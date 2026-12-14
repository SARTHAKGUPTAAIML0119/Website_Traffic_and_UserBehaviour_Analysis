"""
app.py
Interactive Streamlit Dashboard (Prompt P11 alternative to Power BI)
Project 28: Website Traffic and User Behaviour Analysis

Run with:
    streamlit run app.py
"""

from __future__ import annotations

import os
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CLEAN_DIR = os.path.join(BASE_DIR, "data", "clean")
REPORTS_DIR = os.path.join(BASE_DIR, "reports")

st.set_page_config(
    page_title="Website Traffic & User Behaviour Dashboard",
    page_icon="📊",
    layout="wide",
)


@st.cache_data
def load_data():
    sessions = pd.read_csv(os.path.join(CLEAN_DIR, "fact_sessions.csv"))
    events = pd.read_csv(os.path.join(CLEAN_DIR, "fact_events.csv"))
    dim_date = pd.read_csv(os.path.join(CLEAN_DIR, "dim_date.csv"))
    dim_users = pd.read_csv(os.path.join(CLEAN_DIR, "dim_users.csv"))
    dim_pages = pd.read_csv(os.path.join(CLEAN_DIR, "dim_pages.csv"))
    dim_source = pd.read_csv(os.path.join(CLEAN_DIR, "dim_traffic_source.csv"))
    dq_log = pd.read_csv(os.path.join(REPORTS_DIR, "data_quality_log.csv"))
    manual_ver = pd.read_csv(os.path.join(REPORTS_DIR, "manual_session_verification.csv"))

    sess_enriched = (
        sessions.merge(dim_date, on="date_key", how="left")
        .merge(dim_users[["user_id", "country", "region", "user_segment"]], on="user_id", how="left")
        .merge(dim_source, on="traffic_source_id", how="left")
        .merge(dim_pages[["page_id", "page_url", "page_category"]], left_on="entry_page_id", right_on="page_id", how="left")
        .rename(columns={"page_url": "entry_page_url", "page_category": "entry_page_category"})
    )

    evt_enriched = (
        events.merge(dim_date[["date_key", "month", "month_name", "is_weekend"]], on="date_key", how="left")
        .merge(dim_users[["user_id", "region", "user_segment"]], on="user_id", how="left")
        .merge(dim_source, on="traffic_source_id", how="left")
        .merge(dim_pages, on="page_id", how="left")
    )
    return sess_enriched, evt_enriched, dq_log, manual_ver


sess_df, evt_df, dq_df, ver_df = load_data()

# --- Sidebar Slicers ---
st.sidebar.title("Dashboard Slicers")

bot_mode = st.sidebar.radio(
    "Traffic Filter",
    options=["Human Traffic Only (is_bot = 0)", "Bot Traffic Only (is_bot = 1)", "All Traffic"],
    index=0,
)

all_regions = sorted(sess_df["region"].dropna().unique())
sel_regions = st.sidebar.multiselect("Region", all_regions, default=all_regions)

all_sources = sorted(sess_df["traffic_source_name"].dropna().unique())
sel_sources = st.sidebar.multiselect("Traffic Source", all_sources, default=all_sources)

all_devices = sorted(sess_df["device_type"].dropna().unique())
sel_devices = st.sidebar.multiselect("Device Type", all_devices, default=all_devices)

month_opts = sess_df[["month", "month_name"]].drop_duplicates().sort_values("month")
sel_months = st.sidebar.multiselect(
    "Month (2025)",
    options=month_opts["month_name"].tolist(),
    default=month_opts["month_name"].tolist(),
)

# Apply filters
f_sess = sess_df[
    sess_df["region"].isin(sel_regions)
    & sess_df["traffic_source_name"].isin(sel_sources)
    & sess_df["device_type"].isin(sel_devices)
    & sess_df["month_name"].isin(sel_months)
].copy()

f_evt = evt_df[
    evt_df["region"].isin(sel_regions)
    & evt_df["traffic_source_name"].isin(sel_sources)
    & evt_df["device_type"].isin(sel_devices)
    & evt_df["month_name"].isin(sel_months)
].copy()

if bot_mode == "Human Traffic Only (is_bot = 0)":
    f_sess = f_sess[f_sess["is_bot"] == 0]
    f_evt = f_evt[f_evt["is_bot_event"] == 0]
elif bot_mode == "Bot Traffic Only (is_bot = 1)":
    f_sess = f_sess[f_sess["is_bot"] == 1]
    f_evt = f_evt[f_evt["is_bot_event"] == 1]

# --- Header ---
st.title("Website Traffic & User Behaviour Analytics")
st.caption("Project 28 | Star Schema Warehouse | 30-Minute UTC Sessionisation & Bot Detection")

# --- Top KPI Row ---
total_sess = len(f_sess)
bounce_rate = (f_sess["is_bounce"].mean() * 100) if total_sess else 0.0
conv_count = int(f_sess["converted_flag"].sum()) if total_sess else 0
conv_rate = (f_sess["converted_flag"].mean() * 100) if total_sess else 0.0
total_rev = float(f_sess["session_revenue_usd"].sum()) if total_sess else 0.0
avg_dur = float(f_sess["session_duration_sec"].mean()) if total_sess else 0.0

c1, c2, c3, c4, c5 = st.columns(5)
c1.metric("Sessions", f"{total_sess:,}")
c2.metric("Bounce Rate", f"{bounce_rate:.2f}%")
c3.metric("Conversion Rate", f"{conv_rate:.2f}%", f"{conv_count:,} orders")
c4.metric("Total Revenue", f"${total_rev:,.2f}")
c5.metric("Avg Session Duration", f"{avg_dur:.1f} sec")

tab1, tab2, tab3, tab4 = st.tabs(
    ["Overview & Trends", "Channels, Regions & Top Pages", "Conversion Funnel & Bot Diagnostics", "Data Quality & Verification"]
)

with tab1:
    col_a, col_b = st.columns([2, 1])
    with col_a:
        monthly = (
            f_sess.groupby(["month", "month_name"], as_index=False)
            .agg(sessions=("session_id", "count"), revenue_usd=("session_revenue_usd", "sum"))
            .sort_values("month")
        )
        fig_m = go.Figure()
        fig_m.add_bar(x=monthly["month_name"], y=monthly["sessions"], name="Sessions", marker_color="#1E3A8A")
        fig_m.add_trace(
            go.Scatter(
                x=monthly["month_name"],
                y=monthly["revenue_usd"],
                name="Revenue (USD)",
                yaxis="y2",
                mode="lines+markers",
                line=dict(color="#D97706", width=3),
            )
        )
        fig_m.update_layout(
            title="Monthly Sessions & Revenue Trend (2025)",
            yaxis=dict(title="Sessions"),
            yaxis2=dict(title="Revenue (USD)", overlaying="y", side="right"),
            legend=dict(orientation="h", y=1.12),
            height=400,
        )
        st.plotly_chart(fig_m, width="stretch")

    with col_b:
        dev_df = f_sess.groupby("device_type", as_index=False).agg(sessions=("session_id", "count"))
        fig_d = px.pie(
            dev_df,
            names="device_type",
            values="sessions",
            hole=0.45,
            title="Sessions by Device Type",
            color_discrete_sequence=["#1E3A8A", "#0F766E", "#64748B"],
        )
        fig_d.update_layout(height=400)
        st.plotly_chart(fig_d, width="stretch")

with tab2:
    col_c, col_d = st.columns(2)
    with col_c:
        src_df = (
            f_sess.groupby("traffic_source_name", as_index=False)
            .agg(
                sessions=("session_id", "count"),
                bounce_rate_pct=("is_bounce", lambda s: round(s.mean() * 100, 2)),
                conversion_rate_pct=("converted_flag", lambda s: round(s.mean() * 100, 2)),
                revenue_usd=("session_revenue_usd", "sum"),
            )
            .sort_values("revenue_usd", ascending=True)
        )
        fig_src = px.bar(
            src_df,
            x="revenue_usd",
            y="traffic_source_name",
            orientation="h",
            color="conversion_rate_pct",
            color_continuous_scale="Teal",
            title="Revenue & Conversion Rate by Traffic Source",
            labels={"revenue_usd": "Revenue (USD)", "traffic_source_name": "Traffic Source", "conversion_rate_pct": "CVR %"},
        )
        st.plotly_chart(fig_src, width="stretch")

    with col_d:
        reg_df = (
            f_sess.groupby(["region", "user_segment"], as_index=False)
            .agg(sessions=("session_id", "count"), revenue_usd=("session_revenue_usd", "sum"))
        )
        fig_reg = px.bar(
            reg_df,
            x="region",
            y="sessions",
            color="user_segment",
            barmode="group",
            title="Sessions by Region & User Segment",
            color_discrete_sequence=["#1E3A8A", "#0F766E", "#D97706"],
        )
        st.plotly_chart(fig_reg, width="stretch")

    st.subheader("Top 10 Pages by Views & Dwell Time")
    top_pages = (
        f_evt.groupby(["page_id", "page_url", "page_category"], as_index=False)
        .agg(
            page_views=("event_id", "count"),
            unique_sessions=("session_id", "nunique"),
            avg_time_on_page_sec=("time_on_page_sec", "mean"),
            revenue_usd=("revenue_usd", "sum"),
        )
        .sort_values("page_views", ascending=False)
        .head(10)
    )
    top_pages["avg_time_on_page_sec"] = top_pages["avg_time_on_page_sec"].round(1)
    st.dataframe(top_pages, width="stretch", hide_index=True)

with tab3:
    col_e, col_f = st.columns(2)
    with col_e:
        funnel_rows = [
            ("1. Landing / Visit", int((f_sess["max_funnel_step"] >= 1).sum())),
            ("2. Product View", int((f_sess["max_funnel_step"] >= 2).sum())),
            ("3. Add to Cart", int((f_sess["max_funnel_step"] >= 3).sum())),
            ("4. Begin Checkout", int((f_sess["max_funnel_step"] >= 4).sum())),
            ("5. Purchase", int(f_sess["converted_flag"].sum())),
        ]
        f_funnel = pd.DataFrame(funnel_rows, columns=["Stage", "Sessions"])
        fig_fun = px.funnel(f_funnel, x="Sessions", y="Stage", title="5-Step Conversion Funnel")
        st.plotly_chart(fig_fun, width="stretch")

    with col_f:
        # Unfiltered bot comparison for operational context
        bot_comp = pd.DataFrame(
            {
                "Category": ["Sessions", "Sessions", "Events", "Events"],
                "Traffic Type": ["Human", "Bot", "Human", "Bot"],
                "Count": [
                    int((sess_df["is_bot"] == 0).sum()),
                    int((sess_df["is_bot"] == 1).sum()),
                    int((evt_df["is_bot_event"] == 0).sum()),
                    int((evt_df["is_bot_event"] == 1).sum()),
                ],
            }
        )
        fig_bot = px.bar(
            bot_comp,
            x="Category",
            y="Count",
            color="Traffic Type",
            barmode="stack",
            title="Full Warehouse: Human vs Bot Traffic Load",
            color_discrete_map={"Human": "#0F766E", "Bot": "#DC2626"},
        )
        st.plotly_chart(fig_bot, width="stretch")

with tab4:
    st.subheader("Data Quality Audit Log (Zero Silent Drops)")
    st.dataframe(dq_df, width="stretch", hide_index=True)
    st.subheader("Manual Sessionisation & Timezone Verification Sample")
    st.dataframe(ver_df.head(30), width="stretch", hide_index=True)
