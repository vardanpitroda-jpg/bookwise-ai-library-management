"""Deterministic database seeding for BookWise AI from verified project CSVs."""

from __future__ import annotations

import csv
import random
from datetime import date, datetime, timedelta

from sqlalchemy.orm import Session

from src.config import (
    APP_VERSION,
    CATALOG_CSV_PATH,
    COPY_AVAILABLE,
    COPY_ISSUED,
    COPY_RESERVED,
    DAILY_OVERDUE_FINE_INR,
    INTERACTIONS_CSV_PATH,
    LOAN_ACTIVE,
    LOAN_PERIOD_DAYS,
    LOAN_RETURNED,
    MAX_ACTIVE_LOANS_PER_MEMBER,
    MEMBER_ACTIVE,
    MEMBER_INACTIVE,
    RES_READY,
    RES_WAITING,
    RESERVATION_HOLD_DAYS,
)
from src.models import (
    AuditLog,
    Book,
    BookCopy,
    BookInteraction,
    Category,
    DemoSessionMetadata,
    Loan,
    Member,
    MemberPreference,
    Reservation,
)


def _category_meta() -> dict[str, tuple[str, str, str, str]]:
    from scripts.generate_datasets import CATEGORIES

    return {name: (code, zone, color, desc) for name, code, zone, color, desc in CATEGORIES}


def _department_affinities() -> dict[str, tuple[list[str], list[str]]]:
    from scripts.generate_datasets import DEPT_AFFINITIES

    return DEPT_AFFINITIES


def seed_database(session: Session, session_id: str = "demo", seed: int = 2026) -> dict[str, int]:
    """Deterministically seed categories, books, copies, members, loans, reservations, and interactions.

    Safe to call repeatedly: exits early if categories already exist.
    """
    existing_cats = session.query(Category).count()
    if existing_cats > 0:
        return {"skipped": 1}

    rng = random.Random(seed)
    today = date.today()
    cat_meta = _category_meta()
    dept_affinities = _department_affinities()

    # Ensure CSVs exist
    if not CATALOG_CSV_PATH.exists() or not INTERACTIONS_CSV_PATH.exists():
        from scripts.generate_datasets import generate_all

        generate_all(seed=seed)

    # 1. Categories
    category_map: dict[str, Category] = {}
    for cat_name, (code, zone, color, desc) in cat_meta.items():
        cat = Category(name=cat_name, code=code, shelf_zone=zone, accent_color=color, description=desc)
        session.add(cat)
        category_map[cat_name] = cat
    session.flush()

    # 2. Books & Physical Copies from library_recommendation_dataset.csv
    book_by_code: dict[str, Book] = {}
    copies_by_book_id: dict[int, list[BookCopy]] = {}
    total_copies = 0

    with CATALOG_CSV_PATH.open("r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            cat = category_map[row["category"]]
            book = Book(
                book_code=row["book_code"],
                title=row["title"],
                author=row["author"],
                isbn=row["isbn"].strip() or None,
                category_id=cat.id,
                description=row["description"],
                language=row["language"] or "English",
                publication_year=int(row["publication_year"]),
                publisher=row["publisher"],
                shelf_location=row["shelf_location"],
                keywords=row["keywords"],
                is_archived=False,
            )
            session.add(book)
            session.flush()
            book_by_code[book.book_code] = book

            # Create 2-4 physical copies per title
            n_copies = rng.choices([2, 3, 4], weights=[0.28, 0.50, 0.22])[0]
            copies_by_book_id[book.id] = []
            for c_idx in range(1, n_copies + 1):
                accession_no = f"BW-{cat.code}-{row['book_code'].split('-')[-1]}-C{c_idx}"
                acq_days_ago = rng.randint(120, 900)
                copy = BookCopy(
                    book_id=book.id,
                    accession_no=accession_no,
                    shelf_location=book.shelf_location,
                    status=COPY_AVAILABLE,
                    condition=rng.choices(["New", "Good", "Good", "Fair"], weights=[0.25, 0.5, 0.15, 0.1])[0],
                    acquired_date=today - timedelta(days=acq_days_ago),
                    notes="Synthetic catalog copy",
                )
                session.add(copy)
                copies_by_book_id[book.id].append(copy)
                total_copies += 1
    session.flush()

    # 3. Fictional Members (80 students across 8 departments)
    from scripts.generate_datasets import build_member_profiles

    member_profiles = build_member_profiles(random.Random(seed), count=80)
    member_by_code: dict[str, Member] = {}
    all_members: list[Member] = []
    for idx, prof in enumerate(member_profiles, start=1):
        status = MEMBER_INACTIVE if idx in (78, 79, 80) else MEMBER_ACTIVE
        enroll_days = rng.randint(180, 1100)
        member = Member(
            member_code=str(prof["member_code"]),
            full_name=str(prof["full_name"]),
            department=str(prof["department"]),
            academic_year=str(prof["academic_year"]),
            enrollment_date=today - timedelta(days=enroll_days),
            status=status,
            is_synthetic=True,
        )
        session.add(member)
        session.flush()
        member_by_code[member.member_code] = member
        all_members.append(member)

        primary_cats, secondary_cats = dept_affinities[member.department]
        pref_cats = primary_cats + secondary_cats[:1]
        session.add(
            MemberPreference(
                member_id=member.id,
                preferred_categories=", ".join(pref_cats),
                interest_keywords="",
                liked_book_codes="",
            )
        )

    active_members = [m for m in all_members if m.status == MEMBER_ACTIVE]
    all_books = list(book_by_code.values())

    # Map category -> list of books
    books_by_cat_name: dict[str, list[Book]] = {}
    cat_name_by_id = {c.id: c.name for c in category_map.values()}
    for b in all_books:
        books_by_cat_name.setdefault(cat_name_by_id[b.category_id], []).append(b)

    # Helper to pick a department-aligned book
    def pick_book_for_member(m: Member) -> Book:
        primary, secondary = dept_affinities[m.department]
        roll = rng.random()
        if roll < 0.60:
            pool = books_by_cat_name[rng.choice(primary)]
        elif roll < 0.88:
            pool = books_by_cat_name[rng.choice(secondary)]
        else:
            pool = all_books
        return rng.choice(pool)

    # 4. Historical Returned Loans (across past ~8 months for rich monthly analytics)
    loan_seq = 1
    returned_count = 0
    for _ in range(260):
        member = rng.choice(active_members)
        book = pick_book_for_member(member)
        copy = rng.choice(copies_by_book_id[book.id])
        issue_offset = rng.randint(20, 240)
        issue_dt = today - timedelta(days=issue_offset)
        if issue_dt < member.enrollment_date:
            issue_dt = member.enrollment_date + timedelta(days=1)
        if issue_dt > today - timedelta(days=16):
            continue
        due_dt = issue_dt + timedelta(days=LOAN_PERIOD_DAYS)
        # Most returned on time, ~18% slightly overdue
        if rng.random() < 0.18:
            hold_days = rng.randint(LOAN_PERIOD_DAYS + 1, LOAN_PERIOD_DAYS + 9)
        else:
            hold_days = rng.randint(3, LOAN_PERIOD_DAYS)
        ret_dt = min(issue_dt + timedelta(days=hold_days), today - timedelta(days=1))
        overdue_days = max(0, (ret_dt - due_dt).days)
        fine = round(overdue_days * DAILY_OVERDUE_FINE_INR, 2)

        session.add(
            Loan(
                loan_code=f"LN-{loan_seq:05d}",
                book_copy_id=copy.id,
                member_id=member.id,
                issue_date=issue_dt,
                due_date=due_dt,
                return_date=ret_dt,
                overdue_days=overdue_days,
                demo_fine_amount=fine,
                status=LOAN_RETURNED,
                issued_by="Demo Librarian",
                returned_to="Demo Librarian",
            )
        )
        loan_seq += 1
        returned_count += 1

    # 5. Active Loans (respecting copy exclusivity & member borrowing limits)
    # Include some overdue loans (~12), some due soon (~10), and normal active loans (~26)
    active_count_by_member: dict[int, int] = {}
    used_copy_ids: set[int] = set()
    active_loans_created = 0

    def try_create_active_loan(member: Member, issue_days_ago: int, book_override: Book | None = None) -> Book | None:
        nonlocal loan_seq, active_loans_created
        if active_count_by_member.get(member.id, 0) >= MAX_ACTIVE_LOANS_PER_MEMBER:
            return None
        book = book_override or pick_book_for_member(member)
        avail_copies = [c for c in copies_by_book_id[book.id] if c.id not in used_copy_ids]
        if not avail_copies:
            return None
        copy = avail_copies[0]
        issue_dt = today - timedelta(days=issue_days_ago)
        due_dt = issue_dt + timedelta(days=LOAN_PERIOD_DAYS)
        copy.status = COPY_ISSUED
        used_copy_ids.add(copy.id)
        active_count_by_member[member.id] = active_count_by_member.get(member.id, 0) + 1
        overdue = max(0, (today - due_dt).days)
        session.add(
            Loan(
                loan_code=f"LN-{loan_seq:05d}",
                book_copy_id=copy.id,
                member_id=member.id,
                issue_date=issue_dt,
                due_date=due_dt,
                return_date=None,
                overdue_days=overdue,
                demo_fine_amount=round(overdue * DAILY_OVERDUE_FINE_INR, 2),
                status=LOAN_ACTIVE,
                issued_by="Demo Librarian",
            )
        )
        loan_seq += 1
        active_loans_created += 1
        return book

    # Give MEM-0001 (default Demo Student) 2 active loans (1 normal, 1 due soon) for rich demo experience
    demo_student = member_by_code.get("MEM-0001")
    if demo_student:
        try_create_active_loan(demo_student, issue_days_ago=12, book_override=book_by_code.get("BK-CS-001"))
        try_create_active_loan(demo_student, issue_days_ago=5, book_override=book_by_code.get("BK-AI-003"))

    # 12 clearly overdue loans
    overdue_attempts = 0
    while overdue_attempts < 12:
        m = rng.choice(active_members[1:])
        days_ago = rng.randint(LOAN_PERIOD_DAYS + 2, LOAN_PERIOD_DAYS + 18)
        if try_create_active_loan(m, issue_days_ago=days_ago):
            overdue_attempts += 1

    # 10 due-soon loans (due within 0..4 days)
    due_soon = 0
    while due_soon < 10:
        m = rng.choice(active_members[1:])
        days_ago = rng.randint(LOAN_PERIOD_DAYS - 4, LOAN_PERIOD_DAYS)
        if try_create_active_loan(m, issue_days_ago=days_ago):
            due_soon += 1

    # 24 normal active loans
    normal = 0
    while normal < 24:
        m = rng.choice(active_members[1:])
        days_ago = rng.randint(1, 9)
        if try_create_active_loan(m, issue_days_ago=days_ago):
            normal += 1

    session.flush()

    # 6. Reservations (both ready_for_pickup holding a reserved copy & waiting queue)
    res_seq = 1
    reserved_pairs: set[tuple[int, int]] = set()
    # Pick 4 books with an available copy to place a READY_FOR_PICKUP hold
    ready_created = 0
    for book in all_books:
        if ready_created >= 4:
            break
        avail = [c for c in copies_by_book_id[book.id] if c.status == COPY_AVAILABLE]
        if len(avail) >= 2:
            m = rng.choice(active_members)
            if (book.id, m.id) in reserved_pairs:
                continue
            copy = avail[0]
            copy.status = COPY_RESERVED
            reserved_pairs.add((book.id, m.id))
            session.add(
                Reservation(
                    reservation_code=f"RS-{res_seq:04d}",
                    book_id=book.id,
                    member_id=m.id,
                    assigned_copy_id=copy.id,
                    reserved_at=datetime.now() - timedelta(days=2),
                    hold_expires_at=today + timedelta(days=RESERVATION_HOLD_DAYS - 1),
                    status=RES_READY,
                    notes="Copy set aside at circulation desk",
                )
            )
            res_seq += 1
            ready_created += 1

    # Waiting reservations (8)
    waiting_created = 0
    attempts = 0
    while waiting_created < 8 and attempts < 80:
        attempts += 1
        book = rng.choice(all_books)
        m = rng.choice(active_members)
        if (book.id, m.id) in reserved_pairs:
            continue
        reserved_pairs.add((book.id, m.id))
        session.add(
            Reservation(
                reservation_code=f"RS-{res_seq:04d}",
                book_id=book.id,
                member_id=m.id,
                assigned_copy_id=None,
                reserved_at=datetime.now() - timedelta(hours=rng.randint(3, 96)),
                hold_expires_at=None,
                status=RES_WAITING,
                notes="Queued in FIFO priority order",
            )
        )
        res_seq += 1
        waiting_created += 1

    # 7. Seed BookInteractions from member_interactions_dataset.csv
    inter_count = 0
    liked_by_member: dict[int, list[str]] = {}
    with INTERACTIONS_CSV_PATH.open("r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            m = member_by_code.get(row["member_code"])
            b = book_by_code.get(row["book_code"])
            if not m or not b:
                continue
            rating = int(row["rating"]) if row["rating"] else None
            ev_date = date.fromisoformat(row["interaction_date"])
            session.add(
                BookInteraction(
                    member_id=m.id,
                    book_id=b.id,
                    interaction_type=row["interaction_type"],
                    rating=rating,
                    interaction_date=ev_date,
                    split_tag="csv_history",
                )
            )
            inter_count += 1
            if rating and rating >= 4:
                liked_by_member.setdefault(m.id, []).append(b.book_code)

    # Populate liked_book_codes on MemberPreference from top-rated history
    for m_id, codes in liked_by_member.items():
        pref = session.query(MemberPreference).filter_by(member_id=m_id).first()
        if pref:
            pref.liked_book_codes = ", ".join(codes[:6])

    # 8. Seed initial Audit Logs & Demo Session Metadata
    session.add(
        AuditLog(
            actor_role="system",
            actor_name="BookWise Seeder",
            action="DATABASE_SEEDED",
            entity_type="System",
            entity_ref=session_id,
            details=(
                f"Initialized synthetic academic demo catalog: {len(all_books)} titles, "
                f"{total_copies} physical copies, {len(all_members)} members."
            ),
        )
    )
    session.add(
        DemoSessionMetadata(
            session_id=session_id,
            schema_version=APP_VERSION,
            notes="Deterministic synthetic seed (no real student PII or invented ISBNs).",
        )
    )
    session.flush()
    return {
        "categories": len(category_map),
        "books": len(all_books),
        "copies": total_copies,
        "members": len(all_members),
        "returned_loans": returned_count,
        "active_loans": active_loans_created,
        "reservations": ready_created + waiting_created,
        "interactions": inter_count,
    }
