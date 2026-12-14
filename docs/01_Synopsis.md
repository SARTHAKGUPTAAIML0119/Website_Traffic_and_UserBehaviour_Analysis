# Project Synopsis: Website Traffic and User Behaviour Analysis

**Project No.:** 28  
**Domain:** Operations, IT and Supply Chain  
**Technology Stack:** Python (pandas, NumPy, Matplotlib, pytest), SQLite / Oracle SQL, Microsoft Power BI  

---

## 1. Problem Statement
E-commerce and SaaS operations teams generate high-volume clickstream logs across multiple regions, devices, and timezones, but raw event logs cannot directly measure user engagement, funnel drop-off, or marketing ROI. Without reliable sessionisation, bot filtering, and timezone normalization, automated traffic inflates visit counts, single-page bounces distort engagement metrics, and channel attribution breaks across regional boundaries. This project builds an end-to-end data analytics pipeline that cleans and sessionises raw web clickstream events in Python, models them into a star-schema warehouse in SQLite and Oracle SQL, and delivers an executive Power BI dashboard tracking sessions, bounce rates, conversion funnels, top pages, and traffic sources.

## 2. Objectives
1. **Data Engineering & Quality:** Ingest raw clickstream, user, and page datasets; normalize mixed timezone timestamps to UTC; deduplicate records; standardize categorical labels; and flag bot traffic with a full audit log (`data_quality_log.csv`).
2. **Sessionisation & Funnel Logic:** Group chronological user events into sessions using a 30-minute inactivity timeout rule, identify single-page bounce sessions, and compute step-by-step funnel progression (`Visit -> Product View -> Add to Cart -> Checkout -> Purchase`).
3. **Relational Data Warehousing (SQLite & Oracle SQL):** Design a star schema (`dim_date`, `dim_users`, `dim_pages`, `dim_traffic_source`, `fact_sessions`, `fact_events`) with primary keys, foreign keys, and `CHECK` constraints, and implement analytical SQL queries using `JOIN`, `GROUP BY`, `CASE`, and window functions (`LAG`).
4. **KPI Analytics & Visualization:** Compute core web analytics KPIs in Python (`reports/kpis.json`), produce diagnostic PNG charts, and provide a 3-page Power BI dashboard design with DAX measures, slicers, and drill-through capabilities.
5. **Verification & Testing:** Reconcile Python and SQL totals automatically via `tests/test_pipeline.py` and verify sessionisation counts manually on sample user event sequences, including bot traffic, single-page sessions, and timezone-crossing events.

## 3. Scope & Deliverables
- **Documentation:** Synopsis, Software Requirements Specification (`docs/02_SRS.md`), Data Dictionary (`docs/Data_Dictionary.xlsx`), ER / Star Schema documentation, Power BI Build Guide, Excel Route Guide, Viva Prep, and Final Project Report (`docs/03_Report.md`).
- **Source Code:** Synthetic data generator (`src/01_generate_data.py`), cleaning and sessionisation pipeline (`src/02_clean_data.py`), SQL loader and query runner (`src/03_load_sql.py`), KPI & chart generator (`src/04_analysis_charts.py`), and automated validation suite (`tests/test_pipeline.py`).
- **Outputs:** Cleaned CSVs (`data/clean/`), SQL query outputs (`reports/sql_results/`), KPI JSON (`reports/kpis.json`), 4 analytical PNG charts (`reports/charts/`), and automated test results (`reports/test_results.csv`).
