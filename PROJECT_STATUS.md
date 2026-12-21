# BOOKWISE AI — Project Status

Last updated: 2026-12-21

## Completed Milestones
- [x] Project architecture & modular layout (`app.py`, `src/`, `scripts/`, `tests/`, `.github/workflows/ci.yml`).
- [x] Realistic synthetic datasets generated deterministically:
  - `library_recommendation_dataset.csv` — 180 titles across 12 categories (no real student PII, no invented ISBNs).
  - `member_interactions_dataset.csv` — 672 chronological interactions from independent department affinities.
- [x] Relational SQLite + SQLAlchemy 2.x schema (`PRAGMA foreign_keys=ON`, `BEGIN IMMEDIATE` write locks, partial unique indexes `ux_active_loan_per_copy` & `ux_active_reservation_member_book`, per-visitor isolated sandbox DBs).
- [x] Backend services with RBAC enforcement (`books`, `members`, `circulation`, `reservations`, `analytics`, `audit`).
- [x] Genuine Scikit-learn TF-IDF + Cosine Similarity recommender (`vocab=5,000`, `density=0.0080`) with cold-start form, live availability filter, and n-gram explainability.
- [x] Zero-leakage chronological per-user holdout evaluation (80 evaluated, 0 skipped, `leak_ok=True`):
  - `K=3`: P@3 = 0.0750, R@3 = 0.0917, HR@3 = 0.2125 (vs random 0.0341)
  - `K=5`: P@5 = 0.0675, R@5 = 0.1375, HR@5 = 0.3000 (vs random 0.0565)
  - `K=10`: P@10 = 0.0575, R@10 = 0.2375, HR@10 = 0.4625 (vs random 0.1113)
- [x] Premium Light Mode Streamlit UI across all 9 views (Welcome, Dashboard, Book Catalog, AI Recommendations, Issue & Return, Reservations & Overdue, Members, Reports & Analytics, Admin & Audit).
- [x] Automated verification:
  - `ruff check app.py src scripts tests`: **0 errors**
  - `pytest -v`: **18 passed, 0 failed, 0 skipped** (includes concurrency, idempotency, FIFO reservations, RBAC, session isolation, ML, zero-leakage eval, and Streamlit AppTest smoke).
- [x] Genuine 1440×900 UI screenshots captured from live app (`docs/screenshots/01_welcome.png` .. `06_circulation_admin.png`).
- [x] Responsive overflow check passed at `1440×900`, `1280×800`, `768×1024`, and `390×844` (`scrollWidth == innerWidth`).
- [x] Four mandatory faculty files present at repo root:
  1. `app.py`
  2. `library_recommendation_dataset.csv`
  3. `requirements.txt`
  4. `Project_Report.pdf` (1.09 MB, visually verified)
- [x] Documentation complete: `README.md`, `VIVA_GUIDE.md`, `PROJECT_STATUS.md`.

## Remaining External Tasks (Requires User Authorization / Tooling)
- [x] **Git & GitHub repository:** Public repo created and pushed to `https://github.com/vardanpitroda-jpg/bookwise-ai-library-management`.
- [ ] **GitHub Actions CI workflow activation:** Workflow template stored at `docs/ci.yml` because the default GitHub OAuth session lacks the `workflow` scope. Refresh with `gh auth refresh -s workflow` (or copy into `.github/workflows/ci.yml` in the GitHub UI) to enable CI runs.
- [ ] **Streamlit Community Cloud live URL:** Deploy from the student's public GitHub repo (`Main file: app.py`, Python 3.12) at https://share.streamlit.io, then open and verify the live URL and update `README.md`.
- [ ] **Report cover placeholders:** Replace `[Enter Full Student Name]`, enrollment number, college, and faculty guide placeholders inside `scripts/generate_report.py` and regenerate `Project_Report.pdf`.
