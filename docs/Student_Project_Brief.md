# BOOKWISE AI — Student Project Brief (Aligned with Final Implementation)

**Subtitle:** Smart Library Management & Personalized Book Discovery  
**Version:** 1.0.0  
**Status:** Implemented, tested, deployed publicly (student/college/enrollment/guide placeholders pending user details)  
**GitHub:** https://github.com/vardanpitroda-jpg/bookwise-ai-library-management  
**Live Demo:** https://bookwise-ai-library-management-h343ueyrhcjsbvmnep8cmh.streamlit.app/

## 1. Executive Overview
BookWise AI integrates full relational library operations (title vs. physical copy inventory, member management, atomic & idempotent circulation, FIFO reservations, overdue ledger, audit logs, and analytics) with an explainable, locally runnable **Scikit-learn TF-IDF + Cosine Similarity** book recommender inside a single Python/Streamlit application. All data is synthetic and fictional — no paid APIs, no private databases, no real student PII, and no invented ISBNs.

## 2. Implemented Scope vs. Pre-Development Brief
- **Application UI:** 9 responsive Premium Light Mode views (Welcome, Dashboard, Book Catalog, AI Recommendations, Issue & Return, Reservations & Overdue, Members, Reports & Analytics, Admin & Audit).
- **Database & Integrity:** SQLite + SQLAlchemy 2.x with `PRAGMA foreign_keys = ON`, `BEGIN IMMEDIATE` write transactions, partial unique indexes (`ux_active_loan_per_copy`, `ux_active_reservation_member_book`), idempotency keys, and per-visitor isolated temporary SQLite sandboxes.
- **Backend RBAC:** `Demo Librarian` vs. `Demo Student` permissions enforced inside service modules, not merely hidden UI widgets.
- **AI / ML Pipeline:** `TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True, norm="l2", max_features=5000)` fitted directly on `library_recommendation_dataset.csv` (180 titles, 12 categories). Supports similar-book lookup, personalized centroid, cold-start preference form, live availability filter, and overlapping n-gram explanations.
- **Zero-Leakage Evaluation:** Chronological per-user holdout on `member_interactions_dataset.csv` (672 events, 80 evaluated users, 0 skipped, zero overlap verified):
  - `K=3`: `P@3=0.0750`, `R@3=0.0917`, `HR@3=0.2125` (random `0.0341`)
  - `K=5`: `P@5=0.0675`, `R@5=0.1375`, `HR@5=0.3000` (random `0.0565`)
  - `K=10`: `P@10=0.0575`, `R@10=0.2375`, `HR@10=0.4625` (random `0.1113`)
- **Dataset Alignment:** See [`docs/DATASET_CHANGES.md`](DATASET_CHANGES.md). Both `library_recommendation_dataset.csv` and `BOOKWISE_AI_Reference_Dataset.xlsx` are generated from the exact same final 180-title catalog.
- **Quality & Testing:** `ruff check app.py src scripts tests` (0 errors); `pytest -v` (18 passed, 0 failed, 0 skipped including concurrency, idempotency, FIFO reservation handoff, RBAC, session isolation, ML relevance, zero-leakage evaluation, and Streamlit AppTest smoke checks).

## 3. Honest Limitations
- Pure content-based filtering emphasizes lexical/topical similarity rather than cross-genre serendipity.
- Cosine similarity is a geometric overlap score in `[0, 1]`, not a calibrated enjoyment probability.
- Evaluation uses synthetic department-affinity interactions, not real campus logs.
- No generative AI or LLM is used.
- Public Streamlit Community Cloud sandboxes are temporary and may reset on expiry or redeployment.
