"""Content-Based Book Recommendation System using TF-IDF & Cosine Similarity.

Fits a Scikit-learn TfidfVectorizer directly on `library_recommendation_dataset.csv`
(or an augmented catalog DataFrame) using weighted text fields:
    - Title
    - Category / Genre
    - Keywords / Tags
    - Description
    - Author

Important honest framing:
    Cosine similarity measures geometric overlap between normalized TF-IDF vectors
    in [0, 1]. It is NOT a calibrated probability of user enjoyment and is NOT
    a generative AI / LLM model.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import linear_kernel

from src.config import CATALOG_CSV_PATH

_TOKEN_CLEAN_RE = re.compile(r"[^a-z0-9\s]+")
_MULTISPACE_RE = re.compile(r"\s+")


def preprocess_text(text: str) -> str:
    """Lowercase, normalize hyphens/punctuation, and collapse whitespace."""
    if not isinstance(text, str):
        return ""
    cleaned = text.lower().replace("-", " ").replace("_", " ").replace("•", " ")
    cleaned = _TOKEN_CLEAN_RE.sub(" ", cleaned)
    return _MULTISPACE_RE.sub(" ", cleaned).strip()


def build_feature_document(row: pd.Series) -> str:
    """Combine catalog fields with domain-motivated weighting.

    Category and keywords carry high topical signal, title carries crisp focus,
    description adds nuanced semantic context, and author contributes subtle
    stylistic/domain overlap.
    """
    title = preprocess_text(str(row.get("title", "")))
    category = preprocess_text(str(row.get("category", "")))
    keywords = preprocess_text(str(row.get("keywords", "")))
    description = preprocess_text(str(row.get("description", "")))
    author = preprocess_text(str(row.get("author", "")))
    return f"{title} {title} {category} {category} {keywords} {keywords} {keywords} {description} {author}".strip()


@dataclass
class RecommendationResult:
    book_code: str
    title: str
    author: str
    category: str
    description: str
    keywords: str
    publication_year: int
    shelf_location: str
    similarity_score: float
    explanation: str
    shared_terms: list[str]
    available_copies: int | None = None


class BookRecommender:
    """Fitted TF-IDF + Cosine Similarity content-based recommender."""

    def __init__(self, catalog_df: pd.DataFrame) -> None:
        required = {"book_code", "title", "author", "category", "description", "keywords"}
        missing = required - set(catalog_df.columns)
        if missing:
            raise ValueError(f"Catalog dataset missing required columns: {sorted(missing)}")

        self.catalog_df = catalog_df.drop_duplicates(subset=["book_code"]).reset_index(drop=True).copy()
        self.catalog_df["feature_text"] = self.catalog_df.apply(build_feature_document, axis=1)

        self.vectorizer = TfidfVectorizer(
            ngram_range=(1, 2),
            stop_words="english",
            sublinear_tf=True,
            max_features=5000,
            min_df=1,
            norm="l2",
        )
        # Because TF-IDF vectors are L2-normalized, linear_kernel equals exact cosine similarity.
        self.tfidf_matrix = self.vectorizer.fit_transform(self.catalog_df["feature_text"])
        self.feature_names = np.array(self.vectorizer.get_feature_names_out())
        self.code_to_idx: dict[str, int] = {
            str(code): idx for idx, code in enumerate(self.catalog_df["book_code"])
        }
        self.similarity_matrix = linear_kernel(self.tfidf_matrix, self.tfidf_matrix)

    @classmethod
    def from_csv(cls, csv_path: Path = CATALOG_CSV_PATH) -> BookRecommender:
        if not csv_path.exists():
            raise FileNotFoundError(f"Dataset CSV not found at {csv_path}")
        df = pd.read_csv(csv_path)
        return cls(df)

    @property
    def vocab_size(self) -> int:
        return int(len(self.feature_names))

    @property
    def num_books(self) -> int:
        return int(len(self.catalog_df))

    @property
    def matrix_density(self) -> float:
        total = self.tfidf_matrix.shape[0] * self.tfidf_matrix.shape[1]
        if total == 0:
            return 0.0
        return float(self.tfidf_matrix.nnz / total)

    def _top_shared_terms(self, query_vec, candidate_idx: int, top_n: int = 5) -> list[str]:
        """Extract the highest-weighted overlapping TF-IDF n-grams for explanation."""
        cand_vec = self.tfidf_matrix[candidate_idx]
        prod = query_vec.multiply(cand_vec)
        if prod.nnz == 0:
            return []
        indices = prod.indices
        data = prod.data
        order = np.argsort(data)[::-1]
        terms: list[str] = []
        seen: set[str] = set()
        for pos in order:
            term = str(self.feature_names[indices[pos]])
            if len(term) < 3 or term in seen:
                continue
            seen.add(term)
            terms.append(term)
            if len(terms) >= top_n:
                break
        return terms

    def _build_results(
        self,
        scores: np.ndarray,
        query_vec,
        *,
        top_k: int = 6,
        exclude_codes: set[str] | None = None,
        availability_map: dict[str, int] | None = None,
        available_only: bool = False,
        reason_prefix: str = "Matches your selected topic profile",
    ) -> list[RecommendationResult]:
        excluded = exclude_codes or set()
        order = np.argsort(scores)[::-1]
        results: list[RecommendationResult] = []
        seen_titles: set[str] = set()

        for idx in order:
            score = float(scores[idx])
            row = self.catalog_df.iloc[int(idx)]
            code = str(row["book_code"])
            title_norm = str(row["title"]).strip().lower()
            if code in excluded or title_norm in seen_titles:
                continue

            avail_cnt: int | None = None
            if availability_map is not None:
                avail_cnt = int(availability_map.get(code, 0))
                if available_only and avail_cnt <= 0:
                    continue

            if score <= 0.0:
                continue

            shared = self._top_shared_terms(query_vec, int(idx), top_n=5)
            if shared:
                explanation = f"{reason_prefix} — shared TF-IDF terms: {', '.join(shared)}."
            else:
                explanation = f"{reason_prefix} within '{row['category']}'."

            results.append(
                RecommendationResult(
                    book_code=code,
                    title=str(row["title"]),
                    author=str(row["author"]),
                    category=str(row["category"]),
                    description=str(row["description"]),
                    keywords=str(row.get("keywords", "")),
                    publication_year=int(row.get("publication_year", 0) or 0),
                    shelf_location=str(row.get("shelf_location", "")),
                    similarity_score=round(score, 4),
                    explanation=explanation,
                    shared_terms=shared,
                    available_copies=avail_cnt,
                )
            )
            seen_titles.add(title_norm)
            if len(results) >= top_k:
                break
        return results

    def recommend_similar_books(
        self,
        book_code: str,
        *,
        top_k: int = 6,
        availability_map: dict[str, int] | None = None,
        available_only: bool = False,
    ) -> list[RecommendationResult]:
        if book_code not in self.code_to_idx:
            raise KeyError(f"Unknown book_code: {book_code}")
        idx = self.code_to_idx[book_code]
        seed_title = str(self.catalog_df.iloc[idx]["title"])
        scores = self.similarity_matrix[idx]
        query_vec = self.tfidf_matrix[idx]
        return self._build_results(
            scores,
            query_vec,
            top_k=top_k,
            exclude_codes={book_code},
            availability_map=availability_map,
            available_only=available_only,
            reason_prefix=f"Similar to '{seed_title}'",
        )

    def recommend_from_preferences(
        self,
        preferred_categories: list[str] | None = None,
        interest_keywords: str = "",
        *,
        top_k: int = 6,
        exclude_codes: set[str] | None = None,
        availability_map: dict[str, int] | None = None,
        available_only: bool = False,
    ) -> list[RecommendationResult]:
        """Cold-start & interest-based recommendation from chosen categories + free-text keywords."""
        cats = [preprocess_text(c) for c in (preferred_categories or []) if c.strip()]
        kw = preprocess_text(interest_keywords)
        query_parts = []
        if cats:
            query_parts.append(" ".join(cats * 2))
        if kw:
            query_parts.append(" ".join([kw] * 3))
        query_text = " ".join(query_parts).strip()
        if not query_text:
            return []

        query_vec = self.vectorizer.transform([query_text])
        scores = linear_kernel(query_vec, self.tfidf_matrix).ravel()
        label = "Matches your chosen interests"
        if preferred_categories:
            label = f"Aligned with {', '.join(preferred_categories[:2])}" + (
                " & keywords" if kw else ""
            )
        return self._build_results(
            scores,
            query_vec,
            top_k=top_k,
            exclude_codes=exclude_codes,
            availability_map=availability_map,
            available_only=available_only,
            reason_prefix=label,
        )

    def recommend_from_books(
        self,
        book_codes: list[str],
        *,
        weights: list[float] | None = None,
        top_k: int = 6,
        exclude_codes: set[str] | None = None,
        availability_map: dict[str, int] | None = None,
        available_only: bool = False,
        reason_prefix: str = "Based on your liked & borrowed reading history",
    ) -> list[RecommendationResult]:
        """Compute a weighted centroid profile vector over liked/borrowed books."""
        valid_pairs: list[tuple[int, float]] = []
        for pos, code in enumerate(book_codes):
            if code in self.code_to_idx:
                w = float(weights[pos]) if weights and pos < len(weights) else 1.0
                valid_pairs.append((self.code_to_idx[code], max(w, 0.1)))
        if not valid_pairs:
            return []

        indices = [p[0] for p in valid_pairs]
        w_arr = np.array([p[1] for p in valid_pairs], dtype=float).reshape(-1, 1)
        sub = self.tfidf_matrix[indices]
        centroid = np.asarray(sub.multiply(w_arr).sum(axis=0))
        norm = np.linalg.norm(centroid)
        if norm > 0:
            centroid = centroid / norm
        from scipy.sparse import csr_matrix

        profile_vec = csr_matrix(centroid)
        scores = linear_kernel(profile_vec, self.tfidf_matrix).ravel()

        excluded = set(book_codes)
        if exclude_codes:
            excluded |= set(exclude_codes)

        return self._build_results(
            scores,
            profile_vec,
            top_k=top_k,
            exclude_codes=excluded,
            availability_map=availability_map,
            available_only=available_only,
            reason_prefix=reason_prefix,
        )
