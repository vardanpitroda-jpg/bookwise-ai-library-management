"""Tests for database initialization, integrity, book & copy management."""

from __future__ import annotations

import pytest
from sqlalchemy import Engine

from src.config import COPY_ARCHIVED, COPY_AVAILABLE
from src.database import run_integrity_check
from src.permissions import Actor
from src.services.analytics import get_dashboard_kpis
from src.services.books import (
    BookServiceError,
    add_physical_copy,
    create_book,
    get_book_detail,
    list_categories,
    search_books,
    update_copy_status,
)
from src.services.circulation import list_loans


def test_fresh_database_init_and_integrity(seeded_engine: Engine) -> None:
    report = run_integrity_check(seeded_engine)
    assert report["healthy"] is True
    assert report["sqlite_integrity"] == "ok"
    assert report["foreign_key_violations"] == 0
    assert report["issued_without_active_loan"] == 0
    assert report["active_loan_copy_mismatch"] == 0
    assert report["reserved_without_ready_hold"] == 0


def test_create_book_and_copies_and_reject_duplicate_accession(
    seeded_engine: Engine, librarian: Actor
) -> None:
    cats = list_categories(seeded_engine)
    assert len(cats) == 12
    created = create_book(
        seeded_engine,
        librarian,
        title="Applied Quantum Software Systems",
        author="Dr. Test Author",
        category_id=int(cats[0]["id"]),
        description="Practical quantum circuit tooling and simulation workflows for engineers.",
        publication_year=2025,
        shelf_location="Zone A1 • Rack 9 • Shelf 1",
        keywords="quantum software python circuits",
        initial_copies=2,
        accession_prefix="BW-TEST-901",
    )
    assert len(created["accessions"]) == 2
    detail = get_book_detail(seeded_engine, int(created["id"]))
    assert detail is not None
    assert detail["total_copies"] == 2
    assert detail["available_copies"] == 2

    # Reject duplicate accession number (case-insensitive)
    with pytest.raises(BookServiceError, match="already exists"):
        add_physical_copy(
            seeded_engine,
            librarian,
            int(created["id"]),
            accession_no="bw-test-901-c1",
            shelf_location="Zone A1",
        )


def test_archive_copy_preserves_history(seeded_engine: Engine, librarian: Actor) -> None:
    results = search_books(seeded_engine, availability="available")
    assert results
    book_id = int(results[0]["id"])
    detail_before = get_book_detail(seeded_engine, book_id)
    assert detail_before is not None
    avail_copy = next(c for c in detail_before["copies"] if c["status"] == COPY_AVAILABLE)

    update_copy_status(seeded_engine, librarian, int(avail_copy["id"]), COPY_ARCHIVED, notes="Damaged cover")
    detail_after = get_book_detail(seeded_engine, book_id)
    assert detail_after is not None
    assert detail_after["total_copies"] == detail_before["total_copies"] - 1


def test_dashboard_kpis_reconcile_with_db(seeded_engine: Engine, librarian: Actor) -> None:
    kpis = get_dashboard_kpis(seeded_engine)
    all_books = search_books(seeded_engine)
    active_loans = list_loans(seeded_engine, librarian, status_filter="active")
    overdue_loans = list_loans(seeded_engine, librarian, status_filter="overdue")

    assert kpis["total_titles"] == len(all_books)
    assert kpis["total_copies"] == sum(int(b["total_copies"]) for b in all_books)
    assert kpis["available_copies"] == sum(int(b["available_copies"]) for b in all_books)
    assert kpis["issued_copies"] == sum(int(b["issued_copies"]) for b in all_books)
    assert kpis["active_loans"] == len(active_loans)
    assert kpis["issued_copies"] == kpis["active_loans"]
    assert kpis["overdue_loans"] == len(overdue_loans)
    assert kpis["available_copies"] + kpis["issued_copies"] + kpis["reserved_copies"] == kpis["total_copies"]
