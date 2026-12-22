# 📚 BOOKWISE AI

**Smart Library Management & Personalized Book Discovery**

BookWise AI is a college/university-grade library management web application powered by **Python, Streamlit, SQLAlchemy, SQLite, Plotly, and Scikit-learn**. It digitizes cataloging, physical copy tracking, atomic book circulation, FIFO reservation queues, overdue tracking, live analytics, and explainable **TF-IDF + Cosine Similarity** book recommendations — with **no paid APIs, private databases, or secrets required**.

---

## ✨ Key Features

- **Premium Light Mode SaaS UI:** Clean, responsive interface designed for desktop (`1440×900`, `1280×800`), tablet (`768×1024`), and mobile (`390×844`) with zero external image API dependencies.
- **Quick Demo Login & Per-Visitor Isolation:** Password-free Quick Demo (`Demo Librarian` / `Demo Student`) gives **every visitor an isolated temporary SQLite database**. Demo changes never leak across visitors. Persistent Admin login stays safely disabled unless configured via secrets (`BOOKWISE_ADMIN_USER`, `BOOKWISE_ADMIN_PASSWORD_HASH`).
- **Backend RBAC:** Permissions (`Demo Librarian` vs. `Demo Student`) are enforced in the service layer, not just hidden UI controls.
- **Real Operations Dashboard:** Live SQLite-backed KPIs (Book Titles, Physical Copies, Available Copies, Active Members, Currently Issued, Overdue Books), interactive Plotly charts, overdue alerts, upcoming due dates, and Quick Actions.
- **Title vs. Physical Copy Catalog:** Separate title metadata from unique accession-numbered copies (`BW-CS-001-C1`, etc.). Prevents duplicate accession numbers and preserves historical loans using safe `archived` status instead of hard deletes.
- **Atomic, Idempotent Circulation:** Uses SQLite `BEGIN IMMEDIATE` transactions, partial unique indexes (`ux_active_loan_per_copy`), borrowing limits, and idempotency keys to prevent double-issuing, duplicate submits, or invalid returns.
- **FIFO Reservations & Overdue Ledger:** First-come, first-served queue; duplicate active reservations blocked; returned copies automatically move to `ready_for_pickup` for the oldest waiter; configurable 14-day loan period & demo daily overdue ledger (not real payments).
- **Genuine AI Recommendation Engine:** Scikit-learn `TfidfVectorizer` (unigrams + bigrams, sublinear TF, L2 normalization) + Cosine Similarity fitted directly on `library_recommendation_dataset.csv`, with:
  - *Similar to a Selected Book*
  - *Personalized Weighted Centroid from Liked/Borrowed Books*
  - *Cold-Start Interest Form* (categories + free-text keywords)
  - *Live Availability Filtering*
  - *Term-Level Explainability* (shared TF-IDF n-grams)
  - *Zero-Leakage Chronological Holdout Evaluation* (`Precision@K`, `Recall@K`, `Hit Rate@K`)
- **Reports, Audit & Integrity:** Interactive Plotly demand/trend charts, CSV report exports, complete Audit History, and one-click SQLite integrity + stock reconciliation check.

---

## Mandatory Faculty Submission Files

At the repository root:
1. `app.py` — Main Streamlit entry point
2. `library_recommendation_dataset.csv` — Real catalog dataset (180 titles, 12 categories) used by the TF-IDF pipeline
3. `requirements.txt` — Python dependencies
4. `Project_Report.pdf` — Academic project report with genuine running UI screenshots

Additional supporting docs, license & synchronized workbook:
- `BOOKWISE_AI_Reference_Dataset.xlsx` — 4-sheet formatted academic workbook regenerated directly from the deployed CSVs (formulas + chart)
- `member_interactions_dataset.csv` — Synthetic chronological interaction log for zero-leakage ML evaluation
- `docs/DATASET_CHANGES.md` — Documents final dataset alignment vs. pre-development starter template
- `docs/Student_Project_Brief.md` & `docs/Project_Requirements.txt` — Aligned brief and technical specification
- `VIVA_GUIDE.md` — Concise viva Q&A and 5-minute demonstration script
- `PROJECT_STATUS.md` — Verification & milestone log
- `LICENSE` — MIT License

---

## 🧠 AI Methodology (Honest Framing)

BookWise AI implements a **content-based recommender system** using **TF-IDF + Cosine Similarity** (not a generative AI or LLM):
- Weighted text representation per book: `title×2 + category×2 + keywords×3 + description + author`
- Cosine similarity measures geometric topic overlap in `[0, 1]` — it is **not** a calibrated probability of reading enjoyment.
- Offline evaluation uses a strict **chronological per-user holdout** on synthetic department-affinity interactions (`member_interactions_dataset.csv`), asserting zero overlap between train and test books per user.

---

## 🛠 Technology Stack

| Layer | Technologies |
| --- | --- |
| Web UI & Hosting | Streamlit, Scoped CSS, Streamlit Community Cloud |
| Database & ORM | SQLite (`PRAGMA foreign_keys=ON`, `BEGIN IMMEDIATE`, partial unique indexes), SQLAlchemy 2.x |
| Data & Analytics | Pandas, NumPy, Plotly |
| Machine Learning | Scikit-learn (`TfidfVectorizer`, `linear_kernel` cosine similarity) |
| Reporting | ReportLab (PDF), CSV exports |
| Quality & CI | Pytest, Ruff, Streamlit AppTest, GitHub Actions |

---

## 🚀 Run Locally

```bash
git clone <your-public-repo-url>
cd bookwise-ai-library-management
python -m venv .venv
# Windows PowerShell:
.\.venv\Scripts\Activate.ps1
# macOS / Linux:
# source .venv/bin/activate

pip install -r requirements.txt
python -m streamlit run app.py
```

The application starts cleanly with **no environment variables or API keys**.

---

## 🧪 Testing & Linting

```bash
ruff check app.py src scripts tests
pytest -v
```

---

## 📸 Screenshots

Genuine screenshots captured from the running application are stored in `docs/screenshots/` and embedded inside `Project_Report.pdf`.

---

## ⚠️ Disclaimer & Privacy

All student names, member codes (`MEM-0001`..), borrowing transactions, and interaction logs are **100% synthetic/fictional academic demonstration data**. No real student personal information and no invented real ISBNs are included. On public cloud hosting (Streamlit Community Cloud), visitor demo sandboxes are temporary and may reset on session expiry or redeployment.

## 🌐 Live Demo

- **Live Website URL:** https://bookwise-ai-library-management-h343ueyrhcjsbvmnep8cmh.streamlit.app/
- **Public GitHub Repository:** https://github.com/vardanpitroda-jpg/bookwise-ai-library-management
