# Final Project Report: Website Traffic and User Behaviour Analysis (P17)

---

## 1. Abstract
This project delivers an end-to-end web analytics engineering and business intelligence solution for **Website Traffic and User Behaviour Analysis (Project 28)**. Raw clickstream events (`17,779` records), user profiles (`1,215` records), and page metadata (`14` records) are cleaned in Python (`pandas`), normalized from mixed local timezones to UTC, and grouped into `5,539` user sessions using a 30-minute inactivity timeout. Bot traffic (`365` sessions; `6,687` events) is isolated from legitimate human activity (`5,174` sessions; `10,972` events). The cleaned star schema (`dim_date`, `dim_users`, `dim_pages`, `dim_traffic_source`, `fact_sessions`, `fact_events`) is loaded into SQLite with full Oracle SQL DDL, view, and query equivalents. Across 2025, human traffic achieved a `49.07%` bounce rate, `8.95%` conversion rate (`463` orders), and `$51,877.00` in revenue (`$112.05` AOV). All 9 automated verification tests pass (`9/9 PASS`), with exact numeric parity between Python and SQL.

---

## 2. Problem
Digital operations and marketing teams rely on raw web server and tag-manager clickstream logs that suffer from four analytical failures:
1. **Un-sessionised Event Streams:** Individual page hits cannot directly measure bounce rate, session duration, or multi-step funnel progression.
2. **Timezone Fragmentation:** Events arrive with local offsets (`-05:00`, `+05:30`, `+01:00`, `Z`), causing erroneous date attribution and broken inactivity gap math if not normalized to UTC.
3. **Bot Traffic Distortion:** Automated crawlers and scraper bursts inflate raw event volume without generating conversions.
4. **Data Quality Defects:** Duplicate hits, missing channel/device tags, negative durations, negative revenue, and orphan keys corrupt downstream dashboards unless repaired with full auditability.

---

## 3. Data and Cleaning
All raw files were generated deterministically (`SEED = 42`) and audited in `reports/data_quality_log.csv` with **zero silent row drops** (`17,779 raw events = 17,659 clean + 40 quarantined + 80 duplicates`):

| Issue Identified | Rule Applied | Rows Affected |
| :--- | :--- | ---: |
| Duplicate user rows (`raw_users`) | Deduplicate on `user_id` keeping first occurrence | `15` |
| Inconsistent `country` casing/aliases | Trim and map aliases (`india`, `U.S.`, `uk`, `AU`, etc.) | `45` |
| Missing `region` (`raw_users`) | Backfill deterministically from standardized `country` | `12` |
| Inconsistent `user_segment` text | Trim and standardize to `New`, `Returning`, `VIP` | `35` |
| Mixed/missing `signup_date` formats | Parse `DD/MM/YYYY` to `YYYY-MM-DD`; impute nulls to `2024-01-01` | `50` |
| Duplicate/inconsistent `raw_pages` | Deduplicate on `page_id` and trim `page_category` | `2` |
| Exact duplicate event rows | Deduplicate on `event_id` keeping first occurrence | `80` |
| Missing `user_id` in `raw_events` | Route orphan rows to `quarantined_events.csv` | `25` |
| Invalid `page_id` (`PG_99`) | Route orphan rows to `quarantined_events.csv` | `15` |
| Mixed local timezone offsets | Normalize ISO-8601 offsets to unified UTC (`event_ts_utc`) | `17,659` |
| Missing/messy `traffic_source` | Standardize aliases; impute nulls as `Direct` | `200` |
| Missing/messy `device_type` | Standardize casing; impute nulls as `Desktop` | `140` |
| Inconsistent `event_type` text | Trim whitespace and lowercase values | `75` |
| Missing `time_on_page_sec` | Impute nulls with `0` seconds | `120` |
| Negative `time_on_page_sec` | Clamp negative values to `0` seconds | `45` |
| Outlier `time_on_page_sec` (`> 1800s`) | Cap extreme dwell time at `1800` seconds | `30` |
| Negative `revenue_usd` | Replace negative values with `0.0` | `20` |
| Bot/crawler traffic | Flag bot User-Agents or `> 30` hits/min bursts (`is_bot = 1`) | `6,687` |

---

## 4. Design
The analytical warehouse follows a **star schema** implemented in `sql/schema.sql` (SQLite) and `sql/schema_oracle.sql` (Oracle SQL):
- **Dimensions:** `dim_date` (`365` rows), `dim_users` (`1,200` rows), `dim_pages` (`12` rows), `dim_traffic_source` (`6` rows).
- **Facts:** `fact_sessions` (`5,539` rows at session grain) and `fact_events` (`17,659` rows at event grain).
- **Constraints:** Primary keys on all 6 tables, foreign keys enforcing referential integrity, and `CHECK` constraints on `funnel_step` (`0..5`), `time_on_page_sec` (`0..1800`), `revenue_usd >= 0`, `is_bounce IN (0,1)`, and `is_bot IN (0,1)`.

---

## 5. Implementation
1. **`src/01_generate_data.py`:** Deterministic synthetic generator (`SEED = 42`) producing `raw_users.csv`, `raw_pages.csv`, and `raw_events.csv`.
2. **`src/02_clean_data.py`:** Cleans dimensions/events, normalizes timestamps to UTC, assigns `session_id` via 30-minute inactivity gaps, flags bots, exports star-schema CSVs plus `reports/manual_session_verification.csv`.
3. **`src/03_load_sql.py`:** Builds `data/web_analytics.db`, loads all 6 tables, creates analytical views, and exports results for all 7 queries in `sql/queries.sql` (`JOIN`, `GROUP BY`, `CASE`, `LAG`) to `reports/sql_results/`.
4. **`src/04_analysis_charts.py`:** Computes KPIs into `reports/kpis.json` and renders 4 charts (`01_monthly_trend.png`, `02_by_region.png`, `03_by_category.png`, `04_problem_area.png`).
5. **Interactive Dashboards & Oracle Equivalents:** Full Oracle SQL equivalents (`sql/schema_oracle.sql`, `sql/views_oracle.sql`, `sql/queries_oracle.sql`), an interactive Streamlit dashboard (`app.py`), and a formula-driven Excel workbook (`reports/Website_Traffic_Dashboard.xlsx`).

---

## 6. Results

### 6.1 Core KPI Summary
| KPI | Human Traffic (`is_bot=0`) | Bot Traffic (`is_bot=1`) | All Traffic |
| :--- | ---: | ---: | ---: |
| **Total Sessions** | `5,174` (`93.41%`) | `365` (`6.59%`) | `5,539` |
| **Total Events** | `10,972` (`62.13%`) | `6,687` (`37.87%`) | `17,659` |
| **Bounce Sessions / Rate** | `2,539` (`49.07%`) | `58` (`15.89%`) | `2,597` (`46.89%`) |
| **Conversions / CVR** | `463` (`8.95%`) | `0` (`0.00%`) | `463` (`8.36%`) |
| **Total Revenue (USD)** | `$51,877.00` | `$0.00` | `$51,877.00` |

### 6.2 Traffic Source Performance (Human Sessions)
| Traffic Source | Channel Group | Sessions | Bounce Rate | Conversions | Conversion Rate | Revenue (USD) |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: |
| **Organic Search** | Organic | `1,482` | `47.03%` | `142` | `9.58%` | `$15,808.00` |
| **Email** | Owned/CRM | `624` | `33.17%` | `110` | `17.63%` | `$12,670.00` |
| **Paid Search** | Paid | `1,061` | `45.24%` | `109` | `10.27%` | `$12,431.00` |
| **Direct** | Direct | `754` | `49.87%` | `56` | `7.43%` | `$5,754.00` |
| **Social Media** | Social | `926` | `64.47%` | `27` | `2.92%` | `$2,913.00` |
| **Referral** | Referral | `327` | `55.66%` | `19` | `5.81%` | `$2,301.00` |

### 6.3 Conversion Funnel & Regional Breakdown
- **Funnel Steps:** Visit `5,174` (`100.00%`) -> Product View `2,283` (`44.12%`) -> Add to Cart `1,091` (`21.09%`) -> Begin Checkout `677` (`13.08%`) -> Purchase `463` (`8.95%`).
- **Regions:** APAC (`2,093` sessions, `$22,839.00`), North America (`1,816` sessions, `$16,263.00`), Europe (`1,265` sessions, `$12,775.00`).

---

## 7. Insights and Recommendations
1. **Bot Inflation Requires Mandatory Filtering:** Although bots represent only `6.59%` of sessions (`365`), high-velocity scrapers generate `37.87%` of raw clickstream events (`6,687` of `17,659`) with `0` conversions. Always enforce `is_bot = 0` in marketing attribution and server capacity alerts.
2. **Email Outperforms Paid Channels on Efficiency:** Email drives the highest conversion rate (`17.63%`) and lowest bounce rate (`33.17%`), delivering `$12,670.00` from just `624` sessions—nearly matching Paid Search (`$12,431.00` from `1,061` sessions). Expand lifecycle email retargeting.
3. **Social Media Landing Experience Needs Optimization:** Social Media exhibits a `64.47%` bounce rate and `2.92%` conversion rate across `926` sessions. Align social ad creatives directly with product landing pages (`/products/analytics-pro`) instead of generic blog pages.
4. **Mobile UX Gap:** Mobile weekday/weekend bounce rates (`54.36%` / `54.21%`) exceed Desktop (`45.63%` / `44.85%`) by roughly 9 percentage points. Prioritize mobile page speed and cart usability improvements.
5. **Top-of-Funnel & Cart Drop-Off:** `55.88%` of human sessions exit before viewing a product (`5,174` -> `2,283`), and `31.61%` of checkout starters abandon before purchase (`677` -> `463`). Add product recommendations on `/` and `/blog`, and trigger abandoned-cart emails.

---

## 8. Testing
Automated validation (`tests/test_pipeline.py`) executed `9` test cases covering primary key uniqueness (`TC01`), non-null enforcement (`TC02`), value ranges (`TC03`), Python-to-SQL reconciliation (`TC04`), foreign key integrity (`TC05`), row conservation (`TC06`), bot detection (`TC07`), single-page bounce flags (`TC08`), and UTC timezone sessionisation fixtures (`TC09`). All `9/9` tests returned **`PASS`** (`reports/test_results.csv`).

---

## 9. Limitations
1. The dataset is synthetic (`SEED = 42`), designed to reproduce realistic seasonality and edge cases rather than live production traffic.
2. Single-page session duration is recorded as `0` seconds because clickstream logs lack an exit-ping timestamp on the final page.
3. Local database execution uses SQLite via Python; Oracle SQL scripts (`sql/schema_oracle.sql`, `sql/views_oracle.sql`, `sql/queries_oracle.sql`) are syntax-verified equivalents ready for Oracle XE/Live SQL deployment.

---

## 10. Conclusion
The project successfully transforms noisy multi-timezone clickstream logs into a validated star-schema warehouse and KPI suite. Automated reconciliation confirms exact agreement between Python analytics and SQL queries, fulfilling every acceptance criterion for Project 28.

---

## 11. References
1. Google Analytics 4 Sessionisation Documentation — 30-Minute Inactivity Timeout Standard.
2. Kimball, R. & Ross, M. — *The Data Warehouse Toolkit* (Star Schema Modeling).
3. Python `pandas` Documentation — Timezone-aware Datetime Parsing & Grouping.
4. Oracle Database SQL Language Reference — `CREATE TABLE`, `LAG()`, `TO_CHAR()`, and `FETCH FIRST`.
