-- ============================================================================
-- sql/queries.sql (SQLite Analytical Queries with Oracle SQL Differences Marked)
-- Project 28: Website Traffic and User Behaviour Analysis
-- Note: Each query is prefixed with -- @name <filename> for automated export.
-- ============================================================================

-- @name q1_bot_vs_human_summary
-- Q1: Compare Human vs Bot traffic volume, bounce rate, conversion rate, and revenue.
-- Oracle difference: SQLite requires * 100.0 for float division; Oracle NUMBER division is float natively.
SELECT
    CASE
        WHEN s.is_bot = 1 THEN 'Bot Traffic'
        ELSE 'Human Traffic'
    END AS traffic_class,
    COUNT(*) AS total_sessions,
    SUM(s.page_views_count) AS total_events,
    SUM(s.is_bounce) AS bounce_sessions,
    ROUND(SUM(s.is_bounce) * 100.0 / NULLIF(COUNT(*), 0), 2) AS bounce_rate_pct,
    SUM(s.converted_flag) AS conversions,
    ROUND(SUM(s.converted_flag) * 100.0 / NULLIF(COUNT(*), 0), 2) AS conversion_rate_pct,
    ROUND(SUM(s.session_revenue_usd), 2) AS total_revenue_usd
FROM fact_sessions s
GROUP BY
    CASE
        WHEN s.is_bot = 1 THEN 'Bot Traffic'
        ELSE 'Human Traffic'
    END
ORDER BY total_sessions DESC;

-- @name q2_monthly_trend_lag
-- Q2: Monthly human session trend, bounce rate, revenue, and MoM change using LAG().
-- Oracle difference: Replace SUBSTR(d.full_date, 1, 7) with TO_CHAR(d.full_date, 'YYYY-MM').
WITH monthly AS (
    SELECT
        d.year,
        d.month,
        d.month_name,
        SUBSTR(d.full_date, 1, 7) AS year_month,
        COUNT(*) AS human_sessions,
        SUM(s.is_bounce) AS bounce_sessions,
        ROUND(SUM(s.is_bounce) * 100.0 / NULLIF(COUNT(*), 0), 2) AS bounce_rate_pct,
        SUM(s.converted_flag) AS conversions,
        ROUND(SUM(s.converted_flag) * 100.0 / NULLIF(COUNT(*), 0), 2) AS conversion_rate_pct,
        ROUND(SUM(s.session_revenue_usd), 2) AS revenue_usd
    FROM fact_sessions s
    JOIN dim_date d ON s.date_key = d.date_key
    WHERE s.is_bot = 0
    GROUP BY d.year, d.month, d.month_name, SUBSTR(d.full_date, 1, 7)
)
SELECT
    year_month,
    month_name,
    human_sessions,
    LAG(human_sessions) OVER (ORDER BY year, month) AS prev_month_sessions,
    ROUND(
        (human_sessions - LAG(human_sessions) OVER (ORDER BY year, month)) * 100.0
        / NULLIF(LAG(human_sessions) OVER (ORDER BY year, month), 0),
        2
    ) AS mom_session_growth_pct,
    bounce_rate_pct,
    conversions,
    conversion_rate_pct,
    revenue_usd,
    LAG(revenue_usd) OVER (ORDER BY year, month) AS prev_month_revenue_usd
FROM monthly
ORDER BY year, month;

-- @name q3_traffic_source_performance
-- Q3: Acquisition channel performance with CASE-based conversion tiering (Human traffic).
-- Oracle difference: Identical syntax; Oracle supports NVL(x, 0) as an alternative to COALESCE(x, 0).
SELECT
    ts.traffic_source_name,
    ts.channel_group,
    COUNT(*) AS human_sessions,
    ROUND(AVG(s.session_duration_sec), 1) AS avg_duration_sec,
    ROUND(SUM(s.is_bounce) * 100.0 / NULLIF(COUNT(*), 0), 2) AS bounce_rate_pct,
    SUM(s.converted_flag) AS conversions,
    ROUND(SUM(s.converted_flag) * 100.0 / NULLIF(COUNT(*), 0), 2) AS conversion_rate_pct,
    ROUND(SUM(s.session_revenue_usd), 2) AS revenue_usd,
    CASE
        WHEN SUM(s.converted_flag) * 100.0 / NULLIF(COUNT(*), 0) >= 8.0 THEN 'High Converting'
        WHEN SUM(s.converted_flag) * 100.0 / NULLIF(COUNT(*), 0) >= 5.0 THEN 'Medium Converting'
        ELSE 'Needs Optimization'
    END AS channel_tier
FROM fact_sessions s
JOIN dim_traffic_source ts ON s.traffic_source_id = ts.traffic_source_id
WHERE s.is_bot = 0
GROUP BY ts.traffic_source_name, ts.channel_group
ORDER BY revenue_usd DESC;

-- @name q4_conversion_funnel
-- Q4: 5-step human conversion funnel counts and step-to-overall conversion rates.
-- Oracle difference: SQLite uses UNION ALL without FROM DUAL; Oracle requires FROM DUAL on literal SELECTs.
WITH funnel_base AS (
    SELECT
        COUNT(*) AS total_human_sessions,
        SUM(CASE WHEN max_funnel_step >= 1 THEN 1 ELSE 0 END) AS step1_visit,
        SUM(CASE WHEN max_funnel_step >= 2 THEN 1 ELSE 0 END) AS step2_product_view,
        SUM(CASE WHEN max_funnel_step >= 3 THEN 1 ELSE 0 END) AS step3_add_to_cart,
        SUM(CASE WHEN max_funnel_step >= 4 THEN 1 ELSE 0 END) AS step4_begin_checkout,
        SUM(CASE WHEN converted_flag = 1 THEN 1 ELSE 0 END) AS step5_purchase
    FROM fact_sessions
    WHERE is_bot = 0
)
SELECT 1 AS step_order, '1. Landing / Visit' AS funnel_stage, step1_visit AS sessions_reached,
       ROUND(step1_visit * 100.0 / NULLIF(total_human_sessions, 0), 2) AS pct_of_human_sessions FROM funnel_base
UNION ALL
SELECT 2, '2. Product View', step2_product_view,
       ROUND(step2_product_view * 100.0 / NULLIF(total_human_sessions, 0), 2) FROM funnel_base
UNION ALL
SELECT 3, '3. Add to Cart', step3_add_to_cart,
       ROUND(step3_add_to_cart * 100.0 / NULLIF(total_human_sessions, 0), 2) FROM funnel_base
UNION ALL
SELECT 4, '4. Begin Checkout', step4_begin_checkout,
       ROUND(step4_begin_checkout * 100.0 / NULLIF(total_human_sessions, 0), 2) FROM funnel_base
UNION ALL
SELECT 5, '5. Purchase', step5_purchase,
       ROUND(step5_purchase * 100.0 / NULLIF(total_human_sessions, 0), 2) FROM funnel_base
ORDER BY step_order;

-- @name q5_top_10_pages
-- Q5: Top 10 pages by human event views, distinct sessions, and average time on page.
-- Oracle difference: Replace LIMIT 10 with FETCH FIRST 10 ROWS ONLY (Oracle 12c+).
SELECT
    p.page_id,
    p.page_url,
    p.page_category,
    p.funnel_step,
    COUNT(*) AS human_page_views,
    COUNT(DISTINCT e.session_id) AS unique_human_sessions,
    ROUND(AVG(e.time_on_page_sec), 1) AS avg_time_on_page_sec,
    ROUND(SUM(e.revenue_usd), 2) AS attributed_revenue_usd
FROM fact_events e
JOIN dim_pages p ON e.page_id = p.page_id
WHERE e.is_bot_event = 0
GROUP BY p.page_id, p.page_url, p.page_category, p.funnel_step
ORDER BY human_page_views DESC
LIMIT 10;

-- @name q6_regional_and_segment_breakdown
-- Q6: Human sessions, bounce rate, conversion rate, and revenue by region and user segment.
-- Oracle difference: Identical ANSI SQL JOIN/GROUP BY syntax.
SELECT
    u.region,
    u.user_segment,
    COUNT(*) AS human_sessions,
    ROUND(SUM(s.is_bounce) * 100.0 / NULLIF(COUNT(*), 0), 2) AS bounce_rate_pct,
    SUM(s.converted_flag) AS conversions,
    ROUND(SUM(s.converted_flag) * 100.0 / NULLIF(COUNT(*), 0), 2) AS conversion_rate_pct,
    ROUND(SUM(s.session_revenue_usd), 2) AS revenue_usd
FROM fact_sessions s
JOIN dim_users u ON s.user_id = u.user_id
WHERE s.is_bot = 0
GROUP BY u.region, u.user_segment
ORDER BY u.region, revenue_usd DESC;

-- @name q7_device_and_daytype_behaviour
-- Q7: Device type and Weekday vs Weekend engagement comparison (Human sessions).
-- Oracle difference: Identical CASE expression and GROUP BY; * 100.0 optional in Oracle.
SELECT
    s.device_type,
    CASE
        WHEN d.is_weekend = 1 THEN 'Weekend'
        ELSE 'Weekday'
    END AS day_type,
    COUNT(*) AS human_sessions,
    ROUND(AVG(s.page_views_count), 2) AS avg_pages_per_session,
    ROUND(AVG(s.session_duration_sec), 1) AS avg_duration_sec,
    ROUND(SUM(s.is_bounce) * 100.0 / NULLIF(COUNT(*), 0), 2) AS bounce_rate_pct,
    ROUND(SUM(s.converted_flag) * 100.0 / NULLIF(COUNT(*), 0), 2) AS conversion_rate_pct
FROM fact_sessions s
JOIN dim_date d ON s.date_key = d.date_key
WHERE s.is_bot = 0
GROUP BY
    s.device_type,
    CASE
        WHEN d.is_weekend = 1 THEN 'Weekend'
        ELSE 'Weekday'
    END
ORDER BY s.device_type, day_type;
