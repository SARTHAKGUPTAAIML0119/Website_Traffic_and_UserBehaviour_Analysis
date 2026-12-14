"""
01_generate_data.py
Generates a deterministic synthetic web clickstream dataset (seed=42) for
Project 28: Website Traffic and User Behaviour Analysis.

Outputs into data/raw/:
  - raw_users.csv
  - raw_pages.csv
  - raw_events.csv

Injects realistic data-quality issues (duplicates, missing values, invalid values,
inconsistent text) plus domain-specific test cases (bot traffic, single-page sessions,
and multi-timezone timestamps).
"""

from __future__ import annotations

import os
from datetime import datetime, timedelta, timezone
import numpy as np
import pandas as pd

SEED = 42
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW_DIR = os.path.join(BASE_DIR, "data", "raw")


def parse_offset(offset_str: str) -> timezone:
    """Convert '+05:30' or '-05:00' into a datetime.timezone object."""
    sign = 1 if offset_str[0] == "+" else -1
    hh, mm = map(int, offset_str[1:].split(":"))
    return timezone(timedelta(hours=sign * hh, minutes=sign * mm))


def generate_users(rng: np.random.Generator, n_users: int = 1200) -> pd.DataFrame:
    country_meta = [
        ("India", "APAC", "+05:30", 0.30),
        ("United States", "North America", "-05:00", 0.25),
        ("United Kingdom", "Europe", "+00:00", 0.14),
        ("Germany", "Europe", "+01:00", 0.11),
        ("Canada", "North America", "-05:00", 0.10),
        ("Australia", "APAC", "+10:00", 0.10),
    ]
    countries = [c[0] for c in country_meta]
    probs = [c[3] for c in country_meta]
    region_map = {c[0]: c[1] for c in country_meta}
    tz_map = {c[0]: c[2] for c in country_meta}

    chosen_countries = rng.choice(countries, size=n_users, p=probs)
    segments = rng.choice(["New", "Returning", "VIP"], size=n_users, p=[0.48, 0.38, 0.14])

    base_signup = datetime(2024, 1, 1)
    signup_offsets = rng.integers(0, 500, size=n_users)
    signup_dates = [(base_signup + timedelta(days=int(d))).strftime("%Y-%m-%d") for d in signup_offsets]

    df = pd.DataFrame(
        {
            "user_id": [f"USR_{i:04d}" for i in range(1, n_users + 1)],
            "country": chosen_countries,
            "region": [region_map[c] for c in chosen_countries],
            "signup_date": signup_dates,
            "user_segment": segments,
            "timezone_offset": [tz_map[c] for c in chosen_countries],
        }
    )

    # Inject inconsistent text in country
    messy_country = {
        "India": "india",
        "United States": "U.S.",
        "United Kingdom": " uk ",
        "Germany": "GERMANY",
        "Canada": "canada ",
        "Australia": "AU",
    }
    idx_country = rng.choice(df.index, size=45, replace=False)
    df.loc[idx_country, "country"] = df.loc[idx_country, "country"].map(messy_country)

    # Inject inconsistent text in user_segment
    idx_seg = rng.choice(df.index, size=35, replace=False)
    df.loc[idx_seg, "user_segment"] = df.loc[idx_seg, "user_segment"].map(
        {"New": "new ", "Returning": "returning", "VIP": " vip"}
    )

    # Inject missing region (12 rows)
    idx_reg = rng.choice(df.index, size=12, replace=False)
    df.loc[idx_reg, "region"] = np.nan

    # Inject missing signup_date (20 rows) and DD/MM/YYYY format (30 rows)
    idx_sd_null = rng.choice(df.index, size=20, replace=False)
    df.loc[idx_sd_null, "signup_date"] = np.nan
    remaining = df.index.difference(idx_sd_null)
    idx_sd_fmt = rng.choice(remaining, size=30, replace=False)
    df.loc[idx_sd_fmt, "signup_date"] = pd.to_datetime(df.loc[idx_sd_fmt, "signup_date"]).dt.strftime("%d/%m/%Y")

    # Inject 15 duplicate user rows
    dups = df.sample(n=15, random_state=SEED)
    df = pd.concat([df, dups], ignore_index=True)
    return df


def generate_pages() -> pd.DataFrame:
    pages = [
        ("PG_01", "/", "Landing", 1),
        ("PG_02", "/products", "Catalog", 1),
        ("PG_03", "/products/analytics-pro", "Product", 2),
        ("PG_04", "/products/cloud-sync", "Product", 2),
        ("PG_05", "/pricing", "Pricing", 2),
        ("PG_06", "/cart", "Funnel_Cart", 3),
        ("PG_07", "/checkout", "Funnel_Checkout", 4),
        ("PG_08", "/order-confirmation", "Conversion", 5),
        ("PG_09", "/blog", "Content", 1),
        ("PG_10", "/blog/web-analytics-guide", "Content", 1),
        ("PG_11", "/support", "Support", 0),
        ("PG_12", "/about", "Company", 0),
    ]
    df = pd.DataFrame(pages, columns=["page_id", "page_url", "page_category", "funnel_step"])
    # Inject inconsistent text + 2 duplicate rows
    dup_rows = df.iloc[[0, 2]].copy()
    dup_rows.loc[dup_rows.index[0], "page_category"] = " landing "
    dup_rows.loc[dup_rows.index[1], "page_category"] = "product"
    df = pd.concat([df, dup_rows], ignore_index=True)
    return df


def generate_events(rng: np.random.Generator, users_clean: pd.DataFrame) -> pd.DataFrame:
    rows = []
    event_counter = 1

    sources = ["Organic Search", "Paid Search", "Social Media", "Email", "Direct", "Referral"]
    source_probs = [0.30, 0.20, 0.18, 0.12, 0.14, 0.06]
    # Conversion propensity modifier by source
    source_conv_boost = {
        "Organic Search": 1.15,
        "Paid Search": 1.25,
        "Social Media": 0.70,
        "Email": 1.45,
        "Direct": 1.10,
        "Referral": 0.90,
    }

    devices = ["Desktop", "Mobile", "Tablet"]
    device_probs = [0.52, 0.40, 0.08]

    human_agents = [
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/124.0.0.0",
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) Safari/605.1.15",
        "Mozilla/5.0 (iPhone; CPU iPhone OS 17_4 like Mac OS X) Mobile/15E148",
        "Mozilla/5.0 (Linux; Android 14; Pixel 8) Chrome/124.0.0.0 Mobile",
        "Mozilla/5.0 (X11; Linux x86_64; rv:125.0) Gecko/20100101 Firefox/125.0",
    ]
    bot_agents = [
        "Googlebot/2.1 (+http://www.google.com/bot.html)",
        "Mozilla/5.0 (compatible; Bingbot/2.0; +http://www.bing.com/bingbot.htm)",
        "HeadlessChrome/120.0.6099.109",
        "python-requests/2.31.0",
    ]

    user_records = users_clean.to_dict("records")

    # Monthly session volumes (with realistic Q4 peak)
    monthly_sessions = [360, 340, 390, 410, 430, 440, 450, 460, 480, 520, 610, 650]
    start_year = datetime(2025, 1, 1, tzinfo=timezone.utc)

    hour_weights = np.array([
        0.015, 0.012, 0.010, 0.010, 0.015, 0.025,
        0.040, 0.055, 0.065, 0.070, 0.070, 0.065,
        0.060, 0.060, 0.060, 0.060, 0.060, 0.055,
        0.050, 0.045, 0.040, 0.030, 0.020, 0.018
    ])
    hour_probs = hour_weights / hour_weights.sum()

    for month_idx, n_sess in enumerate(monthly_sessions, start=1):
        month_start = datetime(2025, month_idx, 1, tzinfo=timezone.utc)
        next_month = datetime(2025, month_idx + 1, 1, tzinfo=timezone.utc) if month_idx < 12 else datetime(2026, 1, 1, tzinfo=timezone.utc)
        days_in_month = (next_month - month_start).days

        for _ in range(n_sess):
            usr = user_records[int(rng.integers(0, len(user_records)))]
            uid = usr["user_id"]
            tz_obj = parse_offset(usr["timezone_offset"])

            # Random session start in UTC
            day_off = int(rng.integers(0, days_in_month))
            hour = int(rng.choice(range(24), p=hour_probs))
            minute = int(rng.integers(0, 60))
            second = int(rng.integers(0, 60))
            sess_start_utc = month_start + timedelta(days=day_off, hours=hour, minutes=minute, seconds=second)

            is_bot_session = rng.random() < 0.07  # ~7% bot sessions
            src = str(rng.choice(sources, p=source_probs))
            dev = str(rng.choice(devices, p=device_probs))

            if is_bot_session:
                ua = str(rng.choice(bot_agents))
                # Bots either do single-page crawls or high-velocity burst (32-40 hits in <40s)
                if rng.random() < 0.45:
                    n_hits = int(rng.integers(32, 42))
                    cur_utc = sess_start_utc
                    for _h in range(n_hits):
                        pg = str(rng.choice(["PG_01", "PG_02", "PG_03", "PG_04", "PG_05", "PG_09", "PG_10"]))
                        local_ts = cur_utc.astimezone(tz_obj).isoformat()
                        rows.append({
                            "event_id": f"EVT_{event_counter:06d}",
                            "user_id": uid,
                            "page_id": pg,
                            "event_timestamp": local_ts,
                            "event_type": "page_view",
                            "traffic_source": src,
                            "device_type": "Desktop",
                            "user_agent": ua,
                            "time_on_page_sec": int(rng.integers(1, 4)),
                            "revenue_usd": 0.0,
                        })
                        event_counter += 1
                        cur_utc += timedelta(seconds=1)
                else:
                    n_hits = int(rng.integers(1, 5))
                    cur_utc = sess_start_utc
                    for _h in range(n_hits):
                        pg = str(rng.choice(["PG_01", "PG_02", "PG_09", "PG_11", "PG_12"]))
                        local_ts = cur_utc.astimezone(tz_obj).isoformat()
                        rows.append({
                            "event_id": f"EVT_{event_counter:06d}",
                            "user_id": uid,
                            "page_id": pg,
                            "event_timestamp": local_ts,
                            "event_type": "page_view",
                            "traffic_source": src,
                            "device_type": "Desktop",
                            "user_agent": ua,
                            "time_on_page_sec": int(rng.integers(1, 8)),
                            "revenue_usd": 0.0,
                        })
                        event_counter += 1
                        cur_utc += timedelta(seconds=int(rng.integers(5, 30)))
                continue

            # Human session
            ua = str(rng.choice(human_agents))
            # Decide bounce (single-page session)
            base_bounce = 0.44 if dev == "Mobile" else 0.34
            if src == "Social Media":
                base_bounce += 0.10
            elif src == "Email":
                base_bounce -= 0.08

            is_bounce = rng.random() < base_bounce
            cur_utc = sess_start_utc

            entry_page = str(rng.choice(["PG_01", "PG_02", "PG_09", "PG_10"], p=[0.48, 0.24, 0.16, 0.12]))
            if is_bounce:
                local_ts = cur_utc.astimezone(tz_obj).isoformat()
                rows.append({
                    "event_id": f"EVT_{event_counter:06d}",
                    "user_id": uid,
                    "page_id": entry_page,
                    "event_timestamp": local_ts,
                    "event_type": "page_view",
                    "traffic_source": src,
                    "device_type": dev,
                    "user_agent": ua,
                    "time_on_page_sec": int(rng.integers(5, 45)),
                    "revenue_usd": 0.0,
                })
                event_counter += 1
                continue

            # Multi-page human journey
            # Step 1: Landing/Entry
            local_ts = cur_utc.astimezone(tz_obj).isoformat()
            rows.append({
                "event_id": f"EVT_{event_counter:06d}",
                "user_id": uid,
                "page_id": entry_page,
                "event_timestamp": local_ts,
                "event_type": "page_view",
                "traffic_source": src,
                "device_type": dev,
                "user_agent": ua,
                "time_on_page_sec": int(rng.integers(15, 110)),
                "revenue_usd": 0.0,
            })
            event_counter += 1

            # Optional second browse page
            if rng.random() < 0.45:
                cur_utc += timedelta(seconds=int(rng.integers(25, 180)))
                browse_pg = str(rng.choice(["PG_02", "PG_05", "PG_09", "PG_11", "PG_12"]))
                rows.append({
                    "event_id": f"EVT_{event_counter:06d}",
                    "user_id": uid,
                    "page_id": browse_pg,
                    "event_timestamp": cur_utc.astimezone(tz_obj).isoformat(),
                    "event_type": "page_view",
                    "traffic_source": src,
                    "device_type": dev,
                    "user_agent": ua,
                    "time_on_page_sec": int(rng.integers(20, 140)),
                    "revenue_usd": 0.0,
                })
                event_counter += 1

            # Step 2: Product view
            boost = source_conv_boost[src]
            if rng.random() < min(0.85, 0.62 * boost):
                cur_utc += timedelta(seconds=int(rng.integers(30, 240)))
                prod_pg = str(rng.choice(["PG_03", "PG_04", "PG_05"], p=[0.45, 0.35, 0.20]))
                rows.append({
                    "event_id": f"EVT_{event_counter:06d}",
                    "user_id": uid,
                    "page_id": prod_pg,
                    "event_timestamp": cur_utc.astimezone(tz_obj).isoformat(),
                    "event_type": "product_view",
                    "traffic_source": src,
                    "device_type": dev,
                    "user_agent": ua,
                    "time_on_page_sec": int(rng.integers(30, 210)),
                    "revenue_usd": 0.0,
                })
                event_counter += 1

                # Step 3: Add to cart
                if rng.random() < min(0.75, 0.44 * boost):
                    cur_utc += timedelta(seconds=int(rng.integers(25, 180)))
                    rows.append({
                        "event_id": f"EVT_{event_counter:06d}",
                        "user_id": uid,
                        "page_id": "PG_06",
                        "event_timestamp": cur_utc.astimezone(tz_obj).isoformat(),
                        "event_type": "add_to_cart",
                        "traffic_source": src,
                        "device_type": dev,
                        "user_agent": ua,
                        "time_on_page_sec": int(rng.integers(20, 120)),
                        "revenue_usd": 0.0,
                    })
                    event_counter += 1

                    # Step 4: Begin checkout
                    if rng.random() < 0.62:
                        cur_utc += timedelta(seconds=int(rng.integers(20, 150)))
                        rows.append({
                            "event_id": f"EVT_{event_counter:06d}",
                            "user_id": uid,
                            "page_id": "PG_07",
                            "event_timestamp": cur_utc.astimezone(tz_obj).isoformat(),
                            "event_type": "begin_checkout",
                            "traffic_source": src,
                            "device_type": dev,
                            "user_agent": ua,
                            "time_on_page_sec": int(rng.integers(30, 180)),
                            "revenue_usd": 0.0,
                        })
                        event_counter += 1

                        # Step 5: Purchase
                        if rng.random() < 0.68:
                            cur_utc += timedelta(seconds=int(rng.integers(20, 120)))
                            order_val = float(rng.choice([49.0, 79.0, 129.0, 199.0, 299.0], p=[0.25, 0.30, 0.25, 0.15, 0.05]))
                            rows.append({
                                "event_id": f"EVT_{event_counter:06d}",
                                "user_id": uid,
                                "page_id": "PG_08",
                                "event_timestamp": cur_utc.astimezone(tz_obj).isoformat(),
                                "event_type": "purchase",
                                "traffic_source": src,
                                "device_type": dev,
                                "user_agent": ua,
                                "time_on_page_sec": int(rng.integers(15, 90)),
                                "revenue_usd": order_val,
                            })
                            event_counter += 1

    # Add explicit timezone-crossing & boundary test cases for deterministic manual verification
    # USR_0001 (-05:00): 23:50 local -> 04:50 UTC next day, followed 15 mins later -> same session
    # Followed 35 mins later -> new single-page bounce session
    manual_cases = [
        ("USR_0001", "PG_01", "2025-12-28T23:50:00-05:00", "page_view", "Organic Search", "Desktop", human_agents[0], 45, 0.0),
        ("USR_0001", "PG_03", "2025-12-29T00:05:00-05:00", "product_view", "Organic Search", "Desktop", human_agents[0], 90, 0.0),
        ("USR_0001", "PG_09", "2025-12-29T00:40:00-05:00", "page_view", "Organic Search", "Desktop", human_agents[0], 20, 0.0),
        # USR_0002 (+05:30): event in +05:30 and second event formatted in UTC Z within 10 mins -> same session
        ("USR_0002", "PG_01", "2025-12-29T10:00:00+05:30", "page_view", "Email", "Mobile", human_agents[2], 30, 0.0),
        ("USR_0002", "PG_06", "2025-12-29T04:40:00Z", "add_to_cart", "Email", "Mobile", human_agents[2], 60, 0.0),
    ]
    for uid, pg, ts, etype, src, dev, ua, top, rev in manual_cases:
        rows.append({
            "event_id": f"EVT_{event_counter:06d}",
            "user_id": uid,
            "page_id": pg,
            "event_timestamp": ts,
            "event_type": etype,
            "traffic_source": src,
            "device_type": dev,
            "user_agent": ua,
            "time_on_page_sec": top,
            "revenue_usd": rev,
        })
        event_counter += 1

    df = pd.DataFrame(rows)

    # --- Inject data-quality problems into raw_events.csv ---
    n = len(df)
    all_idx = df.index.to_numpy()

    # 1. Missing user_id (25 rows -> to be quarantined)
    idx_null_usr = rng.choice(all_idx, size=25, replace=False)
    df.loc[idx_null_usr, "user_id"] = np.nan

    # 2. Invalid page_id 'PG_99' (15 rows -> to be quarantined)
    rem = np.setdiff1d(all_idx, idx_null_usr)
    idx_bad_pg = rng.choice(rem, size=15, replace=False)
    df.loc[idx_bad_pg, "page_id"] = "PG_99"

    # 3. Missing traffic_source (90 rows)
    rem = np.setdiff1d(rem, idx_bad_pg)
    idx_null_src = rng.choice(rem, size=90, replace=False)
    df.loc[idx_null_src, "traffic_source"] = np.nan

    # 4. Missing device_type (60 rows)
    idx_null_dev = rng.choice(rem, size=60, replace=False)
    df.loc[idx_null_dev, "device_type"] = np.nan

    # 5. Missing time_on_page_sec (120 rows)
    idx_null_top = rng.choice(rem, size=120, replace=False)
    df.loc[idx_null_top, "time_on_page_sec"] = np.nan

    # 6. Negative time_on_page_sec (45 rows)
    rem_top = np.setdiff1d(rem, idx_null_top)
    idx_neg_top = rng.choice(rem_top, size=45, replace=False)
    df.loc[idx_neg_top, "time_on_page_sec"] = -15

    # 7. Outlier time_on_page_sec > 1800 (30 rows)
    rem_top = np.setdiff1d(rem_top, idx_neg_top)
    idx_out_top = rng.choice(rem_top, size=30, replace=False)
    df.loc[idx_out_top, "time_on_page_sec"] = 99999

    # 8. Negative revenue_usd on non-purchase rows (20 rows)
    non_purch = df[df["event_type"] != "purchase"].index.to_numpy()
    idx_neg_rev = rng.choice(non_purch, size=20, replace=False)
    df.loc[idx_neg_rev, "revenue_usd"] = -25.0

    # 9. Inconsistent text in traffic_source, device_type, event_type
    idx_txt_src = rng.choice(np.setdiff1d(rem, idx_null_src), size=110, replace=False)
    df.loc[idx_txt_src, "traffic_source"] = df.loc[idx_txt_src, "traffic_source"].map(
        {
            "Organic Search": "organic search",
            "Paid Search": "PAID_SEARCH",
            "Social Media": "social",
            "Email": " email ",
            "Direct": "DIRECT",
            "Referral": "referral ",
        }
    )

    idx_txt_dev = rng.choice(np.setdiff1d(rem, idx_null_dev), size=80, replace=False)
    df.loc[idx_txt_dev, "device_type"] = df.loc[idx_txt_dev, "device_type"].map(
        {"Desktop": "DESKTOP", "Mobile": "mobile ", "Tablet": "tablet"}
    )

    idx_txt_evt = rng.choice(rem, size=75, replace=False)
    df.loc[idx_txt_evt, "event_type"] = df.loc[idx_txt_evt, "event_type"].map(
        {
            "page_view": "Page_View",
            "product_view": "PRODUCT_VIEW",
            "add_to_cart": "ADD_TO_CART",
            "begin_checkout": "begin_checkout ",
            "purchase": "Purchase",
        }
    )

    # 10. Exact duplicate event rows (80 rows)
    dup_events = df.sample(n=80, random_state=SEED)
    df = pd.concat([df, dup_events], ignore_index=True)

    return df


def main() -> None:
    os.makedirs(RAW_DIR, exist_ok=True)
    rng = np.random.default_rng(SEED)

    raw_users = generate_users(rng, n_users=1200)
    raw_pages = generate_pages()

    # Pass unique clean user list to event generator so user_ids & timezones match
    users_for_events = raw_users.drop_duplicates(subset=["user_id"]).copy()
    raw_events = generate_events(rng, users_for_events)

    raw_users.to_csv(os.path.join(RAW_DIR, "raw_users.csv"), index=False)
    raw_pages.to_csv(os.path.join(RAW_DIR, "raw_pages.csv"), index=False)
    raw_events.to_csv(os.path.join(RAW_DIR, "raw_events.csv"), index=False)

    print(f"Generated raw_users.csv:  {len(raw_users):,} rows")
    print(f"Generated raw_pages.csv:  {len(raw_pages):,} rows")
    print(f"Generated raw_events.csv: {len(raw_events):,} rows")


if __name__ == "__main__":
    main()
