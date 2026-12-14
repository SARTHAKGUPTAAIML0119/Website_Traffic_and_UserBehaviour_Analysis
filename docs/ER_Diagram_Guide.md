# Star Schema & ER Diagram Guide (P7)

## 1. Star Schema Design
The warehouse uses two grain-separated fact tables surrounded by four conformed dimensions:
- **`fact_sessions`** (1 row per 30-min UTC session): primary analytical fact table for sessions, bounce rate, funnel progression, bot share, and revenue.
- **`fact_events`** (1 row per cleaned clickstream hit): event-level drill-down fact table for page popularity, dwell time, and sequential funnel steps.
- **Dimensions:** `dim_date`, `dim_users`, `dim_pages`, `dim_traffic_source`.

### Mermaid ER Diagram
```mermaid
erDiagram
    dim_date ||--o{ fact_sessions : "date_key"
    dim_users ||--o{ fact_sessions : "user_id"
    dim_traffic_source ||--o{ fact_sessions : "traffic_source_id"
    dim_pages ||--o{ fact_sessions : "entry_page_id / exit_page_id"

    fact_sessions ||--o{ fact_events : "session_id"
    dim_date ||--o{ fact_events : "date_key"
    dim_users ||--o{ fact_events : "user_id"
    dim_pages ||--o{ fact_events : "page_id"
    dim_traffic_source ||--o{ fact_events : "traffic_source_id"

    dim_date {
        int date_key PK
        text full_date
        int year
        int quarter
        int month
        text month_name
        int day_of_week
        text day_name
        int is_weekend
    }
    dim_users {
        text user_id PK
        text country
        text region
        text signup_date
        text user_segment
        text timezone_offset
    }
    dim_pages {
        text page_id PK
        text page_url
        text page_category
        int funnel_step
    }
    dim_traffic_source {
        text traffic_source_id PK
        text traffic_source_name
        text channel_group
    }
    fact_sessions {
        text session_id PK
        text user_id FK
        int date_key FK
        text traffic_source_id FK
        text entry_page_id FK
        text exit_page_id FK
        text device_type
        text session_start_utc
        text session_end_utc
        int session_duration_sec
        int page_views_count
        int is_bounce
        int is_bot
        int max_funnel_step
        int converted_flag
        real session_revenue_usd
    }
    fact_events {
        text event_id PK
        text session_id FK
        text user_id FK
        text page_id FK
        int date_key FK
        text traffic_source_id FK
        text event_ts_utc
        text event_type
        text device_type
        int time_on_page_sec
        real revenue_usd
        int is_bot_event
        int event_seq_in_session
    }
```

---

## 2. How to Draw This Star Schema in draw.io
1. Open [app.diagrams.net](https://app.diagrams.net) -> **Blank Diagram** -> enable the **Entity Relation** shape library (`+ More Shapes` -> `Entity Relation`).
2. Place **`fact_sessions`** in the center-left and **`fact_events`** in the center-right using the **Table** shape; shade their headers dark blue (`#1F4E78`) to denote fact tables.
3. Place the four dimension tables around the perimeter (`dim_date` top, `dim_users` left, `dim_traffic_source` bottom, `dim_pages` right) with teal headers (`#2E75B6`).
4. Mark `PK` attributes with **bold + underline** and `FK` attributes in *italics*.
5. Draw **1-to-Many (crow's foot `1` to `0..N`)** connectors from each dimension's PK to the matching FK in `fact_sessions` and `fact_events` (note: `dim_pages` has two relationships to `fact_sessions`: `entry_page_id` and `exit_page_id`, plus one to `fact_events.page_id`).
6. Export as `docs/er_diagram.png` or `docs/er_diagram.pdf`.

---

## 3. What Must Change Between SQLite and Oracle SQL

| Feature | SQLite (`sql/schema.sql`) | Oracle SQL (`sql/schema_oracle.sql`) |
| :--- | :--- | :--- |
| **String types** | `TEXT` | `VARCHAR2(n)` (e.g., `VARCHAR2(60)`) |
| **Integer & decimal types** | `INTEGER`, `REAL` | `NUMBER(p)` and `NUMBER(12, 2)` |
| **Date / Timestamp storage** | `TEXT` ISO-8601 strings | `DATE` and `TIMESTAMP` types (or `TIMESTAMP WITH TIME ZONE` if storing raw offsets) |
| **Foreign key enforcement** | Disabled by default; needs `PRAGMA foreign_keys = ON;` | Always enabled natively |
| **Drop table syntax** | `DROP TABLE IF EXISTS tbl;` | `DROP TABLE tbl CASCADE CONSTRAINTS;` (or PL/SQL `EXECUTE IMMEDIATE` loop; `IF EXISTS` added only in Oracle 23ai) |
| **Constraint naming** | Inline `CHECK (...)` | Explicit `CONSTRAINT chk_...`, `CONSTRAINT pk_...`, `CONSTRAINT fk_...` |
| **Null handling in queries** | `COALESCE(a, b)` | `NVL(a, b)` or `COALESCE(a, b)` |
| **Date formatting / truncation** | `SUBSTR(full_date, 1, 7)` or `strftime('%Y-%m', ...)` | `TO_CHAR(full_date, 'YYYY-MM')` or `TRUNC(full_date, 'MM')` |
| **Division by zero guard** | `NULLIF(denom, 0)` with `* 1.0` for float division | `NULLIF(denom, 0)` (Oracle `NUMBER` division is floating-point automatically) |
