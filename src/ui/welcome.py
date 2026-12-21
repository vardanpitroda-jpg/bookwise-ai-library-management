"""Polished Welcome & Quick Demo Login page."""

from __future__ import annotations

import hashlib
import hmac
import os
from collections.abc import Callable

import streamlit as st

from src.config import (
    APP_NAME,
    APP_SUBTITLE,
    DAILY_OVERDUE_FINE_INR,
    DEFAULT_DEMO_STUDENT_CODE,
    FINE_CURRENCY_SYMBOL,
    LOAN_PERIOD_DAYS,
    MAX_ACTIVE_LOANS_PER_MEMBER,
    ROLE_LIBRARIAN,
    ROLE_STUDENT,
)


def _get_configured_admin_credentials() -> tuple[str | None, str | None]:
    """Read optional admin credentials from env or Streamlit secrets without hardcoding any."""
    user = os.environ.get("BOOKWISE_ADMIN_USER")
    pw_hash = os.environ.get("BOOKWISE_ADMIN_PASSWORD_HASH")
    if not user or not pw_hash:
        try:
            user = user or st.secrets.get("BOOKWISE_ADMIN_USER")
            pw_hash = pw_hash or st.secrets.get("BOOKWISE_ADMIN_PASSWORD_HASH")
        except Exception:
            pass
    return user, pw_hash


def _verify_admin_password(password: str, expected_sha256_hex: str) -> bool:
    computed = hashlib.sha256(password.encode("utf-8")).hexdigest()
    return hmac.compare_digest(computed, expected_sha256_hex.strip().lower())


def render_welcome_page(on_demo_login: Callable[[str, str | None], None]) -> None:
    st.markdown(
        f"""
        <div class="bw-hero">
            <div style="display:flex;gap:0.5rem;flex-wrap:wrap;align-items:center;">
                <span class="bw-pill" style="background:rgba(255,255,255,0.16);color:#FFFFFF;border:1px solid rgba(255,255,255,0.28);">
                    🎓 Academic AI/ML Library Platform
                </span>
                <span class="bw-pill" style="background:#FEF3C7;color:#92400E;">
                    ● Isolated Demo Sandbox
                </span>
            </div>
            <h1>{APP_NAME}</h1>
            <p>{APP_SUBTITLE}. Digitize book cataloging, physical copy tracking, atomic circulation,
            FIFO reservation queues, live library analytics, and genuine Scikit-learn TF-IDF book
            recommendations — all inside a clean, self-contained workspace.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    col_left, col_right = st.columns([1.15, 0.85], gap="large")

    with col_left:
        st.markdown("### 🚀 Quick Demo Login (No Password Required)")
        st.caption(
            "Every visitor receives an **isolated temporary SQLite database** seeded with "
            "180 fictional titles, 500+ physical copies, 80 fictional student records, historical loans, "
            "active reservations, and realistic interaction data. Changes you make cannot affect other visitors."
        )

        role_col1, role_col2 = st.columns(2, gap="medium")
        with role_col1:
            st.markdown(
                """
                <div class="bw-feature-tile" style="border-top:3px solid #1E3A5F;">
                    <div style="font-size:1.35rem;">🧑‍💼</div>
                    <h4>Demo Librarian</h4>
                    <p>Full access to dashboard KPIs, catalog &amp; copy management, member records,
                    atomic book issue/return, reservations, reports, and audit logs.</p>
                </div>
                """,
                unsafe_allow_html=True,
            )
            st.write("")
            if st.button("Enter as Demo Librarian", type="primary", use_container_width=True, key="btn_login_lib"):
                on_demo_login(ROLE_LIBRARIAN, None)
                st.rerun()

        with role_col2:
            st.markdown(
                """
                <div class="bw-feature-tile" style="border-top:3px solid #0F766E;">
                    <div style="font-size:1.35rem;">🎓</div>
                    <h4>Demo Student</h4>
                    <p>Explore the catalog, place &amp; cancel reservations, inspect your own loans
                    and due dates, and test personalized TF-IDF AI book discovery.</p>
                </div>
                """,
                unsafe_allow_html=True,
            )
            st.write("")
            if st.button("Enter as Demo Student", use_container_width=True, key="btn_login_stu"):
                on_demo_login(ROLE_STUDENT, DEFAULT_DEMO_STUDENT_CODE)
                st.rerun()

        st.markdown(
            f"""
            <div class="bw-info-box" style="margin-top:1rem;">
                <strong>Academic Demo Policy:</strong>
                {LOAN_PERIOD_DAYS}-day loan period &bull; Max {MAX_ACTIVE_LOANS_PER_MEMBER} active loans/member &bull;
                Demo overdue ledger {FINE_CURRENCY_SYMBOL}{DAILY_OVERDUE_FINE_INR:.0f}/day (not real payments) &bull;
                Synthetic data only (no real student PII or invented ISBNs).
            </div>
            """,
            unsafe_allow_html=True,
        )

    with col_right:
        st.markdown("### 🔐 Admin / Librarian Login")
        admin_user, admin_hash = _get_configured_admin_credentials()
        if not admin_user or not admin_hash:
            st.markdown(
                """
                <div class="bw-card" style="background:#F8FAFC;">
                    <div style="display:flex;align-items:center;justify-content:space-between;margin-bottom:0.5rem;">
                        <strong style="color:#1E3A5F;">Persistent Admin Sign-In</strong>
                        <span class="bw-pill bw-pill-muted">Safely Disabled</span>
                    </div>
                    <p style="font-size:0.84rem;color:#64748B;line-height:1.5;margin:0 0 0.6rem 0;">
                        No Admin credentials are published in this public repository.
                        To protect security on public hosting (Streamlit Community Cloud),
                        persistent Admin authentication stays disabled unless an administrator configures
                        <code>BOOKWISE_ADMIN_USER</code> and <code>BOOKWISE_ADMIN_PASSWORD_HASH</code>
                        (SHA-256) via environment secrets.
                    </p>
                    <p style="font-size:0.82rem;color:#0F766E;margin:0;">
                        <strong>Faculty reviewers:</strong> Please use <strong>Quick Demo Login</strong> on the left
                        for full access inside your isolated sandbox.
                    </p>
                </div>
                """,
                unsafe_allow_html=True,
            )
        else:
            with st.form("admin_login_form", clear_on_submit=True):
                u = st.text_input("Username")
                p = st.text_input("Password", type="password")
                submitted = st.form_submit_button("Sign In", type="primary", use_container_width=True)
                if submitted:
                    if hmac.compare_digest(u.strip(), admin_user) and _verify_admin_password(p, admin_hash):
                        on_demo_login(ROLE_LIBRARIAN, None)
                        st.session_state["is_configured_admin"] = True
                        st.rerun()
                    else:
                        st.error("Invalid credentials.")

    st.markdown("---")
    f1, f2, f3, f4 = st.columns(4)
    features = [
        ("📚", "Title vs Physical Copies", "Separate catalog metadata from unique accession-numbered copies and shelf zones."),
        ("🔁", "Atomic Circulation", "SQLite BEGIN IMMEDIATE transactions, partial unique indexes, and idempotent forms."),
        ("🧠", "Genuine TF-IDF ML", "Scikit-learn vectorizer fitted on library_recommendation_dataset.csv with cosine similarity."),
        ("📊", "Zero-Leakage Evaluation", "Chronological per-user holdout measuring Precision@K, Recall@K, and Hit Rate@K."),
    ]
    for col, (icon, title, body) in zip([f1, f2, f3, f4], features):
        with col:
            st.markdown(
                f"""
                <div class="bw-feature-tile">
                    <div style="font-size:1.3rem;">{icon}</div>
                    <h4>{title}</h4>
                    <p>{body}</p>
                </div>
                """,
                unsafe_allow_html=True,
            )
