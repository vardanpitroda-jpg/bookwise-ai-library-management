"""Student and Member Management page."""

from __future__ import annotations

from datetime import date

import pandas as pd
import streamlit as st
from sqlalchemy import Engine

from src.config import ACADEMIC_YEARS, DEPARTMENTS, MEMBER_ACTIVE, MEMBER_INACTIVE, MEMBER_SUSPENDED
from src.permissions import Actor, PermissionDeniedError
from src.services.books import list_categories
from src.services.members import (
    MemberServiceError,
    create_member,
    get_member_detail,
    list_members,
    update_member,
)
from src.ui.components import render_page_header, render_status_pill


def render_members_page(engine: Engine, actor: Actor) -> None:
    render_page_header(
        "Students & Library Members",
        "All identities shown are fictional academic records. Manage enrollments, borrowing limits, and histories.",
        actor=actor,
    )

    tabs_list = ["👥 Member Directory", "📋 Member Profile & History"]
    if actor.is_librarian:
        tabs_list.append("➕ Register Member")

    hint = st.session_state.pop("members_tab_hint", None)
    if hint == "add" and actor.is_librarian:
        st.info("Open the **➕ Register Member** tab to enroll a new fictional student.")

    tabs = st.tabs(tabs_list)

    # TAB 1: Directory
    with tabs[0]:
        if actor.is_librarian:
            f1, f2, f3 = st.columns([2, 1.2, 1])
            with f1:
                q = st.text_input("Search name, Member ID, or department", placeholder="e.g. MEM-0001, Computer Science...")
            with f2:
                dept = st.selectbox("Department", ["All Departments"] + DEPARTMENTS)
            with f3:
                st_filter = st.selectbox("Status", ["all", MEMBER_ACTIVE, MEMBER_INACTIVE, MEMBER_SUSPENDED])
        else:
            q, dept, st_filter = "", "All Departments", "all"
            st.caption("In **Demo Student** mode, backend RBAC scopes this view to your own profile.")

        members = list_members(engine, actor, query=q, status_filter=st_filter, department=dept)
        st.caption(f"Showing **{len(members)}** member record(s).")

        if members:
            df = pd.DataFrame(members)[
                [
                    "member_code", "full_name", "department", "academic_year",
                    "enrollment_date", "status", "current_borrowings", "borrow_limit", "total_borrowings",
                ]
            ].rename(
                columns={
                    "member_code": "Member ID",
                    "full_name": "Student Name (Fictional)",
                    "department": "Department",
                    "academic_year": "Year",
                    "enrollment_date": "Enrolled",
                    "status": "Status",
                    "current_borrowings": "Active Loans",
                    "borrow_limit": "Limit",
                    "total_borrowings": "Total Loans",
                }
            )
            st.dataframe(df, use_container_width=True, hide_index=True)
        else:
            st.info("No members match the selected filters.")

    # TAB 2: Profile & History
    with tabs[1]:
        all_members = list_members(engine, actor)
        if not all_members:
            st.info("No members available.")
        else:
            opts = {f"{m['member_code']} — {m['full_name']} ({m['department']})": int(m["id"]) for m in all_members}
            sel_label = st.selectbox("Select Member", list(opts.keys()))
            member_id = opts[sel_label]
            detail = get_member_detail(engine, actor, member_id)

            if detail:
                p_left, p_right = st.columns([1.3, 0.9], gap="large")
                with p_left:
                    st.markdown(
                        f"""
                        <div class="bw-card">
                            <div style="display:flex;justify-content:space-between;align-items:flex-start;flex-wrap:wrap;gap:0.5rem;">
                                <div>
                                    <h3 style="margin:0;color:#1E3A5F;">{detail['full_name']}</h3>
                                    <div style="color:#64748B;font-size:0.86rem;">
                                        {detail['member_code']} &bull; {detail['department']} &bull; {detail['academic_year']}
                                    </div>
                                </div>
                                {render_status_pill(str(detail['status']))}
                            </div>
                            <div style="margin-top:0.8rem;display:flex;gap:1.5rem;flex-wrap:wrap;font-size:0.85rem;">
                                <div><span style="color:#64748B;">Enrolled:</span> <strong>{detail['enrollment_date']}</strong></div>
                                <div><span style="color:#64748B;">Current Loans:</span> <strong>{len(detail['current_loans'])}</strong></div>
                                <div><span style="color:#64748B;">Lifetime Loans:</span> <strong>{len(detail['history'])}</strong></div>
                                <div><span style="color:#64748B;">Reservations:</span> <strong>{len(detail['reservations'])}</strong></div>
                            </div>
                            <div style="margin-top:0.6rem;font-size:0.82rem;color:#475569;">
                                <strong>Saved AI Interests:</strong> {", ".join(detail['preferred_categories']) or "Not configured yet (Cold-start)"}
                            </div>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )

                with p_right:
                    if actor.is_librarian:
                        with st.form(f"edit_member_{member_id}"):
                            st.markdown("**Edit Member / Status**")
                            e_name = st.text_input("Fictional Student Name", value=str(detail["full_name"]))
                            e_dept = st.selectbox(
                                "Department",
                                DEPARTMENTS,
                                index=DEPARTMENTS.index(str(detail["department"])) if detail["department"] in DEPARTMENTS else 0,
                            )
                            e_year = st.selectbox(
                                "Academic Year",
                                ACADEMIC_YEARS,
                                index=ACADEMIC_YEARS.index(str(detail["academic_year"])) if detail["academic_year"] in ACADEMIC_YEARS else 0,
                            )
                            e_status = st.selectbox(
                                "Membership Status",
                                [MEMBER_ACTIVE, MEMBER_INACTIVE, MEMBER_SUSPENDED],
                                index=[MEMBER_ACTIVE, MEMBER_INACTIVE, MEMBER_SUSPENDED].index(str(detail["status"])),
                            )
                            if st.form_submit_button("Update Member", type="primary"):
                                try:
                                    update_member(
                                        engine, actor, member_id,
                                        full_name=e_name, department=e_dept, academic_year=e_year, status=e_status,
                                    )
                                    st.success("Member updated and audited.")
                                    st.rerun()
                                except (MemberServiceError, PermissionDeniedError) as exc:
                                    st.error(str(exc))
                    else:
                        st.info("To update your AI reading preferences, visit the **AI Recommendations** page.")

                st.markdown("##### Current Active Loans & Due Dates")
                if detail["current_loans"]:
                    st.dataframe(
                        pd.DataFrame(detail["current_loans"])[
                            ["loan_code", "title", "accession_no", "issue_date", "due_date", "overdue_days"]
                        ].rename(
                            columns={
                                "loan_code": "Loan ID",
                                "title": "Title",
                                "accession_no": "Copy No.",
                                "issue_date": "Issued",
                                "due_date": "Due Date",
                                "overdue_days": "Overdue Days",
                            }
                        ),
                        use_container_width=True,
                        hide_index=True,
                    )
                else:
                    st.success("No active loans right now.")

                st.markdown("##### Complete Borrowing History")
                if detail["history"]:
                    st.dataframe(
                        pd.DataFrame(detail["history"])[
                            ["loan_code", "title", "accession_no", "issue_date", "due_date", "return_date", "overdue_days", "demo_fine_amount", "status"]
                        ].rename(
                            columns={
                                "loan_code": "Loan ID",
                                "title": "Title",
                                "accession_no": "Copy No.",
                                "issue_date": "Issued",
                                "due_date": "Due",
                                "return_date": "Returned",
                                "overdue_days": "Overdue",
                                "demo_fine_amount": "Demo Fine (₹)",
                                "status": "Status",
                            }
                        ),
                        use_container_width=True,
                        hide_index=True,
                    )
                else:
                    st.info("No historical loans yet.")

                st.markdown("##### Reservations")
                if detail["reservations"]:
                    st.dataframe(
                        pd.DataFrame(detail["reservations"])[
                            ["reservation_code", "title", "assigned_accession", "hold_expires_at", "status"]
                        ].rename(
                            columns={
                                "reservation_code": "Reservation ID",
                                "title": "Book Title",
                                "assigned_accession": "Held Copy",
                                "hold_expires_at": "Hold Until",
                                "status": "Status",
                            }
                        ),
                        use_container_width=True,
                        hide_index=True,
                    )
                else:
                    st.caption("No reservations on record.")

    # TAB 3: Register Member
    if actor.is_librarian:
        with tabs[2]:
            st.markdown("##### Register Fictional Student Member")
            st.warning("Academic demonstration only: Do **not** enter real student personal information.")
            cats = [str(c["name"]) for c in list_categories(engine)]
            with st.form("register_member_form", clear_on_submit=True):
                c1, c2 = st.columns(2)
                with c1:
                    full_name = st.text_input("Fictional Student Name *")
                    department = st.selectbox("Department *", DEPARTMENTS)
                with c2:
                    academic_year = st.selectbox("Academic Year *", ACADEMIC_YEARS)
                    enroll_dt = st.date_input("Enrollment Date", value=date.today())
                pref_cats = st.multiselect("Initial Reading Interests (optional — helps AI cold-start)", cats)
                if st.form_submit_button("Register Member", type="primary"):
                    try:
                        created = create_member(
                            engine, actor,
                            full_name=full_name,
                            department=department,
                            academic_year=academic_year,
                            enrollment_date=enroll_dt,
                            preferred_categories=pref_cats,
                        )
                        st.success(f"Registered **{created['full_name']}** (`{created['member_code']}`).")
                    except (MemberServiceError, PermissionDeniedError) as exc:
                        st.error(str(exc))
