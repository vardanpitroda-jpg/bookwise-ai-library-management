"""Tests for backend RBAC enforcement, demo session isolation, and secretless startup."""

from __future__ import annotations

import os
from pathlib import Path

import pytest
from sqlalchemy import Engine

from src.database import create_isolated_demo_db, dispose_engine, get_cached_engine
from src.permissions import Actor, PermissionDeniedError
from src.services.books import create_book, get_available_copies_for_book, list_categories, search_books
from src.services.circulation import issue_book
from src.services.members import create_member, get_member_detail, list_members
from src.services.reservations import create_reservation


def test_student_role_permissions_enforced_in_services(
    seeded_engine: Engine, student_actor: Actor, librarian: Actor
) -> None:
    cats = list_categories(seeded_engine)
    with pytest.raises(PermissionDeniedError):
        create_book(
            seeded_engine,
            student_actor,
            title="Unauthorized Book",
            author="No One",
            category_id=int(cats[0]["id"]),
            description="Should fail RBAC.",
            publication_year=2025,
            shelf_location="Zone X",
        )

    with pytest.raises(PermissionDeniedError):
        create_member(
            seeded_engine,
            student_actor,
            full_name="Unauthorized Member",
            department="Physics",
            academic_year="1st Year",
        )

    books = search_books(seeded_engine, availability="available")
    copies = get_available_copies_for_book(seeded_engine, int(books[0]["id"]))
    with pytest.raises(PermissionDeniedError):
        issue_book(
            seeded_engine,
            student_actor,
            member_id=int(student_actor.member_id or 1),
            book_copy_id=int(copies[0]["id"]),
        )

    # Student cannot inspect another member's profile
    all_members = list_members(seeded_engine, librarian)
    other = next(m for m in all_members if int(m["id"]) != student_actor.member_id)
    with pytest.raises(PermissionDeniedError):
        get_member_detail(seeded_engine, student_actor, int(other["id"]))

    # Student cannot reserve on behalf of another member
    with pytest.raises(PermissionDeniedError):
        create_reservation(seeded_engine, student_actor, book_id=int(books[0]["id"]), member_id=int(other["id"]))


def test_two_demo_sessions_are_completely_isolated(librarian: Actor) -> None:
    sid_a, path_a = create_isolated_demo_db()
    sid_b, path_b = create_isolated_demo_db()
    try:
        assert sid_a != sid_b
        assert path_a != path_b
        eng_a = get_cached_engine(path_a)
        eng_b = get_cached_engine(path_b)

        # Mutate session A by adding a brand-new book
        cats_a = list_categories(eng_a)
        create_book(
            eng_a,
            librarian,
            title="Unique Session A Book Marker 999",
            author="Session A Author",
            category_id=int(cats_a[0]["id"]),
            description="Exists only inside visitor A sandbox.",
            publication_year=2025,
            shelf_location="Zone A9",
        )

        # Session A sees the book; session B must NOT see it
        assert len(search_books(eng_a, query="Unique Session A Book Marker 999")) == 1
        assert len(search_books(eng_b, query="Unique Session A Book Marker 999")) == 0
    finally:
        dispose_engine(path_a)
        dispose_engine(path_b)
        Path(path_a).unlink(missing_ok=True)
        Path(path_b).unlink(missing_ok=True)


def test_no_secret_credentials_required(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("BOOKWISE_ADMIN_USER", raising=False)
    monkeypatch.delenv("BOOKWISE_ADMIN_PASSWORD_HASH", raising=False)
    assert "BOOKWISE_ADMIN_USER" not in os.environ
    from src.ui.welcome import _get_configured_admin_credentials

    user, pw_hash = _get_configured_admin_credentials()
    assert user is None and pw_hash is None
