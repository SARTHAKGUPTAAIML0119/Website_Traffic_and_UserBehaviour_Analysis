-- ============================================================================
-- sql/views.sql (SQLite Analytical Views)
-- Project 28: Website Traffic and User Behaviour Analysis
-- ============================================================================

DROP VIEW IF EXISTS vw_human_sessions_enriched;
DROP VIEW IF EXISTS vw_channel_scorecard;
DROP VIEW IF EXISTS vw_monthly_kpis;

CREATE VIEW vw_human_sessions_enriched AS
SELECT
    s.session_id,
    s.user_id,
    u.country,
    u.region,
    u.user_segment,
    d.full_date,
    d.year,
    d.month,
    d.month_name,
    d.is_weekend,
    ts.traffic_source_name,
    ts.channel_group,
    p_entry.page_url AS entry_page_url,
    p_exit.page_url  AS exit_page_url,
    s.device_type,
    s.session_start_utc,
    s.session_end_utc,
    s.session_duration_sec,
    s.page_views_count,
    s.is_bounce,
    s.max_funnel_step,
    s.converted_flag,
    s.session_revenue_usd
FROM fact_sessions s
JOIN dim_users u           ON s.user_id = u.user_id
JOIN dim_date d            ON s.date_key = d.date_key
JOIN dim_traffic_source ts ON s.traffic_source_id = ts.traffic_source_id
JOIN dim_pages p_entry     ON s.entry_page_id = p_entry.page_id
JOIN dim_pages p_exit      ON s.exit_page_id = p_exit.page_id
WHERE s.is_bot = 0;

CREATE VIEW vw_channel_scorecard AS
SELECT
    traffic_source_name,
    channel_group,
    COUNT(*) AS human_sessions,
    ROUND(SUM(is_bounce) * 100.0 / NULLIF(COUNT(*), 0), 2) AS bounce_rate_pct,
    SUM(converted_flag) AS conversions,
    ROUND(SUM(converted_flag) * 100.0 / NULLIF(COUNT(*), 0), 2) AS conversion_rate_pct,
    ROUND(SUM(session_revenue_usd), 2) AS revenue_usd
FROM vw_human_sessions_enriched
GROUP BY traffic_source_name, channel_group;

CREATE VIEW vw_monthly_kpis AS
SELECT
    year,
    month,
    month_name,
    COUNT(*) AS human_sessions,
    ROUND(SUM(is_bounce) * 100.0 / NULLIF(COUNT(*), 0), 2) AS bounce_rate_pct,
    SUM(converted_flag) AS conversions,
    ROUND(SUM(converted_flag) * 100.0 / NULLIF(COUNT(*), 0), 2) AS conversion_rate_pct,
    ROUND(SUM(session_revenue_usd), 2) AS revenue_usd
FROM vw_human_sessions_enriched
GROUP BY year, month, month_name;
