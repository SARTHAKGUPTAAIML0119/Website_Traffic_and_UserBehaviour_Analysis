-- ============================================================================
-- sql/schema_oracle.sql (Oracle SQL Star Schema DDL)
-- Project 28: Website Traffic and User Behaviour Analysis
-- Key Oracle Differences from SQLite:
--   1. TEXT -> VARCHAR2(n); INTEGER -> NUMBER(p); REAL -> NUMBER(12,2)
--   2. Date/timestamp columns use DATE or TIMESTAMP
--   3. DROP TABLE uses CASCADE CONSTRAINTS (and conditional PL/SQL block)
--   4. Named constraints (CONSTRAINT pk_..., fk_..., chk_...) for manageability
-- ============================================================================

-- Optional cleanup in Oracle:
-- BEGIN
--   FOR t IN (SELECT table_name FROM user_tables WHERE table_name IN
--     ('FACT_EVENTS','FACT_SESSIONS','DIM_TRAFFIC_SOURCE','DIM_PAGES','DIM_USERS','DIM_DATE')) LOOP
--     EXECUTE IMMEDIATE 'DROP TABLE ' || t.table_name || ' CASCADE CONSTRAINTS';
--   END LOOP;
-- END;
-- /

CREATE TABLE dim_date (
    date_key     NUMBER(8)     CONSTRAINT pk_dim_date PRIMARY KEY,
    full_date    DATE          NOT NULL CONSTRAINT uq_dim_date_full UNIQUE,
    year         NUMBER(4)     NOT NULL CONSTRAINT chk_date_year CHECK (year >= 2020),
    quarter      NUMBER(1)     NOT NULL CONSTRAINT chk_date_qtr CHECK (quarter BETWEEN 1 AND 4),
    month        NUMBER(2)     NOT NULL CONSTRAINT chk_date_mon CHECK (month BETWEEN 1 AND 12),
    month_name   VARCHAR2(10)  NOT NULL,
    day_of_week  NUMBER(1)     NOT NULL CONSTRAINT chk_date_dow CHECK (day_of_week BETWEEN 1 AND 7),
    day_name     VARCHAR2(10)  NOT NULL,
    is_weekend   NUMBER(1)     NOT NULL CONSTRAINT chk_date_wknd CHECK (is_weekend IN (0, 1))
);

CREATE TABLE dim_users (
    user_id          VARCHAR2(20)  CONSTRAINT pk_dim_users PRIMARY KEY,
    country          VARCHAR2(60)  NOT NULL,
    region           VARCHAR2(30)  NOT NULL CONSTRAINT chk_usr_reg CHECK (region IN ('APAC', 'North America', 'Europe')),
    signup_date      DATE          NOT NULL,
    user_segment     VARCHAR2(20)  NOT NULL CONSTRAINT chk_usr_seg CHECK (user_segment IN ('New', 'Returning', 'VIP')),
    timezone_offset  VARCHAR2(10)  NOT NULL
);

CREATE TABLE dim_pages (
    page_id        VARCHAR2(20)   CONSTRAINT pk_dim_pages PRIMARY KEY,
    page_url       VARCHAR2(150)  NOT NULL CONSTRAINT uq_dim_pages_url UNIQUE,
    page_category  VARCHAR2(40)   NOT NULL,
    funnel_step    NUMBER(1)      NOT NULL CONSTRAINT chk_pg_step CHECK (funnel_step BETWEEN 0 AND 5)
);

CREATE TABLE dim_traffic_source (
    traffic_source_id    VARCHAR2(20)  CONSTRAINT pk_dim_source PRIMARY KEY,
    traffic_source_name  VARCHAR2(50)  NOT NULL CONSTRAINT uq_src_name UNIQUE,
    channel_group        VARCHAR2(30)  NOT NULL
);

CREATE TABLE fact_sessions (
    session_id           VARCHAR2(20)   CONSTRAINT pk_fact_sessions PRIMARY KEY,
    user_id              VARCHAR2(20)   NOT NULL CONSTRAINT fk_sess_user REFERENCES dim_users(user_id),
    date_key             NUMBER(8)      NOT NULL CONSTRAINT fk_sess_date REFERENCES dim_date(date_key),
    traffic_source_id    VARCHAR2(20)   NOT NULL CONSTRAINT fk_sess_src  REFERENCES dim_traffic_source(traffic_source_id),
    entry_page_id        VARCHAR2(20)   NOT NULL CONSTRAINT fk_sess_epg  REFERENCES dim_pages(page_id),
    exit_page_id         VARCHAR2(20)   NOT NULL CONSTRAINT fk_sess_xpg  REFERENCES dim_pages(page_id),
    device_type          VARCHAR2(20)   NOT NULL CONSTRAINT chk_sess_dev CHECK (device_type IN ('Desktop', 'Mobile', 'Tablet')),
    session_start_utc    TIMESTAMP      NOT NULL,
    session_end_utc      TIMESTAMP      NOT NULL,
    session_duration_sec NUMBER(10)     NOT NULL CONSTRAINT chk_sess_dur CHECK (session_duration_sec >= 0),
    page_views_count     NUMBER(6)      NOT NULL CONSTRAINT chk_sess_pv  CHECK (page_views_count >= 1),
    is_bounce            NUMBER(1)      NOT NULL CONSTRAINT chk_sess_bnc CHECK (is_bounce IN (0, 1)),
    is_bot               NUMBER(1)      NOT NULL CONSTRAINT chk_sess_bot CHECK (is_bot IN (0, 1)),
    max_funnel_step      NUMBER(1)      NOT NULL CONSTRAINT chk_sess_fstep CHECK (max_funnel_step BETWEEN 0 AND 5),
    converted_flag       NUMBER(1)      NOT NULL CONSTRAINT chk_sess_conv CHECK (converted_flag IN (0, 1)),
    session_revenue_usd  NUMBER(12, 2)  NOT NULL CONSTRAINT chk_sess_rev CHECK (session_revenue_usd >= 0)
);

CREATE TABLE fact_events (
    event_id              VARCHAR2(20)   CONSTRAINT pk_fact_events PRIMARY KEY,
    session_id            VARCHAR2(20)   NOT NULL CONSTRAINT fk_evt_sess REFERENCES fact_sessions(session_id),
    user_id               VARCHAR2(20)   NOT NULL CONSTRAINT fk_evt_user REFERENCES dim_users(user_id),
    page_id               VARCHAR2(20)   NOT NULL CONSTRAINT fk_evt_page REFERENCES dim_pages(page_id),
    date_key              NUMBER(8)      NOT NULL CONSTRAINT fk_evt_date REFERENCES dim_date(date_key),
    traffic_source_id     VARCHAR2(20)   NOT NULL CONSTRAINT fk_evt_src  REFERENCES dim_traffic_source(traffic_source_id),
    event_ts_utc          TIMESTAMP      NOT NULL,
    event_type            VARCHAR2(30)   NOT NULL CONSTRAINT chk_evt_type CHECK (event_type IN ('page_view', 'product_view', 'add_to_cart', 'begin_checkout', 'purchase')),
    device_type           VARCHAR2(20)   NOT NULL CONSTRAINT chk_evt_dev CHECK (device_type IN ('Desktop', 'Mobile', 'Tablet')),
    time_on_page_sec      NUMBER(6)      NOT NULL CONSTRAINT chk_evt_top CHECK (time_on_page_sec BETWEEN 0 AND 1800),
    revenue_usd           NUMBER(12, 2)  NOT NULL CONSTRAINT chk_evt_rev CHECK (revenue_usd >= 0),
    is_bot_event          NUMBER(1)      NOT NULL CONSTRAINT chk_evt_bot CHECK (is_bot_event IN (0, 1)),
    event_seq_in_session  NUMBER(6)      NOT NULL CONSTRAINT chk_evt_seq CHECK (event_seq_in_session >= 1)
);

CREATE INDEX idx_ora_sess_date   ON fact_sessions(date_key);
CREATE INDEX idx_ora_sess_source ON fact_sessions(traffic_source_id);
CREATE INDEX idx_ora_evt_sess    ON fact_events(session_id);
CREATE INDEX idx_ora_evt_page    ON fact_events(page_id);
