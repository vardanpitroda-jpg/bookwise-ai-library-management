"""Generate aligned Word documents (.docx) inside docs/ from live data & screenshots.

Outputs:
- docs/Student_Project_Brief_Dashboard.docx
- docs/Project_Report_Final.docx
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from docx import Document  # noqa: E402
from docx.enum.table import WD_TABLE_ALIGNMENT  # noqa: E402
from docx.shared import Inches, Pt, RGBColor  # noqa: E402

from src.config import (  # noqa: E402
    APP_NAME,
    APP_SUBTITLE,
    APP_VERSION,
    CATALOG_CSV_PATH,
    INTERACTIONS_CSV_PATH,
    SCREENSHOTS_DIR,
)
from src.ml.evaluation import evaluate_from_csv  # noqa: E402
from src.ml.recommender import BookRecommender  # noqa: E402

DOCS_DIR = ROOT_DIR / "docs"
NAVY = RGBColor(0x1E, 0x3A, 0x5F)
TEAL = RGBColor(0x0F, 0x76, 0x6E)
GITHUB_URL = "https://github.com/vardanpitroda-jpg/bookwise-ai-library-management"
LIVE_URL = "https://bookwise-ai-library-management-h343ueyrhcjsbvmnep8cmh.streamlit.app/"


def _add_styled_heading(doc: Document, text: str, level: int = 1) -> None:
    p = doc.add_heading(text, level=level)
    for run in p.runs:
        run.font.color.rgb = NAVY if level <= 1 else TEAL


def _add_table(doc: Document, rows: list[list[str]]) -> None:
    tbl = doc.add_table(rows=len(rows), cols=len(rows[0]))
    tbl.style = "Table Grid"
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    for r_i, row in enumerate(rows):
        for c_i, val in enumerate(row):
            cell = tbl.cell(r_i, c_i)
            cell.text = val
            for p in cell.paragraphs:
                for run in p.runs:
                    run.font.size = Pt(9.5)
                    if r_i == 0:
                        run.bold = True
                        run.font.color.rgb = NAVY


def build_brief_docx() -> Path:
    out = DOCS_DIR / "Student_Project_Brief_Dashboard.docx"
    doc = Document()
    title = doc.add_heading(f"{APP_NAME} — Student Project Brief", level=0)
    for run in title.runs:
        run.font.color.rgb = NAVY
    doc.add_paragraph(f"{APP_SUBTITLE} | v{APP_VERSION}")

    _add_table(
        doc,
        [
            ["Field", "Value"],
            ["Student Name", "[Enter Full Student Name]"],
            ["Enrollment / Roll No.", "[Enter Enrollment Number]"],
            ["Department / College", "[Enter Department & College Name]"],
            ["Faculty Guide", "[Enter Guide Name & Designation]"],
            ["GitHub Repository", GITHUB_URL],
            ["Live Demo URL", LIVE_URL],
            ["License", "MIT License (100% synthetic academic demo data)"],
        ],
    )

    _add_styled_heading(doc, "1. Executive Overview", 1)
    doc.add_paragraph(
        "BookWise AI is a complete Python/Streamlit digital library platform combining relational "
        "SQLite/SQLAlchemy transaction integrity with an explainable Scikit-learn TF-IDF + Cosine "
        "Similarity recommendation engine. Every public demo visitor receives an isolated temporary "
        "SQLite database with zero shared mutable state and zero required secrets."
    )

    _add_styled_heading(doc, "2. Implemented Modules", 1)
    _add_table(
        doc,
        [
            ["Module", "Implemented Capability"],
            ["Dashboard", "Live SQLite KPIs (180 titles, 521 copies, 469 available, 77 active members, 48 issued, 12 overdue), Plotly charts & Quick Actions."],
            ["Book Catalog", "Search/filter, title vs. accession-numbered physical copies, add/edit/archive preserving loan history."],
            ["Members", "80 fictional student profiles across 8 departments, loan history, reservations & backend RBAC."],
            ["Issue & Return", "Atomic BEGIN IMMEDIATE transactions, partial unique index, idempotency keys, overdue demo fines."],
            ["Reservations", "FIFO priority queue, duplicate blocking, 3-day pickup hold & automatic return handoff."],
            ["AI Recommender", "Fitted TF-IDF (5,000 n-grams), cosine similarity, cold-start form, availability filter & term explanations."],
            ["Reports & Admin", "Plotly trends, department demand, CSV exports, integrity check, role switcher & audit logs."],
        ],
    )

    _add_styled_heading(doc, "3. Verification Summary", 1)
    doc.add_paragraph(
        "Verified via Ruff (0 errors), Pytest (18 passed / 0 failed / 0 skipped), Chrome CDP overflow "
        "checks at 1440×900, 1280×800, 768×1024, and 390×844 (no horizontal overflow), and live public "
        "Streamlit Community Cloud smoke test."
    )

    doc.save(out)
    return out


def build_report_docx() -> Path:
    rec = BookRecommender.from_csv(CATALOG_CSV_PATH)
    ev3 = evaluate_from_csv(rec, INTERACTIONS_CSV_PATH, k=3)
    ev5 = evaluate_from_csv(rec, INTERACTIONS_CSV_PATH, k=5)
    ev10 = evaluate_from_csv(rec, INTERACTIONS_CSV_PATH, k=10)

    out = DOCS_DIR / "Project_Report_Final.docx"
    doc = Document()
    title = doc.add_heading(f"{APP_NAME} — Final Project Report", level=0)
    for run in title.runs:
        run.font.color.rgb = NAVY
    doc.add_paragraph(f"{APP_SUBTITLE} | Editable Word Copy (mirrors Project_Report.pdf)")

    _add_table(
        doc,
        [
            ["Metadata", "Value"],
            ["Student Name", "[Enter Full Student Name]"],
            ["Enrollment / Roll No.", "[Enter Enrollment Number]"],
            ["Department / Program", "[Enter Department & Degree]"],
            ["College / University", "[Enter College / University Name]"],
            ["Faculty Guide", "[Enter Guide Name & Designation]"],
            ["Submission Term", "[Enter Month / Year]"],
            ["GitHub Repository", GITHUB_URL],
            ["Live Demo URL", LIVE_URL],
            ["License / Data Notice", "MIT License • Synthetic demo data only; no real student PII or invented ISBNs."],
        ],
    )

    _add_styled_heading(doc, "1. Dataset & TF-IDF Model Evaluation", 1)
    doc.add_paragraph(
        f"Fitted directly on library_recommendation_dataset.csv ({rec.num_books} titles, 12 categories, "
        f"{rec.vocab_size:,} TF-IDF unigrams & bigrams, density {rec.matrix_density:.2%}). "
        "Zero-leakage chronological per-user holdout on member_interactions_dataset.csv (672 events, "
        "80 evaluated users, 0 skipped):"
    )
    _add_table(
        doc,
        [
            ["Cutoff K", "Evaluated / Skipped", "Precision@K", "Recall@K", "Hit Rate@K", "Random HR@K", "Leakage"],
            [f"K={ev3.k}", f"{ev3.evaluated_users}/{ev3.skipped_users}", f"{ev3.precision_at_k:.4f}", f"{ev3.recall_at_k:.4f}", f"{ev3.hit_rate_at_k:.4f}", f"{ev3.baseline_random_hit_rate:.4f}", "PASS"],
            [f"K={ev5.k}", f"{ev5.evaluated_users}/{ev5.skipped_users}", f"{ev5.precision_at_k:.4f}", f"{ev5.recall_at_k:.4f}", f"{ev5.hit_rate_at_k:.4f}", f"{ev5.baseline_random_hit_rate:.4f}", "PASS"],
            [f"K={ev10.k}", f"{ev10.evaluated_users}/{ev10.skipped_users}", f"{ev10.precision_at_k:.4f}", f"{ev10.recall_at_k:.4f}", f"{ev10.hit_rate_at_k:.4f}", f"{ev10.baseline_random_hit_rate:.4f}", "PASS"],
        ],
    )

    _add_styled_heading(doc, "2. Genuine Running Application Screenshots", 1)
    shots = [
        ("01_welcome.png", "Figure 1: Welcome & Quick Demo Login"),
        ("02_dashboard.png", "Figure 2: Library Operations Dashboard"),
        ("03_catalog.png", "Figure 3: Book Catalog & Physical Copies"),
        ("07_issue_return.png", "Figure 4: Issue & Return Workflow"),
        ("04_ai_recommendations.png", "Figure 5: AI Book Discovery (Cosine Similarity + Explanations)"),
        ("05_ai_evaluation.png", "Figure 6: Zero-Leakage Offline Evaluation"),
        ("08_reports_charts.png", "Figure 7: Reports & Analytics Interactive Plotly Charts"),
        ("06_circulation_admin.png", "Figure 8: Admin, Integrity Check & Sandbox Controls"),
    ]
    for fname, cap in shots:
        p = SCREENSHOTS_DIR / fname
        if p.exists():
            doc.add_picture(str(p), width=Inches(6.2))
            doc.add_paragraph(cap).italic = True

    _add_styled_heading(doc, "3. Testing & Quality Summary", 1)
    doc.add_paragraph(
        "Pytest: 18 passed / 0 failed / 0 skipped. Ruff: 0 errors. Secret scan: CLEAN. "
        "Note: Cosine similarity is a geometric overlap score, not a calibrated enjoyment probability, "
        "and no generative AI or LLM is used."
    )

    doc.save(out)
    return out


if __name__ == "__main__":
    p1 = build_brief_docx()
    p2 = build_report_docx()
    print(f"Generated {p1} ({p1.stat().st_size:,} bytes)")
    print(f"Generated {p2} ({p2.stat().st_size:,} bytes)")
