# Code Walkthrough & Viva Readiness Guide (P18)
## Project 28: Website Traffic and User Behaviour Analysis

---

## 1. Line-by-Line Explanation of Core Sessionisation & SQL Logic

### A. Sessionisation Block (`src/02_clean_data.py`)
```python
ts_utc = pd.to_datetime(df["event_timestamp"], format="ISO8601", utc=True)
df["event_ts_utc_dt"] = ts_utc
```
1. Parses raw timestamp strings that contain different local offsets (`+05:30`, `-05:00`, `Z`) and converts every event into a single unified UTC timeline so cross-timezone users can be compared fairly.

```python
df = df.sort_values(["user_id", "event_ts_utc_dt", "event_id"]).reset_index(drop=True)
df["prev_ts"] = df.groupby("user_id")["event_ts_utc_dt"].shift(1)
df["gap_sec"] = (df["event_ts_utc_dt"] - df["prev_ts"]).dt.total_seconds()
```
2. Sorts every event chronologically per user (`user_id`), shifts the previous event's UTC timestamp down by 1 row within each user group (`shift(1)`), and calculates the elapsed gap in seconds (`gap_sec`).

```python
df["is_new_session"] = df["prev_ts"].isna() | (df["gap_sec"] > SESSION_TIMEOUT_SEC)
df["session_num"] = df["is_new_session"].cumsum()
df["session_id"] = df["session_num"].map(lambda n: f"SES_{n:06d}")
df["event_seq_in_session"] = df.groupby("session_id").cumcount() + 1
```
3. Marks a new session whenever it is the user's first event (`prev_ts` is null) OR the inactivity gap exceeds 1,800 seconds (30 minutes).
4. Takes the cumulative sum (`cumsum()`) of `True` flags to assign a unique sequential integer to each session, formats it as `SES_000001`, and numbers events inside each session (`1, 2, 3...`).

### B. SQL Warehouse Loader (`src/03_load_sql.py`)
- Reads `sql/schema.sql` and builds the 6 star-schema tables with `PRAGMA foreign_keys = ON;`.
- Appends dimensions first (`dim_date`, `dim_users`, `dim_pages`, `dim_traffic_source`), then `fact_sessions`, then `fact_events` so foreign key constraints are satisfied in dependency order.
- Parses `-- @name` tags from `sql/queries.sql`, executes each query, and exports each result table to `reports/sql_results/<name>.csv`.

---

## 2. Ten Viva Questions & Verified Answers

1. **Q: Why must timestamps be converted to UTC before sessionisation?**  
   **A:** Users in different timezones (e.g., `-05:00` and `+05:30`) or traveling across offsets would produce wrong time gaps if local wall-clock times were subtracted directly. Normalizing to UTC ensures chronological ordering and exact 1,800-second inactivity gaps.

2. **Q: Why did you choose a 30-minute (1,800s) session timeout?**  
   **A:** 30 minutes of inactivity is the web analytics industry standard (used by Google Analytics / GA4). If a user pauses for > 30 minutes and returns, the next hit starts a new session.

3. **Q: How are single-page bounce sessions defined in your pipeline?**  
   **A:** A session where `page_views_count == 1` and `converted_flag == 0`. In our cleaned dataset, 2,539 of 5,174 human sessions are bounces (`49.07%`).

4. **Q: How do you detect bot traffic, and why don't you delete bot rows?**  
   **A:** Bots are flagged (`is_bot = 1`) via User-Agent regex (`Googlebot`, `Bingbot`, `HeadlessChrome`, `python-requests`) OR velocity `> 30` events within 60 seconds. We retain them in the warehouse with `is_bot = 1` so operations can monitor bot load (`6.59%` of sessions, `37.87%` of raw events) while business KPIs filter `is_bot = 0`.

5. **Q: What happened to the 40 invalid/orphan rows in `raw_events.csv`?**  
   **A:** Rather than silently dropping them, `02_clean_data.py` routed the 25 missing-`user_id` rows and 15 invalid-`page_id` (`PG_99`) rows to `data/clean/quarantined_events.csv` and logged exact counts in `reports/data_quality_log.csv`. Total row conservation holds: `17,779 = 17,659 clean + 40 quarantined + 80 duplicates`.

6. **Q: Explain the difference between `fact_sessions` and `fact_events` in your star schema.**  
   **A:** They represent two grains: `fact_sessions` has 1 row per session (`5,539` rows) for bounce rate, funnel depth, and revenue; `fact_events` has 1 row per clickstream event (`17,659` rows) for page-level dwell time and top-page ranking.

7. **Q: Why does SQLite need `PRAGMA foreign_keys = ON;` while Oracle does not?**  
   **A:** SQLite disables foreign key enforcement by default for backward compatibility and requires `PRAGMA foreign_keys = ON;` per connection. Oracle enforces foreign keys natively at all times.

8. **Q: Name three syntax changes required when moving from SQLite to Oracle SQL.**  
   **A:** (1) Data types change (`TEXT` -> `VARCHAR2(n)`, `INTEGER/REAL` -> `NUMBER`); (2) Date formatting changes (`SUBSTR(full_date, 1, 7)` -> `TO_CHAR(full_date, 'YYYY-MM')`); (3) Row limiting changes (`LIMIT 10` -> `FETCH FIRST 10 ROWS ONLY`).

9. **Q: What does the `LAG()` window function do in Query Q2?**  
   **A:** `LAG(human_sessions) OVER (ORDER BY year, month)` fetches the previous month's session count onto the current row without a self-join, enabling Month-over-Month growth calculation.

10. **Q: How did you verify that Python and SQL produced identical results?**  
    **A:** `tests/test_pipeline.py` (TC04) queries SQLite directly and compares total sessions (`5,539`), human sessions (`5,174`), bot sessions (`365`), bounce count (`2,539`), conversions (`463`), and revenue (`$51,877.00`) against `reports/kpis.json`, plus `TC09` checks manual sessionisation fixtures (`USR_0001` & `USR_0002`).
