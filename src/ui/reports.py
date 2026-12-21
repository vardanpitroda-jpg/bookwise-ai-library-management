"""Reports & Analytics page with interactive Plotly charts and CSV exports."""

from __future__ import annotations

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from sqlalchemy import Engine

from src.config import CATALOG_CSV_PATH, COLORS
from src.ml.recommender import BookRecommender
from src.permissions import Actor
from src.services.analytics import (
    get_dashboard_kpis,
    get_department_demand_df,
    get_inventory_report_df,
    get_member_borrowing_report_df,
    get_monthly_borrowing_df,
    get_overdue_report_df,
    get_popular_categories_df,
)
from src.services.reservations import list_reservations
from src.ui.components import render_page_header


def render_reports_page(engine: Engine, actor: Actor) -> None:
    render_page_header(
        "Reports & Library Analytics",
        "Actionable inventory, circulation, department demand, and AI recommendation reports with CSV export.",
        actor=actor,
    )

    kpis = get_dashboard_kpis(engine)
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Distinct Titles", kpis["total_titles"])
    c2.metric("Physical Copies", kpis["total_copies"])
    c3.metric("Active Loans", kpis["active_loans"])
    c4.metric("Overdue Loans", kpis["overdue_loans"])

    st.caption("Note: **Titles** represent unique catalog entries; **Physical Copies** count individual accession-numbered items; **Active Loans** count currently issued copies.")

    tab_trends, tab_inv, tab_mem, tab_ov, tab_res, tab_ai = st.tabs(
        ["📈 Trends & Demand", "📦 Inventory", "👥 Member Borrowing", "⚠️ Overdue", "📌 Reservations", "🧠 AI Examples"]
    )

    with tab_trends:
        col1, col2 = st.columns(2, gap="large")
        with col1:
            m_df = get_monthly_borrowing_df(engine)
            if not m_df.empty:
                fig = go.Figure()
                fig.add_trace(go.Scatter(x=m_df["month"], y=m_df["issues"], mode="lines+markers", name="Issues", line=dict(color=COLORS["navy"], width=3)))
                fig.add_trace(go.Scatter(x=m_df["month"], y=m_df["returns"], mode="lines+markers", name="Returns", line=dict(color=COLORS["teal"], width=3)))
                fig.update_layout(
                    title="Monthly Issue vs Return Trends",
                    height=330, plot_bgcolor="#FFFFFF", paper_bgcolor="#FFFFFF",
                    yaxis=dict(gridcolor="#E2E8F0"),
                    legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
                )
                st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})
                st.download_button("⬇️ Download Monthly Trends (CSV)", m_df.to_csv(index=False).encode("utf-8"), "monthly_trends.csv", "text/csv")

        with col2:
            dept_df = get_department_demand_df(engine)
            if not dept_df.empty:
                fig_d = px.bar(
                    dept_df, x="loans", y="department", orientation="h",
                    color_discrete_sequence=[COLORS["navy"]],
                    title="Borrowing Demand by Academic Department",
                    labels={"loans": "Total Loans", "department": ""},
                )
                fig_d.update_layout(
                    height=330, plot_bgcolor="#FFFFFF", paper_bgcolor="#FFFFFF",
                    yaxis=dict(categoryorder="total ascending"), xaxis=dict(gridcolor="#E2E8F0"),
                )
                st.plotly_chart(fig_d, use_container_width=True, config={"displayModeBar": False})
                st.download_button("⬇️ Download Dept. Demand (CSV)", dept_df.to_csv(index=False).encode("utf-8"), "department_demand.csv", "text/csv")

        cat_df = get_popular_categories_df(engine)
        if not cat_df.empty:
            fig_c = px.bar(
                cat_df, x="category", y="borrow_count",
                color_discrete_sequence=[COLORS["teal"]],
                title="Popular Book Categories",
                labels={"category": "", "borrow_count": "Total Borrows"},
            )
            fig_c.update_layout(
                height=320, plot_bgcolor="#FFFFFF", paper_bgcolor="#FFFFFF",
                yaxis=dict(gridcolor="#E2E8F0"),
            )
            st.plotly_chart(fig_c, use_container_width=True, config={"displayModeBar": False})

    with tab_inv:
        inv_df = get_inventory_report_df(engine)
        st.dataframe(inv_df, use_container_width=True, hide_index=True)
        st.download_button(
            "⬇️ Download Inventory Report (CSV)",
            inv_df.to_csv(index=False).encode("utf-8"),
            "bookwise_inventory_report.csv",
            "text/csv",
        )

    with tab_mem:
        if not actor.is_librarian:
            st.info("Full member borrowing report requires Demo Librarian privileges.")
        else:
            mem_df = get_member_borrowing_report_df(engine)
            st.dataframe(mem_df, use_container_width=True, hide_index=True)
            st.download_button(
                "⬇️ Download Member Borrowing Report (CSV)",
                mem_df.to_csv(index=False).encode("utf-8"),
                "bookwise_member_borrowing_report.csv",
                "text/csv",
            )

    with tab_ov:
        if not actor.is_librarian:
            st.info("Library-wide overdue report requires Demo Librarian privileges.")
        else:
            ov_df = get_overdue_report_df(engine)
            if ov_df.empty:
                st.success("No overdue books right now!")
            else:
                st.dataframe(ov_df, use_container_width=True, hide_index=True)
                st.download_button(
                    "⬇️ Download Overdue Report (CSV)",
                    ov_df.to_csv(index=False).encode("utf-8"),
                    "bookwise_overdue_report.csv",
                    "text/csv",
                )

    with tab_res:
        res_rows = list_reservations(engine, actor, status_filter="all")
        if res_rows:
            r_df = pd.DataFrame(res_rows)[
                ["reservation_code", "title", "member_code", "member_name", "status", "assigned_accession", "hold_expires_at", "notes"]
            ]
            st.dataframe(r_df, use_container_width=True, hide_index=True)
            st.download_button(
                "⬇️ Download Reservations Report (CSV)",
                r_df.to_csv(index=False).encode("utf-8"),
                "bookwise_reservations_report.csv",
                "text/csv",
            )
        else:
            st.info("No reservations recorded.")

    with tab_ai:
        rec = BookRecommender.from_csv(CATALOG_CSV_PATH)
        sample_seeds = ["BK-AI-003", "BK-CS-001", "BK-EC-002"]
        rows = []
        for sc in sample_seeds:
            if sc not in rec.code_to_idx:
                continue
            seed_title = str(rec.catalog_df.iloc[rec.code_to_idx[sc]]["title"])
            for out in rec.recommend_similar_books(sc, top_k=3):
                rows.append(
                    {
                        "seed_book": seed_title,
                        "recommended_code": out.book_code,
                        "recommended_title": out.title,
                        "category": out.category,
                        "cosine_similarity": out.similarity_score,
                        "shared_tfidf_terms": ", ".join(out.shared_terms),
                    }
                )
        ex_df = pd.DataFrame(rows)
        st.dataframe(ex_df, use_container_width=True, hide_index=True)
        st.download_button(
            "⬇️ Download AI Recommendation Examples (CSV)",
            ex_df.to_csv(index=False).encode("utf-8"),
            "bookwise_ai_examples.csv",
            "text/csv",
        )
