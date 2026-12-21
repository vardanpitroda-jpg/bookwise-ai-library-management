"""Atomic, idempotent book circulation (issue & return) service."""

from __future__ import annotations

from datetime import date, timedelta

from sqlalchemy import Engine, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload

from src.config import (
    COPY_AVAILABLE,
    COPY_ISSUED,
    COPY_RESERVED,
    DAILY_OVERDUE_FINE_INR,
    LOAN_ACTIVE,
    LOAN_PERIOD_DAYS,
    LOAN_RETURNED,
    MAX_ACTIVE_LOANS_PER_MEMBER,
    MEMBER_ACTIVE,
    RES_FULFILLED,
    RES_READY,
    RES_WAITING,
)
from src.database import session_scope, write_transaction
from src.models import BookCopy, BookInteraction, Loan, Member, Reservation
from src.permissions import Actor, require_librarian
from src.services.audit import record_audit
from src.services.reservations import assign_copy_to_next_waiter


class CirculationError(ValueError):
    """Domain rule violation during issue or return."""


def _next_loan_code(session: Session) -> str:
    max_id = session.execute(select(func.max(Loan.id))).scalar() or 0
    return f"LN-{int(max_id) + 1:05d}"


def calculate_overdue_and_fine(
    due_date: date,
    as_of_date: date,
    daily_rate: float = DAILY_OVERDUE_FINE_INR,
) -> tuple[int, float]:
    """Compute overdue days and academic demo fine amount."""
    overdue_days = max(0, (as_of_date - due_date).days)
    fine = round(overdue_days * daily_rate, 2)
    return overdue_days, fine


def issue_book(
    engine: Engine,
    actor: Actor,
    *,
    member_id: int,
    book_copy_id: int,
    issue_date: date | None = None,
    loan_days: int = LOAN_PERIOD_DAYS,
    idempotency_key: str | None = None,
) -> dict[str, object]:
    """Atomically issue a physical copy to an eligible member with idempotency protection."""
    require_librarian(actor, "Issue Book")
    if loan_days < 1 or loan_days > 90:
        raise CirculationError("Loan period must be between 1 and 90 days.")

    eff_issue_date = issue_date or date.today()
    eff_due_date = eff_issue_date + timedelta(days=loan_days)

    try:
        with write_transaction(engine) as session:
            # 1. Idempotency check (duplicate form submit protection)
            if idempotency_key:
                existing = session.execute(
                    select(Loan)
                    .options(joinedload(Loan.copy).joinedload(BookCopy.book), joinedload(Loan.member))
                    .where(Loan.idempotency_key == idempotency_key)
                ).scalar_one_or_none()
                if existing:
                    return {
                        "id": existing.id,
                        "loan_code": existing.loan_code,
                        "member_code": existing.member.member_code,
                        "accession_no": existing.copy.accession_no,
                        "title": existing.copy.book.title,
                        "issue_date": existing.issue_date,
                        "due_date": existing.due_date,
                        "idempotent_replay": True,
                    }

            # 2. Validate member & borrowing limit
            member = session.get(Member, member_id)
            if not member:
                raise CirculationError("Selected member does not exist.")
            if member.status != MEMBER_ACTIVE:
                raise CirculationError(
                    f"Member {member.member_code} ({member.full_name}) is '{member.status}' and cannot borrow books."
                )

            active_loan_count = session.execute(
                select(func.count(Loan.id)).where(
                    Loan.member_id == member.id,
                    Loan.status == LOAN_ACTIVE,
                )
            ).scalar() or 0
            if active_loan_count >= MAX_ACTIVE_LOANS_PER_MEMBER:
                raise CirculationError(
                    f"{member.full_name} has reached the maximum borrowing limit "
                    f"({MAX_ACTIVE_LOANS_PER_MEMBER} active loans)."
                )

            # 3. Validate physical copy & reservation priority
            copy = session.execute(
                select(BookCopy)
                .options(joinedload(BookCopy.book))
                .where(BookCopy.id == book_copy_id)
            ).scalar_one_or_none()
            if not copy:
                raise CirculationError("Selected physical copy does not exist.")

            existing_active_loan = session.execute(
                select(Loan).where(Loan.book_copy_id == copy.id, Loan.status == LOAN_ACTIVE)
            ).scalar_one_or_none()
            if existing_active_loan or copy.status == COPY_ISSUED:
                raise CirculationError(
                    f"Copy {copy.accession_no} is already issued and cannot be issued twice."
                )

            fulfilled_res: Reservation | None = None
            if copy.status == COPY_RESERVED:
                res_for_copy = session.execute(
                    select(Reservation).where(
                        Reservation.assigned_copy_id == copy.id,
                        Reservation.status == RES_READY,
                    )
                ).scalar_one_or_none()
                if not res_for_copy or res_for_copy.member_id != member.id:
                    raise CirculationError(
                        f"Copy {copy.accession_no} is currently held for another member's reservation."
                    )
                fulfilled_res = res_for_copy
            elif copy.status == COPY_AVAILABLE:
                # Honor FIFO waiting queue if any exists
                oldest_waiter = session.execute(
                    select(Reservation)
                    .where(Reservation.book_id == copy.book_id, Reservation.status == RES_WAITING)
                    .order_by(Reservation.reserved_at.asc(), Reservation.id.asc())
                    .limit(1)
                ).scalar_one_or_none()
                if oldest_waiter and oldest_waiter.member_id != member.id:
                    raise CirculationError(
                        f"'{copy.book.title}' has a waiting reservation ({oldest_waiter.reservation_code}) "
                        f"ahead of this member. Please honor the reservation queue."
                    )
                if oldest_waiter and oldest_waiter.member_id == member.id:
                    fulfilled_res = oldest_waiter
            else:
                raise CirculationError(
                    f"Copy {copy.accession_no} has status '{copy.status}' and cannot be issued."
                )

            # 4. Prevent issuing two copies of same title? No, allow or note; just create loan atomically.
            loan_code = _next_loan_code(session)
            loan = Loan(
                loan_code=loan_code,
                book_copy_id=copy.id,
                member_id=member.id,
                issue_date=eff_issue_date,
                due_date=eff_due_date,
                return_date=None,
                overdue_days=0,
                demo_fine_amount=0.0,
                status=LOAN_ACTIVE,
                issued_by=actor.name,
                idempotency_key=idempotency_key,
            )
            copy.status = COPY_ISSUED
            if fulfilled_res is not None:
                fulfilled_res.status = RES_FULFILLED
                fulfilled_res.assigned_copy_id = copy.id
                fulfilled_res.notes = f"Fulfilled via loan {loan_code}."

            session.add(loan)
            session.flush()

            # Record live interaction (skip if identical event exists on same day)
            existing_inter = session.execute(
                select(BookInteraction).where(
                    BookInteraction.member_id == member.id,
                    BookInteraction.book_id == copy.book_id,
                    BookInteraction.interaction_type == "borrow",
                    BookInteraction.interaction_date == eff_issue_date,
                )
            ).scalar_one_or_none()
            if not existing_inter:
                session.add(
                    BookInteraction(
                        member_id=member.id,
                        book_id=copy.book_id,
                        interaction_type="borrow",
                        rating=None,
                        interaction_date=eff_issue_date,
                        split_tag="live",
                    )
                )

            record_audit(
                session,
                actor,
                "BOOK_ISSUED",
                "Loan",
                loan.loan_code,
                f"Issued {copy.accession_no} ('{copy.book.title}') to {member.member_code} ({member.full_name}); due {eff_due_date}.",
            )
            return {
                "id": loan.id,
                "loan_code": loan.loan_code,
                "member_code": member.member_code,
                "member_name": member.full_name,
                "accession_no": copy.accession_no,
                "title": copy.book.title,
                "issue_date": eff_issue_date,
                "due_date": eff_due_date,
                "fulfilled_reservation": fulfilled_res.reservation_code if fulfilled_res else None,
                "idempotent_replay": False,
            }
    except IntegrityError as exc:
        raise CirculationError(
            "Concurrent circulation conflict detected: this physical copy or idempotency key is already recorded."
        ) from exc


def return_book(
    engine: Engine,
    actor: Actor,
    *,
    loan_id: int,
    return_date: date | None = None,
    idempotency_key: str | None = None,
) -> dict[str, object]:
    """Atomically return an active loan, compute overdue demo fine, and hand off to FIFO queue."""
    require_librarian(actor, "Return Book")
    eff_return_date = return_date or date.today()

    with write_transaction(engine) as session:
        if idempotency_key:
            existing = session.execute(
                select(Loan)
                .options(joinedload(Loan.copy).joinedload(BookCopy.book), joinedload(Loan.member))
                .where(Loan.return_idempotency_key == idempotency_key)
            ).scalar_one_or_none()
            if existing:
                return {
                    "loan_code": existing.loan_code,
                    "accession_no": existing.copy.accession_no,
                    "title": existing.copy.book.title,
                    "return_date": existing.return_date,
                    "overdue_days": existing.overdue_days,
                    "demo_fine_amount": existing.demo_fine_amount,
                    "assigned_reservation": None,
                    "idempotent_replay": True,
                }

        loan = session.execute(
            select(Loan)
            .options(joinedload(Loan.copy).joinedload(BookCopy.book), joinedload(Loan.member))
            .where(Loan.id == loan_id)
        ).scalar_one_or_none()
        if not loan:
            raise CirculationError("Loan record not found.")
        if loan.status == LOAN_RETURNED:
            raise CirculationError(f"Loan {loan.loan_code} has already been returned on {loan.return_date}.")
        if eff_return_date < loan.issue_date:
            raise CirculationError(
                f"Return date ({eff_return_date}) cannot be earlier than issue date ({loan.issue_date})."
            )

        overdue_days, fine = calculate_overdue_and_fine(loan.due_date, eff_return_date)
        loan.return_date = eff_return_date
        loan.overdue_days = overdue_days
        loan.demo_fine_amount = fine
        loan.status = LOAN_RETURNED
        loan.returned_to = actor.name
        loan.return_idempotency_key = idempotency_key

        copy = loan.copy
        next_res = assign_copy_to_next_waiter(session, copy, actor)

        record_audit(
            session,
            actor,
            "BOOK_RETURNED",
            "Loan",
            loan.loan_code,
            (
                f"Returned {copy.accession_no} ('{copy.book.title}') from {loan.member.member_code}. "
                f"Overdue: {overdue_days} day(s), Demo fine: ₹{fine:.2f}. "
                f"Next hold: {next_res.reservation_code if next_res else 'none (available)'}."
            ),
        )
        return {
            "loan_code": loan.loan_code,
            "member_code": loan.member.member_code,
            "member_name": loan.member.full_name,
            "accession_no": copy.accession_no,
            "title": copy.book.title,
            "return_date": eff_return_date,
            "overdue_days": overdue_days,
            "demo_fine_amount": fine,
            "new_copy_status": copy.status,
            "assigned_reservation": next_res.reservation_code if next_res else None,
            "idempotent_replay": False,
        }


def list_loans(
    engine: Engine,
    actor: Actor,
    status_filter: str = "active",
    search: str = "",
) -> list[dict[str, object]]:
    today = date.today()
    with session_scope(engine) as session:
        stmt = (
            select(Loan)
            .options(
                joinedload(Loan.copy).joinedload(BookCopy.book),
                joinedload(Loan.member),
            )
            .order_by(Loan.issue_date.desc(), Loan.id.desc())
        )
        if actor.is_student and actor.member_id is not None:
            stmt = stmt.where(Loan.member_id == actor.member_id)
        if status_filter == "active":
            stmt = stmt.where(Loan.status == LOAN_ACTIVE)
        elif status_filter == "overdue":
            stmt = stmt.where(Loan.status == LOAN_ACTIVE, Loan.due_date < today)
        elif status_filter == "returned":
            stmt = stmt.where(Loan.status == LOAN_RETURNED)

        loans = session.execute(stmt).unique().scalars().all()
        q = search.strip().lower()
        rows: list[dict[str, object]] = []
        for ln in loans:
            title = ln.copy.book.title
            m_name = ln.member.full_name
            m_code = ln.member.member_code
            acc = ln.copy.accession_no
            if q and q not in title.lower() and q not in m_name.lower() and q not in m_code.lower() and q not in acc.lower() and q not in ln.loan_code.lower():
                continue
            if ln.status == LOAN_ACTIVE:
                ov_days, fine = calculate_overdue_and_fine(ln.due_date, today)
            else:
                ov_days, fine = ln.overdue_days, ln.demo_fine_amount
            rows.append(
                {
                    "id": ln.id,
                    "loan_code": ln.loan_code,
                    "book_id": ln.copy.book_id,
                    "title": title,
                    "accession_no": acc,
                    "member_id": ln.member_id,
                    "member_code": m_code,
                    "member_name": m_name,
                    "department": ln.member.department,
                    "issue_date": ln.issue_date,
                    "due_date": ln.due_date,
                    "return_date": ln.return_date,
                    "overdue_days": ov_days,
                    "demo_fine_amount": fine,
                    "status": ln.status,
                    "is_overdue": ln.status == LOAN_ACTIVE and ln.due_date < today,
                }
            )
        return rows


def list_reserved_copies_for_member(engine: Engine, member_id: int) -> list[dict[str, object]]:
    with session_scope(engine) as session:
        rows = session.execute(
            select(Reservation)
            .options(joinedload(Reservation.book), joinedload(Reservation.assigned_copy))
            .where(
                Reservation.member_id == member_id,
                Reservation.status == RES_READY,
                Reservation.assigned_copy_id.is_not(None),
            )
        ).unique().scalars().all()
        return [
            {
                "reservation_code": r.reservation_code,
                "book_id": r.book_id,
                "title": r.book.title,
                "copy_id": r.assigned_copy.id,
                "accession_no": r.assigned_copy.accession_no,
                "hold_expires_at": r.hold_expires_at,
            }
            for r in rows
            if r.assigned_copy is not None
        ]
