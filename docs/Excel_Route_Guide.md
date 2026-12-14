# Excel Power Query & Pivot Table Route Guide (P14)
## Project 28: Website Traffic and User Behaviour Analysis

> **Note:** The primary engineering route for Project 28 is **Python + SQLite/Oracle SQL + Power BI**. This guide fulfills Prompt P14 so all data cleaning, pivot reporting, and cross-checks can also be reproduced in Microsoft Excel if required.

---

## 1. Data Cleaning in Excel Power Query
1. Open Excel -> **Data** -> **Get Data** -> **From File** -> **From Text/CSV** and import `data/raw/raw_users.csv`, `raw_pages.csv`, and `raw_events.csv` (click **Transform Data**).
2. **`raw_users` Cleaning Steps:**
   - **Remove Duplicates:** Select `user_id` -> **Home** -> **Remove Rows** -> **Remove Duplicates**.
   - **Fix Text:** Select `country` and `user_segment` -> **Transform** -> **Format** -> **Trim** & **Clean** -> **Replace Values** (`india` -> `India`, `U.S.` -> `United States`, `uk` -> `United Kingdom`, `AU` -> `Australia`, `vip` -> `VIP`, `new` -> `New`, `returning` -> `Returning`).
   - **Replace Errors / Fill Nulls:** Select `signup_date` -> **Using Locale** (English - UK/ISO) -> **Replace Errors** with `2024-01-01`; backfill `region` using a conditional column from `country`.
3. **`raw_events` Cleaning Steps:**
   - **Remove Duplicates:** Select `event_id` -> **Remove Duplicates**.
   - **Filter Invalid Orphans:** Filter out `null` in `user_id` and `PG_99` in `page_id` (export or document those 40 rows separately).
   - **Normalize Timezone to UTC:** Change `event_timestamp` type to **Date/Time/Timezone**, then **Transform** -> **Date & Time** -> **Time Zone** -> **To UTC** (`DateTimeZone.ToUtc`).
   - **Fix Text & Nulls:** Trim/lowercase `event_type`; standardize `traffic_source` and `device_type` (**Replace Values**, replace `null` with `Direct` / `Desktop`).
   - **Fix Invalid Numbers:** On `time_on_page_sec`, replace `null` with `0`, add Custom Column `if [time_on_page_sec] < 0 then 0 else if [time_on_page_sec] > 1800 then 1800 else [time_on_page_sec]`. On `revenue_usd`, clamp negatives to `0`.
   - **Bot Flag Column:** Add Custom Column `is_bot_ua`: `if Text.Contains([user_agent], "Googlebot") or Text.Contains([user_agent], "Bingbot") or Text.Contains([user_agent], "HeadlessChrome") or Text.Contains([user_agent], "python-requests") then 1 else 0`.
4. **Load:** Click **Close & Load To...** -> load cleaned tables (or load `data/clean/fact_sessions.csv`, `dim_date.csv`, `dim_users.csv`, `dim_traffic_source.csv` directly into Excel Data Model for session-level pivots).

---

## 2. Pivot Tables & Dashboard Sheet with Slicers
Load `fact_sessions` and dimension tables to the Excel Data Model (**Insert** -> **PivotTable** -> **From Data Model**) and build 4 PivotTables on a `Pivots` sheet:
1. **Pivot 1 — Monthly Trend:** Rows: `dim_date[month_name]`; Filters: `is_bot = 0`; Values: `Count of session_id`, `Sum of session_revenue_usd`, `Sum of is_bounce`.
2. **Pivot 2 — Traffic Source Scorecard:** Rows: `dim_traffic_source[traffic_source_name]`; Filters: `is_bot = 0`; Values: `Count of session_id`, `Average of is_bounce`, `Average of converted_flag`, `Sum of session_revenue_usd`.
3. **Pivot 3 — Regional & Segment Matrix:** Rows: `dim_users[region]`, Columns: `dim_users[user_segment]`; Filters: `is_bot = 0`; Values: `Count of session_id`, `Sum of session_revenue_usd`.
4. **Pivot 4 — Bot vs Human Split:** Rows: `fact_sessions[is_bot]`; Values: `Count of session_id`, `Sum of page_views_count`, `Sum of converted_flag`.

Create a **`Dashboard`** sheet:
- Insert **PivotCharts** (Combo chart for Monthly Trend, Bar chart for Traffic Source Revenue, Column chart for Region).
- Click **PivotChart Analyze** -> **Insert Slicer** -> choose `region`, `traffic_source_name`, `device_type`, and `month_name`. Right-click each slicer -> **Report Connections** -> link to all Human PivotTables.

---

## 3. Excel Cross-Check Formulas
Assuming `fact_sessions` is loaded on a sheet named `fact_sessions` (columns: `A=session_id`, `D=traffic_source_id`, `L=is_bounce`, `M=is_bot`, `O=converted_flag`, `P=session_revenue_usd`):

```excel
=COUNTIFS(fact_sessions!M:M, 0)
/* Total Human Sessions (must equal 5,174) */

=COUNTIFS(fact_sessions!M:M, 1)
/* Total Bot Sessions (must equal 365) */

=COUNTIFS(fact_sessions!M:M, 0, fact_sessions!L:L, 1) / COUNTIFS(fact_sessions!M:M, 0)
/* Human Bounce Rate % (must equal 49.07%) */

=COUNTIFS(fact_sessions!M:M, 0, fact_sessions!O:O, 1) / COUNTIFS(fact_sessions!M:M, 0)
/* Human Conversion Rate % (must equal 8.95%) */

=SUMIFS(fact_sessions!P:P, fact_sessions!M:M, 0)
/* Total Human Revenue USD (must equal $51,877.00) */
```
