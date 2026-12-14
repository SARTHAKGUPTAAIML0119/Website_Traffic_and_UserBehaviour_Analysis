# Project 28: Website Traffic and User Behaviour Analysis

## 1. Problem Statement
Raw clickstream logs across multiple regions and devices suffer from bot inflation, inconsistent local timezone offsets, missing channel tags, and ungrouped event streams. This project implements an end-to-end analytics pipeline in **Python**, **SQLite / Oracle SQL**, and **Power BI** to normalize timestamps to UTC, reconstruct 30-minute user sessions, isolate bot traffic, analyze conversion funnel drop-offs, and reconcile every metric across tools.

---

## 2. Key Results (Verified Outputs)
| Metric | Value |
| :--- | ---: |
| **Total Raw Events Ingested** | `17,779` |
| **Clean Events Loaded (`fact_events`)** | `17,659` (plus `40` quarantined, `80` duplicates removed) |
| **Total Sessions (`fact_sessions`)** | `5,539` |
| **Human Sessions (`is_bot = 0`)** | `5,174` (`93.41%` of sessions) |
| **Flagged Bot Sessions (`is_bot = 1`)** | `365` (`6.59%` of sessions, `37.87%` of clickstream events) |
| **Human Bounce Rate** | `49.07%` (`2,539` single-page non-converting sessions) |
| **Human Conversions (`purchase`)** | `463` (`8.95%` conversion rate) |
| **Total Human Revenue (USD)** | `$51,877.00` (Average Order Value: `$112.05`) |
| **Avg Human Session Duration / Pages** | `124.3 sec` / `2.12 pages/session` |
| **Top Revenue Channel** | `Organic Search` (`$15,808.00`, `1,482` sessions) |
| **Highest Converting Channel** | `Email` (`17.63%` CVR, `33.17%` bounce rate) |
| **Automated Pipeline Tests** | `9 / 9 PASSED` (`reports/test_results.csv`) |

---

## 3. Folder Structure
```text
website-traffic-analysis/
├── data/
│   ├── raw/                        # Synthetic raw CSVs (seed=42)
│   │   ├── raw_users.csv
│   │   ├── raw_pages.csv
│   │   └── raw_events.csv
│   ├── clean/                      # Star-schema CSVs + quarantine + audit log
│   │   ├── dim_date.csv
│   │   ├── dim_users.csv
│   │   ├── dim_pages.csv
│   │   ├── dim_traffic_source.csv
│   │   ├── fact_sessions.csv
│   │   ├── fact_events.csv
│   │   ├── quarantined_events.csv
│   │   └── data_quality_log.csv
│   └── web_analytics.db            # Built SQLite warehouse
├── docs/
│   ├── 01_Synopsis.md
│   ├── 02_SRS.md
│   ├── 03_Report.md
│   ├── Data_Dictionary.xlsx
│   ├── ER_Diagram_Guide.md
│   ├── PowerBI_Guide.md
│   ├── Excel_Route_Guide.md
│   ├── Viva_Prep.md
│   └── Final_Review_Checklist.md
├── sql/
│   ├── schema.sql                  # SQLite star-schema DDL
│   ├── schema_oracle.sql           # Oracle SQL DDL equivalents
│   ├── views.sql                   # SQLite analytical views
│   ├── views_oracle.sql            # Oracle analytical views
│   ├── queries.sql                 # 7 business queries (SQLite)
│   └── queries_oracle.sql          # 7 business queries (Oracle)
├── src/
│   ├── 00_build_data_dictionary.py
│   ├── 01_generate_data.py
│   ├── 02_clean_data.py
│   ├── 03_load_sql.py
│   ├── 04_analysis_charts.py
│   └── 05_build_excel_dashboard.py
├── tests/
│   └── test_pipeline.py
├── reports/
│   ├── kpis.json
│   ├── data_quality_log.csv
│   ├── manual_session_verification.csv
│   ├── test_results.csv
│   ├── Website_Traffic_Dashboard.xlsx
│   ├── charts/
│   │   ├── 01_monthly_trend.png
│   │   ├── 02_by_region.png
│   │   ├── 03_by_category.png
│   │   └── 04_problem_area.png
│   └── sql_results/                # CSV exports for Q1-Q7
├── app.py                          # Interactive Streamlit Dashboard (P11)
└── README.md
```

---

## 4. How to Run in 5 Steps (+ Interactive Dashboard)
1. **Generate raw clickstream data (seed = 42):**
   ```bash
   python src/01_generate_data.py
   ```
2. **Clean data, normalize timezones to UTC, and run 30-min sessionisation:**
   ```bash
   python src/02_clean_data.py
   ```
3. **Create SQLite star schema, load clean tables, and execute Q1–Q7:**
   ```bash
   python src/03_load_sql.py
   ```
4. **Compute KPI JSON, generate 4 PNG analytical charts, and build the Excel dashboard:**
   ```bash
   python src/04_analysis_charts.py
   python src/05_build_excel_dashboard.py
   ```
5. **Run automated reconciliation & integrity tests, then launch the Streamlit dashboard:**
   ```bash
   python tests/test_pipeline.py
   streamlit run app.py
   ```

---

## 5. Data Source & Alternatives
- **Primary Dataset:** Deterministic synthetic web clickstream dataset generated via `src/01_generate_data.py` (`SEED = 42`) modeling 1,200 users, 12 site pages, and 17,779 raw events across 2025 with injected duplicates, missing/invalid values, bot bursts, single-page sessions, and mixed timezone offsets (`-05:00`, `+00:00`, `+01:00`, `+05:30`, `+10:00`).
- **Comparable Public Datasets (for optional benchmarking):**
  1. *Google Analytics Sample (BigQuery / Kaggle GA Store)* — CC0 / Google Public Dataset ([Kaggle link](https://www.kaggle.com/c/ga-customer-revenue-prediction))
  2. *E-Commerce Behavior Data from Multi-Category Store (REES46)* — CC0 Public Domain ([Kaggle link](https://www.kaggle.com/datasets/mkechinov/ecommerce-behavior-data-from-multi-category-store))
  3. *Online Shoppers Purchasing Intention Dataset (UCI ML Repo)* — CC BY 4.0 ([UCI link](https://archive.ics.uci.edu/dataset/468/online+shoppers+purchasing+intention+dataset))

---

## 6. Key Assumptions
1. **30-Minute Session Timeout:** Consecutive UTC events by the same `user_id` within `<= 1,800` seconds belong to the same session; gaps `> 1,800` seconds start a new session.
2. **Bot Isolation:** Events matching crawler/headless `user_agent` strings or bursts `> 30` hits in `<= 60` seconds are retained with `is_bot = 1` for operational monitoring and excluded (`is_bot = 0`) from marketing KPIs.
3. **Bounce Definition:** Single-page sessions (`page_views_count = 1`) with `converted_flag = 0`.
4. **Session Duration:** Elapsed UTC span `(session_end_utc - session_start_utc)`; single-event sessions have `0` seconds elapsed.

---

## 7. AI Usage & Demo Link
- **AI Assistance Disclosure:** AI assistance was used to structure documentation (`SRS`, `Data_Dictionary.xlsx`, `PowerBI_Guide.md`, `03_Report.md`), scaffold modular Python/SQL scripts, and author automated reconciliation tests; all outputs were executed and verified against SQLite and `test_pipeline.py`.
- **Demo Video Link:** `<Insert YouTube / Google Drive demo walkthrough URL after recording Power BI & pipeline demo>`
