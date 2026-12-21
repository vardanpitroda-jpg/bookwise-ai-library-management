"""Genuine Scikit-learn TF-IDF + Cosine Similarity AI Book Discovery page."""

from __future__ import annotations

import pandas as pd
import plotly.express as px
import streamlit as st
from sqlalchemy import Engine

from src.config import CATALOG_CSV_PATH, COLORS, INTERACTIONS_CSV_PATH
from src.ml.evaluation import EvaluationSummary, evaluate_from_csv
from src.ml.recommender import BookRecommender, RecommendationResult
from src.permissions import Actor, PermissionDeniedError
from src.services.books import list_categories, search_books
from src.services.members import get_member_detail, list_members, save_member_preferences
from src.services.reservations import ReservationError, create_reservation
from src.ui.components import render_book_card_html, render_info_banner, render_page_header


@st.cache_resource(show_spinner="Fitting TF-IDF recommender on library_recommendation_dataset.csv...")
def load_fitted_recommender() -> BookRecommender:
    return BookRecommender.from_csv(CATALOG_CSV_PATH)


@st.cache_data(show_spinner="Computing zero-leakage holdout evaluation metrics...")
def load_evaluation_metrics(_recommender: BookRecommender, k: int = 5) -> EvaluationSummary:
    return evaluate_from_csv(_recommender, INTERACTIONS_CSV_PATH, k=k)


def _render_rec_list(
    recs: list[RecommendationResult],
    books_by_code: dict[str, dict[str, object]],
    engine: Engine,
    actor: Actor,
    key_prefix: str,
) -> None:
    if not recs:
        st.info("No matching recommendations found with the current filter. Try relaxing 'Available Only' or adding more keywords.")
        return

    for i in range(0, len(recs), 2):
        cols = st.columns(2, gap="medium")
        for idx, rec in enumerate(recs[i : i + 2]):
            db_book = books_by_code.get(rec.book_code, {})
            card_data = {
                "book_code": rec.book_code,
                "title": rec.title,
                "author": rec.author,
                "category": rec.category,
                "description": rec.description,
                "publication_year": rec.publication_year,
                "accent_color": db_book.get("accent_color", COLORS["teal"]),
                "available_copies": db_book.get("available_copies", rec.available_copies),
                "total_copies": db_book.get("total_copies"),
            }
            with cols[idx]:
                st.markdown(
                    render_book_card_html(
                        card_data,
                        similarity_score=rec.similarity_score,
                        explanation=rec.explanation,
                    ),
                    unsafe_allow_html=True,
                )
                a1, a2 = st.columns(2)
                with a1:
                    if db_book and st.button("View Copies", key=f"{key_prefix}_v_{rec.book_code}", use_container_width=True):
                        st.session_state["selected_book_id"] = db_book["id"]
                        st.session_state["nav_target"] = "Book Catalog"
                        st.rerun()
                with a2:
                    can_res = actor.is_student and actor.member_id is not None and bool(db_book)
                    if st.button(
                        "Reserve Book" if can_res else "Find Similar",
                        key=f"{key_prefix}_r_{rec.book_code}",
                        use_container_width=True,
                    ):
                        if can_res:
                            try:
                                out = create_reservation(
                                    engine, actor, book_id=int(db_book["id"]), member_id=actor.member_id
                                )
                                st.success(f"Reserved! ID: **{out['reservation_code']}** (`{out['status']}`)")
                            except (ReservationError, PermissionDeniedError) as exc:
                                st.error(str(exc))
                        else:
                            st.session_state["ai_seed_book_code"] = rec.book_code
                            st.toast(f"Seeded similarity lookup with '{rec.title}'.")


def render_ai_page(engine: Engine, actor: Actor) -> None:
    render_page_header(
        "AI Book Discovery & Recommendation Engine",
        "Genuine Scikit-learn TF-IDF vectorization + cosine similarity fitted on library_recommendation_dataset.csv.",
        actor=actor,
    )

    recommender = load_fitted_recommender()
    all_db_books = search_books(engine)
    books_by_code = {str(b["book_code"]): b for b in all_db_books}
    avail_map = {str(b["book_code"]): int(b["available_copies"]) for b in all_db_books}
    categories = [str(c["name"]) for c in list_categories(engine)]

    render_info_banner(
        f"<strong>Honest ML Framing:</strong> Model fitted on <strong>{recommender.num_books}</strong> titles "
        f"(vocabulary: <strong>{recommender.vocab_size:,}</strong> TF-IDF unigrams &amp; bigrams). "
        f"<strong>Cosine similarity</strong> measures geometric topic overlap in [0, 1] — it is "
        f"<em>not</em> a calibrated probability of enjoyment, and this system is a classic explainable "
        f"content-based recommender (not an LLM / generative AI)."
    )

    tab_sim, tab_pers, tab_method = st.tabs(
        ["🔍 Similar to a Book", "🎯 Personalized & Cold-Start", "📐 Methodology & Evaluation"]
    )

    # TAB 1: Similar Books
    with tab_sim:
        book_labels = {
            f"{row['book_code']} — {row['title']} ({row['category']})": str(row["book_code"])
            for _, row in recommender.catalog_df.iterrows()
        }
        labels = list(book_labels.keys())
        default_idx = 0
        seed_code = st.session_state.get("ai_seed_book_code")
        if seed_code:
            for i, lbl in enumerate(labels):
                if book_labels[lbl] == seed_code:
                    default_idx = i
                    break

        c1, c2, c3 = st.columns([2.2, 0.8, 0.9])
        with c1:
            chosen = st.selectbox("Choose a reference book you liked", labels, index=default_idx)
        with c2:
            top_k = st.slider("Results (K)", 3, 12, 6, key="sim_topk")
        with c3:
            avail_only = st.checkbox("Available Only", value=False, key="sim_avail")

        chosen_code = book_labels[chosen]
        recs = recommender.recommend_similar_books(
            chosen_code,
            top_k=top_k,
            availability_map=avail_map,
            available_only=avail_only,
        )
        _render_rec_list(recs, books_by_code, engine, actor, key_prefix="sim")

    # TAB 2: Personalized & Cold-Start
    with tab_pers:
        members = list_members(engine, actor)
        member_id: int | None = None
        member_detail: dict[str, object] | None = None
        if members:
            if actor.is_student and actor.member_id is not None:
                member_id = actor.member_id
                member_detail = get_member_detail(engine, actor, member_id)
                st.caption(f"Personalizing for **{member_detail['full_name']}** (`{member_detail['member_code']}`, {member_detail['department']}).")
            else:
                m_opts = {f"{m['member_code']} — {m['full_name']} ({m['department']})": int(m["id"]) for m in members}
                sel_m = st.selectbox("Select Student Profile (or try Cold-Start below)", ["— New / Cold-Start Visitor —"] + list(m_opts.keys()))
                if sel_m != "— New / Cold-Start Visitor —":
                    member_id = m_opts[sel_m]
                    member_detail = get_member_detail(engine, actor, member_id)

        mode = st.radio(
            "Recommendation Mode",
            ["Interests & Cold-Start Form", "Liked / Borrowed Books Centroid"],
            horizontal=True,
        )

        if mode == "Interests & Cold-Start Form":
            default_cats = member_detail["preferred_categories"] if member_detail else []
            default_kw = member_detail["interest_keywords"] if member_detail else ""
            with st.form("cold_start_form"):
                sel_cats = st.multiselect("Preferred Categories", categories, default=[c for c in default_cats if c in categories])
                kw_input = st.text_input(
                    "Topic Keywords / Interests",
                    value=default_kw,
                    placeholder="e.g. neural networks python optimization OR macroeconomics policy",
                )
                p_col1, p_col2, p_col3 = st.columns([1, 1, 1.2])
                with p_col1:
                    top_k_p = st.slider("Results (K)", 3, 12, 6, key="pref_topk")
                with p_col2:
                    avail_only_p = st.checkbox("Available Only", value=False, key="pref_avail")
                with p_col3:
                    save_prefs = st.checkbox("Save to member profile", value=member_id is not None, disabled=member_id is None)
                submitted = st.form_submit_button("✨ Generate Recommendations", type="primary")

            if submitted:
                if save_prefs and member_id is not None:
                    try:
                        save_member_preferences(engine, actor, member_id, sel_cats, interest_keywords=kw_input)
                    except PermissionDeniedError as exc:
                        st.warning(str(exc))
                if not sel_cats and not kw_input.strip():
                    st.warning("Please select at least one category or enter a few keywords.")
                else:
                    recs = recommender.recommend_from_preferences(
                        preferred_categories=sel_cats,
                        interest_keywords=kw_input,
                        top_k=top_k_p,
                        availability_map=avail_map,
                        available_only=avail_only_p,
                    )
                    _render_rec_list(recs, books_by_code, engine, actor, key_prefix="pref")
            elif default_cats or default_kw:
                recs = recommender.recommend_from_preferences(
                    preferred_categories=default_cats,
                    interest_keywords=default_kw,
                    top_k=6,
                    availability_map=avail_map,
                )
                _render_rec_list(recs, books_by_code, engine, actor, key_prefix="pref_init")
        else:
            all_book_opts = {
                f"{r['book_code']} — {r['title']}": str(r["book_code"])
                for _, r in recommender.catalog_df.iterrows()
            }
            history_codes: list[str] = []
            if member_detail:
                history_codes = list(
                    dict.fromkeys(
                        [c for c in member_detail["liked_book_codes"] if c in recommender.code_to_idx]
                        + [str(ln["book_code"]) for ln in member_detail["history"] if str(ln["book_code"]) in recommender.code_to_idx]
                    )
                )
            default_labels = [lbl for lbl, code in all_book_opts.items() if code in history_codes[:4]]
            selected_labels = st.multiselect(
                "Books you've liked or borrowed (defaults to selected student's history)",
                list(all_book_opts.keys()),
                default=default_labels,
            )
            c1, c2 = st.columns([1, 1])
            with c1:
                top_k_b = st.slider("Results (K)", 3, 12, 6, key="hist_topk")
            with c2:
                avail_only_b = st.checkbox("Available Only", value=False, key="hist_avail")

            chosen_codes = [all_book_opts[lbl] for lbl in selected_labels]
            if not chosen_codes:
                st.info("No borrowing history selected yet — switch to **Interests & Cold-Start Form** or pick 1+ books above.")
            else:
                recs = recommender.recommend_from_books(
                    chosen_codes,
                    top_k=top_k_b,
                    availability_map=avail_map,
                    available_only=avail_only_b,
                )
                _render_rec_list(recs, books_by_code, engine, actor, key_prefix="hist")

    # TAB 3: Methodology & Zero-Leakage Evaluation
    with tab_method:
        st.markdown("#### Reproducible Offline Evaluation (Zero-Leakage Chronological Holdout)")
        k_eval = st.radio("Evaluate Ranking Cutoff K", [3, 5, 10], index=1, horizontal=True)
        ev = load_evaluation_metrics(recommender, k=k_eval)

        m1, m2, m3, m4 = st.columns(4)
        m1.metric(f"Precision@{ev.k}", f"{ev.precision_at_k:.3f}")
        m2.metric(f"Recall@{ev.k}", f"{ev.recall_at_k:.3f}")
        m3.metric(f"Hit Rate@{ev.k}", f"{ev.hit_rate_at_k:.3f}", delta=f"+{ev.hit_rate_at_k - ev.baseline_random_hit_rate:.3f} vs random")
        m4.metric("Evaluated / Skipped Users", f"{ev.evaluated_users} / {ev.skipped_users}")

        st.caption(
            f"Zero-leakage check passed: **{ev.zero_leakage_verified}** | "
            f"Random baseline Hit Rate@{ev.k}: **{ev.baseline_random_hit_rate:.3f}** | "
            f"Total users in dataset: **{ev.total_users}**."
        )
        st.info(ev.notes)

        if not ev.per_department_df.empty:
            fig = px.bar(
                ev.per_department_df,
                x="department",
                y=["hit_rate_at_k", "recall_at_k", "precision_at_k"],
                barmode="group",
                color_discrete_sequence=[COLORS["navy"], COLORS["teal"], "#0284C7"],
                labels={"value": "Score", "department": "Department", "variable": "Metric"},
                title=f"Offline Holdout Metrics by Academic Department (K={ev.k})",
            )
            fig.update_layout(
                height=340,
                plot_bgcolor="#FFFFFF",
                paper_bgcolor="#FFFFFF",
                yaxis=dict(gridcolor="#E2E8F0", range=[0, 1.05]),
                legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
                font=dict(family="Inter, sans-serif", color="#1E293B"),
            )
            st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})

        st.markdown("#### AI / ML Pipeline Architecture")
        st.markdown(
            f"""
            1. **Dataset Provenance:** Fitted directly on `library_recommendation_dataset.csv`
               (180 academic & general titles across 12 categories). Offline holdout evaluation uses
               `member_interactions_dataset.csv` (672 synthetic chronological interactions generated from
               independent department affinities — **never** from the recommender's own outputs).
            2. **Text Preprocessing:** Lowercasing, punctuation/hyphen normalization, English stopword removal,
               and weighted field concatenation (`title × 2`, `category × 2`, `keywords × 3`, `description`, `author`).
            3. **TF-IDF Vectorization:** Scikit-learn `TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True, norm='l2')`
               creates sparse L2-normalized vectors in a **{recommender.vocab_size:,}**-dimensional vocabulary space (density: **{recommender.matrix_density:.2%}**).
            4. **Cosine Similarity Ranking:** Because vectors are L2-normalized, dot product (`linear_kernel`)
               equals exact cosine similarity $\\text{{sim}}(u, v) = \\frac{{u \\cdot v}}{{\\|u\\|\\,\\|v\\|}} \\in [0, 1]$.
            5. **User Profile & Cold-Start:** For returning students, a rating-weighted centroid vector summarizes
               liked/borrowed books while excluding already-read titles. New students with zero history use the
               **Interests & Cold-Start Form** to project preferred categories and keywords into the same TF-IDF space.
            6. **Explainability:** Each recommendation surfaces the top overlapping TF-IDF n-grams via element-wise
               vector product (`query_vec * candidate_vec`).
            7. **Known Limitations:**
               - Pure content-based filtering favors topical similarity over serendipitous cross-genre discovery.
               - Cosine similarity is *not* a probability estimate of reading satisfaction.
               - Synthetic evaluation data measures topical alignment, not real campus borrowing outcomes.
               - No generative AI or large language model (LLM) is used.
            """
        )

        # Quick dataset preview
        with st.expander("Preview `library_recommendation_dataset.csv` (first 10 rows)"):
            st.dataframe(
                pd.read_csv(CATALOG_CSV_PATH).head(10),
                use_container_width=True,
                hide_index=True,
            )
