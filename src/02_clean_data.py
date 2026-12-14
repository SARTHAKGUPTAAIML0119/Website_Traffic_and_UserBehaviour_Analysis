"""
02_clean_data.py
Reads raw CSVs from data/raw/, applies documented data-quality fixes without
silent drops, normalizes multi-timezone timestamps to UTC, performs 30-minute
inactivity sessionisation, flags bot traffic, and writes star-schema CSVs to
data/clean/ plus audit logs to reports/data_quality_log.csv.
"""

from __future__ import annotations

import os
import re
import pandas as pd
import numpy as np

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW_DIR = os.path.join(BASE_DIR, "data", "raw")
CLEAN_DIR = os.path.join(BASE_DIR, "data", "clean")
REPORTS_DIR = os.path.join(BASE_DIR, "reports")

SESSION_TIMEOUT_SEC = 1800  # 30 minutes inactivity timeout
BOT_UA_PATTERN = re.compile(r"Googlebot|Bingbot|HeadlessChrome|python-requests|curl|spider|crawler", re.IGNORECASE)


def clean_users(raw_users: pd.DataFrame, log_entries: list[dict]) -> pd.DataFrame:
    df = raw_users.copy()

    # Rule 1: Deduplicate user_id keeping first occurrence
    dup_mask = df.duplicated(subset=["user_id"], keep="first")
    log_entries.append({
        "issue": "Duplicate user rows in raw_users",
        "rule_applied": "Drop duplicate user_id rows keeping first occurrence",
        "rows_affected": int(dup_mask.sum()),
    })
    df = df.loc[~dup_mask].copy()

    # Rule 2: Standardize country text
    country_map = {
        "india": "India",
        "u.s.": "United States",
        "us": "United States",
        "united states": "United States",
        "uk": "United Kingdom",
        "united kingdom": "United Kingdom",
        "germany": "Germany",
        "canada": "Canada",
        "au": "Australia",
        "australia": "Australia",
    }
    country_clean = df["country"].astype(str).str.strip().str.lower().map(country_map).fillna(df["country"].astype(str).str.strip())
    changed_country = int((df["country"].astype(str) != country_clean).sum())
    df["country"] = country_clean
    log_entries.append({
        "issue": "Inconsistent country casing/abbreviations",
        "rule_applied": "Trim whitespace and map country aliases to canonical full names",
        "rows_affected": changed_country,
    })

    # Rule 3: Backfill missing region from canonical country
    region_lookup = {
        "India": "APAC",
        "Australia": "APAC",
        "United States": "North America",
        "Canada": "North America",
        "United Kingdom": "Europe",
        "Germany": "Europe",
    }
    missing_reg = df["region"].isna()
    df.loc[missing_reg, "region"] = df.loc[missing_reg, "country"].map(region_lookup)
    log_entries.append({
        "issue": "Missing region in raw_users",
        "rule_applied": "Backfill null region deterministically from standardized country",
        "rows_affected": int(missing_reg.sum()),
    })

    # Rule 4: Standardize user_segment text
    seg_map = {"new": "New", "returning": "Returning", "vip": "VIP"}
    seg_clean = df["user_segment"].astype(str).str.strip().str.lower().map(seg_map).fillna("New")
    changed_seg = int((df["user_segment"].astype(str) != seg_clean).sum())
    df["user_segment"] = seg_clean
    log_entries.append({
        "issue": "Inconsistent user_segment casing/spacing",
        "rule_applied": "Trim whitespace and standardize user_segment to New, Returning, or VIP",
        "rows_affected": changed_seg,
    })

    # Rule 5: Parse mixed signup_date formats and impute missing dates
    null_sd = df["signup_date"].isna()
    parsed_iso = pd.to_datetime(df["signup_date"], format="%Y-%m-%d", errors="coerce")
    need_dmy = parsed_iso.isna() & df["signup_date"].notna()
    parsed_dmy = pd.to_datetime(df.loc[need_dmy, "signup_date"], format="%d/%m/%Y", errors="coerce")
    parsed_iso.loc[need_dmy] = parsed_dmy
    fixed_fmt_count = int(need_dmy.sum())
    null_sd_count = int(null_sd.sum())
    parsed_iso = parsed_iso.fillna(pd.Timestamp("2024-01-01"))
    df["signup_date"] = parsed_iso.dt.strftime("%Y-%m-%d")
    log_entries.append({
        "issue": "Mixed or missing signup_date formats",
        "rule_applied": "Parse DD/MM/YYYY to YYYY-MM-DD and impute missing signup_date with 2024-01-01",
        "rows_affected": fixed_fmt_count + null_sd_count,
    })

    return df.sort_values("user_id").reset_index(drop=True)


def clean_pages(raw_pages: pd.DataFrame, log_entries: list[dict]) -> pd.DataFrame:
    df = raw_pages.copy()
    dup_mask = df.duplicated(subset=["page_id"], keep="first")
    df = df.loc[~dup_mask].copy()
    df["page_category"] = df["page_category"].astype(str).str.strip()
    log_entries.append({
        "issue": "Duplicate/inconsistent page rows in raw_pages",
        "rule_applied": "Deduplicate on page_id keeping first canonical row and trim page_category",
        "rows_affected": int(dup_mask.sum()),
    })
    return df.sort_values("page_id").reset_index(drop=True)


def clean_and_sessionise_events(
    raw_events: pd.DataFrame,
    dim_users: pd.DataFrame,
    dim_pages: pd.DataFrame,
    log_entries: list[dict],
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    df = raw_events.copy()

    # Rule 7: Remove exact duplicate event_id rows
    dup_mask = df.duplicated(subset=["event_id"], keep="first")
    log_entries.append({
        "issue": "Exact duplicate event rows in raw_events",
        "rule_applied": "Deduplicate on event_id keeping first occurrence",
        "rows_affected": int(dup_mask.sum()),
    })
    df = df.loc[~dup_mask].copy()

    # Rule 8 & 9: Quarantine orphan events (missing user_id or invalid page_id) instead of silently dropping
    valid_users = set(dim_users["user_id"])
    valid_pages = set(dim_pages["page_id"])

    missing_usr_mask = df["user_id"].isna() | (~df["user_id"].isin(valid_users))
    bad_page_mask = (~missing_usr_mask) & (df["page_id"].isna() | (~df["page_id"].isin(valid_pages)))

    quarantine_parts = []
    if missing_usr_mask.any():
        q1 = df.loc[missing_usr_mask].copy()
        q1["quarantine_reason"] = "missing_or_unknown_user_id"
        quarantine_parts.append(q1)
    if bad_page_mask.any():
        q2 = df.loc[bad_page_mask].copy()
        q2["quarantine_reason"] = "invalid_page_id"
        quarantine_parts.append(q2)

    quarantined = pd.concat(quarantine_parts, ignore_index=True) if quarantine_parts else pd.DataFrame()

    log_entries.append({
        "issue": "Missing or unknown user_id in raw_events",
        "rule_applied": "Route orphan user events to quarantined_events.csv (no silent drop)",
        "rows_affected": int(missing_usr_mask.sum()),
    })
    log_entries.append({
        "issue": "Invalid page_id (e.g. PG_99) in raw_events",
        "rule_applied": "Route invalid page events to quarantined_events.csv (no silent drop)",
        "rows_affected": int(bad_page_mask.sum()),
    })

    df = df.loc[~(missing_usr_mask | bad_page_mask)].copy()

    # Rule 10: Normalize mixed timezone timestamps to UTC
    ts_utc = pd.to_datetime(df["event_timestamp"], format="ISO8601", utc=True)
    log_entries.append({
        "issue": "Mixed local timezone offsets in event_timestamp",
        "rule_applied": "Parse ISO-8601 offsets (+05:30, -05:00, Z) and normalize all events to UTC",
        "rows_affected": int(len(df)),
    })
    df["event_ts_utc_dt"] = ts_utc

    # Rule 11: Standardize & impute traffic_source
    src_map = {
        "organic search": "Organic Search",
        "paid_search": "Paid Search",
        "paid search": "Paid Search",
        "social": "Social Media",
        "social media": "Social Media",
        "email": "Email",
        "direct": "Direct",
        "referral": "Referral",
    }
    null_src = df["traffic_source"].isna()
    raw_src_str = df["traffic_source"].fillna("Direct").astype(str)
    clean_src = raw_src_str.str.strip().str.lower().map(src_map).fillna("Direct")
    changed_src = int((df["traffic_source"].fillna("__NA__") != clean_src).sum())
    df["traffic_source"] = clean_src
    log_entries.append({
        "issue": "Missing or inconsistently formatted traffic_source",
        "rule_applied": "Trim/normalize channel aliases and impute null traffic_source as Direct",
        "rows_affected": changed_src,
    })

    # Rule 12: Standardize & impute device_type
    dev_map = {"desktop": "Desktop", "mobile": "Mobile", "tablet": "Tablet"}
    clean_dev = df["device_type"].fillna("Desktop").astype(str).str.strip().str.lower().map(dev_map).fillna("Desktop")
    changed_dev = int((df["device_type"].fillna("__NA__") != clean_dev).sum())
    df["device_type"] = clean_dev
    log_entries.append({
        "issue": "Missing or inconsistently cased device_type",
        "rule_applied": "Trim/title-case device_type and impute nulls as Desktop",
        "rows_affected": changed_dev,
    })

    # Rule 13: Standardize event_type
    clean_evt = df["event_type"].astype(str).str.strip().str.lower()
    changed_evt = int((df["event_type"].astype(str) != clean_evt).sum())
    df["event_type"] = clean_evt
    log_entries.append({
        "issue": "Inconsistent event_type casing/whitespace",
        "rule_applied": "Trim whitespace and lowercase event_type values",
        "rows_affected": changed_evt,
    })

    # Rule 14, 15, 16: time_on_page_sec nulls, negatives, outliers
    null_top = df["time_on_page_sec"].isna()
    log_entries.append({
        "issue": "Missing time_on_page_sec",
        "rule_applied": "Impute null time_on_page_sec values with 0 seconds",
        "rows_affected": int(null_top.sum()),
    })
    df["time_on_page_sec"] = df["time_on_page_sec"].fillna(0.0)

    neg_top = df["time_on_page_sec"] < 0
    log_entries.append({
        "issue": "Negative time_on_page_sec",
        "rule_applied": "Clamp negative time_on_page_sec values to 0 seconds",
        "rows_affected": int(neg_top.sum()),
    })
    df.loc[neg_top, "time_on_page_sec"] = 0.0

    out_top = df["time_on_page_sec"] > SESSION_TIMEOUT_SEC
    log_entries.append({
        "issue": "Extreme outlier time_on_page_sec (>1800s)",
        "rule_applied": "Cap time_on_page_sec at 1800 seconds (30-min session cap)",
        "rows_affected": int(out_top.sum()),
    })
    df.loc[out_top, "time_on_page_sec"] = float(SESSION_TIMEOUT_SEC)
    df["time_on_page_sec"] = df["time_on_page_sec"].round().astype(int)

    # Rule 17: Negative revenue_usd
    neg_rev = df["revenue_usd"].fillna(0.0) < 0
    log_entries.append({
        "issue": "Negative revenue_usd values",
        "rule_applied": "Replace negative revenue_usd values with 0.0",
        "rows_affected": int(neg_rev.sum()),
    })
    df["revenue_usd"] = df["revenue_usd"].fillna(0.0)
    df.loc[neg_rev, "revenue_usd"] = 0.0
    df.loc[df["event_type"] != "purchase", "revenue_usd"] = 0.0

    # --- Sessionisation (30-minute inactivity window in UTC per user_id) ---
    df = df.sort_values(["user_id", "event_ts_utc_dt", "event_id"]).reset_index(drop=True)
    df["prev_ts"] = df.groupby("user_id")["event_ts_utc_dt"].shift(1)
    df["gap_sec"] = (df["event_ts_utc_dt"] - df["prev_ts"]).dt.total_seconds()
    df["is_new_session"] = df["prev_ts"].isna() | (df["gap_sec"] > SESSION_TIMEOUT_SEC)
    df["session_num"] = df["is_new_session"].cumsum()
    df["session_id"] = df["session_num"].map(lambda n: f"SES_{n:06d}")
    df["event_seq_in_session"] = df.groupby("session_id").cumcount() + 1

    # Merge funnel_step from dim_pages
    page_step_map = dim_pages.set_index("page_id")["funnel_step"].to_dict()
    df["funnel_step"] = df["page_id"].map(page_step_map).astype(int)

    # Bot detection (User-Agent regex OR high-velocity automated burst > 30 events in <= 60s)
    df["is_bot_ua"] = df["user_agent"].astype(str).str.contains(BOT_UA_PATTERN, regex=True).astype(int)
    sess_stats_tmp = df.groupby("session_id").agg(
        evt_cnt=("event_id", "count"),
        s_start=("event_ts_utc_dt", "min"),
        s_end=("event_ts_utc_dt", "max"),
        any_bot_ua=("is_bot_ua", "max"),
    )
    sess_stats_tmp["span_sec"] = (sess_stats_tmp["s_end"] - sess_stats_tmp["s_start"]).dt.total_seconds()
    sess_stats_tmp["is_bot_velocity"] = ((sess_stats_tmp["evt_cnt"] > 30) & (sess_stats_tmp["span_sec"] <= 60)).astype(int)
    sess_stats_tmp["is_bot"] = ((sess_stats_tmp["any_bot_ua"] == 1) | (sess_stats_tmp["is_bot_velocity"] == 1)).astype(int)
    bot_sess_map = sess_stats_tmp["is_bot"].to_dict()
    df["is_bot_event"] = df["session_id"].map(bot_sess_map).astype(int)

    log_entries.append({
        "issue": "Bot/crawler traffic mixed with human events",
        "rule_applied": "Flag bot user-agents or >30 events/min bursts with is_bot=1 (retained for ops reporting)",
        "rows_affected": int((df["is_bot_event"] == 1).sum()),
    })

    # Map traffic_source_id
    dim_traffic_source = pd.DataFrame([
        ("SRC_01", "Organic Search", "Organic"),
        ("SRC_02", "Paid Search", "Paid"),
        ("SRC_03", "Social Media", "Social"),
        ("SRC_04", "Email", "Owned/CRM"),
        ("SRC_05", "Direct", "Direct"),
        ("SRC_06", "Referral", "Referral"),
    ], columns=["traffic_source_id", "traffic_source_name", "channel_group"])
    src_id_map = dim_traffic_source.set_index("traffic_source_name")["traffic_source_id"].to_dict()
    df["traffic_source_id"] = df["traffic_source"].map(src_id_map)
    df["date_key"] = df["event_ts_utc_dt"].dt.strftime("%Y%m%d").astype(int)
    df["event_ts_utc"] = df["event_ts_utc_dt"].dt.strftime("%Y-%m-%d %H:%M:%S")

    # Build fact_sessions
    df_sorted = df.sort_values(["session_id", "event_seq_in_session"])
    fact_sessions = df_sorted.groupby("session_id", as_index=False).agg(
        user_id=("user_id", "first"),
        date_key=("date_key", "first"),
        traffic_source_id=("traffic_source_id", "first"),
        entry_page_id=("page_id", "first"),
        exit_page_id=("page_id", "last"),
        device_type=("device_type", "first"),
        session_start_dt=("event_ts_utc_dt", "min"),
        session_end_dt=("event_ts_utc_dt", "max"),
        page_views_count=("event_id", "count"),
        is_bot=("is_bot_event", "max"),
        max_funnel_step=("funnel_step", "max"),
        converted_flag=("event_type", lambda s: int((s == "purchase").any())),
        session_revenue_usd=("revenue_usd", "sum"),
    )
    fact_sessions["session_duration_sec"] = (
        fact_sessions["session_end_dt"] - fact_sessions["session_start_dt"]
    ).dt.total_seconds().round().astype(int)
    fact_sessions["is_bounce"] = (
        (fact_sessions["page_views_count"] == 1) & (fact_sessions["converted_flag"] == 0)
    ).astype(int)
    fact_sessions["session_start_utc"] = fact_sessions["session_start_dt"].dt.strftime("%Y-%m-%d %H:%M:%S")
    fact_sessions["session_end_utc"] = fact_sessions["session_end_dt"].dt.strftime("%Y-%m-%d %H:%M:%S")
    fact_sessions["session_revenue_usd"] = fact_sessions["session_revenue_usd"].round(2)

    fact_sessions = fact_sessions[
        [
            "session_id",
            "user_id",
            "date_key",
            "traffic_source_id",
            "entry_page_id",
            "exit_page_id",
            "device_type",
            "session_start_utc",
            "session_end_utc",
            "session_duration_sec",
            "page_views_count",
            "is_bounce",
            "is_bot",
            "max_funnel_step",
            "converted_flag",
            "session_revenue_usd",
        ]
    ]

    fact_events = df_sorted[
        [
            "event_id",
            "session_id",
            "user_id",
            "page_id",
            "date_key",
            "traffic_source_id",
            "event_ts_utc",
            "event_type",
            "device_type",
            "time_on_page_sec",
            "revenue_usd",
            "is_bot_event",
            "event_seq_in_session",
        ]
    ].copy()

    # Export manual session verification sample (USR_0001, USR_0002 + 8 sample users)
    sample_users = ["USR_0001", "USR_0002"] + sorted(df["user_id"].unique())[:8]
    sample_users = list(dict.fromkeys(sample_users))[:10]
    ver = df_sorted[df_sorted["user_id"].isin(sample_users)].merge(
        fact_sessions[["session_id", "page_views_count", "is_bounce", "is_bot"]],
        on="session_id",
        how="left",
    )
    ver["new_session_reason"] = np.where(
        ver["prev_ts"].isna(),
        "First event for user",
        np.where(ver["gap_sec"] > SESSION_TIMEOUT_SEC, "Inactivity gap > 1800s", "Same session (<=1800s)"),
    )
    manual_ver = ver[
        [
            "user_id",
            "event_id",
            "event_timestamp",
            "event_ts_utc",
            "gap_sec",
            "new_session_reason",
            "session_id",
            "event_seq_in_session",
            "page_views_count",
            "is_bounce",
            "is_bot",
        ]
    ]

    return fact_events, fact_sessions, dim_traffic_source, quarantined, manual_ver


def build_dim_date(start_date: str = "2025-01-01", end_date: str = "2025-12-31") -> pd.DataFrame:
    dates = pd.date_range(start=start_date, end=end_date, freq="D")
    return pd.DataFrame(
        {
            "date_key": dates.strftime("%Y%m%d").astype(int),
            "full_date": dates.strftime("%Y-%m-%d"),
            "year": dates.year,
            "quarter": dates.quarter,
            "month": dates.month,
            "month_name": dates.strftime("%b"),
            "day_of_week": dates.dayofweek + 1,  # 1=Mon .. 7=Sun
            "day_name": dates.strftime("%a"),
            "is_weekend": (dates.dayofweek >= 5).astype(int),
        }
    )


def main() -> None:
    os.makedirs(CLEAN_DIR, exist_ok=True)
    os.makedirs(REPORTS_DIR, exist_ok=True)

    raw_users = pd.read_csv(os.path.join(RAW_DIR, "raw_users.csv"))
    raw_pages = pd.read_csv(os.path.join(RAW_DIR, "raw_pages.csv"))
    raw_events = pd.read_csv(os.path.join(RAW_DIR, "raw_events.csv"))

    log_entries: list[dict] = []
    dim_users = clean_users(raw_users, log_entries)
    dim_pages = clean_pages(raw_pages, log_entries)
    dim_date = build_dim_date("2025-01-01", "2025-12-31")

    fact_events, fact_sessions, dim_traffic_source, quarantined, manual_ver = clean_and_sessionise_events(
        raw_events, dim_users, dim_pages, log_entries
    )

    dim_users.to_csv(os.path.join(CLEAN_DIR, "dim_users.csv"), index=False)
    dim_pages.to_csv(os.path.join(CLEAN_DIR, "dim_pages.csv"), index=False)
    dim_date.to_csv(os.path.join(CLEAN_DIR, "dim_date.csv"), index=False)
    dim_traffic_source.to_csv(os.path.join(CLEAN_DIR, "dim_traffic_source.csv"), index=False)
    fact_sessions.to_csv(os.path.join(CLEAN_DIR, "fact_sessions.csv"), index=False)
    fact_events.to_csv(os.path.join(CLEAN_DIR, "fact_events.csv"), index=False)
    quarantined.to_csv(os.path.join(CLEAN_DIR, "quarantined_events.csv"), index=False)

    dq_log = pd.DataFrame(log_entries)
    dq_log.to_csv(os.path.join(REPORTS_DIR, "data_quality_log.csv"), index=False)
    dq_log.to_csv(os.path.join(CLEAN_DIR, "data_quality_log.csv"), index=False)
    manual_ver.to_csv(os.path.join(REPORTS_DIR, "manual_session_verification.csv"), index=False)

    print(f"Clean dim_users:     {len(dim_users):,} rows")
    print(f"Clean dim_pages:     {len(dim_pages):,} rows")
    print(f"Clean dim_date:      {len(dim_date):,} rows")
    print(f"Clean fact_sessions: {len(fact_sessions):,} rows")
    print(f"Clean fact_events:   {len(fact_events):,} rows")
    print(f"Quarantined events:  {len(quarantined):,} rows")
    print("\nData Quality Log:")
    print(dq_log.to_string(index=False))


if __name__ == "__main__":
    main()
