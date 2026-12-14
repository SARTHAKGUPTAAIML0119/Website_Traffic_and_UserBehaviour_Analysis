# Final Review & Strict Evaluator Checklist (P20)
## Project 28: Website Traffic and User Behaviour Analysis

| Deliverable / Requirement | Status | Verified Artifact(s) | Notes / Action Needed Before Final Submission |
| :--- | :---: | :--- | :--- |
| **1. Problem statement & KPI definitions** | **DONE** | `docs/01_Synopsis.md`, `docs/02_SRS.md` | FR1–FR10, NFR1–NFR6, and KPI definitions complete. |
| **2. Data dictionary** | **DONE** | `docs/Data_Dictionary.xlsx` | 71 documented columns across raw and star-schema tables. |
| **3. ER / star-schema diagram** | **PARTIAL** | `docs/ER_Diagram_Guide.md` | Mermaid ER diagram and draw.io instructions ready; export `docs/er_diagram.png` from draw.io if an image file is required. |
| **4. Python cleaning & sessionisation scripts** | **DONE** | `src/01_generate_data.py`, `src/02_clean_data.py`, `src/04_analysis_charts.py` | Deterministic (`SEED=42`), UTC normalized, 30-min sessionisation, 4 PNG charts. |
| **5. SQLite & Oracle SQL scripts (DDL, load, queries, views)** | **DONE** | `sql/schema.sql`, `sql/schema_oracle.sql`, `sql/views.sql`, `sql/views_oracle.sql`, `sql/queries.sql`, `sql/queries_oracle.sql`, `src/03_load_sql.py` | SQLite executed and exported; Oracle dialect equivalents verified and documented. |
| **6. Data-quality & manual verification logs** | **DONE** | `reports/data_quality_log.csv`, `data/clean/quarantined_events.csv`, `reports/manual_session_verification.csv` | Zero silent drops (`17,779 = 17,659 + 40 + 80`); manual fixture verified. |
| **7. Automated pipeline tests** | **DONE** | `tests/test_pipeline.py`, `reports/test_results.csv` | `9 / 9 PASSED` (keys, nulls, ranges, Python=SQL, FK integrity, bot/bounce/TZ). |
| **8. Interactive Dashboard (Streamlit / Excel / Power BI)** | **DONE (Alt)** | `app.py`, `reports/Website_Traffic_Dashboard.xlsx`, `docs/PowerBI_Guide.md` | Interactive Streamlit dashboard (`streamlit run app.py`) + Excel Dashboard workbook with live formulas & charts ready now; if your course strictly mandates `.pbix`, install free Power BI Desktop (`winget install Microsoft.PowerBI`) and follow `docs/PowerBI_Guide.md`. |
| **9. Insights summary & Final Report** | **DONE** | `docs/03_Report.md`, `reports/kpis.json`, `reports/charts/*.png` | All 11 report headings populated strictly from verified pipeline numbers. |
| **10. README, GitHub repo & Demo video** | **ACTION NEEDED** | `README.md` | `README.md` complete except `<Insert demo link>` placeholder. Push folder to GitHub, record 2–3 min demo walkthrough, and update demo link in `README.md`. |
