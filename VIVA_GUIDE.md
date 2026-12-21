# BOOKWISE AI — Faculty Viva Guide & Demonstration Script

## 1. Quick Elevator Pitch
**BookWise AI** is a production-style digital library management and personalized book discovery platform built with Python, Streamlit, SQLAlchemy, SQLite, Plotly, and Scikit-learn. It combines **transactional library operations** (title vs. physical copy inventory, atomic circulation, FIFO reservation queues, overdue tracking, audit history) with a **genuine, explainable TF-IDF + Cosine Similarity recommender system**.

---

## 2. Core Viva Questions & Crisp Answers

### Why was this project selected and what problem does it solve?
Traditional college libraries rely on spreadsheets or basic CRUD forms that fail to prevent double-issuing copies, ignore reservation queues, and leave students browsing shelves manually without topic-based discovery. BookWise AI digitizes circulation with database-enforced integrity and helps students discover relevant academic books from natural-language interests or reading history.

### Why Python?
Python offers a cohesive ecosystem across web UI (`Streamlit`), ORM and transactions (`SQLAlchemy`), data processing (`Pandas`, `NumPy`), machine learning (`Scikit-learn`), interactive visualization (`Plotly`), PDF generation (`ReportLab`), and automated testing (`Pytest`, `Ruff`).

### How is the database designed?
It uses a normalized relational SQLite schema managed by SQLAlchemy 2.x:
- `categories`, `books` (metadata/title level), and `book_copies` (physical accession-numbered items).
- `members`, `member_preferences`, `book_interactions`.
- `loans` and `reservations`.
- `audit_logs` and `demo_session_metadata`.

**Integrity highlights:**
- `PRAGMA foreign_keys = ON` is enabled on every SQLite connection.
- A **partial unique index** `ux_active_loan_per_copy` guarantees at the database level that one physical copy can never have two active loans simultaneously.
- A **partial unique index** `ux_active_reservation_member_book` blocks duplicate active reservations for the same member and title.
- Copies with borrowing history are **archived/withdrawn**, never hard-deleted.

### How does the software prevent duplicate borrowing and inconsistent stock?
1. Critical writes use SQLite `BEGIN IMMEDIATE` transactions (`write_transaction()` in `src/database.py`), acquiring the RESERVED write lock immediately so concurrent requests cannot race past availability checks.
2. Issue and return forms submit **idempotency keys** (`idempotency_key`, `return_idempotency_key`), so double-clicking or retrying returns the existing transaction instead of creating duplicates.
3. Returning a copy atomically checks the oldest FIFO `waiting` reservation and sets the copy to `reserved` (`ready_for_pickup`) instead of freely available.
4. The Admin page includes a live stock reconciliation check verifying zero mismatch between `loans` and `book_copies`.

### How are public demo visitors isolated from one another?
Each Streamlit visitor session receives its own temporary SQLite file copied from a deterministic pre-seeded template DB. Visitor A's loans, new books, or cancellations can never affect Visitor B's sandbox.

### What is TF-IDF?
**Term Frequency–Inverse Document Frequency (TF-IDF)** converts text into weighted numeric vectors:
- **TF** rewards terms occurring frequently in a book's text (we apply sublinear scaling $1 + \log(\text{tf})$).
- **IDF** down-weights generic words that appear across many books and boosts distinctive domain terms (e.g., *backpropagation*, *macroeconomics*, *eigenvalues*).
- We fit `TfidfVectorizer(ngram_range=(1, 2), stop_words="english", sublinear_tf=True, norm="l2")` on `library_recommendation_dataset.csv` using weighted fields (`title×2`, `category×2`, `keywords×3`, `description`, `author`).

### Why Cosine Similarity?
Cosine similarity measures the angle between two L2-normalized TF-IDF vectors:
$$\text{sim}(u, v) = \frac{u \cdot v}{\|u\|\,\|v\|} \in [0, 1]$$
It focuses on topical overlap rather than raw document length, is fast (exact dot product via `linear_kernel`), deterministic, and **explainable** (we surface the exact highest-weighted shared n-grams). It is *not* a probability that a user will enjoy a book.

### How are cold-start users handled?
New students with zero borrowing history use the **Interests & Cold-Start Form** to choose preferred categories and optional keywords. Those inputs are transformed by the already-fitted TF-IDF vectorizer and ranked directly against the catalog vectors.

### What do the datasets contain and how was the recommender evaluated?
- `library_recommendation_dataset.csv`: 180 fictional/original academic & general book titles across 12 categories (no invented real ISBNs).
- `member_interactions_dataset.csv`: 672 synthetic chronological student interactions generated independently from department affinities (never from TF-IDF outputs).
- **Zero-leakage evaluation:** Each member's interactions are sorted chronologically; the earliest ~70% forms the known profile, and the latest ~30% is held out as the test set. We assert zero overlap between train and test book sets per user and report **Precision@K**, **Recall@K**, and **Hit Rate@K** against a random baseline.

### What are the limitations?
- Pure content-based filtering favors topical similarity and may under-recommend serendipitous cross-genre titles.
- Cosine similarity is a geometric score, not a calibrated enjoyment probability.
- Evaluation uses synthetic department-affinity data, not real campus logs.
- It is **not** a generative AI or LLM system.
- On free public hosting (Streamlit Community Cloud), demo session changes are temporary and may reset.

---

## 3. Five-Minute Live Demo Script

1. **Welcome Screen:** Point out **Quick Demo Login**, the disabled Admin login note (no published secrets), and isolated sandbox guarantee. Click **Enter as Demo Librarian**.
2. **Dashboard:** Walk through the 6 live KPI cards, Monthly Borrowing chart, Popular Categories, Overdue Returns, and Quick Actions.
3. **Book Catalog:** Filter by category/availability, switch Cards vs. Table view, open **Book Details & Copies** to show title vs. unique accession-numbered physical copies (`BW-xx-xxx-Cx`).
4. **AI Recommendations:**
   - Click **Find Similar (AI)** from a book (e.g., *Natural Language Processing and Text Mining*). Highlight the cosine similarity score and **shared TF-IDF terms** explanation.
   - Open **Personalized & Cold-Start**, enter custom keywords (e.g., `"macroeconomics inflation"`), and show instant vector results with live availability filtering.
   - Open **Methodology & Evaluation** to show **zero-leakage Precision@K / Recall@K / Hit Rate@K** vs. random baseline.
5. **Issue & Return:** Issue a copy to an active member (noting due date and eligibility check), then return an overdue loan to demonstrate automatic overdue fine calculation (demo ledger only) and FIFO reservation handoff.
6. **Reservations & Admin:** Show the FIFO queue, switch to **Demo Student** briefly to demonstrate role scoping, switch back, and run **Database Integrity Check** + show **Audit History**.
