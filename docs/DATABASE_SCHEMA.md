# Database Schema & Concurrency Architecture

**Engine:** SQLite + SQLAlchemy 2.x (`src/models.py`, `src/database.py`)  
**Connection PRAGMAs (every connection):** `foreign_keys = ON`, `busy_timeout = 5000`, `synchronous = NORMAL`, `temp_store = MEMORY`, `cache_size = -16000`.

## Relational Tables
| Table | Purpose | Key Constraints |
| --- | --- | --- |
| `categories` | 12 academic/general categories & shelf zones | `UNIQUE(name)`, `UNIQUE(code)` |
| `books` | Title-level metadata (distinct from physical copies) | `UNIQUE(book_code)`, `FK(category_id)`, `CHECK(publication_year)` |
| `book_copies` | Individual accession-numbered physical items | `UNIQUE(accession_no)`, `FK(book_id)`, `CHECK(status IN ('available','issued','reserved','archived'))` |
| `members` | 80 fictional student records (no real PII) | `UNIQUE(member_code)`, `CHECK(status IN ('active','inactive','suspended'))` |
| `loans` | Issue/return ledger with overdue days & demo fines | `UNIQUE(loan_code)`, `UNIQUE(idempotency_key)`, `UNIQUE(return_idempotency_key)`, **partial unique index** `ux_active_loan_per_copy` |
| `reservations` | FIFO reservation queue & pickup holds | `UNIQUE(reservation_code)`, **partial unique index** `ux_active_reservation_member_book` |
| `member_preferences` | Saved preferred categories, keywords, liked books | `UNIQUE(member_id)`, `FK(member_id)` |
| `book_interactions` | Historical & live borrow/rating/bookmark events | `UNIQUE(member_id, book_id, interaction_type, interaction_date)`, `CHECK(rating 1..5)` |
| `audit_logs` | Immutable action trail (actor role, action, ref, details) | Indexed `timestamp`, `action` |
| `demo_session_metadata` | Sandbox session metadata & schema version | `UNIQUE(session_id)` |

## Concurrency & Isolation Controls
- **No PostgreSQL row locks assumed:** Critical write operations (`issue_book`, `return_book`, `create_reservation`, `cancel_reservation`) execute inside `BEGIN IMMEDIATE` SQLite transactions (`write_transaction()`).
- **Double-issue prevention:** Enforced both in application logic and at the database level via `CREATE UNIQUE INDEX ux_active_loan_per_copy ON loans(book_copy_id) WHERE status = 'active'`.
- **Idempotency:** Duplicate form submissions carrying the same `idempotency_key` return the existing loan/return instead of mutating state twice.
- **Per-visitor sandbox isolation:** Each Streamlit visitor receives a unique temporary SQLite DB copied from a deterministic pre-seeded template DB; Visitor A cannot see or affect Visitor B's state.
- **Hard-delete protection:** Copies with historical loans use `status = 'archived'` instead of deletion.
