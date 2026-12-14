"""
06_build_er_diagram.py
Generates a clean Star Schema ER Diagram PNG (docs/er_diagram.png) showing
all 4 dimension tables, 2 fact tables, PK/FK tags, and 1:N relationships.
"""

from __future__ import annotations

import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_PNG = os.path.join(BASE_DIR, "docs", "er_diagram.png")


def draw_table(ax, x, y, w, title, cols, header_color="#1E3A8A", body_color="#F8FAFC"):
    row_h = 0.34
    header_h = 0.45
    total_h = header_h + len(cols) * row_h + 0.12

    # Outer box
    box = FancyBboxPatch(
        (x, y - total_h),
        w,
        total_h,
        boxstyle="round,pad=0.02,rounding_size=0.12",
        linewidth=1.5,
        edgecolor=header_color,
        facecolor=body_color,
        zorder=2,
    )
    ax.add_patch(box)

    # Header bar
    hdr = FancyBboxPatch(
        (x, y - header_h),
        w,
        header_h,
        boxstyle="round,pad=0.02,rounding_size=0.10",
        linewidth=0,
        facecolor=header_color,
        zorder=3,
    )
    ax.add_patch(hdr)
    ax.text(x + w / 2, y - header_h / 2, title, ha="center", va="center", color="white", fontsize=10.5, fontweight="bold", zorder=4)

    for idx, (col_name, col_type, badge) in enumerate(cols):
        cy = y - header_h - 0.22 - idx * row_h
        label = f"{badge} {col_name}" if badge else f"   {col_name}"
        weight = "bold" if "PK" in badge else "normal"
        color = "#B45309" if "PK" in badge else ("#1D4ED8" if "FK" in badge else "#0F172A")
        ax.text(x + 0.14, cy, label, ha="left", va="center", fontsize=8.5, fontweight=weight, color=color, zorder=4)
        ax.text(x + w - 0.14, cy, col_type, ha="right", va="center", fontsize=8, color="#64748B", zorder=4)

    return (x, y - total_h, w, total_h)


def connect(ax, x1, y1, x2, y2, label=""):
    ax.annotate(
        "",
        xy=(x2, y2),
        xytext=(x1, y1),
        arrowprops=dict(arrowstyle="-|>", color="#475569", lw=1.4, shrinkA=2, shrinkB=2),
        zorder=1,
    )
    if label:
        mx, my = (x1 + x2) / 2, (y1 + y2) / 2
        ax.text(mx, my + 0.10, label, fontsize=7.5, color="#334155", ha="center", va="center",
                bbox=dict(boxstyle="round,pad=0.15", facecolor="white", edgecolor="#CBD5E1", lw=0.7), zorder=5)


def main() -> None:
    fig, ax = plt.subplots(figsize=(15.5, 11.5))
    ax.set_xlim(0, 15.5)
    ax.set_ylim(0, 11.5)
    ax.axis("off")

    ax.text(7.75, 11.1, "Star Schema ER Diagram - Project 28: Website Traffic & User Behaviour Analysis",
            ha="center", va="center", fontsize=14, fontweight="bold", color="#0F172A")
    ax.text(7.75, 10.75, "4 Conformed Dimensions + 2 Grain-Separated Fact Tables (Session Grain & Event Grain)",
            ha="center", va="center", fontsize=10, color="#475569")

    # Top: dim_date (height ~ 2.27 -> bottom ~ 8.08)
    draw_table(ax, 5.75, 10.35, 4.0, "dim_date (Dimension)", [
        ("date_key", "INTEGER", "[PK]"),
        ("full_date", "TEXT / DATE", ""),
        ("year / quarter / month", "INTEGER", ""),
        ("month_name / day_name", "TEXT", ""),
        ("is_weekend", "INTEGER (0/1)", ""),
    ], header_color="#0F766E")

    # Left: dim_users
    draw_table(ax, 0.35, 6.85, 3.6, "dim_users (Dimension)", [
        ("user_id", "TEXT / VARCHAR2", "[PK]"),
        ("country", "TEXT", ""),
        ("region", "TEXT", ""),
        ("signup_date", "TEXT / DATE", ""),
        ("user_segment", "TEXT", ""),
        ("timezone_offset", "TEXT", ""),
    ], header_color="#0F766E")

    # Right: dim_pages
    draw_table(ax, 11.55, 6.85, 3.6, "dim_pages (Dimension)", [
        ("page_id", "TEXT / VARCHAR2", "[PK]"),
        ("page_url", "TEXT", ""),
        ("page_category", "TEXT", ""),
        ("funnel_step", "INTEGER (0-5)", ""),
    ], header_color="#0F766E")

    # Bottom: dim_traffic_source (top=2.05, height~1.6 -> bottom~0.45)
    draw_table(ax, 5.65, 2.05, 4.2, "dim_traffic_source (Dimension)", [
        ("traffic_source_id", "TEXT / VARCHAR2", "[PK]"),
        ("traffic_source_name", "TEXT", ""),
        ("channel_group", "TEXT", ""),
    ], header_color="#0F766E")

    # Center-Left: fact_sessions (top=7.35, height~4.3 -> bottom~3.05)
    draw_table(ax, 4.45, 7.35, 3.1, "fact_sessions (Fact)", [
        ("session_id", "TEXT", "[PK]"),
        ("user_id", "TEXT", "[FK]"),
        ("date_key", "INTEGER", "[FK]"),
        ("traffic_source_id", "TEXT", "[FK]"),
        ("entry_page_id / exit_page_id", "TEXT", "[FK]"),
        ("device_type", "TEXT", ""),
        ("session_duration_sec", "INTEGER", ""),
        ("page_views_count", "INTEGER", ""),
        ("is_bounce / is_bot", "INTEGER", ""),
        ("max_funnel_step / converted_flag", "INTEGER", ""),
        ("session_revenue_usd", "REAL", ""),
    ], header_color="#1E3A8A", body_color="#EFF6FF")

    # Center-Right: fact_events (top=7.35, height~4.65 -> bottom~2.70)
    draw_table(ax, 7.95, 7.35, 3.1, "fact_events (Fact)", [
        ("event_id", "TEXT", "[PK]"),
        ("session_id", "TEXT", "[FK]"),
        ("user_id", "TEXT", "[FK]"),
        ("page_id", "TEXT", "[FK]"),
        ("date_key", "INTEGER", "[FK]"),
        ("traffic_source_id", "TEXT", "[FK]"),
        ("event_ts_utc", "TIMESTAMP", ""),
        ("event_type", "TEXT", ""),
        ("time_on_page_sec", "INTEGER", ""),
        ("revenue_usd", "REAL", ""),
        ("is_bot_event", "INTEGER", ""),
        ("event_seq_in_session", "INTEGER", ""),
    ], header_color="#1E3A8A", body_color="#EFF6FF")

    # Clean non-overlapping relationships
    connect(ax, 6.75, 8.08, 6.0, 7.37, "1:N date_key")
    connect(ax, 8.75, 8.08, 9.5, 7.37, "1:N date_key")
    connect(ax, 3.97, 5.55, 4.43, 5.55, "1:N")
    connect(ax, 11.53, 5.55, 11.07, 5.55, "1:N")
    connect(ax, 7.57, 5.20, 7.93, 5.20, "1:N")
    connect(ax, 6.75, 2.07, 6.0, 3.02, "1:N source")
    connect(ax, 8.75, 2.07, 9.5, 2.68, "1:N source")

    plt.tight_layout()
    plt.savefig(OUT_PNG, dpi=180, bbox_inches="tight")
    plt.close(fig)
    print(f"Saved {OUT_PNG}")


if __name__ == "__main__":
    main()
