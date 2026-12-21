"""BOOKWISE AI — Smart Library Management & Personalized Book Discovery.

Main Streamlit entry point. Run with:
    python -m streamlit run app.py
"""

from __future__ import annotations

from pathlib import Path

import streamlit as st

from src.config import (
    APP_NAME,
    APP_SUBTITLE,
    APP_VERSION,
    DEFAULT_DEMO_STUDENT_CODE,
    ROLE_LIBRARIAN,
    ROLE_STUDENT,
)
from src.database import create_isolated_demo_db, get_cached_engine
from src.permissions import Actor
from src.services.members import get_member_by_code
from src.ui.admin import render_admin_page
from src.ui.ai_recommender import render_ai_page
from src.ui.catalog import render_catalog_page
from src.ui.circulation import render_circulation_page
from src.ui.dashboard import render_dashboard
from src.ui.members import render_members_page
from src.ui.reports import render_reports_page
from src.ui.reservations import render_reservations_page
from src.ui.theme import inject_theme_css
from src.ui.welcome import render_welcome_page

NAV_PAGES = [
    "Dashboard",
    "Book Catalog",
    "AI Recommendations",
    "Issue & Return",
    "Reservations & Overdue",
    "Members",
    "Reports & Analytics",
    "Admin & Audit",
]

NAV_ICONS = {
    "Dashboard": "📊",
    "Book Catalog": "📚",
    "AI Recommendations": "🧠",
    "Issue & Return": "🔁",
    "Reservations & Overdue": "📌",
    "Members": "👥",
    "Reports & Analytics": "📈",
    "Admin & Audit": "🛡️",
}


def _ensure_session_db() -> tuple[str, Path]:
    """Ensure every Streamlit visitor gets an isolated SQLite sandbox database."""
    db_path_str = st.session_state.get("session_db_path")
    sid = st.session_state.get("session_id")
    if sid and db_path_str and Path(db_path_str).exists():
        return str(sid), Path(db_path_str)

    sid, db_path = create_isolated_demo_db()
    st.session_state["session_id"] = sid
    st.session_state["session_db_path"] = str(db_path)
    return sid, db_path


def _start_demo_session(role: str, student_code: str | None = None) -> None:
    sid, db_path = _ensure_session_db()
    engine = get_cached_engine(db_path)
    st.session_state["authenticated"] = True
    st.session_state["demo_role"] = role
    if role == ROLE_STUDENT:
        stu = get_member_by_code(engine, student_code or DEFAULT_DEMO_STUDENT_CODE)
        st.session_state["actor_member_id"] = stu["id"] if stu else None
        st.session_state["actor_member_code"] = stu["member_code"] if stu else DEFAULT_DEMO_STUDENT_CODE
        st.session_state["actor_name"] = stu["full_name"] if stu else "Demo Student"
    else:
        st.session_state["actor_member_id"] = None
        st.session_state["actor_member_code"] = None
        st.session_state["actor_name"] = "Demo Librarian"
    st.session_state["nav_target"] = "Dashboard" if role == ROLE_LIBRARIAN else "AI Recommendations"
    st.session_state["session_id"] = sid


def _get_current_actor() -> Actor:
    role = st.session_state.get("demo_role", ROLE_LIBRARIAN)
    return Actor(
        role=role,
        name=str(st.session_state.get("actor_name", "Demo Librarian")),
        member_id=st.session_state.get("actor_member_id"),
        member_code=st.session_state.get("actor_member_code"),
    )


def main() -> None:
    st.set_page_config(
        page_title=f"{APP_NAME} — {APP_SUBTITLE}",
        page_icon="📚",
        layout="wide",
        initial_sidebar_state="expanded",
    )
    inject_theme_css()

    if not st.session_state.get("authenticated", False):
        render_welcome_page(on_demo_login=_start_demo_session)
        return

    sid, db_path = _ensure_session_db()
    engine = get_cached_engine(db_path)
    actor = _get_current_actor()

    # Apply any pending programmatic navigation before rendering sidebar radio
    if "nav_target" in st.session_state:
        target = st.session_state.pop("nav_target")
        if target in NAV_PAGES:
            st.session_state["sidebar_nav"] = target

    if "sidebar_nav" not in st.session_state:
        st.session_state["sidebar_nav"] = "Dashboard"

    with st.sidebar:
        st.markdown(
            f"""
            <div class="bw-brand">
                <div class="bw-brand-mark">B</div>
                <div>
                    <div class="bw-brand-title">{APP_NAME}</div>
                    <div class="bw-brand-sub">Smart Library &amp; AI</div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        st.markdown(
            f"""
            <div style="margin-bottom:0.8rem;">
                <span class="bw-pill bw-pill-demo">● DEMO MODE</span>
                <div style="font-size:0.82rem;color:#1E3A5F;font-weight:600;margin-top:0.35rem;">{actor.name}</div>
                <div style="font-size:0.74rem;color:#64748B;">{actor.display_role} &bull; Sandbox <code>{sid[:8]}</code></div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        page = st.radio(
            "Navigation",
            NAV_PAGES,
            key="sidebar_nav",
            format_func=lambda p: f"{NAV_ICONS.get(p, '•')}  {p}",
            label_visibility="collapsed",
        )

        st.markdown("---")
        if st.button("🚪 Sign Out to Welcome", use_container_width=True):
            st.session_state["authenticated"] = False
            st.session_state.pop("is_configured_admin", None)
            st.rerun()

        st.caption(f"v{APP_VERSION} • Synthetic academic demo\nIsolated per-visitor SQLite DB")

    # Render selected view
    if page == "Dashboard":
        render_dashboard(engine, actor)
    elif page == "Book Catalog":
        render_catalog_page(engine, actor)
    elif page == "AI Recommendations":
        render_ai_page(engine, actor)
    elif page == "Issue & Return":
        render_circulation_page(engine, actor)
    elif page == "Reservations & Overdue":
        render_reservations_page(engine, actor)
    elif page == "Members":
        render_members_page(engine, actor)
    elif page == "Reports & Analytics":
        render_reports_page(engine, actor)
    elif page == "Admin & Audit":
        render_admin_page(engine, actor, db_path, sid)


if __name__ == "__main__":
    main()
