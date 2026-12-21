"""Reservations Queue, Overdue Books Tracker, and Demo Fine Ledger."""

from __future__ import annotations

import pandas as pd
import streamlit as st
from sqlalchemy import Engine

from src.config import (
    DAILY_OVERDUE_FINE_INR,
    FINE_CURRENCY_SYMBOL,
    LOAN_PERIOD_DAYS,
    MAX_ACTIVE_RESERVATIONS_PER_MEMBER,
    RESERVATION_HOLD_DAYS,
)
from src.permissions import Actor, PermissionDeniedError
from src.services.analytics import get_overdue_report_df
from src.services.books import search_books
from src.services.members import list_members
from src.services.reservations import (
    ReservationError,
    cancel_reservation,
    create_reservation,
    list_reservations,
)
from src.ui.components import render_info_banner, render_page_header


def render_reservations_page(engine: Engine, actor: Actor) -> None:
    render_page_header(
        "Reservations & Overdue Management",
        "FIFO reservation queue, pickup holds, due-date tracking, and academic demo fine ledger.",
        actor=actor,
    )

    render_info_banner(
        f"<strong>Reservation Priority Policy (FIFO):</strong> Reservations are fulfilled strictly in "
        f"<strong>first-come, first-served</strong> order. When a reserved title has an available copy (or a copy is returned), "
        f"it is held as <code>ready_for_pickup</code> for <strong>{RESERVATION_HOLD_DAYS} days</strong> and cannot be issued to another member. "
        f"Max <strong>{MAX_ACTIVE_RESERVATIONS_PER_MEMBER} active reservations</strong> per member. "
        f"Duplicate active reservations for the same title are blocked.<br>"
        f"<strong>Overdue Ledger:</strong> {LOAN_PERIOD_DAYS}-day loan period &bull; "
        f"{FINE_CURRENCY_SYMBOL}{DAILY_OVERDUE_FINE_INR:.0f}/day demo ledger fine (not real payment)."
    )

    tab_queue, tab_new, tab_overdue = st.tabs(["📌 Reservation Queue", "➕ Place Reservation", "⚠️ Overdue Books & Fines"])

    # TAB 1: Active / Historical Queue
    with tab_queue:
        flt = st.radio(
            "Filter Queue",
            ["active", "ready_for_pickup", "waiting", "fulfilled", "cancelled"],
            horizontal=True,
            format_func=lambda x: x.replace("_", " ").title(),
        )
        rows = list_reservations(engine, actor, status_filter=flt)
        if not rows:
            st.info("No reservations found for this filter.")
        else:
            df = pd.DataFrame(rows)[
                [
                    "reservation_code", "queue_position", "title", "member_code", "member_name",
                    "assigned_accession", "hold_expires_at", "status", "notes",
                ]
            ].rename(
                columns={
                    "reservation_code": "Res. ID",
                    "queue_position": "Rank",
                    "title": "Book Title",
                    "member_code": "Member ID",
                    "member_name": "Member",
                    "assigned_accession": "Held Copy",
                    "hold_expires_at": "Hold Until",
                    "status": "Status",
                    "notes": "Notes",
                }
            )
            st.dataframe(df, use_container_width=True, hide_index=True)

            # Cancel action for active reservations
            active_rows = [r for r in rows if r["status"] in ("waiting", "ready_for_pickup")]
            if active_rows:
                st.markdown("##### Cancel an Active Reservation")
                c_opts = {
                    f"{r['reservation_code']} — {r['title']} ({r['member_name']}, {r['status']})": int(r["id"])
                    for r in active_rows
                }
                c1, c2 = st.columns([3, 1])
                with c1:
                    sel_cancel = st.selectbox("Select Reservation", list(c_opts.keys()), label_visibility="collapsed")
                with c2:
                    if st.button("Cancel Reservation", use_container_width=True):
                        try:
                            out = cancel_reservation(engine, actor, c_opts[sel_cancel])
                            msg = f"Cancelled **{out['reservation_code']}**."
                            if out.get("reassigned_to"):
                                msg += f" Held copy reassigned to next waiting reservation **{out['reassigned_to']}**."
                            st.success(msg)
                            st.rerun()
                        except (ReservationError, PermissionDeniedError) as exc:
                            st.error(str(exc))

    # TAB 2: Place Reservation
    with tab_new:
        books = search_books(engine)
        if actor.is_librarian:
            members = list_members(engine, actor, status_filter="active")
            m_opts = {f"{m['member_code']} — {m['full_name']} ({m['department']})": int(m["id"]) for m in members}
            sel_m = st.selectbox("Select Member", list(m_opts.keys()))
            target_member_id = m_opts[sel_m]
        else:
            target_member_id = actor.member_id
            st.caption(f"Reserving as **{actor.name}** (`{actor.member_code}`).")

        b_opts = {
            f"{b['book_code']} — {b['title']} ({b['available_copies']} avail, {b['active_reservations']} queued)": int(b["id"])
            for b in books
        }
        sel_b = st.selectbox("Select Book Title to Reserve", list(b_opts.keys()))
        notes = st.text_input("Notes (optional)", placeholder="e.g. Needed for upcoming semester project")
        if st.button("📌 Confirm Reservation", type="primary"):
            if target_member_id is None:
                st.error("No member identity linked to current session.")
            else:
                try:
                    res = create_reservation(
                        engine, actor, book_id=b_opts[sel_b], member_id=target_member_id, notes=notes
                    )
                    if res["status"] == "ready_for_pickup":
                        st.success(
                            f"Reservation **{res['reservation_code']}** confirmed! Copy **{res['assigned_accession']}** "
                            f"is held for pickup until **{res['hold_expires_at']}**."
                        )
                    else:
                        st.success(
                            f"Reservation **{res['reservation_code']}** added to the **FIFO waiting queue**. "
                            f"You will be assigned the next returned copy automatically."
                        )
                except (ReservationError, PermissionDeniedError) as exc:
                    st.error(str(exc))

    # TAB 3: Overdue Books & Demo Fine Ledger
    with tab_overdue:
        if actor.is_student:
            from src.services.circulation import list_loans

            my_ov = list_loans(engine, actor, status_filter="overdue")
            if not my_ov:
                st.success("You have no overdue books!")
            else:
                st.dataframe(
                    pd.DataFrame(my_ov)[["loan_code", "title", "accession_no", "due_date", "overdue_days", "demo_fine_amount"]],
                    use_container_width=True,
                    hide_index=True,
                )
        else:
            ov_df = get_overdue_report_df(engine)
            if ov_df.empty:
                st.success("Zero overdue books across the library!")
            else:
                total_demo_fines = float(ov_df["demo_fine_inr"].sum())
                m1, m2, m3 = st.columns(3)
                m1.metric("Overdue Loans", len(ov_df))
                m2.metric("Avg Days Late", f"{ov_df['overdue_days'].mean():.1f}")
                m3.metric("Total Demo Fine Ledger", f"{FINE_CURRENCY_SYMBOL}{total_demo_fines:,.2f}")
                st.dataframe(
                    ov_df.rename(
                        columns={
                            "loan_code": "Loan ID",
                            "title": "Title",
                            "accession_no": "Copy No.",
                            "member_code": "Member ID",
                            "member_name": "Member",
                            "department": "Department",
                            "issue_date": "Issued",
                            "due_date": "Due Date",
                            "overdue_days": "Days Late",
                            "demo_fine_inr": f"Demo Fine ({FINE_CURRENCY_SYMBOL})",
                        }
                    ),
                    use_container_width=True,
                    hide_index=True,
                )
                st.download_button(
                    "⬇️ Download Overdue Report (CSV)",
                    data=ov_df.to_csv(index=False).encode("utf-8"),
                    file_name="bookwise_overdue_report.csv",
                    mime="text/csv",
                )
