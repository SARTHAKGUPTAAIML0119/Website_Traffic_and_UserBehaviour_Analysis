"""
07_build_report_pdf.py
Generates a polished, submission-ready PDF report (docs/Project_28_Final_Report.pdf)
containing the full project description, verified KPI tables, data-quality log,
test results, Star Schema ER diagram, all 4 analytical PNG charts, and clickable
GitHub repository link.
"""

from __future__ import annotations

import base64
import json
import os
import subprocess
import tempfile
import pandas as pd

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOCS_DIR = os.path.join(BASE_DIR, "docs")
REPORTS_DIR = os.path.join(BASE_DIR, "reports")
CHARTS_DIR = os.path.join(REPORTS_DIR, "charts")
SQL_DIR = os.path.join(REPORTS_DIR, "sql_results")
OUT_PDF = os.path.join(DOCS_DIR, "Project_28_Final_Report.pdf")

GITHUB_URL = "https://github.com/SARTHAKGUPTAAIML0119/Website_Traffic_and_UserBehaviour_Analysis"
CHROME_CANDIDATES = [
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
]


def img_to_data_uri(path: str) -> str:
    with open(path, "rb") as f:
        b64 = base64.b64encode(f.read()).decode("ascii")
    return f"data:image/png;base64,{b64}"


def find_browser() -> str:
    for p in CHROME_CANDIDATES:
        if os.path.exists(p):
            return p
    raise FileNotFoundError("Neither Chrome nor Edge executable was found for PDF rendering.")


def build_html() -> str:
    with open(os.path.join(REPORTS_DIR, "kpis.json"), "r", encoding="utf-8") as f:
        kpis = json.load(f)

    dq_df = pd.read_csv(os.path.join(REPORTS_DIR, "data_quality_log.csv"))
    test_df = pd.read_csv(os.path.join(REPORTS_DIR, "test_results.csv"))
    q1_df = pd.read_csv(os.path.join(SQL_DIR, "q1_bot_vs_human_summary.csv"))
    q3_df = pd.read_csv(os.path.join(SQL_DIR, "q3_traffic_source_performance.csv"))
    q4_df = pd.read_csv(os.path.join(SQL_DIR, "q4_conversion_funnel.csv"))
    q6_df = pd.read_csv(os.path.join(SQL_DIR, "q6_regional_and_segment_breakdown.csv"))

    er_uri = img_to_data_uri(os.path.join(DOCS_DIR, "er_diagram.png"))
    c1_uri = img_to_data_uri(os.path.join(CHARTS_DIR, "01_monthly_trend.png"))
    c2_uri = img_to_data_uri(os.path.join(CHARTS_DIR, "02_by_region.png"))
    c3_uri = img_to_data_uri(os.path.join(CHARTS_DIR, "03_by_category.png"))
    c4_uri = img_to_data_uri(os.path.join(CHARTS_DIR, "04_problem_area.png"))

    dq_rows_html = "\n".join(
        f"<tr><td>{r.issue}</td><td>{r.rule_applied}</td><td class='num'>{int(r.rows_affected):,}</td></tr>"
        for r in dq_df.itertuples(index=False)
    )

    q1_rows_html = "\n".join(
        f"<tr><td><strong>{r.traffic_class}</strong></td><td class='num'>{int(r.total_sessions):,}</td>"
        f"<td class='num'>{int(r.total_events):,}</td><td class='num'>{int(r.bounce_sessions):,}</td>"
        f"<td class='num'>{r.bounce_rate_pct:.2f}%</td><td class='num'>{int(r.conversions):,}</td>"
        f"<td class='num'>{r.conversion_rate_pct:.2f}%</td><td class='num'>${r.total_revenue_usd:,.2f}</td></tr>"
        for r in q1_df.itertuples(index=False)
    )

    q3_rows_html = "\n".join(
        f"<tr><td><strong>{r.traffic_source_name}</strong></td><td>{r.channel_group}</td>"
        f"<td class='num'>{int(r.human_sessions):,}</td><td class='num'>{r.avg_duration_sec:.1f}s</td>"
        f"<td class='num'>{r.bounce_rate_pct:.2f}%</td><td class='num'>{int(r.conversions):,}</td>"
        f"<td class='num'>{r.conversion_rate_pct:.2f}%</td><td class='num'>${r.revenue_usd:,.2f}</td>"
        f"<td>{r.channel_tier}</td></tr>"
        for r in q3_df.itertuples(index=False)
    )

    q4_rows_html = "\n".join(
        f"<tr><td>{r.funnel_stage}</td><td class='num'>{int(r.sessions_reached):,}</td>"
        f"<td class='num'>{r.pct_of_human_sessions:.2f}%</td></tr>"
        for r in q4_df.itertuples(index=False)
    )

    q6_rows_html = "\n".join(
        f"<tr><td>{r.region}</td><td>{r.user_segment}</td><td class='num'>{int(r.human_sessions):,}</td>"
        f"<td class='num'>{r.bounce_rate_pct:.2f}%</td><td class='num'>{int(r.conversions):,}</td>"
        f"<td class='num'>{r.conversion_rate_pct:.2f}%</td><td class='num'>${r.revenue_usd:,.2f}</td></tr>"
        for r in q6_df.itertuples(index=False)
    )

    test_rows_html = "\n".join(
        f"<tr><td><strong>{r.test_id}</strong></td><td>{r.test_name}</td>"
        f"<td><span class='badge-pass'>{r.status}</span></td><td>{r.details}</td></tr>"
        for r in test_df.itertuples(index=False)
    )

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<title>Project 28 Final Report - Website Traffic and User Behaviour Analysis</title>
<style>
  @page {{
    size: A4;
    margin: 12mm 13mm 12mm 13mm;
  }}
  body {{
    font-family: 'Segoe UI', Arial, sans-serif;
    color: #0F172A;
    line-height: 1.42;
    font-size: 9.4pt;
    margin: 0;
  }}
  .cover-banner {{
    background: linear-gradient(135deg, #1E3A8A 0%, #0F766E 100%);
    color: #FFFFFF;
    padding: 16px 20px;
    border-radius: 10px;
    margin-bottom: 12px;
  }}
  .cover-kicker {{
    font-size: 8.5pt;
    text-transform: uppercase;
    letter-spacing: 1.2px;
    opacity: 0.88;
    margin-bottom: 4px;
  }}
  .cover-title {{
    font-size: 20pt;
    font-weight: 700;
    margin: 0 0 6px 0;
  }}
  .cover-sub {{
    font-size: 10pt;
    opacity: 0.94;
    margin: 0 0 12px 0;
  }}
  .repo-box {{
    background: rgba(255,255,255,0.14);
    border: 1px solid rgba(255,255,255,0.30);
    padding: 8px 12px;
    border-radius: 6px;
    font-size: 9pt;
  }}
  .repo-box a {{
    color: #FDE68A;
    font-weight: 600;
    text-decoration: underline;
    word-break: break-all;
  }}
  .kpi-grid {{
    display: grid;
    grid-template-columns: repeat(5, 1fr);
    gap: 8px;
    margin-bottom: 16px;
  }}
  .kpi-card {{
    background: #F8FAFC;
    border: 1px solid #CBD5E1;
    border-top: 3px solid #1E3A8A;
    border-radius: 6px;
    padding: 8px 10px;
    text-align: center;
  }}
  .kpi-label {{
    font-size: 7.5pt;
    color: #475569;
    text-transform: uppercase;
    font-weight: 600;
  }}
  .kpi-val {{
    font-size: 13pt;
    font-weight: 700;
    color: #0F172A;
    margin-top: 2px;
  }}
  h2 {{
    color: #1E3A8A;
    font-size: 12.5pt;
    border-bottom: 2px solid #E2E8F0;
    padding-bottom: 3px;
    margin: 16px 0 8px 0;
    page-break-after: avoid;
  }}
  h3 {{
    color: #0F766E;
    font-size: 10.5pt;
    margin: 10px 0 5px 0;
    page-break-after: avoid;
  }}
  p, li {{
    margin: 4px 0;
  }}
  ul, ol {{
    padding-left: 18px;
    margin: 4px 0 8px 0;
  }}
  table {{
    width: 100%;
    border-collapse: collapse;
    margin: 5px 0 10px 0;
    font-size: 8pt;
    page-break-inside: auto;
  }}
  tr {{
    page-break-inside: avoid;
  }}
  th {{
    background-color: #1E3A8A;
    color: #FFFFFF;
    text-align: left;
    padding: 4px 6px;
    font-weight: 600;
  }}
  td {{
    border-bottom: 1px solid #E2E8F0;
    padding: 3px 6px;
    vertical-align: top;
  }}
  tr:nth-child(even) td {{
    background-color: #F8FAFC;
  }}
  td.num, th.num {{
    text-align: right;
    font-variant-numeric: tabular-nums;
  }}
  .badge-pass {{
    display: inline-block;
    background: #DCFCE7;
    color: #166534;
    font-weight: 700;
    padding: 1px 6px;
    border-radius: 4px;
    font-size: 7.5pt;
  }}
  .figure {{
    text-align: center;
    margin: 10px 0 14px 0;
    page-break-inside: avoid;
  }}
  .figure img {{
    max-width: 100%;
    border: 1px solid #CBD5E1;
    border-radius: 6px;
    padding: 4px;
    background: #FFFFFF;
  }}
  .caption {{
    font-size: 8.2pt;
    color: #475569;
    font-style: italic;
    margin-top: 4px;
  }}
  .two-col {{
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 10px;
    page-break-inside: avoid;
  }}
  .callout {{
    background: #EFF6FF;
    border-left: 4px solid #1E3A8A;
    padding: 8px 12px;
    border-radius: 0 6px 6px 0;
    margin: 8px 0;
    font-size: 9pt;
  }}
  .page-break {{
    page-break-before: always;
  }}
  code {{
    font-family: Consolas, monospace;
    background: #F1F5F9;
    padding: 1px 4px;
    border-radius: 3px;
    font-size: 8.5pt;
  }}
</style>
</head>
<body>

<div class="cover-banner">
  <div class="cover-kicker">Project No. 28 &bull; Operations, IT and Supply Chain &bull; Final Project Report</div>
  <div class="cover-title">Website Traffic and User Behaviour Analysis</div>
  <div class="cover-sub">End-to-End Clickstream Engineering, UTC Sessionisation, Star-Schema Warehousing &amp; Analytics (Python, SQLite / Oracle SQL, Streamlit &amp; Excel)</div>
  <div class="repo-box">
    <strong>Author:</strong> Sarthak Gupta &nbsp;|&nbsp;
    <strong>GitHub Repository:</strong>
    <a href="{GITHUB_URL}">{GITHUB_URL}</a>
  </div>
</div>

<div class="kpi-grid">
  <div class="kpi-card">
    <div class="kpi-label">Human Sessions</div>
    <div class="kpi-val">{kpis['human_sessions']:,}</div>
  </div>
  <div class="kpi-card">
    <div class="kpi-label">Bounce Rate</div>
    <div class="kpi-val">{kpis['human_bounce_rate_pct']:.2f}%</div>
  </div>
  <div class="kpi-card">
    <div class="kpi-label">Conversion Rate</div>
    <div class="kpi-val">{kpis['human_conversion_rate_pct']:.2f}%</div>
  </div>
  <div class="kpi-card">
    <div class="kpi-label">Total Revenue</div>
    <div class="kpi-val">${kpis['total_revenue_usd']:,.0f}</div>
  </div>
  <div class="kpi-card">
    <div class="kpi-label">Automated Tests</div>
    <div class="kpi-val">9 / 9 PASS</div>
  </div>
</div>

<h2>1. Abstract &amp; Problem Statement</h2>
<p>
E-commerce and digital operations teams collect high-volume clickstream logs across multiple regions, devices, and timezones, yet raw event logs cannot directly measure user engagement, funnel drop-off, or channel ROI. Without deterministic sessionisation, bot isolation, and timezone normalization, automated crawlers inflate hit counts, single-page bounces distort engagement metrics, and acquisition attribution breaks across geographic offsets.
</p>
<p>
This project builds a reproducible analytics pipeline in <strong>Python (<code>pandas</code>, <code>NumPy</code>, <code>Matplotlib</code>, <code>Streamlit</code>)</strong> and <strong>SQLite / Oracle SQL</strong>. From <code>17,779</code> raw clickstream events, <code>1,215</code> user rows, and <code>14</code> page records (seed <code>42</code>), the pipeline cleans and repairs data defects with zero silent drops, normalizes multi-timezone ISO timestamps to UTC, reconstructs <code>5,539</code> sessions using a 30-minute inactivity window, flags <code>365</code> bot sessions (<code>6,687</code> events), loads a 6-table star schema, and achieves <strong>exact numeric parity</strong> across Python, SQL, Streamlit, and Excel.
</p>

<h2>2. Data Architecture &amp; Star Schema Diagram</h2>
<p>
The warehouse implements a grain-separated star schema in <code>sql/schema.sql</code> (SQLite) and <code>sql/schema_oracle.sql</code> (Oracle SQL) with primary keys, foreign keys, and <code>CHECK</code> constraints across four conformed dimensions (<code>dim_date</code>, <code>dim_users</code>, <code>dim_pages</code>, <code>dim_traffic_source</code>) and two fact tables (<code>fact_sessions</code> at session grain and <code>fact_events</code> at event grain).
</p>

<div class="figure">
  <img src="{er_uri}" alt="Star Schema ER Diagram" style="max-height: 310px;">
  <div class="caption">Figure 1: Star Schema Entity-Relationship Diagram (4 Conformed Dimensions + 2 Fact Tables).</div>
</div>

<div class="page-break"></div>

<h2>3. Data Cleaning &amp; Audit Log (Zero Silent Drops)</h2>
<div class="callout">
  <strong>Row Conservation Guarantee:</strong> <code>17,779</code> raw events = <code>17,659</code> clean events (<code>fact_events</code>) + <code>40</code> quarantined orphan events (<code>quarantined_events.csv</code>) + <code>80</code> exact duplicates removed. Zero rows are silently discarded.
</div>
<table>
  <thead>
    <tr><th>Data Quality Issue</th><th>Rule Applied</th><th class="num">Rows Affected</th></tr>
  </thead>
  <tbody>
    {dq_rows_html}
  </tbody>
</table>

<div class="page-break"></div>

<h2>4. Implementation Pipeline</h2>
<ul>
  <li><strong>Data Generation (<code>src/01_generate_data.py</code>):</strong> Deterministic synthetic dataset (<code>SEED=42</code>) spanning Jan–Dec 2025 with injected duplicates, nulls, invalid numbers, inconsistent casing, bot bursts, single-page bounces, and local timezone offsets (<code>-05:00</code>, <code>+00:00</code>, <code>+01:00</code>, <code>+05:30</code>, <code>+10:00</code>).</li>
  <li><strong>Cleaning &amp; Sessionisation (<code>src/02_clean_data.py</code>):</strong> Normalizes timestamps to UTC, repairs/quarantines anomalies, groups chronological events per <code>user_id</code> using a 1,800-second (30-minute) timeout, flags bots via User-Agent regex and velocity (&gt;30 events/min), and exports star-schema CSVs plus <code>reports/manual_session_verification.csv</code>.</li>
  <li><strong>SQLite &amp; Oracle Warehousing (<code>src/03_load_sql.py</code>, <code>sql/*.sql</code>):</strong> Builds <code>data/web_analytics.db</code>, creates analytical views (<code>vw_human_sessions_enriched</code>, <code>vw_channel_scorecard</code>, <code>vw_monthly_kpis</code>), runs 7 business queries (using <code>JOIN</code>, <code>GROUP BY</code>, <code>CASE</code>, and <code>LAG</code>), and provides full Oracle SQL equivalents.</li>
  <li><strong>Interactive Dashboards &amp; Charts:</strong> Generates <code>reports/kpis.json</code> and 4 PNG charts (<code>src/04_analysis_charts.py</code>), a formula-driven Excel workbook (<code>reports/Website_Traffic_Dashboard.xlsx</code> via <code>src/05_build_excel_dashboard.py</code>), and an interactive Streamlit + Plotly web app (<code>app.py</code>).</li>
</ul>

<h2>5. Analytical Results</h2>
<h3>5.1 Human vs. Bot Traffic Isolation (SQL Query Q1)</h3>
<table>
  <thead>
    <tr><th>Traffic Class</th><th class="num">Sessions</th><th class="num">Events</th><th class="num">Bounces</th><th class="num">Bounce Rate</th><th class="num">Conversions</th><th class="num">CVR</th><th class="num">Revenue (USD)</th></tr>
  </thead>
  <tbody>{q1_rows_html}</tbody>
</table>

<h3>5.2 Acquisition Channel Performance (Human Traffic — SQL Query Q3)</h3>
<table>
  <thead>
    <tr><th>Traffic Source</th><th>Group</th><th class="num">Sessions</th><th class="num">Avg Dur</th><th class="num">Bounce %</th><th class="num">Orders</th><th class="num">CVR %</th><th class="num">Revenue</th><th>Tier</th></tr>
  </thead>
  <tbody>{q3_rows_html}</tbody>
</table>

<div class="two-col">
  <div>
    <h3>5.3 5-Step Conversion Funnel (Q4)</h3>
    <table>
      <thead><tr><th>Funnel Stage</th><th class="num">Sessions</th><th class="num">% of Human</th></tr></thead>
      <tbody>{q4_rows_html}</tbody>
    </table>
  </div>
  <div>
    <h3>5.4 Regional &amp; Segment Summary (Q6)</h3>
    <table>
      <thead><tr><th>Region</th><th>Segment</th><th class="num">Sessions</th><th class="num">Bounce %</th><th class="num">Orders</th><th class="num">CVR %</th><th class="num">Revenue</th></tr></thead>
      <tbody>{q6_rows_html}</tbody>
    </table>
  </div>
</div>

<div class="page-break"></div>

<h2>6. Visual Analytics &amp; Diagnostic Charts</h2>
<div class="two-col">
  <div class="figure">
    <img src="{c1_uri}" alt="Monthly Trend">
    <div class="caption">Figure 2: Monthly Human Sessions &amp; Revenue Trend (2025).</div>
  </div>
  <div class="figure">
    <img src="{c2_uri}" alt="Regional Breakdown">
    <div class="caption">Figure 3: Human Sessions, Revenue &amp; CVR by Region.</div>
  </div>
</div>
<div class="two-col">
  <div class="figure">
    <img src="{c3_uri}" alt="Traffic Source Performance">
    <div class="caption">Figure 4: Revenue, Bounce Rate &amp; CVR by Traffic Source.</div>
  </div>
  <div class="figure">
    <img src="{c4_uri}" alt="Funnel and Bot Diagnostics">
    <div class="caption">Figure 5: Conversion Funnel Drop-Off &amp; Bot Log Inflation.</div>
  </div>
</div>

<h2>7. Key Insights &amp; Recommendations</h2>
<ol>
  <li><strong>Mandatory Bot Filtering:</strong> Bots account for only <code>6.59%</code> of sessions (<code>365</code>) yet generate <code>37.87%</code> of raw clickstream events (<code>6,687</code>) with <code>0</code> conversions. Marketing KPIs and server alerts must enforce <code>is_bot = 0</code>.</li>
  <li><strong>Scale High-ROI Email Lifecycle Campaigns:</strong> Email achieved the highest conversion rate (<code>17.63%</code>) and lowest bounce rate (<code>33.17%</code>), generating <code>$12,670.00</code> from just <code>624</code> sessions—nearly matching Paid Search (<code>$12,431.00</code> from <code>1,061</code> sessions).</li>
  <li><strong>Optimize Social Media Landing Pages:</strong> Social Media suffers a <code>64.47%</code> bounce rate and <code>2.92%</code> conversion rate across <code>926</code> sessions; route social ads directly to dedicated product/pricing pages rather than generic blog content.</li>
  <li><strong>Close the Mobile UX Gap:</strong> Mobile bounce rates (~<code>54.3%</code>) exceed Desktop (~<code>45.4%</code>) by ~9 percentage points; prioritize mobile page-load optimization and checkout ergonomics.</li>
  <li><strong>Reduce Top-of-Funnel &amp; Checkout Drop-Off:</strong> <code>55.88%</code> of human sessions exit before viewing a product (<code>5,174</code> &rarr; <code>2,283</code>) and <code>31.61%</code> abandon checkout (<code>677</code> &rarr; <code>463</code>); add product CTAs on landing/blog pages and trigger cart-abandonment follow-ups.</li>
</ol>

<div style="page-break-inside: avoid;">
<h2>8. Automated Verification &amp; Test Results (<code>tests/test_pipeline.py</code>)</h2>
<table>
  <thead><tr><th>ID</th><th>Test Case</th><th>Status</th><th>Verified Result</th></tr></thead>
  <tbody>{test_rows_html}</tbody>
</table>
</div>

<h2>9. Limitations, Conclusion &amp; References</h2>
<p>
<strong>Limitations:</strong> The dataset is deterministic synthetic clickstream data (<code>SEED=42</code>); single-page sessions record <code>0</code> seconds elapsed due to the absence of exit-ping beacons; Oracle SQL scripts are syntax-ready equivalents while local execution runs on SQLite.
</p>
<p>
<strong>Conclusion:</strong> The pipeline reliably transforms messy, multi-timezone clickstream logs into a verified star-schema warehouse, SQLite/Oracle SQL analytical views, automated test suite (<code>9/9 PASS</code>), interactive Streamlit app, and Excel dashboard workbook.
</p>
<p>
<strong>References:</strong> (1) Google Analytics 4 Sessionisation Standard (30-min inactivity rule); (2) Kimball &amp; Ross, <em>The Data Warehouse Toolkit</em>; (3) Python <code>pandas</code> &amp; <code>sqlite3</code> Documentation; (4) Oracle Database SQL Language Reference.
</p>

<div class="callout" style="margin-top: 12px;">
  <strong>Full Source Code, Datasets &amp; Interactive App:</strong>
  <a href="{GITHUB_URL}">{GITHUB_URL}</a>
</div>

</body>
</html>
"""


def main() -> None:
    browser = find_browser()
    html_str = build_html()

    os.makedirs(DOCS_DIR, exist_ok=True)
    with tempfile.NamedTemporaryFile("w", suffix=".html", delete=False, encoding="utf-8") as tmp:
        tmp.write(html_str)
        tmp_html = tmp.name

    try:
        cmd = [
            browser,
            "--headless",
            "--disable-gpu",
            "--no-pdf-header-footer",
            f"--print-to-pdf={OUT_PDF}",
            tmp_html,
        ]
        subprocess.run(cmd, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        size_kb = os.path.getsize(OUT_PDF) / 1024
        print(f"Saved PDF report: {OUT_PDF} ({size_kb:.1f} KB)")
    finally:
        if os.path.exists(tmp_html):
            os.remove(tmp_html)


if __name__ == "__main__":
    main()
