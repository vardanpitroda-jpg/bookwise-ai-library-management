"""SQLAlchemy ORM models for BookWise AI."""

from __future__ import annotations

from datetime import UTC, date, datetime

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    text,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship

from src.config import (
    COPY_AVAILABLE,
    LOAN_ACTIVE,
    MEMBER_ACTIVE,
    RES_WAITING,
)


def utc_now() -> datetime:
    return datetime.now(UTC).replace(tzinfo=None)


class Base(DeclarativeBase):
    pass


class Category(Base):
    __tablename__ = "categories"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(80), unique=True, nullable=False, index=True)
    code: Mapped[str] = mapped_column(String(12), unique=True, nullable=False)
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)
    shelf_zone: Mapped[str] = mapped_column(String(32), default="A", nullable=False)
    accent_color: Mapped[str] = mapped_column(String(16), default="#1E3A5F", nullable=False)

    books: Mapped[list[Book]] = relationship("Book", back_populates="category")


class Book(Base):
    __tablename__ = "books"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    book_code: Mapped[str] = mapped_column(String(24), unique=True, nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(220), nullable=False, index=True)
    author: Mapped[str] = mapped_column(String(180), nullable=False, index=True)
    isbn: Mapped[str | None] = mapped_column(String(32), nullable=True)
    category_id: Mapped[int] = mapped_column(ForeignKey("categories.id", ondelete="RESTRICT"), nullable=False, index=True)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    language: Mapped[str] = mapped_column(String(40), default="English", nullable=False)
    publication_year: Mapped[int] = mapped_column(Integer, nullable=False)
    publisher: Mapped[str] = mapped_column(String(120), default="Academic Press Demo", nullable=False)
    shelf_location: Mapped[str] = mapped_column(String(40), nullable=False)
    keywords: Mapped[str] = mapped_column(Text, default="", nullable=False)
    is_archived: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now, nullable=False)

    category: Mapped[Category] = relationship("Category", back_populates="books")
    copies: Mapped[list[BookCopy]] = relationship("BookCopy", back_populates="book", cascade="all, delete-orphan")
    reservations: Mapped[list[Reservation]] = relationship("Reservation", back_populates="book")
    interactions: Mapped[list[BookInteraction]] = relationship("BookInteraction", back_populates="book")

    __table_args__ = (
        CheckConstraint("publication_year >= 1450 AND publication_year <= 2100", name="ck_book_pub_year"),
    )


class BookCopy(Base):
    __tablename__ = "book_copies"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    book_id: Mapped[int] = mapped_column(ForeignKey("books.id", ondelete="RESTRICT"), nullable=False, index=True)
    accession_no: Mapped[str] = mapped_column(String(40), unique=True, nullable=False, index=True)
    shelf_location: Mapped[str] = mapped_column(String(40), nullable=False)
    status: Mapped[str] = mapped_column(String(24), default=COPY_AVAILABLE, nullable=False, index=True)
    condition: Mapped[str] = mapped_column(String(32), default="Good", nullable=False)
    acquired_date: Mapped[date] = mapped_column(Date, default=date.today, nullable=False)
    notes: Mapped[str] = mapped_column(Text, default="", nullable=False)

    book: Mapped[Book] = relationship("Book", back_populates="copies")
    loans: Mapped[list[Loan]] = relationship("Loan", back_populates="copy")

    __table_args__ = (
        CheckConstraint(
            "status IN ('available', 'issued', 'reserved', 'archived')",
            name="ck_copy_status",
        ),
    )


class Member(Base):
    __tablename__ = "members"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    member_code: Mapped[str] = mapped_column(String(24), unique=True, nullable=False, index=True)
    full_name: Mapped[str] = mapped_column(String(120), nullable=False, index=True)
    department: Mapped[str] = mapped_column(String(80), nullable=False, index=True)
    academic_year: Mapped[str] = mapped_column(String(32), nullable=False)
    enrollment_date: Mapped[date] = mapped_column(Date, nullable=False)
    status: Mapped[str] = mapped_column(String(24), default=MEMBER_ACTIVE, nullable=False, index=True)
    is_synthetic: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now, nullable=False)

    loans: Mapped[list[Loan]] = relationship("Loan", back_populates="member")
    reservations: Mapped[list[Reservation]] = relationship("Reservation", back_populates="member")
    preferences: Mapped[MemberPreference | None] = relationship(
        "MemberPreference", back_populates="member", uselist=False, cascade="all, delete-orphan"
    )
    interactions: Mapped[list[BookInteraction]] = relationship("BookInteraction", back_populates="member")

    __table_args__ = (
        CheckConstraint(
            "status IN ('active', 'inactive', 'suspended')",
            name="ck_member_status",
        ),
    )


class Loan(Base):
    __tablename__ = "loans"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    loan_code: Mapped[str] = mapped_column(String(32), unique=True, nullable=False, index=True)
    book_copy_id: Mapped[int] = mapped_column(ForeignKey("book_copies.id", ondelete="RESTRICT"), nullable=False, index=True)
    member_id: Mapped[int] = mapped_column(ForeignKey("members.id", ondelete="RESTRICT"), nullable=False, index=True)
    issue_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    due_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    return_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    overdue_days: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    demo_fine_amount: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    status: Mapped[str] = mapped_column(String(20), default=LOAN_ACTIVE, nullable=False, index=True)
    issued_by: Mapped[str] = mapped_column(String(64), default="Demo Librarian", nullable=False)
    returned_to: Mapped[str | None] = mapped_column(String(64), nullable=True)
    idempotency_key: Mapped[str | None] = mapped_column(String(80), unique=True, nullable=True)
    return_idempotency_key: Mapped[str | None] = mapped_column(String(80), unique=True, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now, nullable=False)

    copy: Mapped[BookCopy] = relationship("BookCopy", back_populates="loans")
    member: Mapped[Member] = relationship("Member", back_populates="loans")

    __table_args__ = (
        CheckConstraint("status IN ('active', 'returned')", name="ck_loan_status"),
        CheckConstraint("due_date >= issue_date", name="ck_loan_due_after_issue"),
        CheckConstraint("return_date IS NULL OR return_date >= issue_date", name="ck_loan_return_after_issue"),
        CheckConstraint("overdue_days >= 0", name="ck_loan_overdue_nonneg"),
        CheckConstraint("demo_fine_amount >= 0", name="ck_loan_fine_nonneg"),
        Index(
            "ux_active_loan_per_copy",
            "book_copy_id",
            unique=True,
            sqlite_where=text("status = 'active'"),
        ),
    )


class Reservation(Base):
    __tablename__ = "reservations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    reservation_code: Mapped[str] = mapped_column(String(32), unique=True, nullable=False, index=True)
    book_id: Mapped[int] = mapped_column(ForeignKey("books.id", ondelete="RESTRICT"), nullable=False, index=True)
    member_id: Mapped[int] = mapped_column(ForeignKey("members.id", ondelete="RESTRICT"), nullable=False, index=True)
    assigned_copy_id: Mapped[int | None] = mapped_column(
        ForeignKey("book_copies.id", ondelete="SET NULL"), nullable=True
    )
    reserved_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now, nullable=False, index=True)
    hold_expires_at: Mapped[date | None] = mapped_column(Date, nullable=True)
    status: Mapped[str] = mapped_column(String(24), default=RES_WAITING, nullable=False, index=True)
    notes: Mapped[str] = mapped_column(Text, default="", nullable=False)
    idempotency_key: Mapped[str | None] = mapped_column(String(80), unique=True, nullable=True)

    book: Mapped[Book] = relationship("Book", back_populates="reservations")
    member: Mapped[Member] = relationship("Member", back_populates="reservations")
    assigned_copy: Mapped[BookCopy | None] = relationship("BookCopy")

    __table_args__ = (
        CheckConstraint(
            "status IN ('waiting', 'ready_for_pickup', 'fulfilled', 'cancelled', 'expired')",
            name="ck_reservation_status",
        ),
        Index(
            "ux_active_reservation_member_book",
            "book_id",
            "member_id",
            unique=True,
            sqlite_where=text("status IN ('waiting', 'ready_for_pickup')"),
        ),
    )


class MemberPreference(Base):
    __tablename__ = "member_preferences"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    member_id: Mapped[int] = mapped_column(
        ForeignKey("members.id", ondelete="CASCADE"), unique=True, nullable=False, index=True
    )
    preferred_categories: Mapped[str] = mapped_column(Text, default="", nullable=False)
    interest_keywords: Mapped[str] = mapped_column(Text, default="", nullable=False)
    liked_book_codes: Mapped[str] = mapped_column(Text, default="", nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now, onupdate=utc_now, nullable=False)

    member: Mapped[Member] = relationship("Member", back_populates="preferences")


class BookInteraction(Base):
    __tablename__ = "book_interactions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    member_id: Mapped[int] = mapped_column(ForeignKey("members.id", ondelete="CASCADE"), nullable=False, index=True)
    book_id: Mapped[int] = mapped_column(ForeignKey("books.id", ondelete="CASCADE"), nullable=False, index=True)
    interaction_type: Mapped[str] = mapped_column(String(24), default="borrow", nullable=False)
    rating: Mapped[int | None] = mapped_column(Integer, nullable=True)
    interaction_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    split_tag: Mapped[str] = mapped_column(String(16), default="live", nullable=False)

    member: Mapped[Member] = relationship("Member", back_populates="interactions")
    book: Mapped[Book] = relationship("Book", back_populates="interactions")

    __table_args__ = (
        CheckConstraint("rating IS NULL OR (rating >= 1 AND rating <= 5)", name="ck_interaction_rating"),
        UniqueConstraint("member_id", "book_id", "interaction_type", "interaction_date", name="ux_member_book_interaction"),
    )


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    timestamp: Mapped[datetime] = mapped_column(DateTime, default=utc_now, nullable=False, index=True)
    actor_role: Mapped[str] = mapped_column(String(32), nullable=False)
    actor_name: Mapped[str] = mapped_column(String(100), nullable=False)
    action: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    entity_type: Mapped[str] = mapped_column(String(40), nullable=False)
    entity_ref: Mapped[str] = mapped_column(String(64), nullable=False)
    details: Mapped[str] = mapped_column(Text, default="", nullable=False)


class DemoSessionMetadata(Base):
    __tablename__ = "demo_session_metadata"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    session_id: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now, nullable=False)
    schema_version: Mapped[str] = mapped_column(String(16), default="1.0.0", nullable=False)
    seed_version: Mapped[str] = mapped_column(String(32), default="2026-deterministic-v1", nullable=False)
    notes: Mapped[str] = mapped_column(Text, default="Isolated synthetic demo sandbox", nullable=False)
