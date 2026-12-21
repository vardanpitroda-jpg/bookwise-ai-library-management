"""Tests for genuine TF-IDF + Cosine Similarity ML recommender & zero-leakage evaluation."""

from __future__ import annotations

import pandas as pd

from src.config import CATALOG_CSV_PATH, INTERACTIONS_CSV_PATH
from src.ml.evaluation import evaluate_recommender
from src.ml.recommender import BookRecommender


def test_recommender_fits_on_real_csv_and_returns_relevant_similar_books() -> None:
    rec = BookRecommender.from_csv(CATALOG_CSV_PATH)
    assert rec.num_books == 180
    assert rec.vocab_size > 1000

    # Query NLP & TF-IDF book -> expect AI/NLP/Recommender/ML books ranked at top
    nlp_recs = rec.recommend_similar_books("BK-AI-003", top_k=5)
    assert len(nlp_recs) == 5
    # Must exclude seed itself & no duplicate titles
    assert all(r.book_code != "BK-AI-003" for r in nlp_recs)
    assert len({r.title for r in nlp_recs}) == 5
    # Scores strictly in (0, 1] and descending
    scores = [r.similarity_score for r in nlp_recs]
    assert scores == sorted(scores, reverse=True)
    assert all(0.0 < s <= 1.0 for s in scores)
    # Explanations must reference real TF-IDF shared terms
    assert all(len(r.shared_terms) >= 1 for r in nlp_recs)
    # At least 3 of top 5 should be in AI/ML or Data Science
    top_cats = [r.category for r in nlp_recs]
    assert sum(1 for c in top_cats if c in ("Artificial Intelligence & ML", "Data Science & Statistics")) >= 3


def test_cold_start_recommendations_and_availability_filter() -> None:
    rec = BookRecommender.from_csv(CATALOG_CSV_PATH)
    results = rec.recommend_from_preferences(
        preferred_categories=["Business & Economics"],
        interest_keywords="macroeconomics monetary policy inflation",
        top_k=5,
    )
    assert len(results) == 5
    assert any("Macroeconomics" in r.title for r in results)

    # Availability filter removes books marked as 0 available
    blocked_code = results[0].book_code
    avail_map = {code: (0 if code == blocked_code else 2) for code in rec.code_to_idx}
    filtered = rec.recommend_from_preferences(
        preferred_categories=["Business & Economics"],
        interest_keywords="macroeconomics monetary policy inflation",
        top_k=5,
        availability_map=avail_map,
        available_only=True,
    )
    assert all(r.book_code != blocked_code for r in filtered)


def test_zero_leakage_chronological_evaluation() -> None:
    rec = BookRecommender.from_csv(CATALOG_CSV_PATH)
    inter_df = pd.read_csv(INTERACTIONS_CSV_PATH)
    summary = evaluate_recommender(rec, inter_df, k=5)

    assert summary.zero_leakage_verified is True
    assert summary.evaluated_users > 40
    assert 0.0 <= summary.precision_at_k <= 1.0
    assert 0.0 <= summary.recall_at_k <= 1.0
    assert 0.0 <= summary.hit_rate_at_k <= 1.0
    # Model should meaningfully outperform random guessing on independent department affinities
    assert summary.hit_rate_at_k > summary.baseline_random_hit_rate
    assert not summary.per_department_df.empty
