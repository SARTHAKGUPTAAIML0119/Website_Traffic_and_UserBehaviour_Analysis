"""
05_build_excel_dashboard.py
Builds a ready-to-open Microsoft Excel workbook (reports/Website_Traffic_Dashboard.xlsx)
implementing the Prompt P14 Excel route with:
  - Dashboard sheet (KPI cards with live COUNTIFS/SUMIFS/AVERAGEIFS cross-check formulas + native Excel charts)
  - Summary_Tables sheet (Monthly, Traffic Source, Region, Funnel)
  - Data_Quality_Log sheet
  - fact_sessions_data sheet (backing data for live Excel formulas)
"""

from __future__ import annotations

import os
import openpyxl
from openpyxl.chart import BarChart, LineChart, Reference
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
import pandas as pd

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CLEAN_DIR = os.path.join(BASE_DIR, "data", "clean")
REPORTS_DIR = os.path.join(BASE_DIR, "reports")
SQL_DIR = os.path.join(REPORTS_DIR, "sql_results")
OUT_XLSX = os.path.join(REPORTS_DIR, "Website_Traffic_Dashboard.xlsx")


def style_header_row(ws, row_idx: int, n_cols: int, fill_hex: str = "1E3A8A") -> None:
    fill = PatternFill(start_color=fill_hex, end_color=fill_hex, fill_type="solid")
    font = Font(color="FFFFFF", bold=True, size=10)
    thin = Side(border_style="thin", color="D1D5DB")
    border = Border(left=thin, right=thin, top=thin, bottom=thin)
    for c in range(1, n_cols + 1):
        cell = ws.cell(row=row_idx, column=c)
        cell.fill = fill
        cell.font = font
        cell.alignment = Alignment(horizontal="center", vertical="center")
        cell.border = border


def write_df_to_sheet(ws, df: pd.DataFrame, start_row: int = 1, start_col: int = 1, fill_hex: str = "1E3A8A") -> int:
    for c_offset, col_name in enumerate(df.columns):
        ws.cell(row=start_row, column=start_col + c_offset, value=col_name)
    style_header_row_offset(ws, start_row, start_col, len(df.columns), fill_hex)

    thin = Side(border_style="thin", color="E5E7EB")
    border = Border(left=thin, right=thin, top=thin, bottom=thin)
    for r_offset, row_vals in enumerate(df.itertuples(index=False), start=1):
        for c_offset, val in enumerate(row_vals):
            cell = ws.cell(row=start_row + r_offset, column=start_col + c_offset, value=val)
            cell.border = border
    return start_row + len(df)


def style_header_row_offset(ws, row_idx: int, start_col: int, n_cols: int, fill_hex: str) -> None:
    fill = PatternFill(start_color=fill_hex, end_color=fill_hex, fill_type="solid")
    font = Font(color="FFFFFF", bold=True, size=10)
    thin = Side(border_style="thin", color="D1D5DB")
    border = Border(left=thin, right=thin, top=thin, bottom=thin)
    for c in range(start_col, start_col + n_cols):
        cell = ws.cell(row=row_idx, column=c)
        cell.fill = fill
        cell.font = font
        cell.alignment = Alignment(horizontal="center", vertical="center")
        cell.border = border


def main() -> None:
    sessions = pd.read_csv(os.path.join(CLEAN_DIR, "fact_sessions.csv"))
    dq_log = pd.read_csv(os.path.join(REPORTS_DIR, "data_quality_log.csv"))
    q1 = pd.read_csv(os.path.join(SQL_DIR, "q1_bot_vs_human_summary.csv"))
    q2 = pd.read_csv(os.path.join(SQL_DIR, "q2_monthly_trend_lag.csv"))
    q3 = pd.read_csv(os.path.join(SQL_DIR, "q3_traffic_source_performance.csv"))
    q4 = pd.read_csv(os.path.join(SQL_DIR, "q4_conversion_funnel.csv"))

    wb = openpyxl.Workbook()

    # 1. Dashboard Sheet
    ws_dash = wb.active
    ws_dash.title = "Dashboard"
    ws_dash.views.sheetView[0].showGridLines = True

    ws_dash["A1"] = "Project 28: Website Traffic & User Behaviour Dashboard (Excel Route)"
    ws_dash["A1"].font = Font(size=15, bold=True, color="1E3A8A")
    ws_dash["A2"] = "All KPIs below are dynamically calculated via Excel COUNTIFS / SUMIFS / AVERAGEIFS from fact_sessions_data."
    ws_dash["A2"].font = Font(size=10, italic=True, color="4B5563")

    # KPI Cross-Check Table (rows 4..12)
    kpi_headers = ["KPI Metric", "Formula Value", "Expected (Python/SQL)", "Excel Formula Used"]
    for i, h in enumerate(kpi_headers, start=1):
        ws_dash.cell(row=4, column=i, value=h)
    style_header_row_offset(ws_dash, 4, 1, 4, "1E3A8A")

    n_rows = len(sessions) + 1  # header + data in fact_sessions_data
    # Columns in fact_sessions: L=is_bounce (12), M=is_bot (13), O=converted_flag (15), P=session_revenue_usd (16), J=session_duration_sec (10)
    kpis_excel = [
        ("Total Sessions (All)", f"=COUNTA(fact_sessions_data!A2:A{n_rows})", 5539, "#,##0"),
        ("Human Sessions (is_bot=0)", f"=COUNTIF(fact_sessions_data!M2:M{n_rows}, 0)", 5174, "#,##0"),
        ("Bot Sessions (is_bot=1)", f"=COUNTIF(fact_sessions_data!M2:M{n_rows}, 1)", 365, "#,##0"),
        ("Human Bounce Sessions", f"=COUNTIFS(fact_sessions_data!M2:M{n_rows}, 0, fact_sessions_data!L2:L{n_rows}, 1)", 2539, "#,##0"),
        ("Human Bounce Rate", "=B8/B6", 0.4907, "0.00%"),
        ("Human Conversions", f"=COUNTIFS(fact_sessions_data!M2:M{n_rows}, 0, fact_sessions_data!O2:O{n_rows}, 1)", 463, "#,##0"),
        ("Human Conversion Rate", "=B10/B6", 0.0895, "0.00%"),
        ("Total Human Revenue (USD)", f"=SUMIF(fact_sessions_data!M2:M{n_rows}, 0, fact_sessions_data!P2:P{n_rows})", 51877.0, "$#,##0.00"),
        ("Avg Human Session Duration (sec)", f"=AVERAGEIF(fact_sessions_data!M2:M{n_rows}, 0, fact_sessions_data!J2:J{n_rows})", 124.3, "0.0"),
    ]
    thin = Side(border_style="thin", color="D1D5DB")
    border = Border(left=thin, right=thin, top=thin, bottom=thin)
    for idx, (label, formula, expected, num_fmt) in enumerate(kpis_excel, start=5):
        ws_dash.cell(row=idx, column=1, value=label).font = Font(bold=True)
        c_val = ws_dash.cell(row=idx, column=2, value=formula)
        c_val.number_format = num_fmt
        c_val.font = Font(bold=True, color="0F766E")
        c_exp = ws_dash.cell(row=idx, column=3, value=expected)
        c_exp.number_format = num_fmt
        ws_dash.cell(row=idx, column=4, value=formula.lstrip("=")).font = Font(name="Consolas", size=9, color="374151")
        for c in range(1, 5):
            ws_dash.cell(row=idx, column=c).border = border

    ws_dash.column_dimensions["A"].width = 34
    ws_dash.column_dimensions["B"].width = 18
    ws_dash.column_dimensions["C"].width = 22
    ws_dash.column_dimensions["D"].width = 56

    # 2. Summary_Tables Sheet
    ws_sum = wb.create_sheet("Summary_Tables")
    ws_sum["A1"] = "Monthly Human Traffic & Revenue"
    ws_sum["A1"].font = Font(bold=True, size=12, color="1E3A8A")
    q2_sub = q2[["month_name", "human_sessions", "bounce_rate_pct", "conversions", "revenue_usd"]].copy()
    write_df_to_sheet(ws_sum, q2_sub, start_row=2, start_col=1, fill_hex="1E3A8A")

    ws_sum["G1"] = "Traffic Source Scorecard"
    ws_sum["G1"].font = Font(bold=True, size=12, color="0F766E")
    q3_sub = q3[["traffic_source_name", "human_sessions", "bounce_rate_pct", "conversion_rate_pct", "revenue_usd"]].copy()
    write_df_to_sheet(ws_sum, q3_sub, start_row=2, start_col=7, fill_hex="0F766E")

    ws_sum["A17"] = "5-Step Conversion Funnel"
    ws_sum["A17"].font = Font(bold=True, size=12, color="1E3A8A")
    write_df_to_sheet(ws_sum, q4[["funnel_stage", "sessions_reached", "pct_of_human_sessions"]], start_row=18, start_col=1, fill_hex="1E3A8A")

    ws_sum["G17"] = "Human vs Bot Summary"
    ws_sum["G17"].font = Font(bold=True, size=12, color="DC2626")
    write_df_to_sheet(ws_sum, q1[["traffic_class", "total_sessions", "total_events", "conversions", "total_revenue_usd"]], start_row=18, start_col=7, fill_hex="DC2626")

    for col_letter in ["A", "B", "C", "D", "E", "G", "H", "I", "J", "K"]:
        ws_sum.column_dimensions[col_letter].width = 20

    # Add Native Excel Charts onto Dashboard sheet
    chart1 = BarChart()
    chart1.title = "Monthly Human Sessions (2025)"
    chart1.y_axis.title = "Sessions"
    chart1.x_axis.title = "Month"
    data1 = Reference(ws_sum, min_col=2, min_row=2, max_row=14)
    cats1 = Reference(ws_sum, min_col=1, min_row=3, max_row=14)
    chart1.add_data(data1, titles_from_data=True)
    chart1.set_categories(cats1)
    chart1.legend = None
    chart1.width = 16
    chart1.height = 9
    ws_dash.add_chart(chart1, "A16")

    chart2 = BarChart()
    chart2.type = "bar"
    chart2.title = "Revenue (USD) by Traffic Source"
    chart2.x_axis.title = "Revenue (USD)"
    data2 = Reference(ws_sum, min_col=11, min_row=2, max_row=8)
    cats2 = Reference(ws_sum, min_col=7, min_row=3, max_row=8)
    chart2.add_data(data2, titles_from_data=True)
    chart2.set_categories(cats2)
    chart2.legend = None
    chart2.width = 16
    chart2.height = 9
    ws_dash.add_chart(chart2, "D16")

    chart3 = BarChart()
    chart3.type = "bar"
    chart3.title = "Conversion Funnel (Human Sessions)"
    data3 = Reference(ws_sum, min_col=2, min_row=18, max_row=23)
    cats3 = Reference(ws_sum, min_col=1, min_row=19, max_row=23)
    chart3.add_data(data3, titles_from_data=True)
    chart3.set_categories(cats3)
    chart3.legend = None
    chart3.width = 16
    chart3.height = 8
    ws_dash.add_chart(chart3, "A35")

    # 3. Data_Quality_Log Sheet
    ws_dq = wb.create_sheet("Data_Quality_Log")
    write_df_to_sheet(ws_dq, dq_log, start_row=1, start_col=1, fill_hex="1E3A8A")
    ws_dq.column_dimensions["A"].width = 42
    ws_dq.column_dimensions["B"].width = 68
    ws_dq.column_dimensions["C"].width = 16

    # 4. Backing fact_sessions_data Sheet
    ws_fact = wb.create_sheet("fact_sessions_data")
    write_df_to_sheet(ws_fact, sessions, start_row=1, start_col=1, fill_hex="374151")
    ws_fact.freeze_panes = "A2"

    wb.save(OUT_XLSX)
    print(f"Saved Excel Dashboard workbook: {OUT_XLSX}")


if __name__ == "__main__":
    main()
