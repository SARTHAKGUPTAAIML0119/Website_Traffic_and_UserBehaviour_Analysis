# Software Requirements Specification (SRS)
## Project 28: Website Traffic and User Behaviour Analysis

---

## 1. Introduction

### 1.1 Purpose
This Software Requirements Specification (SRS) defines the functional, non-functional, data, and acceptance requirements for the **Website Traffic and User Behaviour Analysis** analytics pipeline. It serves as the authoritative reference for development, SQL warehousing, Power BI reporting, and automated verification.

### 1.2 Scope
The system ingests raw clickstream event logs, user metadata, and page metadata; repairs data quality defects without silent data loss; normalizes multi-timezone timestamps to UTC; performs 30-minute inactivity sessionisation; flags bot traffic; loads the resulting star schema into SQLite (with full Oracle SQL DDL and query equivalents); generates KPI reports and charts; and supports a 3-page interactive Power BI dashboard.

### 1.3 Definitions and Acronyms
- **Session:** A contiguous sequence of events by a single `user_id` where consecutive events occur within 30 minutes (1,800 seconds) of each other in UTC.
- **Bounce (Single-Page Session):** A session containing exactly one page view (`page_views_count = 1`) and zero conversion events.
- **Conversion Funnel:** Sequential stages from `Landing/Visit` (Step 1) -> `Product View` (Step 2) -> `Add to Cart` (Step 3) -> `Begin Checkout` (Step 4) -> `Purchase` (Step 5).
- **Bot Traffic:** Automated hits identified by known crawler/headless `user_agent` patterns or inhuman velocity (> 30 events within 60 seconds).

---

## 2. Overall Description

### 2.1 Target Users
| User Role | Primary Goal |
| :--- | :--- |
| **Digital Marketing Manager** | Evaluate traffic source performance, bounce rate by channel, and conversion ROI. |
| **Product / UX Analyst** | Identify top-performing pages, high-exit pages, and conversion funnel drop-off steps. |
| **Operations / IT Engineer** | Monitor bot traffic share, timezone normalization integrity, and pipeline data quality. |
| **Business / Academic Evaluator** | Audit code reproducibility, SQL/Python parity, test results, and reporting clarity. |

### 2.2 Assumptions
1. Raw timestamps may arrive in local timezone ISO formats (e.g., `+05:30`, `-05:00`, `+00:00`) and must be converted to UTC before computing inter-event gaps.
2. A 30-minute (1,800-second) inactivity threshold defines session boundaries, consistent with standard web analytics platforms (e.g., Google Analytics).
3. Bot sessions remain stored in the warehouse with `is_bot = 1` so operations can quantify bot volume while business KPIs filter on `is_bot = 0`.
4. SQLite is used for local, zero-install execution in Python, while Oracle-compatible DDL and queries are provided alongside it with documented dialect differences.

### 2.3 Constraints
1. The pipeline must be 100% reproducible using fixed random seed `42`.
2. Cleaning scripts must never silently drop rows; every fix or quarantine action must be logged in `reports/data_quality_log.csv`.
3. Python KPIs and SQL query outputs must reconcile within 0.01% (exact match for integer counts).

---

## 3. Functional Requirements

| ID | Requirement | Priority |
| :--- | :--- | :--- |
| **FR1** | The system shall generate deterministic synthetic raw CSV datasets (`raw_users.csv`, `raw_pages.csv`, `raw_events.csv`) into `data/raw/` using seed `42`, including injected duplicates, nulls, invalid values, inconsistent text, bot traffic, single-page sessions, and multi-timezone timestamps. | High |
| **FR2** | The cleaning pipeline (`src/02_clean_data.py`) shall normalize all event timestamps from local offsets to UTC, standardize text casing/labels, resolve duplicates, fix or quarantine invalid records, and log every rule and affected row count to `reports/data_quality_log.csv`. | High |
| **FR3** | The sessionisation engine shall group events per `user_id` ordered by UTC timestamp using a 30-minute inactivity timeout to assign `session_id`, `event_seq_in_session`, `session_duration_sec`, `is_bounce`, and `is_bot` flags. | High |
| **FR4** | The system shall classify each session's deepest funnel progression (`max_funnel_step` 1–5) and `converted_flag` (`1` if `purchase` occurred). | High |
| **FR5** | The data model shall implement a star schema (`dim_date`, `dim_users`, `dim_pages`, `dim_traffic_source`, `fact_sessions`, `fact_events`) with primary keys, foreign keys, and `CHECK` constraints in `sql/schema.sql` (SQLite) and `sql/schema_oracle.sql` (Oracle). | High |
| **FR6** | The SQL loader (`src/03_load_sql.py`) shall build the SQLite database from `sql/schema.sql`, load all cleaned CSVs, execute all 7 analytical queries in `sql/queries.sql` (including `JOIN`, `GROUP BY`, `CASE`, and `LAG`), and export each result to `reports/sql_results/`. | High |
| **FR7** | The analysis script (`src/04_analysis_charts.py`) shall compute core KPIs into `reports/kpis.json` and render 4 labeled PNG charts: monthly trend, regional breakdown, traffic source/category breakdown, and problem-area diagnostic (funnel drop-off & bot impact). | Medium |
| **FR8** | The system shall export a manual verification sample (`reports/manual_session_verification.csv`) enabling line-by-line hand checking of UTC conversion, 30-minute session breaks, and bounce flags. | Medium |
| **FR9** | The automated test suite (`tests/test_pipeline.py`) shall validate unique keys, non-null required fields, valid value ranges, Python-to-SQL total reconciliation, and fact-to-dimension referential integrity, saving results to `reports/test_results.csv`. | High |
| **FR10** | The documentation shall include Power BI Desktop star-schema modeling steps, DAX measures, a 3-page report specification, and an Excel Power Query alternative guide. | Medium |

---

## 4. Non-Functional Requirements

| ID | Requirement | How It Is Measured |
| :--- | :--- | :--- |
| **NFR1** | **Reproducibility** | Running `01_generate_data.py` -> `02_clean_data.py` twice yields identical MD5/row counts and exact KPI values in `reports/kpis.json`. |
| **NFR2** | **Auditability (Zero Silent Drops)** | `raw_events` row count equals `clean_events` + `quarantined_events` + logged exact duplicates; verified in `reports/data_quality_log.csv` and `test_pipeline.py`. |
| **NFR3** | **Cross-Tool Accuracy** | Total sessions, human sessions, bounce rate, conversion count, and total revenue in Python `kpis.json` match SQLite query outputs with 0 discrepancy. |
| **NFR4** | **Execution Performance** | Full end-to-end Python + SQLite + chart + test pipeline completes in under 30 seconds on a standard laptop. |
| **NFR5** | **Portability (SQLite & Oracle)** | All SQLite scripts execute cleanly via Python `sqlite3`, and all Oracle dialect equivalents (`NUMBER`, `VARCHAR2`, `TIMESTAMP WITH TIME ZONE`, `TRUNC`, `NVL`) are documented and provided. |
| **NFR6** | **Maintainability** | Modular single-responsibility scripts (`01_` through `04_`), clear inline assumptions, and automated `PASS/FAIL` test reporting. |

---

## 5. Data Requirements
- **Raw Tables:** `raw_users.csv`, `raw_pages.csv`, `raw_events.csv`
- **Cleaned Star Schema Tables:**
  - Dimensions: `dim_date`, `dim_users`, `dim_pages`, `dim_traffic_source`
  - Facts: `fact_sessions`, `fact_events`
- **Timezone Standard:** ISO-8601 UTC (`YYYY-MM-DD HH:MM:SS`) in clean tables; original local timezone offset preserved for auditability.
- **Value Ranges:** `time_on_page_sec >= 0`, `revenue_usd >= 0`, `funnel_step BETWEEN 0 AND 5`, `is_bounce IN (0, 1)`, `is_bot IN (0, 1)`.

---

## 6. Acceptance Criteria
1. **Sessionisation Accuracy:** Manual hand-check of `reports/manual_session_verification.csv` matches Python `session_id` and `is_bounce` assignments 100%.
2. **Test Cases Covered:** Bot traffic flagged accurately; single-page sessions accurately counted as bounces; timezone-offset timestamps normalized to UTC before gap calculation.
3. **KPI Completeness:** Total sessions, human sessions, bounce rate, conversion rate, funnel step drop-offs, top 10 pages, and traffic source performance are verified and equal across Python and SQL.
4. **Automated Tests:** 100% of test cases in `tests/test_pipeline.py` print `PASS` in `reports/test_results.csv`.
