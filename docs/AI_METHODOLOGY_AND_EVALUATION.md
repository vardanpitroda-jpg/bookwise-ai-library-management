# AI Methodology & Zero-Leakage Evaluation

## 1. Model Overview
BookWise AI implements a **content-based recommender system** using **Scikit-learn `TfidfVectorizer` + Cosine Similarity** (`src/ml/recommender.py`). It is **not** a generative AI or large language model (LLM).

- **Training Input:** `library_recommendation_dataset.csv` (180 unique titles, 12 categories)
- **Feature Text per Book:** `title × 2 + category × 2 + keywords × 3 + description + author`
- **Preprocessing:** Lowercase, hyphen/punctuation normalization, English stopword removal
- **Vectorizer Config:** `TfidfVectorizer(ngram_range=(1, 2), stop_words="english", sublinear_tf=True, max_features=5000, min_df=1, norm="l2")`
- **Vocabulary Size:** `5,000` unigrams & bigrams | **Matrix Density:** `0.80%`
- **Similarity Metric:** Exact cosine similarity computed via `linear_kernel` on L2-normalized vectors, bounded in `[0, 1]`.

> **Honest Interpretation:** Cosine similarity measures geometric term overlap between book/query vectors. It is **not** a calibrated probability that a student will enjoy a book.

## 2. Recommendation Modes
1. **Similar to a Selected Book:** Ranks nearest catalog titles (excluding seed and duplicate titles).
2. **Personalized History Centroid:** Computes a rating-weighted centroid vector over liked/borrowed books (excluding already-read titles).
3. **Cold-Start Interest Form:** Projects chosen categories + free-text keywords directly into the fitted TF-IDF space for new members with zero history.
4. **Live Availability Filter:** Filters candidate rankings against the visitor's real-time SQLite copy counts.
5. **Explainability:** Extracts highest-weighted overlapping TF-IDF n-grams via element-wise vector multiplication (`query_vec * candidate_vec`).

## 3. Zero-Leakage Chronological Holdout Evaluation
Implemented in `src/ml/evaluation.py` using `member_interactions_dataset.csv` (672 synthetic chronological events across 80 fictional students generated from independent department affinities — never from TF-IDF output):
- Each member's unique books are sorted chronologically.
- Earliest ~70% = known profile (training history).
- Latest ~30% = held-out test set.
- Strict assertion confirms zero overlap between train and test book sets per user (`zero_leakage_verified = True`).

| Cutoff K | Evaluated / Skipped | Precision@K | Recall@K | Hit Rate@K | Random Baseline HR@K | Leakage Check |
| --- | --- | --- | --- | --- | --- | --- |
| `K = 3` | 80 / 0 | `0.0750` | `0.0917` | `0.2125` | `0.0341` | PASS |
| `K = 5` | 80 / 0 | `0.0675` | `0.1375` | `0.3000` | `0.0565` | PASS |
| `K = 10` | 80 / 0 | `0.0575` | `0.2375` | `0.4625` | `0.1113` | PASS |

## 4. Sample Output (`BK-AI-003`: *Natural Language Processing and Text Mining*)
1. `BK-DS-015` — *Text Analytics for Social and Business Research* (`0.2402`) — terms: `text`, `idf`, `tf idf`, `nlp`, `nlp text`
2. `BK-AI-004` — *Recommender Systems: Algorithms and Evaluation* (`0.2150`) — terms: `tf idf`, `idf`, `cosine`, `similarity`, `cosine similarity`
3. `BK-AI-006` — *Transformer Models and Representation Learning* (`0.1236`) — terms: `nlp`, `transformers`, `transformer`
4. `BK-AI-013` — *Graph Neural Networks and Network Intelligence* (`0.0945`) — terms: `embeddings`, `intelligence`
5. `BK-AI-015` — *Speech Processing and Audio Intelligence* (`0.0844`) — terms: `processing`, `intelligence`

## 5. Limitations
- Favors lexical/topical similarity; weaker at serendipitous cross-genre discovery.
- Synthetic evaluation interactions measure topical alignment, not real campus borrowing outcomes.
