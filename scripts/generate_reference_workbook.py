"""Generate BOOKWISE_AI_Reference_Dataset.xlsx from the FINAL deployed CSVs.

Produces the 4-sheet academic reference workbook matching the Submission Kit
layout — 100% synchronized with the live SQLite seed & TF-IDF training input:
    1. START HERE
    2. Book Catalog
    3. Synthetic Interactions
    4. Category Summary (with live Excel formulas + native bar chart)
"""

from __future__ import annotations

import csv
import sys
from datetime import date
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from openpyxl import Workbook  # noqa: E402
from openpyxl.chart import BarChart, Reference  # noqa: E402
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side  # noqa: E402
from openpyxl.utils import get_column_letter  # noqa: E402

from src.config import CATALOG_CSV_PATH, INTERACTIONS_CSV_PATH  # noqa: E402
from src.database import create_sqlite_engine, init_schema, session_scope  # noqa: E402
from src.models import Book, BookCopy, Category  # noqa: E402
from src.seed_data import seed_database  # noqa: E402

OUTPUT_XLSX = ROOT_DIR / "BOOKWISE_AI_Reference_Dataset.xlsx"

NAVY_FILL = PatternFill("solid", fgColor="193953")
SOFT_FILL = PatternFill("solid", fgColor="F1F6F6")
ALT_FILL = PatternFill("solid", fgColor="F5F8FA")
HDR_FONT = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
BODY_FONT = Font(name="Calibri", size=10, color="1E293B")
BOLD_FONT = Font(name="Calibri", size=10, bold=True, color="193953")
THIN_BORDER = Border(
    left=Side(style="thin", color="CBD5E1"),
    right=Side(style="thin", color="CBD5E1"),
    top=Side(style="thin", color="CBD5E1"),
    bottom=Side(style="thin", color="CBD5E1"),
)


def _get_live_copy_counts() -> dict[str, int]:
    tmp_db = ROOT_DIR / "docs" / "_xlsx_temp.db"
    tmp_db.parent.mkdir(parents=True, exist_ok=True)
    tmp_db.unlink(missing_ok=True)
    eng = create_sqlite_engine(tmp_db)
    init_schema(eng)
    counts: dict[str, int] = {}
    with session_scope(eng) as session:
        seed_database(session, session_id="xlsx-sync")
        books = session.query(Book).all()
        for b in books:
            c_cnt = session.query(BookCopy).filter(BookCopy.book_id == b.id).count()
            counts[b.book_code] = c_cnt
    eng.dispose()
    tmp_db.unlink(missing_ok=True)
    return counts


def build_workbook() -> Path:
    with CATALOG_CSV_PATH.open("r", encoding="utf-8", newline="") as f:
        catalog_rows = list(csv.DictReader(f))
    with INTERACTIONS_CSV_PATH.open("r", encoding="utf-8", newline="") as f:
        inter_rows = list(csv.DictReader(f))

    copy_counts = _get_live_copy_counts()
    categories = sorted({r["category"] for r in catalog_rows})
    unique_members = len({r["member_code"] for r in inter_rows})
    total_copies = sum(copy_counts.get(r["book_code"], 0) for r in catalog_rows)

    wb = Workbook()

    # ── Sheet 1: START HERE ─────────────────────────────────────────────────
    ws1 = wb.active
    ws1.title = "START HERE"
    intro_rows = [
        ("BOOKWISE AI", "FINAL DEPLOYED ACADEMIC REFERENCE DATASET"),
        ("Purpose", "Synthetic book metadata used directly by the TF-IDF ML recommender and SQLite demo database."),
        ("Origin", "Generated deterministically from fixed seed (2026). ALL names, publishers, and interactions are fictional."),
        ("Model input", "library_recommendation_dataset.csv (book_code, title, author, category, description, keywords)."),
        ("Evaluation data", "member_interactions_dataset.csv — chronological per-user holdout (no real-user accuracy claims)."),
        ("Catalog size", len(catalog_rows)),
        ("Total physical copies", total_copies),
        ("Interactions", len(inter_rows)),
        ("Member IDs", unique_members),
        ("ISBN", "Intentionally omitted; do not invent real ISBNs."),
        ("Alignment note", "Matches deployed app exactly. See docs/DATASET_CHANGES.md for changes vs. starter template."),
        ("GitHub Repository", "https://github.com/vardanpitroda-jpg/bookwise-ai-library-management"),
        ("Live Demo URL", "https://bookwise-ai-library-management-h343ueyrhcjsbvmnep8cmh.streamlit.app/"),
        ("Generated Date", date.today().isoformat()),
    ]
    for r_idx, (k, v) in enumerate(intro_rows, start=1):
        c1 = ws1.cell(row=r_idx, column=1, value=k)
        c2 = ws1.cell(row=r_idx, column=2, value=v)
        c1.border = THIN_BORDER
        c2.border = THIN_BORDER
        if r_idx == 1:
            c1.fill = NAVY_FILL
            c2.fill = NAVY_FILL
            c1.font = HDR_FONT
            c2.font = HDR_FONT
        else:
            c1.font = BOLD_FONT
            c2.font = BODY_FONT
            if r_idx % 2 == 0:
                c1.fill = SOFT_FILL
                c2.fill = SOFT_FILL
        c2.alignment = Alignment(wrap_text=True, vertical="center")
    ws1.column_dimensions["A"].width = 24
    ws1.column_dimensions["B"].width = 86

    # ── Sheet 2: Book Catalog ───────────────────────────────────────────────
    ws2 = wb.create_sheet("Book Catalog")
    cat_headers = [
        "book_code", "title", "author", "category", "description", "keywords",
        "language", "publication_year", "publisher", "shelf_location", "total_copies", "data_origin",
    ]
    for col_i, h in enumerate(cat_headers, start=1):
        cell = ws2.cell(row=1, column=col_i, value=h)
        cell.fill = NAVY_FILL
        cell.font = HDR_FONT
        cell.border = THIN_BORDER
        cell.alignment = Alignment(horizontal="center", vertical="center")

    for r_i, row in enumerate(catalog_rows, start=2):
        vals = [
            row["book_code"], row["title"], row["author"], row["category"],
            row["description"], row["keywords"], row["language"],
            int(row["publication_year"]), row["publisher"], row["shelf_location"],
            int(copy_counts.get(row["book_code"], 0)), "SYNTHETIC_DEMO",
        ]
        for c_i, val in enumerate(vals, start=1):
            cell = ws2.cell(row=r_i, column=c_i, value=val)
            cell.font = BODY_FONT
            cell.border = THIN_BORDER
            if r_i % 2 == 0:
                cell.fill = ALT_FILL
    ws2.freeze_panes = "C2"
    ws2.auto_filter.ref = f"A1:L{len(catalog_rows) + 1}"
    widths_2 = [13, 44, 24, 28, 56, 40, 11, 14, 26, 26, 13, 16]
    for idx, w in enumerate(widths_2, start=1):
        ws2.column_dimensions[get_column_letter(idx)].width = w

    # ── Sheet 3: Synthetic Interactions ─────────────────────────────────────
    ws3 = wb.create_sheet("Synthetic Interactions")
    int_headers = [
        "interaction_id", "member_code", "member_department", "book_code",
        "book_category", "interaction_type", "rating", "interaction_date", "data_origin",
    ]
    for col_i, h in enumerate(int_headers, start=1):
        cell = ws3.cell(row=1, column=col_i, value=h)
        cell.fill = NAVY_FILL
        cell.font = HDR_FONT
        cell.border = THIN_BORDER
        cell.alignment = Alignment(horizontal="center", vertical="center")

    for r_i, row in enumerate(inter_rows, start=2):
        vals = [
            f"INT-{r_i - 1:05d}", row["member_code"], row["member_department"],
            row["book_code"], row["book_category"], row["interaction_type"],
            int(row["rating"]) if row.get("rating") else "", row["interaction_date"], "SYNTHETIC_DEMO",
        ]
        for c_i, val in enumerate(vals, start=1):
            cell = ws3.cell(row=r_i, column=c_i, value=val)
            cell.font = BODY_FONT
            cell.border = THIN_BORDER
            if r_i % 2 == 0:
                cell.fill = ALT_FILL
    ws3.freeze_panes = "C2"
    ws3.auto_filter.ref = f"A1:I{len(inter_rows) + 1}"
    widths_3 = [13, 13, 22, 12, 28, 16, 9, 15, 16]
    for idx, w in enumerate(widths_3, start=1):
        ws3.column_dimensions[get_column_letter(idx)].width = w

    # ── Sheet 4: Category Summary (Live Formulas + Native Bar Chart) ────────
    ws4 = wb.create_sheet("Category Summary")
    for c_i, h in enumerate(["Category", "Titles", "Number of Copies"], start=1):
        cell = ws4.cell(row=1, column=c_i, value=h)
        cell.fill = NAVY_FILL
        cell.font = HDR_FONT
        cell.border = THIN_BORDER
        cell.alignment = Alignment(horizontal="center", vertical="center")

    last_cat_row = len(catalog_rows) + 1
    for idx, cat_name in enumerate(categories, start=2):
        ca = ws4.cell(row=idx, column=1, value=cat_name)
        cb = ws4.cell(row=idx, column=2, value=f"=COUNTIF('Book Catalog'!$D$2:$D${last_cat_row},A{idx})")
        cc = ws4.cell(row=idx, column=3, value=f"=SUMIF('Book Catalog'!$D$2:$D${last_cat_row},A{idx},'Book Catalog'!$K$2:$K${last_cat_row})")
        for c in (ca, cb, cc):
            c.font = BODY_FONT
            c.border = THIN_BORDER
            if idx % 2 == 0:
                c.fill = SOFT_FILL

    tot_row = len(categories) + 2
    t1 = ws4.cell(row=tot_row, column=1, value="TOTAL")
    t2 = ws4.cell(row=tot_row, column=2, value=f"=SUM(B2:B{tot_row - 1})")
    t3 = ws4.cell(row=tot_row, column=3, value=f"=SUM(C2:C{tot_row - 1})")
    for c in (t1, t2, t3):
        c.font = BOLD_FONT
        c.fill = SOFT_FILL
        c.border = THIN_BORDER

    ws4.freeze_panes = "A2"
    ws4.column_dimensions["A"].width = 32
    ws4.column_dimensions["B"].width = 12
    ws4.column_dimensions["C"].width = 18

    chart = BarChart()
    chart.type = "col"
    chart.title = "Physical Copies by Academic Category"
    chart.y_axis.title = "Copies"
    data_ref = Reference(ws4, min_col=3, min_row=1, max_row=tot_row - 1)
    cats_ref = Reference(ws4, min_col=1, min_row=2, max_row=tot_row - 1)
    chart.add_data(data_ref, titles_from_data=True)
    chart.set_categories(cats_ref)
    chart.legend = None
    chart.width = 20
    chart.height = 10
    ws4.add_chart(chart, "E2")

    # Unused Category import cleanup sanity check
    _ = Category

    wb.save(OUTPUT_XLSX)
    return OUTPUT_XLSX


if __name__ == "__main__":
    out = build_workbook()
    print(f"Generated {out} ({out.stat().st_size:,} bytes)")
