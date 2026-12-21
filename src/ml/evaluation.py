"""Zero-leakage chronological holdout evaluation for the TF-IDF recommender.

Design:
- Uses `member_interactions_dataset.csv`, generated independently from student
  department affinities (NOT from the recommender's similarity output).
- For each member with at least `min_total_interactions` records, sorts events
  chronologically:
      - Earliest ~70% -> known profile (training history)
      - Latest ~30%   -> held-out test preferences
- Asserts strictly zero overlap between train and test book sets per user.
- Reports Precision@K, Recall@K, and Hit Rate@K plus the exact count of
  evaluated vs skipped (cold-start/sparse) members.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

from src.config import INTERACTIONS_CSV_PATH
from src.ml.recommender import BookRecommender


@dataclass
class EvaluationSummary:
    k: int
    total_users: int
    evaluated_users: int
    skipped_users: int
    precision_at_k: float
    recall_at_k: float
    hit_rate_at_k: float
    zero_leakage_verified: bool
    baseline_random_hit_rate: float
    per_department_df: pd.DataFrame
    notes: str


def evaluate_recommender(
    recommender: BookRecommender,
    interactions_df: pd.DataFrame,
    *,
    k: int = 5,
    min_total_interactions: int = 4,
    holdout_ratio: float = 0.30,
    min_rating_for_relevance: int = 3,
) -> EvaluationSummary:
    required = {"member_code", "book_code", "interaction_date"}
    missing = required - set(interactions_df.columns)
    if missing:
        raise ValueError(f"Interactions dataset missing columns: {sorted(missing)}")

    df = interactions_df.copy()
    df["interaction_date"] = pd.to_datetime(df["interaction_date"])
    if "rating" in df.columns:
        df = df[df["rating"].fillna(4) >= min_rating_for_relevance].copy()
    df = df[df["book_code"].isin(recommender.code_to_idx)].copy()
    df = df.sort_values(["member_code", "interaction_date", "book_code"])

    precisions: list[float] = []
    recalls: list[float] = []
    hits: list[float] = []
    dept_rows: list[dict[str, object]] = []

    total_users = int(df["member_code"].nunique())
    skipped_users = 0
    leakage_clean = True
    n_catalog = recommender.num_books

    for member_code, grp in df.groupby("member_code"):
        # Deduplicate keeping earliest date per book for clean chronological holdout
        dedup = grp.drop_duplicates(subset=["book_code"], keep="first").sort_values("interaction_date")
        if len(dedup) < min_total_interactions:
            skipped_users += 1
            continue

        split_idx = max(2, int(round(len(dedup) * (1.0 - holdout_ratio))))
        if split_idx >= len(dedup):
            split_idx = len(dedup) - 1

        train_df = dedup.iloc[:split_idx]
        test_df = dedup.iloc[split_idx:]
        train_books = train_df["book_code"].astype(str).tolist()
        test_books = set(test_df["book_code"].astype(str).tolist())

        # Strict zero-leakage assertion
        if set(train_books) & test_books:
            leakage_clean = False
            continue
        if not test_books:
            skipped_users += 1
            continue

        weights = (
            train_df["rating"].fillna(3.5).astype(float).tolist()
            if "rating" in train_df.columns
            else None
        )
        recs = recommender.recommend_from_books(
            train_books,
            weights=weights,
            top_k=k,
            exclude_codes=set(train_books),
        )
        rec_codes = [r.book_code for r in recs]
        n_hits = len(set(rec_codes) & test_books)

        p_k = n_hits / k
        r_k = n_hits / len(test_books)
        h_k = 1.0 if n_hits > 0 else 0.0

        precisions.append(p_k)
        recalls.append(r_k)
        hits.append(h_k)

        dept = str(grp["member_department"].iloc[0]) if "member_department" in grp.columns else "General"
        dept_rows.append(
            {
                "department": dept,
                "precision": p_k,
                "recall": r_k,
                "hit_rate": h_k,
            }
        )

    evaluated_users = len(precisions)
    if evaluated_users == 0:
        return EvaluationSummary(
            k=k,
            total_users=total_users,
            evaluated_users=0,
            skipped_users=skipped_users,
            precision_at_k=0.0,
            recall_at_k=0.0,
            hit_rate_at_k=0.0,
            zero_leakage_verified=leakage_clean,
            baseline_random_hit_rate=0.0,
            per_department_df=pd.DataFrame(),
            notes="Insufficient holdout interactions to compute offline ranking metrics.",
        )

    # Approximate random baseline Hit Rate@K for a typical 2-item holdout over remaining pool
    avg_test = 2.0
    pool_size = max(n_catalog - 5, k + 1)
    baseline_hr = 1.0 - float(np.prod([(pool_size - avg_test - i) / (pool_size - i) for i in range(k)]))

    dept_df = (
        pd.DataFrame(dept_rows)
        .groupby("department", as_index=False)
        .agg(
            users=("hit_rate", "count"),
            precision_at_k=("precision", "mean"),
            recall_at_k=("recall", "mean"),
            hit_rate_at_k=("hit_rate", "mean"),
        )
        .sort_values("hit_rate_at_k", ascending=False)
        .reset_index(drop=True)
    )

    return EvaluationSummary(
        k=k,
        total_users=total_users,
        evaluated_users=evaluated_users,
        skipped_users=skipped_users,
        precision_at_k=round(float(np.mean(precisions)), 4),
        recall_at_k=round(float(np.mean(recalls)), 4),
        hit_rate_at_k=round(float(np.mean(hits)), 4),
        zero_leakage_verified=leakage_clean,
        baseline_random_hit_rate=round(max(0.0, min(1.0, baseline_hr)), 4),
        per_department_df=dept_df,
        notes=(
            "Evaluated using chronological per-user holdout on synthetic department-affinity "
            "interactions (`member_interactions_dataset.csv`). Results demonstrate topical "
            "consistency on fictional data, not real-world user satisfaction."
        ),
    )


def evaluate_from_csv(
    recommender: BookRecommender,
    interactions_path: Path = INTERACTIONS_CSV_PATH,
    *,
    k: int = 5,
) -> EvaluationSummary:
    df = pd.read_csv(interactions_path)
    return evaluate_recommender(recommender, df, k=k)
