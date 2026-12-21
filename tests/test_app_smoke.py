"""Streamlit AppTest smoke checks verifying startup, login, and core views."""

from __future__ import annotations

from pathlib import Path

from streamlit.testing.v1 import AppTest

APP_PATH = str(Path(__file__).resolve().parent.parent / "app.py")


def test_welcome_screen_renders_without_error() -> None:
    at = AppTest.from_file(APP_PATH, default_timeout=25)
    at.run()
    assert not at.exception
    # Welcome screen should present Quick Demo Login button
    labels = [b.label for b in at.button]
    assert any("Demo Librarian" in lbl for lbl in labels)
    assert any("Demo Student" in lbl for lbl in labels)


def test_quick_demo_librarian_navigation_smoke() -> None:
    at = AppTest.from_file(APP_PATH, default_timeout=25)
    at.run()
    assert not at.exception

    # Click Enter as Demo Librarian
    lib_btn = next(b for b in at.button if "Demo Librarian" in b.label)
    lib_btn.click().run()
    assert not at.exception

    # Visit key pages via sidebar radio
    nav = at.sidebar.radio[0]
    for page in [
        "Book Catalog",
        "AI Recommendations",
        "Issue & Return",
        "Reservations & Overdue",
        "Members",
        "Reports & Analytics",
        "Admin & Audit",
    ]:
        nav.set_value(page).run()
        assert not at.exception, f"Exception on page '{page}': {at.exception}"
