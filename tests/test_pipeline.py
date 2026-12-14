"""
tests/test_pipeline.py
Automated verification suite for Project 28: Website Traffic and User Behaviour Analysis.
Checks:
  1. No duplicate primary keys across dimensions & facts
  2. No missing required fields across dimensions & facts
  3. Valid value ranges on durations, revenue, flags, and funnel steps
  4. Python KPIs (reports/kpis.json) exactly match SQLite query totals
  5. Every fact row has a matching dimension row (referential integrity)
  6. Zero silent row drops (raw_events = clean + quarantined + duplicates)
  7. Domain edge cases: bot traffic, single-page bounce logic, timezone sessionisation

Prints PASS/FAIL per test case and saves reports/test_results.csv.
"""

from __future__ import annotations

import json
import os
import sqlite3
import pandas as pd

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW_DIR = os.path.join(BASE_DIR, "data", "raw")
CLEAN_DIR = os.path.join(BASE_DIR, "data", "clean")
DB_PATH = os.path.join(BASE_DIR, "data", "web_analytics.db")
REPORTS_DIR = os.path.join(BASE_DIR, "reports")


def run_all_tests() -> pd.DataFrame:
    dim_date = pd.read_csv(os.path.join(CLEAN_DIR, "dim_date.csv"))
    dim_users = pd.read_csv(os.path.join(CLEAN_DIR, "dim_users.csv"))
    dim_pages = pd.read_csv(os.path.join(CLEAN_DIR, "dim_pages.csv"))
    dim_source = pd.read_csv(os.path.join(CLEAN_DIR, "dim_traffic_source.csv"))
    fact_sessions = pd.read_csv(os.path.join(CLEAN_DIR, "fact_sessions.csv"))
    fact_events = pd.read_csv(os.path.join(CLEAN_DIR, "fact_events.csv"))
    quarantined = pd.read_csv(os.path.join(CLEAN_DIR, "quarantined_events.csv"))
    raw_events = pd.read_csv(os.path.join(RAW_DIR, "raw_events.csv"))
    dq_log = pd.read_csv(os.path.join(REPORTS_DIR, "data_quality_log.csv"))
    manual_ver = pd.read_csv(os.path.join(REPORTS_DIR, "manual_session_verification.csv"))

    with open(os.path.join(REPORTS_DIR, "kpis.json"), "r", encoding="utf-8") as f:
        kpis = json.load(f)

    results = []

    def record(test_id: str, test_name: str, passed: bool, details: str) -> None:
        status = "PASS" if passed else "FAIL"
        results.append({
            "test_id": test_id,
            "test_name": test_name,
            "status": status,
            "details": details,
        })
        print(f"[{status}] {test_id} - {test_name}: {details}")

    # TC01: No duplicate primary keys
    dup_counts = {
        "dim_date": int(dim_date["date_key"].duplicated().sum()),
        "dim_users": int(dim_users["user_id"].duplicated().sum()),
        "dim_pages": int(dim_pages["page_id"].duplicated().sum()),
        "dim_traffic_source": int(dim_source["traffic_source_id"].duplicated().sum()),
        "fact_sessions": int(fact_sessions["session_id"].duplicated().sum()),
        "fact_events": int(fact_events["event_id"].duplicated().sum()),
    }
    record(
        "TC01",
        "No duplicate primary keys",
        sum(dup_counts.values()) == 0,
        f"Duplicate key counts={dup_counts}",
    )

    # TC02: No missing required fields
    null_counts = {
        "dim_date": int(dim_date.isna().sum().sum()),
        "dim_users": int(dim_users.isna().sum().sum()),
        "dim_pages": int(dim_pages.isna().sum().sum()),
        "dim_traffic_source": int(dim_source.isna().sum().sum()),
        "fact_sessions": int(fact_sessions.isna().sum().sum()),
        "fact_events": int(fact_events.isna().sum().sum()),
    }
    record(
        "TC02",
        "No missing required fields",
        sum(null_counts.values()) == 0,
        f"Null cell counts={null_counts}",
    )

    # TC03: Valid value ranges
    valid_ranges = (
        (fact_events["time_on_page_sec"].between(0, 1800).all())
        and (fact_events["revenue_usd"] >= 0).all()
        and (fact_sessions["session_duration_sec"] >= 0).all()
        and (fact_sessions["page_views_count"] >= 1).all()
        and (fact_sessions["session_revenue_usd"] >= 0).all()
        and (fact_sessions["is_bounce"].isin([0, 1]).all())
        and (fact_sessions["is_bot"].isin([0, 1]).all())
        and (fact_sessions["max_funnel_step"].between(0, 5).all())
    )
    record(
        "TC03",
        "Valid numeric and categorical value ranges",
        bool(valid_ranges),
        "All durations [0..1800], revenue >= 0, flags in {0,1}, funnel_step in [0..5]",
    )

    # TC04: Python KPI totals equal SQL totals
    conn = sqlite3.connect(DB_PATH)
    try:
        sql_summary = pd.read_sql_query(
            """
            SELECT
                COUNT(*) AS total_sessions_all,
                SUM(CASE WHEN is_bot = 0 THEN 1 ELSE 0 END) AS human_sessions,
                SUM(CASE WHEN is_bot = 1 THEN 1 ELSE 0 END) AS bot_sessions,
                SUM(CASE WHEN is_bot = 0 THEN is_bounce ELSE 0 END) AS human_bounces,
                SUM(CASE WHEN is_bot = 0 THEN converted_flag ELSE 0 END) AS human_conversions,
                ROUND(SUM(CASE WHEN is_bot = 0 THEN session_revenue_usd ELSE 0 END), 2) AS total_revenue_usd
            FROM fact_sessions
            """,
            conn,
        ).iloc[0]
    finally:
        conn.close()

    py_vs_sql_match = (
        int(sql_summary["total_sessions_all"]) == int(kpis["total_sessions_all"])
        and int(sql_summary["human_sessions"]) == int(kpis["human_sessions"])
        and int(sql_summary["bot_sessions"]) == int(kpis["bot_sessions"])
        and int(sql_summary["human_bounces"]) == int(kpis["human_bounce_sessions"])
        and int(sql_summary["human_conversions"]) == int(kpis["human_conversions"])
        and abs(float(sql_summary["total_revenue_usd"]) - float(kpis["total_revenue_usd"])) < 0.01
    )
    record(
        "TC04",
        "Python totals equal SQL totals",
        py_vs_sql_match,
        (
            f"HumanSess Py={kpis['human_sessions']}/SQL={int(sql_summary['human_sessions'])}, "
            f"Rev Py={kpis['total_revenue_usd']}/SQL={float(sql_summary['total_revenue_usd'])}"
        ),
    )

    # TC05: Every fact row has a matching dimension row (Referential Integrity)
    orphan_checks = {
        "sess_user": int((~fact_sessions["user_id"].isin(dim_users["user_id"])).sum()),
        "sess_date": int((~fact_sessions["date_key"].isin(dim_date["date_key"])).sum()),
        "sess_src": int((~fact_sessions["traffic_source_id"].isin(dim_source["traffic_source_id"])).sum()),
        "sess_entry_pg": int((~fact_sessions["entry_page_id"].isin(dim_pages["page_id"])).sum()),
        "sess_exit_pg": int((~fact_sessions["exit_page_id"].isin(dim_pages["page_id"])).sum()),
        "evt_sess": int((~fact_events["session_id"].isin(fact_sessions["session_id"])).sum()),
        "evt_user": int((~fact_events["user_id"].isin(dim_users["user_id"])).sum()),
        "evt_page": int((~fact_events["page_id"].isin(dim_pages["page_id"])).sum()),
        "evt_date": int((~fact_events["date_key"].isin(dim_date["date_key"])).sum()),
        "evt_src": int((~fact_events["traffic_source_id"].isin(dim_source["traffic_source_id"])).sum()),
    }
    record(
        "TC05",
        "Every fact row has a matching dimension row",
        sum(orphan_checks.values()) == 0,
        f"Orphan FK counts={orphan_checks}",
    )

    # TC06: Zero silent row drops (Row conservation check)
    dup_evt_logged = int(dq_log.loc[dq_log["issue"] == "Exact duplicate event rows in raw_events", "rows_affected"].sum())
    reconciled = len(fact_events) + len(quarantined) + dup_evt_logged == len(raw_events)
    record(
        "TC06",
        "No silent row drops (row conservation)",
        reconciled,
        f"raw={len(raw_events)} == clean({len(fact_events)}) + quarantined({len(quarantined)}) + dups({dup_evt_logged})",
    )

    # TC07: Bot traffic test case
    bot_df = fact_sessions[fact_sessions["is_bot"] == 1]
    bot_ok = len(bot_df) > 0 and int(bot_df["converted_flag"].sum()) == 0
    record(
        "TC07",
        "Bot traffic detection and isolation",
        bot_ok,
        f"Bot sessions={len(bot_df)}, Bot conversions={int(bot_df['converted_flag'].sum())}",
    )

    # TC08: Single-page bounce session test case
    expected_bounce = ((fact_sessions["page_views_count"] == 1) & (fact_sessions["converted_flag"] == 0)).astype(int)
    bounce_ok = bool((fact_sessions["is_bounce"] == expected_bounce).all()) and int(fact_sessions["is_bounce"].sum()) > 0
    record(
        "TC08",
        "Single-page bounce flag integrity",
        bounce_ok,
        f"Total bounce sessions={int(fact_sessions['is_bounce'].sum())}",
    )

    # TC09: Timezone normalization & 30-min sessionisation manual fixture check
    u1 = manual_ver[(manual_ver["user_id"] == "USR_0001") & (manual_ver["event_timestamp"].str.contains("2025-12-2"))]
    u2 = manual_ver[(manual_ver["user_id"] == "USR_0002") & (manual_ver["event_timestamp"].str.contains("2025-12-29"))]
    tz_ok = (len(u1) == 3 and u1["session_id"].nunique() == 2) and (len(u2) == 2 and u2["session_id"].nunique() == 1)
    record(
        "TC09",
        "Timezone normalization and 30-min session split",
        tz_ok,
        f"USR_0001 midnight-crossing events={len(u1)}->sessions={u1['session_id'].nunique()}; USR_0002 mixed-TZ events={len(u2)}->sessions={u2['session_id'].nunique()}",
    )

    res_df = pd.DataFrame(results)
    os.makedirs(REPORTS_DIR, exist_ok=True)
    out_path = os.path.join(REPORTS_DIR, "test_results.csv")
    res_df.to_csv(out_path, index=False)
    print(f"\nSaved test results to {out_path} ({(res_df['status'] == 'PASS').sum()}/{len(res_df)} PASSED)")
    return res_df


def test_pipeline_pytest() -> None:
    res_df = run_all_tests()
    assert (res_df["status"] == "PASS").all(), "One or more pipeline tests failed!"


if __name__ == "__main__":
    df_out = run_all_tests()
    if not (df_out["status"] == "PASS").all():
        raise SystemExit(1)
