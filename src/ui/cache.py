"""Lightweight mtime-keyed Streamlit cache helpers for fast, always-fresh reads.

Every cache entry is keyed by (db_path, st_mtime_ns, st_size), so:
- Repeated reruns on the same DB state execute in ~1 ms.
- Any write to the visitor's isolated SQLite DB changes mtime/size and
  immediately bypasses stale cache entries with zero cross-visitor leakage.
"""

from __future__ import annotations

import os
from pathlib import Path

import pandas as pd
import streamlit as st
from sqlalchemy import Engine

from src.database import get_cached_engine
from src.services.analytics import (
    get_dashboard_kpis,
    get_monthly_borrowing_df,
    get_most_borrowed_books_df,
    get_overdue_report_df,
    get_popular_categories_df,
    get_recent_transactions,
    get_upcoming_due_dates,
)


def _db_signature(engine: Engine) -> tuple[str, int, int] | None:
    raw = engine.url.database
    if not raw or raw == ":memory:":
        return None
    p = Path(raw).resolve()
    try:
        st_info = os.stat(p)
        return (str(p), int(st_info.st_mtime_ns), int(st_info.st_size))
    except OSError:
        return None


@st.cache_data(ttl=120, show_spinner=False, max_entries=64)
def _cached_dashboard_bundle(
    db_path: str, mtime_ns: int, file_size: int
) -> tuple[
    dict[str, int],
    pd.DataFrame,
    pd.DataFrame,
    pd.DataFrame,
    pd.DataFrame,
    list[dict[str, object]],
    list[dict[str, object]],
]:
    _ = (mtime_ns, file_size)
    eng = get_cached_engine(db_path)
    return (
        get_dashboard_kpis(eng),
        get_monthly_borrowing_df(eng),
        get_popular_categories_df(eng),
        get_most_borrowed_books_df(eng, limit=8),
        get_overdue_report_df(eng),
        get_recent_transactions(eng, limit=8),
        get_upcoming_due_dates(eng, days_ahead=7),
    )


def load_dashboard_bundle(engine: Engine):
    sig = _db_signature(engine)
    if sig is None:
        return (
            get_dashboard_kpis(engine),
            get_monthly_borrowing_df(engine),
            get_popular_categories_df(engine),
            get_most_borrowed_books_df(engine, limit=8),
            get_overdue_report_df(engine),
            get_recent_transactions(engine, limit=8),
            get_upcoming_due_dates(engine, days_ahead=7),
        )
    return _cached_dashboard_bundle(sig[0], sig[1], sig[2])
