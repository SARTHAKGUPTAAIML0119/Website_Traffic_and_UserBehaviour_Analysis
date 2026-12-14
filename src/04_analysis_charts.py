"""
04_analysis_charts.py
Computes web analytics KPIs from cleaned star-schema CSVs in data/clean/,
exports reports/kpis.json, and generates 4 labeled PNG charts in reports/charts/.

Assumptions (explicitly stated per project requirements):
  1. Business engagement and revenue KPIs filter out flagged bot sessions (is_bot == 0),
     while operational traffic totals report both Human and Bot volumes.
  2. Session duration is measured in UTC as (session_end_utc - session_start_utc);
     single-event sessions have duration 0s.
  3. Bounce sessions are defined as single-page, non-converting sessions
     (page_views_count == 1 and converted_flag == 0).
  4. Funnel steps follow max_funnel_step reached per session (1=Visit .. 5=Purchase).
"""

from __future__ import annotations

import json
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CLEAN_DIR = os.path.join(BASE_DIR, "data", "clean")
REPORTS_DIR = os.path.join(BASE_DIR, "reports")
CHARTS_DIR = os.path.join(REPORTS_DIR, "charts")


def compute_kpis(
    sessions: pd.DataFrame,
    events: pd.DataFrame,
    dim_date: pd.DataFrame,
    dim_users: pd.DataFrame,
    dim_pages: pd.DataFrame,
    dim_source: pd.DataFrame,
) -> dict:
    human_sess = sessions[sessions["is_bot"] == 0].copy()
    bot_sess = sessions[sessions["is_bot"] == 1].copy()
    human_evts = events[events["is_bot_event"] == 0].copy()
    bot_evts = events[events["is_bot_event"] == 1].copy()

    n_total_sess = int(len(sessions))
    n_human_sess = int(len(human_sess))
    n_bot_sess = int(len(bot_sess))
    n_bounces = int(human_sess["is_bounce"].sum())
    n_conv = int(human_sess["converted_flag"].sum())
    total_rev = round(float(human_sess["session_revenue_usd"].sum()), 2)

    # Monthly summary
    m_df = (
        human_sess.merge(dim_date[["date_key", "year", "month", "month_name"]], on="date_key", how="left")
        .groupby(["year", "month", "month_name"], as_index=False)
        .agg(
            human_sessions=("session_id", "count"),
            bounce_sessions=("is_bounce", "sum"),
            conversions=("converted_flag", "sum"),
            revenue_usd=("session_revenue_usd", "sum"),
        )
        .sort_values(["year", "month"])
    )
    m_df["bounce_rate_pct"] = (m_df["bounce_sessions"] * 100.0 / m_df["human_sessions"]).round(2)
    m_df["conversion_rate_pct"] = (m_df["conversions"] * 100.0 / m_df["human_sessions"]).round(2)
    m_df["revenue_usd"] = m_df["revenue_usd"].round(2)

    # Regional summary
    r_df = (
        human_sess.merge(dim_users[["user_id", "region"]], on="user_id", how="left")
        .groupby("region", as_index=False)
        .agg(
            human_sessions=("session_id", "count"),
            bounce_sessions=("is_bounce", "sum"),
            conversions=("converted_flag", "sum"),
            revenue_usd=("session_revenue_usd", "sum"),
        )
        .sort_values("revenue_usd", ascending=False)
    )
    r_df["bounce_rate_pct"] = (r_df["bounce_sessions"] * 100.0 / r_df["human_sessions"]).round(2)
    r_df["conversion_rate_pct"] = (r_df["conversions"] * 100.0 / r_df["human_sessions"]).round(2)
    r_df["revenue_usd"] = r_df["revenue_usd"].round(2)

    # Source summary
    s_df = (
        human_sess.merge(dim_source, on="traffic_source_id", how="left")
        .groupby(["traffic_source_name", "channel_group"], as_index=False)
        .agg(
            human_sessions=("session_id", "count"),
            bounce_sessions=("is_bounce", "sum"),
            conversions=("converted_flag", "sum"),
            revenue_usd=("session_revenue_usd", "sum"),
            avg_duration_sec=("session_duration_sec", "mean"),
        )
        .sort_values("revenue_usd", ascending=False)
    )
    s_df["bounce_rate_pct"] = (s_df["bounce_sessions"] * 100.0 / s_df["human_sessions"]).round(2)
    s_df["conversion_rate_pct"] = (s_df["conversions"] * 100.0 / s_df["human_sessions"]).round(2)
    s_df["revenue_usd"] = s_df["revenue_usd"].round(2)
    s_df["avg_duration_sec"] = s_df["avg_duration_sec"].round(1)

    # Funnel steps
    funnel = [
        {"step": 1, "stage": "1. Landing / Visit", "sessions": int((human_sess["max_funnel_step"] >= 1).sum())},
        {"step": 2, "stage": "2. Product View", "sessions": int((human_sess["max_funnel_step"] >= 2).sum())},
        {"step": 3, "stage": "3. Add to Cart", "sessions": int((human_sess["max_funnel_step"] >= 3).sum())},
        {"step": 4, "stage": "4. Begin Checkout", "sessions": int((human_sess["max_funnel_step"] >= 4).sum())},
        {"step": 5, "stage": "5. Purchase", "sessions": n_conv},
    ]
    for item in funnel:
        item["pct_of_human_sessions"] = round(item["sessions"] * 100.0 / n_human_sess, 2)

    # Top pages
    p_df = (
        human_evts.merge(dim_pages, on="page_id", how="left")
        .groupby(["page_id", "page_url", "page_category"], as_index=False)
        .agg(human_page_views=("event_id", "count"), avg_time_on_page_sec=("time_on_page_sec", "mean"))
        .sort_values("human_page_views", ascending=False)
    )
    p_df["avg_time_on_page_sec"] = p_df["avg_time_on_page_sec"].round(1)

    kpis = {
        "total_sessions_all": n_total_sess,
        "human_sessions": n_human_sess,
        "bot_sessions": n_bot_sess,
        "bot_session_share_pct": round(n_bot_sess * 100.0 / n_total_sess, 2),
        "total_events_all": int(len(events)),
        "human_events": int(len(human_evts)),
        "bot_events": int(len(bot_evts)),
        "bot_event_share_pct": round(len(bot_evts) * 100.0 / len(events), 2),
        "human_bounce_sessions": n_bounces,
        "human_bounce_rate_pct": round(n_bounces * 100.0 / n_human_sess, 2),
        "human_conversions": n_conv,
        "human_conversion_rate_pct": round(n_conv * 100.0 / n_human_sess, 2),
        "total_revenue_usd": total_rev,
        "avg_order_value_usd": round(total_rev / n_conv, 2) if n_conv else 0.0,
        "avg_human_session_duration_sec": round(float(human_sess["session_duration_sec"].mean()), 1),
        "avg_pages_per_human_session": round(float(human_sess["page_views_count"].mean()), 2),
        "top_source_by_revenue": str(s_df.iloc[0]["traffic_source_name"]),
        "top_source_by_conversion_rate": str(s_df.sort_values("conversion_rate_pct", ascending=False).iloc[0]["traffic_source_name"]),
        "top_page_by_views": str(p_df.iloc[0]["page_url"]),
        "funnel_steps": funnel,
        "monthly_summary": m_df.to_dict(orient="records"),
        "regional_summary": r_df.to_dict(orient="records"),
        "traffic_source_summary": s_df.to_dict(orient="records"),
        "top_10_pages": p_df.head(10).to_dict(orient="records"),
    }
    return kpis


def make_charts(kpis: dict) -> None:
    os.makedirs(CHARTS_DIR, exist_ok=True)
    plt.rcParams.update({"font.size": 10, "axes.edgecolor": "#CCCCCC"})

    # Chart 1: Monthly Trend (Sessions & Revenue)
    m_df = pd.DataFrame(kpis["monthly_summary"])
    fig, ax1 = plt.subplots(figsize=(10, 5))
    x = np.arange(len(m_df))
    bars = ax1.bar(x, m_df["human_sessions"], width=0.58, color="#2B6CB0", alpha=0.88, label="Human Sessions")
    ax1.set_title("Monthly Human Sessions and Revenue Trend (2025)", fontsize=13, fontweight="bold", pad=12)
    ax1.set_xlabel("Month (UTC)")
    ax1.set_ylabel("Human Sessions", color="#2B6CB0", fontweight="bold")
    ax1.set_xticks(x)
    ax1.set_xticklabels(m_df["month_name"])
    ax1.grid(axis="y", linestyle="--", alpha=0.35)

    ax2 = ax1.twinx()
    ax2.plot(x, m_df["revenue_usd"], color="#D97706", marker="o", linewidth=2.4, label="Revenue (USD)")
    ax2.set_ylabel("Revenue (USD)", color="#D97706", fontweight="bold")
    ax2.set_ylim(0, m_df["revenue_usd"].max() * 1.2)

    for b in bars:
        h = b.get_height()
        ax1.text(b.get_x() + b.get_width() / 2, h + 8, f"{int(h)}", ha="center", va="bottom", fontsize=8, color="#1A365D")

    lines1, labels1 = ax1.get_legend_handles_labels()
    lines2, labels2 = ax2.get_legend_handles_labels()
    ax1.legend(lines1 + lines2, labels1 + labels2, loc="upper left", frameon=True)
    plt.tight_layout()
    plt.savefig(os.path.join(CHARTS_DIR, "01_monthly_trend.png"), dpi=160)
    plt.close(fig)

    # Chart 2: By Region (Sessions & Conversion Rate)
    r_df = pd.DataFrame(kpis["regional_summary"])
    fig, ax1 = plt.subplots(figsize=(8.5, 5))
    xr = np.arange(len(r_df))
    bars = ax1.bar(xr, r_df["human_sessions"], width=0.48, color=["#1D4ED8", "#0F766E", "#4338CA"], alpha=0.88)
    ax1.set_title("Human Sessions and Revenue by Region (2025)", fontsize=13, fontweight="bold", pad=12)
    ax1.set_xlabel("Geographic Region")
    ax1.set_ylabel("Human Sessions", fontweight="bold")
    ax1.set_xticks(xr)
    ax1.set_xticklabels(r_df["region"])
    ax1.grid(axis="y", linestyle="--", alpha=0.35)
    ax1.set_ylim(0, r_df["human_sessions"].max() * 1.18)

    for b, rev, conv in zip(bars, r_df["revenue_usd"], r_df["conversion_rate_pct"]):
        h = b.get_height()
        ax1.text(
            b.get_x() + b.get_width() / 2,
            h + 35,
            f"{int(h):,} sess\n${rev:,.0f} ({conv:.1f}% CVR)",
            ha="center",
            va="bottom",
            fontsize=9,
            fontweight="bold",
        )
    plt.tight_layout()
    plt.savefig(os.path.join(CHARTS_DIR, "02_by_region.png"), dpi=160)
    plt.close(fig)

    # Chart 3: By Category / Traffic Source (Revenue & Bounce Rate)
    s_df = pd.DataFrame(kpis["traffic_source_summary"]).sort_values("revenue_usd", ascending=True)
    fig, ax = plt.subplots(figsize=(9.5, 5))
    ys = np.arange(len(s_df))
    colors = ["#94A3B8" if b > 55 else "#0EA5E9" if b > 45 else "#10B981" for b in s_df["bounce_rate_pct"]]
    bars = ax.barh(ys, s_df["revenue_usd"], height=0.58, color=colors)
    ax.set_title("Revenue and Bounce Rate by Traffic Source Category", fontsize=13, fontweight="bold", pad=12)
    ax.set_xlabel("Total Revenue (USD)", fontweight="bold")
    ax.set_ylabel("Traffic Source")
    ax.set_yticks(ys)
    ax.set_yticklabels(s_df["traffic_source_name"])
    ax.grid(axis="x", linestyle="--", alpha=0.35)
    ax3_xlim = s_df["revenue_usd"].max() * 1.45
    ax.set_xlim(0, ax3_xlim)

    for b, br, cvr in zip(bars, s_df["bounce_rate_pct"], s_df["conversion_rate_pct"]):
        w = b.get_width()
        ax.text(
            w + 250,
            b.get_y() + b.get_height() / 2,
            f"${w:,.0f} | Bounce: {br:.1f}% | CVR: {cvr:.1f}%",
            va="center",
            ha="left",
            fontsize=8.5,
        )
    plt.tight_layout()
    plt.savefig(os.path.join(CHARTS_DIR, "03_by_category.png"), dpi=160)
    plt.close(fig)

    # Chart 4: Problem Area Diagnostic (Conversion Funnel Drop-off & Bot Traffic Impact)
    f_df = pd.DataFrame(kpis["funnel_steps"])
    fig, (ax_l, ax_r) = plt.subplots(1, 2, figsize=(12, 5))

    yf = np.arange(len(f_df))[::-1]
    f_bars = ax_l.barh(yf, f_df["sessions"], height=0.56, color=["#1E3A8A", "#2563EB", "#3B82F6", "#60A5FA", "#10B981"])
    ax_l.set_title("Problem Area 1: Conversion Funnel Drop-Off", fontsize=12, fontweight="bold")
    ax_l.set_xlabel("Human Sessions")
    ax_l.set_yticks(yf)
    ax_l.set_yticklabels(f_df["stage"])
    ax_l.set_xlim(0, f_df["sessions"].max() * 1.35)
    ax_l.grid(axis="x", linestyle="--", alpha=0.35)
    for b, pct in zip(f_bars, f_df["pct_of_human_sessions"]):
        w = b.get_width()
        ax_l.text(w + 70, b.get_y() + b.get_height() / 2, f"{int(w):,} ({pct:.1f}%)", va="center", fontsize=8.5)

    # Panel 2: Bot share of Sessions vs Raw Events
    cats = ["Sessions\n(n=5,539)", "Clickstream Events\n(n=17,659)"]
    human_vals = [
        100.0 - kpis["bot_session_share_pct"],
        100.0 - kpis["bot_event_share_pct"],
    ]
    bot_vals = [
        kpis["bot_session_share_pct"],
        kpis["bot_event_share_pct"],
    ]
    xp = np.arange(len(cats))
    ax_r.bar(xp, human_vals, width=0.45, color="#0F766E", label="Human Traffic (%)")
    ax_r.bar(xp, bot_vals, width=0.45, bottom=human_vals, color="#DC2626", label="Flagged Bot Traffic (%)")
    ax_r.set_title("Problem Area 2: Bot Inflation in Raw Logs", fontsize=12, fontweight="bold")
    ax_r.set_ylabel("Share of Total (%)")
    ax_r.set_xticks(xp)
    ax_r.set_xticklabels(cats)
    ax_r.set_ylim(0, 124)
    ax_r.grid(axis="y", linestyle="--", alpha=0.35)
    for i, (hv, bv) in enumerate(zip(human_vals, bot_vals)):
        ax_r.text(i, hv / 2, f"{hv:.1f}%", ha="center", va="center", color="white", fontweight="bold")
        ax_r.text(i, hv + bv / 2, f"{bv:.1f}% Bot", ha="center", va="center", color="white", fontweight="bold", fontsize=8.5)
    ax_r.legend(loc="upper right")

    plt.suptitle("Diagnostic Problem Areas: Funnel Attrition & Bot Traffic Distortion", fontsize=13, fontweight="bold", y=1.01)
    plt.tight_layout()
    plt.savefig(os.path.join(CHARTS_DIR, "04_problem_area.png"), dpi=160, bbox_inches="tight")
    plt.close(fig)


def main() -> None:
    os.makedirs(REPORTS_DIR, exist_ok=True)
    sessions = pd.read_csv(os.path.join(CLEAN_DIR, "fact_sessions.csv"))
    events = pd.read_csv(os.path.join(CLEAN_DIR, "fact_events.csv"))
    dim_date = pd.read_csv(os.path.join(CLEAN_DIR, "dim_date.csv"))
    dim_users = pd.read_csv(os.path.join(CLEAN_DIR, "dim_users.csv"))
    dim_pages = pd.read_csv(os.path.join(CLEAN_DIR, "dim_pages.csv"))
    dim_source = pd.read_csv(os.path.join(CLEAN_DIR, "dim_traffic_source.csv"))

    kpis = compute_kpis(sessions, events, dim_date, dim_users, dim_pages, dim_source)

    kpi_path = os.path.join(REPORTS_DIR, "kpis.json")
    with open(kpi_path, "w", encoding="utf-8") as f:
        json.dump(kpis, f, indent=2)

    make_charts(kpis)
    print(f"Saved KPIs to {kpi_path}")
    print(f"Saved 4 PNG charts to {CHARTS_DIR}")
    for k in [
        "total_sessions_all",
        "human_sessions",
        "bot_sessions",
        "bot_session_share_pct",
        "bot_event_share_pct",
        "human_bounce_rate_pct",
        "human_conversion_rate_pct",
        "total_revenue_usd",
        "avg_order_value_usd",
    ]:
        print(f"  {k}: {kpis[k]}")


if __name__ == "__main__":
    main()
