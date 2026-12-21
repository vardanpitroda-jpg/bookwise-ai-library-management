"""Student/Member management service with backend RBAC."""

from __future__ import annotations

from datetime import date

from sqlalchemy import Engine, func, or_, select
from sqlalchemy.orm import joinedload

from src.config import (
    ACTIVE_RES_STATUSES,
    LOAN_ACTIVE,
    MAX_ACTIVE_LOANS_PER_MEMBER,
    MEMBER_ACTIVE,
    MEMBER_INACTIVE,
    MEMBER_SUSPENDED,
)
from src.database import session_scope, write_transaction
from src.models import Book, BookCopy, Loan, Member, MemberPreference, Reservation
from src.permissions import Actor, require_librarian, require_self_or_librarian
from src.services.audit import record_audit


class MemberServiceError(ValueError):
    """Domain validation error for member operations."""


def list_members(
    engine: Engine,
    actor: Actor,
    query: str = "",
    status_filter: str = "all",
    department: str | None = None,
) -> list[dict[str, object]]:
    with session_scope(engine) as session:
        stmt = select(Member).order_by(Member.member_code)
        # Students can only view their own profile record in member management
        if actor.is_student and actor.member_id is not None:
            stmt = stmt.where(Member.id == actor.member_id)
        if status_filter in (MEMBER_ACTIVE, MEMBER_INACTIVE, MEMBER_SUSPENDED):
            stmt = stmt.where(Member.status == status_filter)
        if department and department != "All Departments":
            stmt = stmt.where(Member.department == department)
        q = query.strip()
        if q:
            pattern = f"%{q}%"
            stmt = stmt.where(
                or_(
                    Member.full_name.ilike(pattern),
                    Member.member_code.ilike(pattern),
                    Member.department.ilike(pattern),
                )
            )
        members = session.execute(stmt).scalars().all()

        active_loans_rows = session.execute(
            select(Loan.member_id, func.count(Loan.id))
            .where(Loan.status == LOAN_ACTIVE)
            .group_by(Loan.member_id)
        ).all()
        active_loans_map = {mid: int(cnt) for mid, cnt in active_loans_rows}

        total_loans_rows = session.execute(
            select(Loan.member_id, func.count(Loan.id)).group_by(Loan.member_id)
        ).all()
        total_loans_map = {mid: int(cnt) for mid, cnt in total_loans_rows}

        return [
            {
                "id": m.id,
                "member_code": m.member_code,
                "full_name": m.full_name,
                "department": m.department,
                "academic_year": m.academic_year,
                "enrollment_date": m.enrollment_date,
                "status": m.status,
                "current_borrowings": active_loans_map.get(m.id, 0),
                "total_borrowings": total_loans_map.get(m.id, 0),
                "borrow_limit": MAX_ACTIVE_LOANS_PER_MEMBER,
            }
            for m in members
        ]


def get_member_detail(engine: Engine, actor: Actor, member_id: int) -> dict[str, object] | None:
    require_self_or_librarian(actor, member_id, "View Member Details")
    today = date.today()
    with session_scope(engine) as session:
        m = session.execute(
            select(Member)
            .options(joinedload(Member.preferences))
            .where(Member.id == member_id)
        ).scalar_one_or_none()
        if not m:
            return None

        loans = session.execute(
            select(Loan)
            .options(joinedload(Loan.copy).joinedload(BookCopy.book))
            .where(Loan.member_id == m.id)
            .order_by(Loan.issue_date.desc(), Loan.id.desc())
        ).unique().scalars().all()

        reservations = session.execute(
            select(Reservation)
            .options(joinedload(Reservation.book), joinedload(Reservation.assigned_copy))
            .where(Reservation.member_id == m.id)
            .order_by(Reservation.reserved_at.desc())
        ).unique().scalars().all()

        loan_rows = []
        for ln in loans:
            live_overdue = (
                max(0, (today - ln.due_date).days)
                if ln.status == LOAN_ACTIVE
                else ln.overdue_days
            )
            loan_rows.append(
                {
                    "id": ln.id,
                    "loan_code": ln.loan_code,
                    "book_id": ln.copy.book.id,
                    "book_code": ln.copy.book.book_code,
                    "title": ln.copy.book.title,
                    "accession_no": ln.copy.accession_no,
                    "issue_date": ln.issue_date,
                    "due_date": ln.due_date,
                    "return_date": ln.return_date,
                    "overdue_days": live_overdue,
                    "demo_fine_amount": ln.demo_fine_amount,
                    "status": ln.status,
                }
            )

        res_rows = [
            {
                "id": r.id,
                "reservation_code": r.reservation_code,
                "book_id": r.book_id,
                "title": r.book.title,
                "reserved_at": r.reserved_at,
                "hold_expires_at": r.hold_expires_at,
                "assigned_accession": r.assigned_copy.accession_no if r.assigned_copy else "—",
                "status": r.status,
                "is_active": r.status in ACTIVE_RES_STATUSES,
            }
            for r in reservations
        ]

        pref = m.preferences
        return {
            "id": m.id,
            "member_code": m.member_code,
            "full_name": m.full_name,
            "department": m.department,
            "academic_year": m.academic_year,
            "enrollment_date": m.enrollment_date,
            "status": m.status,
            "current_loans": [x for x in loan_rows if x["status"] == LOAN_ACTIVE],
            "history": loan_rows,
            "reservations": res_rows,
            "preferred_categories": [
                x.strip() for x in (pref.preferred_categories if pref else "").split(",") if x.strip()
            ],
            "interest_keywords": (pref.interest_keywords if pref else ""),
            "liked_book_codes": [
                x.strip() for x in (pref.liked_book_codes if pref else "").split(",") if x.strip()
            ],
        }


def get_member_by_code(engine: Engine, member_code: str) -> dict[str, object] | None:
    with session_scope(engine) as session:
        m = session.execute(select(Member).where(Member.member_code == member_code)).scalar_one_or_none()
        if not m:
            return None
        return {
            "id": m.id,
            "member_code": m.member_code,
            "full_name": m.full_name,
            "department": m.department,
            "academic_year": m.academic_year,
            "status": m.status,
        }


def create_member(
    engine: Engine,
    actor: Actor,
    *,
    full_name: str,
    department: str,
    academic_year: str,
    enrollment_date: date | None = None,
    preferred_categories: list[str] | None = None,
) -> dict[str, object]:
    require_librarian(actor, "Register Member")
    name = full_name.strip()
    if len(name) < 2:
        raise MemberServiceError("Fictional student name must be at least 2 characters.")

    with write_transaction(engine) as session:
        existing_codes = session.execute(select(Member.member_code)).scalars().all()
        max_num = 0
        for code in existing_codes:
            parts = code.split("-")
            if len(parts) == 2 and parts[1].isdigit():
                max_num = max(max_num, int(parts[1]))
        member_code = f"MEM-{max_num + 1:04d}"

        member = Member(
            member_code=member_code,
            full_name=name,
            department=department.strip(),
            academic_year=academic_year.strip(),
            enrollment_date=enrollment_date or date.today(),
            status=MEMBER_ACTIVE,
            is_synthetic=True,
        )
        session.add(member)
        session.flush()
        session.add(
            MemberPreference(
                member_id=member.id,
                preferred_categories=", ".join(preferred_categories or []),
                interest_keywords="",
                liked_book_codes="",
            )
        )
        record_audit(
            session,
            actor,
            "MEMBER_CREATED",
            "Member",
            member.member_code,
            f"Registered fictional student '{member.full_name}' ({member.department}).",
        )
        return {
            "id": member.id,
            "member_code": member.member_code,
            "full_name": member.full_name,
        }


def update_member(
    engine: Engine,
    actor: Actor,
    member_id: int,
    *,
    full_name: str,
    department: str,
    academic_year: str,
    status: str,
) -> None:
    require_librarian(actor, "Edit Member")
    if status not in (MEMBER_ACTIVE, MEMBER_INACTIVE, MEMBER_SUSPENDED):
        raise MemberServiceError(f"Invalid member status: {status}")
    if len(full_name.strip()) < 2:
        raise MemberServiceError("Name must be at least 2 characters.")

    with write_transaction(engine) as session:
        member = session.get(Member, member_id)
        if not member:
            raise MemberServiceError("Member not found.")
        member.full_name = full_name.strip()
        member.department = department.strip()
        member.academic_year = academic_year.strip()
        member.status = status
        record_audit(
            session,
            actor,
            "MEMBER_UPDATED",
            "Member",
            member.member_code,
            f"Updated profile ({member.department}, {member.academic_year}, status={member.status}).",
        )


def save_member_preferences(
    engine: Engine,
    actor: Actor,
    member_id: int,
    preferred_categories: list[str],
    interest_keywords: str = "",
    liked_book_codes: list[str] | None = None,
) -> None:
    require_self_or_librarian(actor, member_id, "Update Reading Preferences")
    with write_transaction(engine) as session:
        member = session.get(Member, member_id)
        if not member:
            raise MemberServiceError("Member not found.")
        pref = session.execute(
            select(MemberPreference).where(MemberPreference.member_id == member_id)
        ).scalar_one_or_none()
        if not pref:
            pref = MemberPreference(member_id=member_id)
            session.add(pref)
        pref.preferred_categories = ", ".join(dict.fromkeys(c.strip() for c in preferred_categories if c.strip()))
        pref.interest_keywords = interest_keywords.strip()
        if liked_book_codes is not None:
            valid_codes = [c.strip() for c in liked_book_codes if c.strip()]
            # Verify book codes exist
            found = session.execute(select(Book.book_code).where(Book.book_code.in_(valid_codes))).scalars().all()
            pref.liked_book_codes = ", ".join(dict.fromkeys(found))
        record_audit(
            session,
            actor,
            "PREFERENCES_UPDATED",
            "Member",
            member.member_code,
            f"Saved {len(preferred_categories)} preferred categories for AI discovery.",
        )
