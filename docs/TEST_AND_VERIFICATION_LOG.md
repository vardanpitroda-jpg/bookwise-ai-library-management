# Automated Testing & Live Verification Log

**Last Verified:** 2026-12-22  
**Commit:** `7e5475b` (prior to docs bundle addition)  
**Environment:** Windows / Python 3.14.2 (local) + Streamlit Community Cloud / Python 3.12 (live)

## 1. Ruff Static Analysis
```
ruff check app.py src scripts tests
-> All checks passed! (0 errors)
```

## 2. Pytest Suite (`18 passed / 0 failed / 0 skipped`)
- `tests/test_database_and_books.py` (4 passed): DB init, SQLite PRAGMA integrity & FK check, create book/copies, duplicate accession rejected (case-insensitive), archive preserves history, KPI reconciliation.
- `tests/test_circulation_and_rules.py` (6 passed): Idempotent issue & return, concurrent two-thread double-issue race rejected, borrowing limit enforced, return-before-issue rejected, exact overdue calculation, FIFO reservation handoff & duplicate reservation prevention.
- `tests/test_security_and_isolation.py` (3 passed): Backend RBAC enforcement (Student blocked from librarian endpoints & other users), complete two-visitor SQLite DB isolation, secretless startup.
- `tests/test_ml_recommender.py` (3 passed): TF-IDF fitted on CSV (180 titles, 5,000 terms), NLP relevance & explanations, cold-start form + availability filter, zero-leakage chronological evaluation beats random baseline.
- `tests/test_app_smoke.py` (2 passed): Streamlit AppTest renders Welcome screen & navigates every sidebar page as Demo Librarian with zero uncaught exceptions.

## 3. Responsive Viewport Overflow Check (Chrome CDP Headless)
- `1440×900`: `scrollWidth=1440`, `innerWidth=1440`, `overflow=False`
- `1280×800`: `scrollWidth=1280`, `innerWidth=1280`, `overflow=False`
- `768×1024`: `scrollWidth=768`, `innerWidth=768`, `overflow=False`
- `390×844`: `scrollWidth=390`, `innerWidth=390`, `overflow=False`

## 4. Performance Benchmarks (Local Single-Core)
- `search_books()` optimized from `31.1ms` → **`13.5ms`** (`2.3×` faster via SQL `GROUP BY` instead of hydrating 521 ORM objects).
- Reports AI Examples tab switched from re-fitting TF-IDF on every render (`~60ms`) to reusing cached `load_fitted_recommender()`.
- Blocking Google Fonts CDN `@import` removed for instant first paint.
- Dashboard uses mtime-keyed `@st.cache_data` bundle for near-instant reruns with zero stale reads after writes.

## 5. Live Cloud Verification
- **URL:** https://bookwise-ai-library-management-h343ueyrhcjsbvmnep8cmh.streamlit.app/
- Welcome screen loads without credentials; clicking **Enter as Demo Librarian** loads Dashboard KPIs (`180` titles, `521` copies, `469` available, `77` active members, `48` issued, `12` overdue) with zero exceptions.

## 6. Secret Scan
- Pattern scan across `app.py`, `src/`, `scripts/`, `tests/`, `docs/`: **CLEAN (0 secrets found)**.
