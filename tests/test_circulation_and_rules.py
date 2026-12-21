"""Tests for transactional circulation, limits, idempotency, overdue, and reservations."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta

import pytest
from sqlalchemy import Engine

from src.config import (
    COPY_AVAILABLE,
    COPY_RESERVED,
    DAILY_OVERDUE_FINE_INR,
    LOAN_PERIOD_DAYS,
    MAX_ACTIVE_LOANS_PER_MEMBER,
    RES_READY,
    RES_WAITING,
)
from src.database import run_integrity_check
from src.permissions import Actor
from src.services.books import create_book, get_available_copies_for_book, get_book_detail, list_categories
from src.services.circulation import (
    CirculationError,
    calculate_overdue_and_fine,
    issue_book,
    return_book,
)
from src.services.members import create_member
from src.services.reservations import ReservationError, cancel_reservation, create_reservation


def _make_fresh_book(engine: Engine, librarian: Actor, copies: int = 1) -> tuple[int, list[int]]:
    cats = list_categories(engine)
    created = create_book(
        engine,
        librarian,
        title=f"Circulation Test Book {date.today().isoformat()}",
        author="Test Author",
        category_id=int(cats[0]["id"]),
        description="Book specifically created for circulation verification.",
        publication_year=2025,
        shelf_location="Zone T1",
        initial_copies=copies,
    )
    avail = get_available_copies_for_book(engine, int(created["id"]))
    return int(created["id"]), [int(c["id"]) for c in avail]


def _make_fresh_member(engine: Engine, librarian: Actor, name: str) -> int:
    m = create_member(
        engine,
        librarian,
        full_name=name,
        department="Computer Science",
        academic_year="2nd Year",
    )
    return int(m["id"])


def test_issue_reduces_availability_once_and_idempotency_works(
    seeded_engine: Engine, librarian: Actor
) -> None:
    book_id, copy_ids = _make_fresh_book(seeded_engine, librarian, copies=2)
    member_id = _make_fresh_member(seeded_engine, librarian, "Idempotency Student")

    idem = "idem-issue-001"
    r1 = issue_book(seeded_engine, librarian, member_id=member_id, book_copy_id=copy_ids[0], idempotency_key=idem)
    r2 = issue_book(seeded_engine, librarian, member_id=member_id, book_copy_id=copy_ids[0], idempotency_key=idem)

    assert r1["idempotent_replay"] is False
    assert r2["idempotent_replay"] is True
    assert r1["loan_code"] == r2["loan_code"]

    detail = get_book_detail(seeded_engine, book_id)
    assert detail is not None
    assert detail["available_copies"] == 1
    assert detail["issued_copies"] == 1


def test_concurrent_issue_same_copy_only_one_succeeds(
    seeded_engine: Engine, librarian: Actor
) -> None:
    _book_id, copy_ids = _make_fresh_book(seeded_engine, librarian, copies=1)
    m1 = _make_fresh_member(seeded_engine, librarian, "Concurrent Reader One")
    m2 = _make_fresh_member(seeded_engine, librarian, "Concurrent Reader Two")

    def attempt(mid: int) -> str:
        try:
            res = issue_book(seeded_engine, librarian, member_id=mid, book_copy_id=copy_ids[0])
            return f"ok:{res['loan_code']}"
        except CirculationError:
            return "rejected"

    with ThreadPoolExecutor(max_workers=2) as pool:
        outcomes = list(pool.map(attempt, [m1, m2]))

    assert sum(1 for o in outcomes if o.startswith("ok:")) == 1
    assert outcomes.count("rejected") == 1
    assert run_integrity_check(seeded_engine)["healthy"] is True


def test_borrowing_limit_enforced(seeded_engine: Engine, librarian: Actor) -> None:
    _book_id, copy_ids = _make_fresh_book(seeded_engine, librarian, copies=MAX_ACTIVE_LOANS_PER_MEMBER + 1)
    member_id = _make_fresh_member(seeded_engine, librarian, "Heavy Reader")

    for i in range(MAX_ACTIVE_LOANS_PER_MEMBER):
        issue_book(seeded_engine, librarian, member_id=member_id, book_copy_id=copy_ids[i])

    with pytest.raises(CirculationError, match="maximum borrowing limit"):
        issue_book(seeded_engine, librarian, member_id=member_id, book_copy_id=copy_ids[-1])


def test_return_restores_availability_and_blocks_duplicate_or_invalid_return(
    seeded_engine: Engine, librarian: Actor
) -> None:
    book_id, copy_ids = _make_fresh_book(seeded_engine, librarian, copies=1)
    member_id = _make_fresh_member(seeded_engine, librarian, "Return Tester")

    iss_date = date.today() - timedelta(days=LOAN_PERIOD_DAYS + 5)
    loan = issue_book(seeded_engine, librarian, member_id=member_id, book_copy_id=copy_ids[0], issue_date=iss_date)

    # Reject return before issue date
    with pytest.raises(CirculationError, match="earlier than issue date"):
        return_book(seeded_engine, librarian, loan_id=int(loan["id"]), return_date=iss_date - timedelta(days=1))

    # Valid return with overdue calculation + idempotency key
    ret_idem = "idem-ret-001"
    r1 = return_book(seeded_engine, librarian, loan_id=int(loan["id"]), return_date=date.today(), idempotency_key=ret_idem)
    assert r1["overdue_days"] == 5
    assert r1["demo_fine_amount"] == round(5 * DAILY_OVERDUE_FINE_INR, 2)
    assert r1["new_copy_status"] == COPY_AVAILABLE

    # Idempotent replay returns same result without error or double mutation
    r2 = return_book(seeded_engine, librarian, loan_id=int(loan["id"]), return_date=date.today(), idempotency_key=ret_idem)
    assert r2["idempotent_replay"] is True

    # Non-idempotent second return is explicitly rejected
    with pytest.raises(CirculationError, match="already been returned"):
        return_book(seeded_engine, librarian, loan_id=int(loan["id"]), return_date=date.today(), idempotency_key="different-key")

    detail = get_book_detail(seeded_engine, book_id)
    assert detail is not None
    assert detail["available_copies"] == 1


def test_overdue_calculation_exact() -> None:
    due = date(2026, 5, 1)
    assert calculate_overdue_and_fine(due, date(2026, 4, 28)) == (0, 0.0)
    assert calculate_overdue_and_fine(due, date(2026, 5, 1)) == (0, 0.0)
    assert calculate_overdue_and_fine(due, date(2026, 5, 8), daily_rate=10.0) == (7, 70.0)


def test_reservation_priority_fifo_and_duplicate_blocked(
    seeded_engine: Engine, librarian: Actor
) -> None:
    book_id, copy_ids = _make_fresh_book(seeded_engine, librarian, copies=1)
    m_holder = _make_fresh_member(seeded_engine, librarian, "Current Holder")
    m_wait1 = _make_fresh_member(seeded_engine, librarian, "First Waiter")
    m_wait2 = _make_fresh_member(seeded_engine, librarian, "Second Waiter")

    loan = issue_book(seeded_engine, librarian, member_id=m_holder, book_copy_id=copy_ids[0])

    # Place FIFO reservations while copy is issued
    res1 = create_reservation(seeded_engine, librarian, book_id=book_id, member_id=m_wait1)
    res2 = create_reservation(seeded_engine, librarian, book_id=book_id, member_id=m_wait2)
    assert res1["status"] == RES_WAITING
    assert res2["status"] == RES_WAITING

    # Duplicate active reservation rejected
    with pytest.raises(ReservationError, match="already has an active reservation"):
        create_reservation(seeded_engine, librarian, book_id=book_id, member_id=m_wait1)

    # Returning the copy must hold it for m_wait1 (NOT make it freely available)
    ret = return_book(seeded_engine, librarian, loan_id=int(loan["id"]))
    assert ret["new_copy_status"] == COPY_RESERVED
    assert ret["assigned_reservation"] == res1["reservation_code"]

    # m_wait2 cannot steal the reserved copy
    with pytest.raises(CirculationError, match="held for another member"):
        issue_book(seeded_engine, librarian, member_id=m_wait2, book_copy_id=copy_ids[0])

    # Cancelling res1 automatically reassigns the copy to res2
    cancel_out = cancel_reservation(seeded_engine, librarian, int(res1["id"]))
    assert cancel_out["reassigned_to"] == res2["reservation_code"]

    # Now m_wait2 can borrow their held copy, fulfilling res2
    fulfilled = issue_book(seeded_engine, librarian, member_id=m_wait2, book_copy_id=copy_ids[0])
    assert fulfilled["fulfilled_reservation"] == res2["reservation_code"]
    assert run_integrity_check(seeded_engine)["healthy"] is True

    # Verify unused RES_READY import semantics: fresh book reservation gets RES_READY immediately
    book2_id, _ = _make_fresh_book(seeded_engine, librarian, copies=1)
    ready_res = create_reservation(seeded_engine, librarian, book_id=book2_id, member_id=m_holder)
    assert ready_res["status"] == RES_READY
