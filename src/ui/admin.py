"""Administration, Sandbox Controls, Integrity Checks, and Audit History."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import streamlit as st
from sqlalchemy import Engine

from src.config import (
    DAILY_OVERDUE_FINE_INR,
    DEFAULT_DEMO_STUDENT_CODE,
    FINE_CURRENCY_SYMBOL,
    LOAN_PERIOD_DAYS,
    MAX_ACTIVE_LOANS_PER_MEMBER,
    MAX_ACTIVE_RESERVATIONS_PER_MEMBER,
    RESERVATION_HOLD_DAYS,
    ROLE_LIBRARIAN,
    ROLE_STUDENT,
)
from src.database import reset_demo_db, run_integrity_check
from src.permissions import Actor
from src.services.analytics import get_audit_logs
from src.services.members import get_member_by_code
from src.ui.components import render_info_banner, render_page_header


def render_admin_page(engine: Engine, actor: Actor, db_path: Path, session_id: str) -> None:
    render_page_header(
        "Administration & Audit History",
        "Inspect database integrity, review circulation policies, switch demo roles, or reset your isolated sandbox.",
        actor=actor,
    )

    render_info_banner(
        f"<strong>Isolated Demo Sandbox ID:</strong> <code>{session_id}</code> &bull; "
        f"Stored in a temporary per-session SQLite file. Your changes never affect other visitors and "
        f"may reset on public cloud redeploys or session expiry."
    )

    c1, c2 = st.columns(2, gap="large")
    with c1:
        st.markdown("##### Library Policy Configuration")
        st.markdown(
            f"""
            <div class="bw-card">
                <table style="width:100%;font-size:0.88rem;border-collapse:collapse;">
                    <tr><td style="padding:0.35rem 0;color:#64748B;">Loan Period</td><td style="text-align:right;"><strong>{LOAN_PERIOD_DAYS} days</strong></td></tr>
                    <tr><td style="padding:0.35rem 0;color:#64748B;">Max Active Loans / Member</td><td style="text-align:right;"><strong>{MAX_ACTIVE_LOANS_PER_MEMBER} books</strong></td></tr>
                    <tr><td style="padding:0.35rem 0;color:#64748B;">Max Active Reservations / Member</td><td style="text-align:right;"><strong>{MAX_ACTIVE_RESERVATIONS_PER_MEMBER} titles</strong></td></tr>
                    <tr><td style="padding:0.35rem 0;color:#64748B;">Reservation Hold Window</td><td style="text-align:right;"><strong>{RESERVATION_HOLD_DAYS} days</strong></td></tr>
                    <tr><td style="padding:0.35rem 0;color:#64748B;">Demo Overdue Fine Rate</td><td style="text-align:right;"><strong>{FINE_CURRENCY_SYMBOL}{DAILY_OVERDUE_FINE_INR:.2f} / day</strong></td></tr>
                    <tr><td style="padding:0.35rem 0;color:#64748B;">SQLite Concurrency Control</td><td style="text-align:right;"><strong>BEGIN IMMEDIATE + Partial Unique Index</strong></td></tr>
                </table>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with c2:
        st.markdown("##### Demo Role Simulation & Sandbox Controls")
        with st.container(border=True):
            st.caption("Simulate Librarian vs Student permissions inside your isolated sandbox. Enforcement occurs inside backend service functions.")
            b1, b2 = st.columns(2)
            with b1:
                if st.button("Switch to Demo Librarian", use_container_width=True, disabled=actor.is_librarian):
                    st.session_state["demo_role"] = ROLE_LIBRARIAN
                    st.session_state["actor_member_id"] = None
                    st.session_state["actor_member_code"] = None
                    st.session_state["actor_name"] = "Demo Librarian"
                    st.rerun()
            with b2:
                if st.button("Switch to Demo Student", use_container_width=True, disabled=actor.is_student):
                    stu = get_member_by_code(engine, DEFAULT_DEMO_STUDENT_CODE)
                    st.session_state["demo_role"] = ROLE_STUDENT
                    st.session_state["actor_member_id"] = stu["id"] if stu else None
                    st.session_state["actor_member_code"] = stu["member_code"] if stu else DEFAULT_DEMO_STUDENT_CODE
                    st.session_state["actor_name"] = stu["full_name"] if stu else "Demo Student"
                    st.rerun()
            st.markdown("---")
            if st.button("🔄 Reset My Demo Sandbox to Fresh Seed Data", use_container_width=True):
                reset_demo_db(db_path, session_id)
                st.success("Sandbox reset cleanly from deterministic template!")
                st.rerun()

    st.markdown("##### Database Integrity & Stock Reconciliation Check")
    if st.button("Run Integrity Check", type="primary"):
        report = run_integrity_check(engine)
        if report["healthy"]:
            st.success("✅ Database is healthy! SQLite integrity OK, zero foreign-key violations, and 100% copy/loan reconciliation.")
        else:
            st.error(f"⚠️ Integrity issues detected: {report}")
        st.json(report)

    st.markdown("##### Audit History")
    if not actor.is_librarian:
        st.info("Full system audit history requires the **Demo Librarian** role.")
    else:
        logs = get_audit_logs(engine, limit=150)
        if logs:
            st.dataframe(
                pd.DataFrame(logs).rename(
                    columns={
                        "timestamp": "Timestamp (UTC)",
                        "actor_role": "Role",
                        "actor_name": "Actor",
                        "action": "Action",
                        "entity_type": "Entity",
                        "entity_ref": "Reference",
                        "details": "Details",
                    }
                ),
                use_container_width=True,
                hide_index=True,
            )
        else:
            st.caption("No audit entries yet.")
