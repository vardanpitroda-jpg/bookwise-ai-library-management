"""Atomic & idempotent Book Issue and Return circulation page."""

from __future__ import annotations

import uuid
from datetime import date, timedelta

import pandas as pd
import streamlit as st
from sqlalchemy import Engine

from src.config import (
    DAILY_OVERDUE_FINE_INR,
    FINE_CURRENCY_SYMBOL,
    LOAN_PERIOD_DAYS,
    MAX_ACTIVE_LOANS_PER_MEMBER,
)
from src.permissions import Actor, PermissionDeniedError
from src.services.books import get_available_copies_for_book, search_books
from src.services.circulation import (
    CirculationError,
    calculate_overdue_and_fine,
    issue_book,
    list_loans,
    list_reserved_copies_for_member,
    return_book,
)
from src.services.members import list_members
from src.ui.components import render_info_banner, render_page_header


def render_circulation_page(engine: Engine, actor: Actor) -> None:
    render_page_header(
        "Book Issue & Return",
        "Transactional circulation engine with SQLite BEGIN IMMEDIATE locking, borrowing limits, and idempotency keys.",
        actor=actor,
    )

    render_info_banner(
        f"<strong>Circulation Rules:</strong> Standard loan period <strong>{LOAN_PERIOD_DAYS} days</strong> &bull; "
        f"Max <strong>{MAX_ACTIVE_LOANS_PER_MEMBER} active loans</strong> per member &bull; "
        f"Demo overdue ledger <strong>{FINE_CURRENCY_SYMBOL}{DAILY_OVERDUE_FINE_INR:.0f}/day</strong> &bull; "
        f"Returned copies automatically fulfill the oldest FIFO waiting reservation before returning to open shelves."
    )

    if not actor.is_librarian:
        st.warning("Issuing and returning physical copies requires **Demo Librarian** privileges (enforced in backend services). Below are your personal loans.")
        my_loans = list_loans(engine, actor, status_filter="active")
        if my_loans:
            st.dataframe(
                pd.DataFrame(my_loans)[["loan_code", "title", "accession_no", "issue_date", "due_date", "overdue_days", "demo_fine_amount"]],
                use_container_width=True,
                hide_index=True,
            )
        else:
            st.info("You currently have no active loans.")
        return

    # Maintain stable idempotency keys per rendered form cycle
    if "issue_idem_key" not in st.session_state:
        st.session_state["issue_idem_key"] = f"iss-{uuid.uuid4().hex}"
    if "return_idem_key" not in st.session_state:
        st.session_state["return_idem_key"] = f"ret-{uuid.uuid4().hex}"

    tab_issue, tab_return, tab_history = st.tabs(["📤 Issue Book", "📥 Return Book", "📜 Active & Closed Loans"])

    # TAB 1: Issue Book
    with tab_issue:
        members = list_members(engine, actor, status_filter="active")
        if not members:
            st.warning("No active members found.")
        else:
            m_opts = {
                f"{m['member_code']} — {m['full_name']} ({m['current_borrowings']}/{m['borrow_limit']} active loans)": m
                for m in members
            }
            sel_m_label = st.selectbox("1. Select Eligible Member", list(m_opts.keys()))
            sel_member = m_opts[sel_m_label]
            member_id = int(sel_member["id"])

            # Highlight any ready-for-pickup held copy for this member!
            held_for_member = list_reserved_copies_for_member(engine, member_id)
            if held_for_member:
                st.success(
                    f"📌 **{sel_member['full_name']}** has {len(held_for_member)} reserved copy(ies) ready for pickup!"
                )

            books = search_books(engine)
            book_search = st.text_input("2. Filter Book Catalog", placeholder="Search title, author, or code...")
            if book_search.strip():
                q_low = book_search.strip().lower()
                filtered_books = [
                    b for b in books
                    if q_low in str(b["title"]).lower() or q_low in str(b["author"]).lower() or q_low in str(b["book_code"]).lower()
                ]
            else:
                filtered_books = books

            if not filtered_books:
                st.info("No matching titles found.")
            else:
                b_opts = {
                    f"{b['book_code']} — {b['title']} ({b['available_copies']} avail / {b['reserved_copies']} held)": b
                    for b in filtered_books
                }
                sel_b_label = st.selectbox("Select Book Title", list(b_opts.keys()))
                sel_book = b_opts[sel_b_label]

                # Gather selectable copies: available + any held specifically for THIS member
                avail_copies = get_available_copies_for_book(engine, int(sel_book["id"]))
                member_held_this = [
                    {"id": h["copy_id"], "accession_no": h["accession_no"], "shelf_location": "Circulation Desk (Held)", "condition": f"Hold {h['reservation_code']}"}
                    for h in held_for_member
                    if int(h["book_id"]) == int(sel_book["id"])
                ]
                selectable_copies = member_held_this + avail_copies

                c1, c2 = st.columns(2)
                with c1:
                    eff_issue_date = st.date_input("Issue Date", value=date.today())
                with c2:
                    loan_days = st.number_input("Loan Period (Days)", min_value=1, max_value=60, value=LOAN_PERIOD_DAYS)
                due_preview = eff_issue_date + timedelta(days=int(loan_days))

                eligible = int(sel_member["current_borrowings"]) < int(sel_member["borrow_limit"])
                st.markdown(
                    f"""
                    <div class="bw-card" style="background:#F8FAFC;padding:0.9rem 1.05rem;">
                        <strong>Eligibility Check:</strong>
                        {'<span class="bw-pill bw-pill-success">Eligible</span>' if eligible else '<span class="bw-pill bw-pill-error">Borrowing Limit Reached</span>'}
                        &nbsp;|&nbsp; Active Loans: <strong>{sel_member['current_borrowings']}/{sel_member['borrow_limit']}</strong>
                        &nbsp;|&nbsp; Calculated Due Date: <strong>{due_preview.isoformat()}</strong>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

                if not selectable_copies:
                    st.warning("No freely available copies for this title right now. Place a reservation in **Reservations & Overdue**.")
                else:
                    copy_opts = {
                        f"{c['accession_no']} — {c['shelf_location']} ({c['condition']})": int(c["id"])
                        for c in selectable_copies
                    }
                    sel_copy_label = st.selectbox("3. Select Physical Copy", list(copy_opts.keys()))

                    if st.button("✅ Confirm Book Issue", type="primary", disabled=not eligible, key="btn_confirm_issue"):
                        try:
                            result = issue_book(
                                engine,
                                actor,
                                member_id=member_id,
                                book_copy_id=copy_opts[sel_copy_label],
                                issue_date=eff_issue_date,
                                loan_days=int(loan_days),
                                idempotency_key=st.session_state["issue_idem_key"],
                            )
                            st.session_state["issue_idem_key"] = f"iss-{uuid.uuid4().hex}"
                            extra = (
                                f" Fulfilled reservation **{result['fulfilled_reservation']}**."
                                if result.get("fulfilled_reservation")
                                else ""
                            )
                            st.success(
                                f"Issued **{result['accession_no']}** (*{result['title']}*) to "
                                f"**{result['member_name']}**. Loan ID: `{result['loan_code']}` | Due: **{result['due_date']}**.{extra}"
                            )
                        except (CirculationError, PermissionDeniedError) as exc:
                            st.error(str(exc))

    # TAB 2: Return Book
    with tab_return:
        search_loan = st.text_input("Locate Active Loan (Loan ID, Title, Copy No., or Member)", key="ret_search")
        active_loans = list_loans(engine, actor, status_filter="active", search=search_loan)

        if not active_loans:
            st.success("No matching active loans found.")
        else:
            l_opts = {
                f"{ln['loan_code']} | {ln['accession_no']} — {ln['title']} | {ln['member_name']} (Due {ln['due_date']})": ln
                for ln in active_loans
            }
            sel_l_label = st.selectbox("Select Active Loan to Return", list(l_opts.keys()))
            sel_loan = l_opts[sel_l_label]

            ret_date = st.date_input("Return Date", value=date.today(), key="ret_date_input")
            if ret_date < sel_loan["issue_date"]:
                st.error(f"Return date cannot be earlier than issue date ({sel_loan['issue_date']}).")
            else:
                ov_days, est_fine = calculate_overdue_and_fine(sel_loan["due_date"], ret_date)
                color = "#DC2626" if ov_days > 0 else "#16A34A"
                st.markdown(
                    f"""
                    <div class="bw-card" style="background:#F8FAFC;padding:0.95rem 1.1rem;">
                        <div style="display:flex;gap:1.5rem;flex-wrap:wrap;font-size:0.88rem;">
                            <div><span style="color:#64748B;">Issued:</span> <strong>{sel_loan['issue_date']}</strong></div>
                            <div><span style="color:#64748B;">Due Date:</span> <strong>{sel_loan['due_date']}</strong></div>
                            <div><span style="color:#64748B;">Overdue Days:</span> <strong style="color:{color};">{ov_days}</strong></div>
                            <div><span style="color:#64748B;">Demo Fine (Ledger Only):</span> <strong style="color:{color};">{FINE_CURRENCY_SYMBOL}{est_fine:.2f}</strong></div>
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

                if st.button("📥 Confirm Return", type="primary", key="btn_confirm_return"):
                    try:
                        res = return_book(
                            engine,
                            actor,
                            loan_id=int(sel_loan["id"]),
                            return_date=ret_date,
                            idempotency_key=st.session_state["return_idem_key"],
                        )
                        st.session_state["return_idem_key"] = f"ret-{uuid.uuid4().hex}"
                        if res.get("assigned_reservation"):
                            st.success(
                                f"Returned **{res['accession_no']}** (`{res['loan_code']}`). "
                                f"Overdue: {res['overdue_days']} day(s), Demo Fine: {FINE_CURRENCY_SYMBOL}{res['demo_fine_amount']:.2f}. "
                                f"📌 Automatically held for waiting reservation **{res['assigned_reservation']}**!"
                            )
                        else:
                            st.success(
                                f"Returned **{res['accession_no']}** (`{res['loan_code']}`). "
                                f"Overdue: {res['overdue_days']} day(s), Demo Fine: {FINE_CURRENCY_SYMBOL}{res['demo_fine_amount']:.2f}. "
                                f"Copy status restored to **Available**."
                            )
                    except (CirculationError, PermissionDeniedError) as exc:
                        st.error(str(exc))

    # TAB 3: Active & Returned Loans Table
    with tab_history:
        st_mode = st.radio("Filter Loans", ["active", "overdue", "returned", "all"], horizontal=True)
        rows = list_loans(engine, actor, status_filter=st_mode)
        if rows:
            df = pd.DataFrame(rows)[
                [
                    "loan_code", "title", "accession_no", "member_code", "member_name",
                    "issue_date", "due_date", "return_date", "overdue_days", "demo_fine_amount", "status",
                ]
            ].rename(
                columns={
                    "loan_code": "Loan ID",
                    "title": "Book Title",
                    "accession_no": "Copy No.",
                    "member_code": "Member ID",
                    "member_name": "Member",
                    "issue_date": "Issued",
                    "due_date": "Due",
                    "return_date": "Returned",
                    "overdue_days": "Days Late",
                    "demo_fine_amount": f"Fine ({FINE_CURRENCY_SYMBOL})",
                    "status": "Status",
                }
            )
            st.dataframe(df, use_container_width=True, hide_index=True)
        else:
            st.info("No loans match this filter.")
