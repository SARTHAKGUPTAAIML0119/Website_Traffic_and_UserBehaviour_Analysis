# Final Review & Strict Evaluator Checklist (P20)
## Project 28: Website Traffic and User Behaviour Analysis

| Deliverable / Requirement | Status | Verified Artifact(s) | Notes / Action Needed Before Final Submission |
| :--- | :---: | :--- | :--- |
| **1. Problem statement & KPI definitions** | **DONE** | `docs/01_Synopsis.md`, `docs/02_SRS.md` | FR1–FR10, NFR1–NFR6, and KPI definitions complete. |
| **2. Data dictionary** | **DONE** | `docs/Data_Dictionary.xlsx` | 71 documented columns across raw and star-schema tables. |
| **3. ER / star-schema diagram** | **DONE** | `docs/er_diagram.png`, `docs/ER_Diagram_Guide.md` | Visual star-schema diagram PNG generated and verified alongside Mermaid & draw.io spec. |
| **4. Python cleaning & sessionisation scripts** | **DONE** | `src/01_generate_data.py`, `src/02_clean_data.py`, `src/04_analysis_charts.py` | Deterministic (`SEED=42`), UTC normalized, 30-min sessionisation, 4 PNG charts. |
| **5. SQLite & Oracle SQL scripts (DDL, load, queries, views)** | **DONE** | `sql/schema.sql`, `sql/schema_oracle.sql`, `sql/views.sql`, `sql/views_oracle.sql`, `sql/queries.sql`, `sql/queries_oracle.sql`, `src/03_load_sql.py` | SQLite executed and exported; Oracle dialect equivalents verified and documented. |
| **6. Data-quality & manual verification logs** | **DONE** | `reports/data_quality_log.csv`, `data/clean/quarantined_events.csv`, `reports/manual_session_verification.csv` | Zero silent drops (`17,779 = 17,659 + 40 + 80`); manual fixture verified. |
| **7. Automated pipeline tests** | **DONE** | `tests/test_pipeline.py`, `reports/test_results.csv` | `9 / 9 PASSED` (keys, nulls, ranges, Python=SQL, FK integrity, bot/bounce/TZ). |
| **8. Interactive Dashboard (Streamlit & Excel)** | **DONE** | `app.py`, `reports/Website_Traffic_Dashboard.xlsx` | Interactive Streamlit dashboard (`streamlit run app.py`) + Excel Dashboard workbook with live formulas & charts verified. |
| **9. Insights summary & Final Report** | **DONE** | `docs/03_Report.md`, `reports/kpis.json`, `reports/charts/*.png` | All 11 report headings populated strictly from verified pipeline numbers. |
| **10. README, GitHub repo & Demo video** | **READY** | `README.md` | Repository pushed to GitHub (`main`). Record 2–3 min walkthrough and replace demo link placeholder in `README.md`. |
