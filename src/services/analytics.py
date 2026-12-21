"""Live database analytics and reporting queries (no hardcoded numbers)."""

from __future__ import annotations

from datetime import date, timedelta

import pandas as pd
from sqlalchemy import Engine, func, select
from sqlalchemy.orm import joinedload

from src.config import (
    ACTIVE_RES_STATUSES,
    COPY_ARCHIVED,
    COPY_AVAILABLE,
    COPY_ISSUED,
    COPY_RESERVED,
    DAILY_OVERDUE_FINE_INR,
    LOAN_ACTIVE,
    LOAN_RETURNED,
    MEMBER_ACTIVE,
)
from src.database import session_scope
from src.models import AuditLog, Book, BookCopy, Category, Loan, Member, Reservation


def get_dashboard_kpis(engine: Engine) -> dict[str, int]:
    """Compute all dashboard KPI counts directly from the live SQLite database.

    Uses consolidated GROUP BY / conditional aggregate queries for minimal latency.
    """
    from sqlalchemy import case

    today = date.today()
    with session_scope(engine) as session:
        total_titles = session.execute(
            select(func.count(Book.id)).where(Book.is_archived.is_(False))
        ).scalar() or 0

        copy_counts = dict(
            session.execute(
                select(BookCopy.status, func.count(BookCopy.id))
                .where(BookCopy.status != COPY_ARCHIVED)
                .group_by(BookCopy.status)
            ).all()
        )
        available_copies = int(copy_counts.get(COPY_AVAILABLE, 0))
        reserved_copies = int(copy_counts.get(COPY_RESERVED, 0))
        issued_copies = int(copy_counts.get(COPY_ISSUED, 0))
        total_copies = available_copies + reserved_copies + issued_copies

        active_members = session.execute(
            select(func.count(Member.id)).where(Member.status == MEMBER_ACTIVE)
        ).scalar() or 0

        loan_row = session.execute(
            select(
                func.count(Loan.id),
                func.coalesce(func.sum(case((Loan.due_date < today, 1), else_=0)), 0),
            ).where(Loan.status == LOAN_ACTIVE)
        ).one()
        active_loans = int(loan_row[0] or 0)
        overdue_loans = int(loan_row[1] or 0)

        active_reservations = session.execute(
            select(func.count(Reservation.id)).where(Reservation.status.in_(ACTIVE_RES_STATUSES))
        ).scalar() or 0

    return {
        "total_titles": int(total_titles),
        "total_copies": total_copies,
        "available_copies": available_copies,
        "reserved_copies": reserved_copies,
        "issued_copies": issued_copies,
        "active_members": int(active_members),
        "active_loans": active_loans,
        "overdue_loans": overdue_loans,
        "active_reservations": int(active_reservations),
    }


def get_monthly_borrowing_df(engine: Engine) -> pd.DataFrame:
    with session_scope(engine) as session:
        rows = session.execute(select(Loan.issue_date, Loan.return_date, Loan.status)).all()
    if not rows:
        return pd.DataFrame(columns=["month", "issues", "returns"])

    issue_months = [r.issue_date.strftime("%Y-%m") for r in rows]
    return_months = [r.return_date.strftime("%Y-%m") for r in rows if r.return_date is not None]

    issues_s = pd.Series(issue_months).value_counts().rename("issues")
    returns_s = pd.Series(return_months).value_counts().rename("returns") if return_months else pd.Series(dtype=int, name="returns")
    df = pd.concat([issues_s, returns_s], axis=1).fillna(0).astype(int).reset_index()
    df.columns = ["month", "issues", "returns"]
    return df.sort_values("month").tail(9).reset_index(drop=True)


def get_popular_categories_df(engine: Engine) -> pd.DataFrame:
    with session_scope(engine) as session:
        rows = session.execute(
            select(Category.name, func.count(Loan.id).label("borrow_count"))
            .join(Book, Book.category_id == Category.id)
            .join(BookCopy, BookCopy.book_id == Book.id)
            .join(Loan, Loan.book_copy_id == BookCopy.id)
            .group_by(Category.name)
            .order_by(func.count(Loan.id).desc())
        ).all()
    return pd.DataFrame([{"category": r[0], "borrow_count": int(r[1])} for r in rows])


def get_most_borrowed_books_df(engine: Engine, limit: int = 10) -> pd.DataFrame:
    with session_scope(engine) as session:
        rows = session.execute(
            select(Book.book_code, Book.title, Book.author, Category.name, func.count(Loan.id).label("borrows"))
            .join(Category, Category.id == Book.category_id)
            .join(BookCopy, BookCopy.book_id == Book.id)
            .join(Loan, Loan.book_copy_id == BookCopy.id)
            .group_by(Book.id, Book.book_code, Book.title, Book.author, Category.name)
            .order_by(func.count(Loan.id).desc(), Book.title.asc())
            .limit(limit)
        ).all()
    return pd.DataFrame(
        [
            {"book_code": r[0], "title": r[1], "author": r[2], "category": r[3], "borrows": int(r[4])}
            for r in rows
        ]
    )


def get_department_demand_df(engine: Engine) -> pd.DataFrame:
    with session_scope(engine) as session:
        rows = session.execute(
            select(Member.department, func.count(Loan.id).label("loans"))
            .join(Loan, Loan.member_id == Member.id)
            .group_by(Member.department)
            .order_by(func.count(Loan.id).desc())
        ).all()
    return pd.DataFrame([{"department": r[0], "loans": int(r[1])} for r in rows])


def get_recent_transactions(engine: Engine, limit: int = 10) -> list[dict[str, object]]:
    with session_scope(engine) as session:
        rows = session.execute(
            select(Loan)
            .options(joinedload(Loan.copy).joinedload(BookCopy.book), joinedload(Loan.member))
            .order_by(Loan.created_at.desc(), Loan.id.desc())
            .limit(limit)
        ).unique().scalars().all()
        return [
            {
                "loan_code": ln.loan_code,
                "title": ln.copy.book.title,
                "accession_no": ln.copy.accession_no,
                "member": f"{ln.member.full_name} ({ln.member.member_code})",
                "issue_date": ln.issue_date,
                "due_date": ln.due_date,
                "return_date": ln.return_date,
                "status": ln.status,
            }
            for ln in rows
        ]


def get_upcoming_due_dates(engine: Engine, days_ahead: int = 7) -> list[dict[str, object]]:
    today = date.today()
    horizon = today + timedelta(days=days_ahead)
    with session_scope(engine) as session:
        rows = session.execute(
            select(Loan)
            .options(joinedload(Loan.copy).joinedload(BookCopy.book), joinedload(Loan.member))
            .where(Loan.status == LOAN_ACTIVE, Loan.due_date >= today, Loan.due_date <= horizon)
            .order_by(Loan.due_date.asc())
        ).unique().scalars().all()
        return [
            {
                "loan_code": ln.loan_code,
                "title": ln.copy.book.title,
                "accession_no": ln.copy.accession_no,
                "member_name": ln.member.full_name,
                "member_code": ln.member.member_code,
                "due_date": ln.due_date,
                "days_left": (ln.due_date - today).days,
            }
            for ln in rows
        ]


def get_overdue_report_df(engine: Engine) -> pd.DataFrame:
    today = date.today()
    with session_scope(engine) as session:
        rows = session.execute(
            select(Loan)
            .options(joinedload(Loan.copy).joinedload(BookCopy.book), joinedload(Loan.member))
            .where(Loan.status == LOAN_ACTIVE, Loan.due_date < today)
            .order_by(Loan.due_date.asc())
        ).unique().scalars().all()
    records = []
    for ln in rows:
        ov = max(0, (today - ln.due_date).days)
        records.append(
            {
                "loan_code": ln.loan_code,
                "title": ln.copy.book.title,
                "accession_no": ln.copy.accession_no,
                "member_code": ln.member.member_code,
                "member_name": ln.member.full_name,
                "department": ln.member.department,
                "issue_date": ln.issue_date.isoformat(),
                "due_date": ln.due_date.isoformat(),
                "overdue_days": ov,
                "demo_fine_inr": round(ov * DAILY_OVERDUE_FINE_INR, 2),
            }
        )
    return pd.DataFrame(records)


def get_inventory_report_df(engine: Engine) -> pd.DataFrame:
    with session_scope(engine) as session:
        books = session.execute(
            select(Book).options(joinedload(Book.category), joinedload(Book.copies)).order_by(Book.book_code)
        ).unique().scalars().all()
    records = []
    for b in books:
        active_copies = [c for c in b.copies if c.status != COPY_ARCHIVED]
        records.append(
            {
                "book_code": b.book_code,
                "title": b.title,
                "author": b.author,
                "category": b.category.name,
                "publication_year": b.publication_year,
                "shelf_location": b.shelf_location,
                "total_copies": len(active_copies),
                "available_copies": sum(1 for c in active_copies if c.status == COPY_AVAILABLE),
                "issued_copies": sum(1 for c in active_copies if c.status == COPY_ISSUED),
                "reserved_copies": sum(1 for c in active_copies if c.status == COPY_RESERVED),
            }
        )
    return pd.DataFrame(records)


def get_member_borrowing_report_df(engine: Engine) -> pd.DataFrame:
    with session_scope(engine) as session:
        members = session.execute(
            select(Member).options(joinedload(Member.loans)).order_by(Member.member_code)
        ).unique().scalars().all()
    records = []
    for m in members:
        active_cnt = sum(1 for ln in m.loans if ln.status == LOAN_ACTIVE)
        returned_cnt = sum(1 for ln in m.loans if ln.status == LOAN_RETURNED)
        total_fines = round(sum(ln.demo_fine_amount for ln in m.loans), 2)
        records.append(
            {
                "member_code": m.member_code,
                "full_name": m.full_name,
                "department": m.department,
                "academic_year": m.academic_year,
                "status": m.status,
                "active_loans": active_cnt,
                "returned_loans": returned_cnt,
                "total_loans": len(m.loans),
                "cumulative_demo_fine_inr": total_fines,
            }
        )
    return pd.DataFrame(records)


def get_audit_logs(engine: Engine, limit: int = 120) -> list[dict[str, object]]:
    with session_scope(engine) as session:
        rows = session.execute(
            select(AuditLog).order_by(AuditLog.timestamp.desc(), AuditLog.id.desc()).limit(limit)
        ).scalars().all()
        return [
            {
                "timestamp": r.timestamp.strftime("%Y-%m-%d %H:%M:%S"),
                "actor_role": r.actor_role,
                "actor_name": r.actor_name,
                "action": r.action,
                "entity_type": r.entity_type,
                "entity_ref": r.entity_ref,
                "details": r.details,
            }
            for r in rows
        ]
