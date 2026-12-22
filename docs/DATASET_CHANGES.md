# Dataset Alignment & Change Log

This document records the alignment between the pre-development `BOOKWISE_AI_Submission_Kit` starter dataset and the **actual deployed dataset** used by `BOOKWISE AI`.

## Summary Comparison

| Property | Pre-Development Starter Kit | Final Deployed App & Workbook |
| --- | --- | --- |
| Catalog file | Starter 200-row template | `library_recommendation_dataset.csv` |
| Book titles | 200 (repetitive template phrasing) | **180** (15 uniquely crafted titles × 12 categories with rich domain descriptions & keywords) |
| Physical copies | Planned copy counts (`total_copies`) | **521** unique accession-numbered copies (`BW-XX-NNN-CN`) reconciled in SQLite |
| Categories | 12 academic categories | **12** academic & general categories |
| Interaction file | Starter 900-row template | `member_interactions_dataset.csv` (672 chronological events) |
| Fictional members | 100 member IDs | **80** fictional members across 8 departments (77 active, 3 inactive) |
| Reference workbook | Starter XLSX | **`BOOKWISE_AI_Reference_Dataset.xlsx`** regenerated directly from the final deployed CSVs & live copy counts |
| ISBNs | Intentionally omitted | Intentionally omitted (no invented real ISBNs) |
| Student PII | None (synthetic only) | None (100% synthetic/fictional) |

## Why the Final Catalog Replaced the Starter Template
1. **Higher-quality TF-IDF signals:** The starter template repeated nearly identical boilerplate descriptions across titles (`"A fictional academic learning resource covering ... practical examples, core terminology..."`). Our final 180-title catalog provides distinct, realistic descriptions and targeted domain keywords for every book, producing far more meaningful cosine-similarity rankings and explainable shared TF-IDF n-grams.
2. **Strict single source of truth:** Both the SQLite database seeder (`src/seed_data.py`) and the TF-IDF recommender (`src/ml/recommender.py`) read the **exact same** `library_recommendation_dataset.csv` at runtime.
3. **Workbook synchronization:** `BOOKWISE_AI_Reference_Dataset.xlsx` is generated programmatically by `scripts/generate_reference_workbook.py` from the deployed CSVs and deterministic SQLite copy counts — so CSV, XLSX, SQLite DB, and ML training input are 100% synchronized.
4. **Independent evaluation data:** `member_interactions_dataset.csv` (672 events) is generated from student department affinities — never from TF-IDF output — and evaluated with a strict chronological per-user holdout (zero leakage). It demonstrates topical alignment on synthetic data and does **not** claim real-world student satisfaction accuracy.
