-- ============================================================================
-- sql/schema.sql (SQLite Star Schema DDL)
-- Project 28: Website Traffic and User Behaviour Analysis
-- ============================================================================

PRAGMA foreign_keys = OFF;

DROP TABLE IF EXISTS fact_events;
DROP TABLE IF EXISTS fact_sessions;
DROP TABLE IF EXISTS dim_traffic_source;
DROP TABLE IF EXISTS dim_pages;
DROP TABLE IF EXISTS dim_users;
DROP TABLE IF EXISTS dim_date;

PRAGMA foreign_keys = ON;

CREATE TABLE dim_date (
    date_key     INTEGER PRIMARY KEY,
    full_date    TEXT    NOT NULL UNIQUE,
    year         INTEGER NOT NULL CHECK (year >= 2020),
    quarter      INTEGER NOT NULL CHECK (quarter BETWEEN 1 AND 4),
    month        INTEGER NOT NULL CHECK (month BETWEEN 1 AND 12),
    month_name   TEXT    NOT NULL,
    day_of_week  INTEGER NOT NULL CHECK (day_of_week BETWEEN 1 AND 7),
    day_name     TEXT    NOT NULL,
    is_weekend   INTEGER NOT NULL CHECK (is_weekend IN (0, 1))
);

CREATE TABLE dim_users (
    user_id          TEXT PRIMARY KEY,
    country          TEXT NOT NULL,
    region           TEXT NOT NULL CHECK (region IN ('APAC', 'North America', 'Europe')),
    signup_date      TEXT NOT NULL,
    user_segment     TEXT NOT NULL CHECK (user_segment IN ('New', 'Returning', 'VIP')),
    timezone_offset  TEXT NOT NULL
);

CREATE TABLE dim_pages (
    page_id        TEXT PRIMARY KEY,
    page_url       TEXT    NOT NULL UNIQUE,
    page_category  TEXT    NOT NULL,
    funnel_step    INTEGER NOT NULL CHECK (funnel_step BETWEEN 0 AND 5)
);

CREATE TABLE dim_traffic_source (
    traffic_source_id    TEXT PRIMARY KEY,
    traffic_source_name  TEXT NOT NULL UNIQUE,
    channel_group        TEXT NOT NULL
);

CREATE TABLE fact_sessions (
    session_id           TEXT    PRIMARY KEY,
    user_id              TEXT    NOT NULL,
    date_key             INTEGER NOT NULL,
    traffic_source_id    TEXT    NOT NULL,
    entry_page_id        TEXT    NOT NULL,
    exit_page_id         TEXT    NOT NULL,
    device_type          TEXT    NOT NULL CHECK (device_type IN ('Desktop', 'Mobile', 'Tablet')),
    session_start_utc    TEXT    NOT NULL,
    session_end_utc      TEXT    NOT NULL,
    session_duration_sec INTEGER NOT NULL CHECK (session_duration_sec >= 0),
    page_views_count     INTEGER NOT NULL CHECK (page_views_count >= 1),
    is_bounce            INTEGER NOT NULL CHECK (is_bounce IN (0, 1)),
    is_bot               INTEGER NOT NULL CHECK (is_bot IN (0, 1)),
    max_funnel_step      INTEGER NOT NULL CHECK (max_funnel_step BETWEEN 0 AND 5),
    converted_flag       INTEGER NOT NULL CHECK (converted_flag IN (0, 1)),
    session_revenue_usd  REAL    NOT NULL CHECK (session_revenue_usd >= 0.0),
    FOREIGN KEY (user_id)           REFERENCES dim_users(user_id),
    FOREIGN KEY (date_key)          REFERENCES dim_date(date_key),
    FOREIGN KEY (traffic_source_id) REFERENCES dim_traffic_source(traffic_source_id),
    FOREIGN KEY (entry_page_id)     REFERENCES dim_pages(page_id),
    FOREIGN KEY (exit_page_id)      REFERENCES dim_pages(page_id)
);

CREATE TABLE fact_events (
    event_id              TEXT    PRIMARY KEY,
    session_id            TEXT    NOT NULL,
    user_id               TEXT    NOT NULL,
    page_id               TEXT    NOT NULL,
    date_key              INTEGER NOT NULL,
    traffic_source_id     TEXT    NOT NULL,
    event_ts_utc          TEXT    NOT NULL,
    event_type            TEXT    NOT NULL CHECK (event_type IN ('page_view', 'product_view', 'add_to_cart', 'begin_checkout', 'purchase')),
    device_type           TEXT    NOT NULL CHECK (device_type IN ('Desktop', 'Mobile', 'Tablet')),
    time_on_page_sec      INTEGER NOT NULL CHECK (time_on_page_sec BETWEEN 0 AND 1800),
    revenue_usd           REAL    NOT NULL CHECK (revenue_usd >= 0.0),
    is_bot_event          INTEGER NOT NULL CHECK (is_bot_event IN (0, 1)),
    event_seq_in_session  INTEGER NOT NULL CHECK (event_seq_in_session >= 1),
    FOREIGN KEY (session_id)        REFERENCES fact_sessions(session_id),
    FOREIGN KEY (user_id)           REFERENCES dim_users(user_id),
    FOREIGN KEY (page_id)           REFERENCES dim_pages(page_id),
    FOREIGN KEY (date_key)          REFERENCES dim_date(date_key),
    FOREIGN KEY (traffic_source_id) REFERENCES dim_traffic_source(traffic_source_id)
);

CREATE INDEX idx_sessions_date   ON fact_sessions(date_key);
CREATE INDEX idx_sessions_user   ON fact_sessions(user_id);
CREATE INDEX idx_sessions_source ON fact_sessions(traffic_source_id);
CREATE INDEX idx_events_session  ON fact_events(session_id);
CREATE INDEX idx_events_page     ON fact_events(page_id);
