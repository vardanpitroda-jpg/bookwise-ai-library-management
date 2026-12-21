"""Library Operations Dashboard with live DB KPIs and interactive Plotly charts."""

from __future__ import annotations

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from sqlalchemy import Engine

from src.config import COLORS, FINE_CURRENCY_SYMBOL
from src.permissions import Actor
from src.services.analytics import (
    get_dashboard_kpis,
    get_monthly_borrowing_df,
    get_most_borrowed_books_df,
    get_overdue_report_df,
    get_popular_categories_df,
    get_recent_transactions,
    get_upcoming_due_dates,
)
from src.ui.components import render_kpi_card, render_page_header


def _goto(page: str) -> None:
    st.session_state["nav_target"] = page
    st.rerun()


def render_dashboard(engine: Engine, actor: Actor) -> None:
    render_page_header(
        "Library Operations Dashboard",
        "Real-time metrics reconciled directly from your isolated SQLite database.",
        actor=actor,
    )

    kpis = get_dashboard_kpis(engine)

    # Row 1: 6 KPI Cards (3x2 on narrower screens via clean 3+3 or 6 columns)
    row1 = st.columns(3, gap="medium")
    with row1[0]:
        render_kpi_card(
            "Total Book Titles",
            kpis["total_titles"],
            "Distinct catalog records",
            "📘",
            "#EEF2FF",
            COLORS["navy"],
        )
    with row1[1]:
        render_kpi_card(
            "Total Physical Copies",
            kpis["total_copies"],
            f"{kpis['reserved_copies']} currently held on reserve",
            "📚",
            "#E0F2FE",
            "#0369A1",
        )
    with row1[2]:
        render_kpi_card(
            "Available Copies",
            kpis["available_copies"],
            "Ready on shelves to borrow",
            "✅",
            COLORS["success_bg"],
            COLORS["success"],
        )

    st.markdown("<div style='height:0.65rem;'></div>", unsafe_allow_html=True)

    row2 = st.columns(3, gap="medium")
    with row2[0]:
        render_kpi_card(
            "Active Members",
            kpis["active_members"],
            "Fictional student profiles",
            "👥",
            COLORS["teal_light"],
            COLORS["teal"],
        )
    with row2[1]:
        render_kpi_card(
            "Books Currently Issued",
            kpis["active_loans"],
            "Reconciled with issued copies",
            "🔄",
            "#F3E8FF",
            "#6D28D9",
        )
    with row2[2]:
        render_kpi_card(
            "Overdue Books",
            kpis["overdue_loans"],
            f"{kpis['active_reservations']} active reservations queued",
            "⚠️",
            COLORS["error_bg"] if kpis["overdue_loans"] > 0 else COLORS["success_bg"],
            COLORS["error"] if kpis["overdue_loans"] > 0 else COLORS["success"],
        )

    # Quick Actions Bar
    st.markdown("<div style='height:1.1rem;'></div>", unsafe_allow_html=True)
    st.markdown("#### Quick Actions")
    qa = st.columns(5, gap="small")
    with qa[0]:
        if st.button("🔎 Search Catalog", use_container_width=True):
            _goto("Book Catalog")
    with qa[1]:
        if st.button("🧠 AI Discovery", type="primary", use_container_width=True):
            _goto("AI Recommendations")
    with qa[2]:
        if st.button("➕ Add Book", use_container_width=True, disabled=not actor.is_librarian):
            st.session_state["catalog_tab_hint"] = "add"
            _goto("Book Catalog")
    with qa[3]:
        if st.button("👤 Register Member", use_container_width=True, disabled=not actor.is_librarian):
            st.session_state["members_tab_hint"] = "add"
            _goto("Members")
    with qa[4]:
        if st.button("🔁 Issue / Return", use_container_width=True, disabled=not actor.is_librarian):
            _goto("Issue & Return")

    if actor.is_student:
        st.caption("Tip: Quick actions for Add Book, Register Member, and Issue/Return require the Demo Librarian role.")

    st.markdown("<div style='height:0.9rem;'></div>", unsafe_allow_html=True)

    # Charts Row: Monthly Borrowing Activity + Most Popular Categories
    c_left, c_right = st.columns([1.25, 1], gap="large")
    with c_left:
        st.markdown('<div class="bw-section-title">Borrowing Activity by Month</div>', unsafe_allow_html=True)
        monthly_df = get_monthly_borrowing_df(engine)
        if monthly_df.empty:
            st.info("No borrowing activity recorded yet.")
        else:
            fig = go.Figure()
            fig.add_trace(
                go.Bar(
                    x=monthly_df["month"],
                    y=monthly_df["issues"],
                    name="Issues",
                    marker_color=COLORS["navy"],
                )
            )
            fig.add_trace(
                go.Bar(
                    x=monthly_df["month"],
                    y=monthly_df["returns"],
                    name="Returns",
                    marker_color=COLORS["teal"],
                )
            )
            fig.update_layout(
                barmode="group",
                height=310,
                margin=dict(l=10, r=10, t=20, b=15),
                plot_bgcolor="#FFFFFF",
                paper_bgcolor="#FFFFFF",
                legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
                xaxis=dict(title="", showgrid=False),
                yaxis=dict(title="Loans", gridcolor="#E2E8F0"),
                font=dict(family="Inter, sans-serif", color="#1E293B", size=12),
            )
            st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})

    with c_right:
        st.markdown('<div class="bw-section-title">Most Popular Categories</div>', unsafe_allow_html=True)
        cat_df = get_popular_categories_df(engine).head(8)
        if cat_df.empty:
            st.info("No category borrowing statistics yet.")
        else:
            cat_plot = cat_df.sort_values("borrow_count", ascending=True)
            fig_cat = px.bar(
                cat_plot,
                x="borrow_count",
                y="category",
                orientation="h",
                color_discrete_sequence=[COLORS["teal"]],
                labels={"borrow_count": "Total Borrows", "category": ""},
            )
            fig_cat.update_layout(
                height=310,
                margin=dict(l=10, r=15, t=20, b=15),
                plot_bgcolor="#FFFFFF",
                paper_bgcolor="#FFFFFF",
                xaxis=dict(gridcolor="#E2E8F0"),
                yaxis=dict(showgrid=False, automargin=True),
                font=dict(family="Inter, sans-serif", color="#1E293B", size=11),
            )
            st.plotly_chart(fig_cat, use_container_width=True, config={"displayModeBar": False})

    # Middle Row: Most Borrowed Books + Overdue Returns
    b_left, b_right = st.columns([1, 1], gap="large")
    with b_left:
        st.markdown('<div class="bw-section-title">Most Borrowed Books</div>', unsafe_allow_html=True)
        top_books = get_most_borrowed_books_df(engine, limit=8)
        if top_books.empty:
            st.info("No loans recorded yet.")
        else:
            st.dataframe(
                top_books.rename(
                    columns={
                        "book_code": "Code",
                        "title": "Title",
                        "author": "Author",
                        "category": "Category",
                        "borrows": "Borrows",
                    }
                ),
                use_container_width=True,
                hide_index=True,
                height=280,
            )

    with b_right:
        st.markdown('<div class="bw-section-title">Overdue Returns</div>', unsafe_allow_html=True)
        overdue_df = get_overdue_report_df(engine)
        if overdue_df.empty:
            st.success("All active loans are currently within their due dates!")
        else:
            display_ov = overdue_df[
                ["loan_code", "title", "member_name", "overdue_days", "demo_fine_inr"]
            ].head(8).rename(
                columns={
                    "loan_code": "Loan",
                    "title": "Title",
                    "member_name": "Member",
                    "overdue_days": "Days Late",
                    "demo_fine_inr": f"Demo Fine ({FINE_CURRENCY_SYMBOL})",
                }
            )
            st.dataframe(display_ov, use_container_width=True, hide_index=True, height=280)
            if st.button("View All Overdue & Reservations →", key="dash_ov_btn"):
                _goto("Reservations & Overdue")

    # Bottom Row: Recent Transactions + Upcoming Due Dates
    t_left, t_right = st.columns([1.2, 0.8], gap="large")
    with t_left:
        st.markdown('<div class="bw-section-title">Recent Transactions</div>', unsafe_allow_html=True)
        recent = get_recent_transactions(engine, limit=8)
        if recent:
            st.dataframe(
                pd.DataFrame(recent).rename(
                    columns={
                        "loan_code": "Loan ID",
                        "title": "Book Title",
                        "accession_no": "Copy No.",
                        "member": "Member",
                        "issue_date": "Issued",
                        "due_date": "Due",
                        "return_date": "Returned",
                        "status": "Status",
                    }
                ),
                use_container_width=True,
                hide_index=True,
            )
        else:
            st.info("No transactions yet.")

    with t_right:
        st.markdown('<div class="bw-section-title">Upcoming Due Dates (Next 7 Days)</div>', unsafe_allow_html=True)
        upcoming = get_upcoming_due_dates(engine, days_ahead=7)
        if upcoming:
            st.dataframe(
                pd.DataFrame(upcoming)[["title", "member_name", "due_date", "days_left"]].rename(
                    columns={
                        "title": "Title",
                        "member_name": "Member",
                        "due_date": "Due Date",
                        "days_left": "Days Left",
                    }
                ),
                use_container_width=True,
                hide_index=True,
            )
        else:
            st.success("No books due in the next 7 days.")
