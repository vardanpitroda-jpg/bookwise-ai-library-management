"""Book catalog and physical copy management service."""

from __future__ import annotations

from datetime import date

from sqlalchemy import Engine, func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload

from src.config import (
    ACTIVE_RES_STATUSES,
    COPY_ARCHIVED,
    COPY_AVAILABLE,
    COPY_ISSUED,
    COPY_RESERVED,
    COPY_STATUSES,
)
from src.database import session_scope, write_transaction
from src.models import Book, BookCopy, Category, Loan, Reservation
from src.permissions import Actor, require_librarian
from src.services.audit import record_audit


class BookServiceError(ValueError):
    """Domain validation error for book/copy operations."""


def list_categories(engine: Engine) -> list[dict[str, object]]:
    with session_scope(engine) as session:
        rows = session.execute(select(Category).order_by(Category.name)).scalars().all()
        return [
            {
                "id": c.id,
                "name": c.name,
                "code": c.code,
                "shelf_zone": c.shelf_zone,
                "accent_color": c.accent_color,
                "description": c.description,
            }
            for c in rows
        ]


def search_books(
    engine: Engine,
    query: str = "",
    category_name: str | None = None,
    availability: str = "all",
    include_archived: bool = False,
) -> list[dict[str, object]]:
    """Search titles and aggregate live physical copy counts via SQL GROUP BY."""
    with session_scope(engine) as session:
        stmt = select(Book).options(joinedload(Book.category)).order_by(Book.title)
        if not include_archived:
            stmt = stmt.where(Book.is_archived.is_(False))
        if category_name and category_name != "All Categories":
            stmt = stmt.join(Book.category).where(Category.name == category_name)
        q = query.strip()
        if q:
            pattern = f"%{q}%"
            stmt = stmt.where(
                or_(
                    Book.title.ilike(pattern),
                    Book.author.ilike(pattern),
                    Book.book_code.ilike(pattern),
                    Book.keywords.ilike(pattern),
                    Book.description.ilike(pattern),
                )
            )
        books = session.execute(stmt).scalars().all()
        if not books:
            return []

        # Single grouped SQL count across all copy statuses (avoids hydrating 500+ ORM objects)
        copy_counts_rows = session.execute(
            select(BookCopy.book_id, BookCopy.status, func.count(BookCopy.id))
            .group_by(BookCopy.book_id, BookCopy.status)
        ).all()
        copy_counts: dict[int, dict[str, int]] = {}
        for bid, st, cnt in copy_counts_rows:
            copy_counts.setdefault(int(bid), {})[str(st)] = int(cnt)

        # Active reservation counts per book
        res_counts_rows = session.execute(
            select(Reservation.book_id, func.count(Reservation.id))
            .where(Reservation.status.in_(ACTIVE_RES_STATUSES))
            .group_by(Reservation.book_id)
        ).all()
        res_counts = {int(bid): int(cnt) for bid, cnt in res_counts_rows}

        results: list[dict[str, object]] = []
        for b in books:
            cmap = copy_counts.get(b.id, {})
            avail_count = cmap.get(COPY_AVAILABLE, 0)
            issued_count = cmap.get(COPY_ISSUED, 0)
            reserved_count = cmap.get(COPY_RESERVED, 0)
            archived_count = cmap.get(COPY_ARCHIVED, 0)
            total_physical = avail_count + issued_count + reserved_count

            if availability == "available" and avail_count == 0:
                continue
            if availability == "unavailable" and avail_count > 0:
                continue

            results.append(
                {
                    "id": b.id,
                    "book_code": b.book_code,
                    "title": b.title,
                    "author": b.author,
                    "isbn": b.isbn or "Not assigned (Demo)",
                    "category": b.category.name,
                    "category_code": b.category.code,
                    "accent_color": b.category.accent_color,
                    "description": b.description,
                    "language": b.language,
                    "publication_year": b.publication_year,
                    "publisher": b.publisher,
                    "shelf_location": b.shelf_location,
                    "keywords": b.keywords,
                    "is_archived": b.is_archived,
                    "total_copies": total_physical,
                    "available_copies": avail_count,
                    "issued_copies": issued_count,
                    "reserved_copies": reserved_count,
                    "archived_copies": archived_count,
                    "active_reservations": res_counts.get(b.id, 0),
                }
            )
        return results


def get_book_detail(engine: Engine, book_id: int) -> dict[str, object] | None:
    with session_scope(engine) as session:
        b = session.execute(
            select(Book)
            .options(
                joinedload(Book.category),
                joinedload(Book.copies).joinedload(BookCopy.loans),
            )
            .where(Book.id == book_id)
        ).unique().scalar_one_or_none()
        if not b:
            return None

        active_res = session.execute(
            select(func.count(Reservation.id)).where(
                Reservation.book_id == b.id,
                Reservation.status.in_(ACTIVE_RES_STATUSES),
            )
        ).scalar() or 0

        copies_list = [
            {
                "id": c.id,
                "accession_no": c.accession_no,
                "shelf_location": c.shelf_location,
                "status": c.status,
                "condition": c.condition,
                "acquired_date": c.acquired_date,
                "notes": c.notes,
                "loan_count": len(c.loans),
            }
            for c in sorted(b.copies, key=lambda x: x.accession_no)
        ]
        active_copies = [c for c in copies_list if c["status"] != COPY_ARCHIVED]
        return {
            "id": b.id,
            "book_code": b.book_code,
            "title": b.title,
            "author": b.author,
            "isbn": b.isbn or "Not assigned (Demo)",
            "category_id": b.category_id,
            "category": b.category.name,
            "category_code": b.category.code,
            "accent_color": b.category.accent_color,
            "description": b.description,
            "language": b.language,
            "publication_year": b.publication_year,
            "publisher": b.publisher,
            "shelf_location": b.shelf_location,
            "keywords": b.keywords,
            "is_archived": b.is_archived,
            "total_copies": len(active_copies),
            "available_copies": sum(1 for c in active_copies if c["status"] == COPY_AVAILABLE),
            "issued_copies": sum(1 for c in active_copies if c["status"] == COPY_ISSUED),
            "reserved_copies": sum(1 for c in active_copies if c["status"] == COPY_RESERVED),
            "active_reservations": int(active_res),
            "copies": copies_list,
        }


def get_available_copies_for_book(engine: Engine, book_id: int) -> list[dict[str, object]]:
    with session_scope(engine) as session:
        rows = session.execute(
            select(BookCopy)
            .where(BookCopy.book_id == book_id, BookCopy.status == COPY_AVAILABLE)
            .order_by(BookCopy.accession_no)
        ).scalars().all()
        return [
            {
                "id": c.id,
                "accession_no": c.accession_no,
                "shelf_location": c.shelf_location,
                "condition": c.condition,
            }
            for c in rows
        ]


def _next_book_code(session: Session, cat: Category) -> str:
    prefix = f"BK-{cat.code}-"
    existing = session.execute(
        select(Book.book_code).where(Book.book_code.like(f"{prefix}%"))
    ).scalars().all()
    max_num = 0
    for code in existing:
        tail = code.replace(prefix, "")
        if tail.isdigit():
            max_num = max(max_num, int(tail))
    return f"{prefix}{max_num + 1:03d}"


def create_book(
    engine: Engine,
    actor: Actor,
    *,
    title: str,
    author: str,
    category_id: int,
    description: str,
    publication_year: int,
    shelf_location: str,
    language: str = "English",
    publisher: str = "Academic Press Demo",
    isbn: str | None = None,
    keywords: str = "",
    initial_copies: int = 1,
    accession_prefix: str | None = None,
) -> dict[str, object]:
    require_librarian(actor, "Add Book")
    title = title.strip()
    author = author.strip()
    description = description.strip()
    shelf_location = shelf_location.strip()
    if not title or not author or not description or not shelf_location:
        raise BookServiceError("Title, author, description, and shelf location are required.")
    if not (1450 <= int(publication_year) <= 2100):
        raise BookServiceError("Publication year must be between 1450 and 2100.")
    if initial_copies < 0 or initial_copies > 50:
        raise BookServiceError("Initial copy count must be between 0 and 50.")

    with write_transaction(engine) as session:
        cat = session.get(Category, category_id)
        if not cat:
            raise BookServiceError("Selected category does not exist.")

        book_code = _next_book_code(session, cat)
        book = Book(
            book_code=book_code,
            title=title,
            author=author,
            isbn=(isbn.strip() or None) if isbn else None,
            category_id=cat.id,
            description=description,
            language=language.strip() or "English",
            publication_year=int(publication_year),
            publisher=publisher.strip() or "Academic Press Demo",
            shelf_location=shelf_location,
            keywords=keywords.strip(),
            is_archived=False,
        )
        session.add(book)
        session.flush()

        created_accessions: list[str] = []
        base_acc = (accession_prefix.strip().upper() if accession_prefix else f"BW-{cat.code}-{book_code.split('-')[-1]}")
        for idx in range(1, initial_copies + 1):
            acc = f"{base_acc}-C{idx}"
            session.add(
                BookCopy(
                    book_id=book.id,
                    accession_no=acc,
                    shelf_location=shelf_location,
                    status=COPY_AVAILABLE,
                    condition="New",
                    acquired_date=date.today(),
                    notes="Added via BookWise catalog",
                )
            )
            created_accessions.append(acc)

        record_audit(
            session,
            actor,
            "BOOK_CREATED",
            "Book",
            book.book_code,
            f"Added '{book.title}' by {book.author} with {initial_copies} physical copy(ies).",
        )
        try:
            session.flush()
        except IntegrityError as exc:
            raise BookServiceError("Duplicate book code or accession number detected.") from exc

        return {
            "id": book.id,
            "book_code": book.book_code,
            "title": book.title,
            "accessions": created_accessions,
        }


def update_book(
    engine: Engine,
    actor: Actor,
    book_id: int,
    *,
    title: str,
    author: str,
    category_id: int,
    description: str,
    publication_year: int,
    shelf_location: str,
    language: str,
    publisher: str,
    isbn: str | None,
    keywords: str,
) -> None:
    require_librarian(actor, "Edit Book")
    if not title.strip() or not author.strip() or not description.strip():
        raise BookServiceError("Title, author, and description cannot be empty.")

    with write_transaction(engine) as session:
        book = session.get(Book, book_id)
        if not book:
            raise BookServiceError("Book not found.")
        cat = session.get(Category, category_id)
        if not cat:
            raise BookServiceError("Invalid category.")

        book.title = title.strip()
        book.author = author.strip()
        book.category_id = category_id
        book.description = description.strip()
        book.publication_year = int(publication_year)
        book.shelf_location = shelf_location.strip()
        book.language = language.strip() or "English"
        book.publisher = publisher.strip() or "Academic Press Demo"
        book.isbn = (isbn.strip() or None) if isbn else None
        book.keywords = keywords.strip()

        record_audit(
            session,
            actor,
            "BOOK_UPDATED",
            "Book",
            book.book_code,
            f"Updated metadata for '{book.title}'.",
        )


def add_physical_copy(
    engine: Engine,
    actor: Actor,
    book_id: int,
    *,
    accession_no: str,
    shelf_location: str,
    condition: str = "Good",
    notes: str = "",
) -> dict[str, object]:
    require_librarian(actor, "Add Physical Copy")
    acc = accession_no.strip().upper()
    if not acc:
        raise BookServiceError("Accession number is required.")

    with write_transaction(engine) as session:
        book = session.get(Book, book_id)
        if not book:
            raise BookServiceError("Book title not found.")

        existing = session.execute(
            select(BookCopy).where(func.upper(BookCopy.accession_no) == acc)
        ).scalar_one_or_none()
        if existing:
            raise BookServiceError(f"Accession number '{acc}' already exists. Duplicates are not permitted.")

        copy = BookCopy(
            book_id=book.id,
            accession_no=acc,
            shelf_location=shelf_location.strip() or book.shelf_location,
            status=COPY_AVAILABLE,
            condition=condition,
            acquired_date=date.today(),
            notes=notes.strip(),
        )
        session.add(copy)
        session.flush()
        record_audit(
            session,
            actor,
            "COPY_ADDED",
            "BookCopy",
            copy.accession_no,
            f"Added physical copy {copy.accession_no} to '{book.title}'.",
        )
        return {"id": copy.id, "accession_no": copy.accession_no, "status": copy.status}


def update_copy_status(
    engine: Engine,
    actor: Actor,
    copy_id: int,
    new_status: str,
    notes: str = "",
) -> None:
    """Safely withdraw/archive or restore a copy while preserving borrowing history."""
    require_librarian(actor, "Update Copy Status")
    if new_status not in COPY_STATUSES:
        raise BookServiceError(f"Invalid copy status: {new_status}")

    with write_transaction(engine) as session:
        copy = session.get(BookCopy, copy_id)
        if not copy:
            raise BookServiceError("Physical copy not found.")
        active_loan = session.execute(
            select(Loan).where(Loan.book_copy_id == copy.id, Loan.status == "active")
        ).scalar_one_or_none()
        if active_loan and new_status in (COPY_ARCHIVED, COPY_AVAILABLE):
            raise BookServiceError(
                f"Cannot mark copy {copy.accession_no} as '{new_status}' while it has an active loan ({active_loan.loan_code})."
            )
        if copy.status == COPY_RESERVED and new_status == COPY_ARCHIVED:
            raise BookServiceError(
                f"Cannot archive copy {copy.accession_no} while it is held for a ready-for-pickup reservation."
            )

        old_status = copy.status
        copy.status = new_status
        if notes.strip():
            copy.notes = notes.strip()
        record_audit(
            session,
            actor,
            "COPY_STATUS_CHANGED",
            "BookCopy",
            copy.accession_no,
            f"Status changed from '{old_status}' to '{new_status}'. {notes.strip()}".strip(),
        )
