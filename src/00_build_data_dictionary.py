"""
build_data_dictionary.py (helper script)
Creates a formatted Excel workbook docs/Data_Dictionary.xlsx from the actual
raw and clean CSV schemas and sample values.
"""
import os
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_XLSX = os.path.join(BASE_DIR, "docs", "Data_Dictionary.xlsx")

ROWS = [
    # Raw tables
    ("raw_users", "user_id", "TEXT (PK)", "Unique visitor/customer identifier", "USR_0001; deduplicated on load"),
    ("raw_users", "country", "TEXT", "Visitor country (contains messy casing/aliases in raw)", "Germany / india / U.S. -> standardized"),
    ("raw_users", "region", "TEXT", "Geographic macro-region (contains 12 nulls in raw)", "Europe, APAC, North America"),
    ("raw_users", "signup_date", "TEXT (DATE)", "Account registration date (mixed YYYY-MM-DD & DD/MM/YYYY)", "2024-11-01; nulls imputed to 2024-01-01"),
    ("raw_users", "user_segment", "TEXT", "User loyalty tier", "New, Returning, VIP"),
    ("raw_users", "timezone_offset", "TEXT", "User local UTC offset", "+05:30, -05:00, +00:00"),
    ("raw_pages", "page_id", "TEXT (PK)", "Unique page identifier", "PG_01 .. PG_12"),
    ("raw_pages", "page_url", "TEXT", "Relative website URL path", "/, /products/analytics-pro, /checkout"),
    ("raw_pages", "page_category", "TEXT", "Functional grouping of page", "Landing, Product, Funnel_Cart, Conversion"),
    ("raw_pages", "funnel_step", "INTEGER", "Conversion funnel stage (0=Non-funnel, 1..5=Funnel)", "1=Landing, 2=Product, 3=Cart, 4=Checkout, 5=Purchase"),
    ("raw_events", "event_id", "TEXT (PK)", "Unique clickstream event identifier", "EVT_000001"),
    ("raw_events", "user_id", "TEXT (FK)", "Visitor identifier (25 nulls in raw quarantined)", "USR_0452"),
    ("raw_events", "page_id", "TEXT (FK)", "Page identifier (15 PG_99 invalids quarantined)", "PG_01"),
    ("raw_events", "event_timestamp", "TEXT (ISO-8601)", "Raw local event timestamp with timezone offset", "2025-01-01T02:18:27-05:00"),
    ("raw_events", "event_type", "TEXT", "User interaction type", "page_view, product_view, add_to_cart, begin_checkout, purchase"),
    ("raw_events", "traffic_source", "TEXT", "Acquisition channel (nulls & casing defects in raw)", "Organic Search, Paid Search, Email, Direct"),
    ("raw_events", "device_type", "TEXT", "Client device category", "Desktop, Mobile, Tablet"),
    ("raw_events", "user_agent", "TEXT", "HTTP User-Agent string used for bot detection", "Mozilla/5.0 ... or Googlebot/2.1"),
    ("raw_events", "time_on_page_sec", "FLOAT", "Dwell time on page in seconds (negatives/outliers in raw)", "72.0; clamped to [0, 1800]"),
    ("raw_events", "revenue_usd", "FLOAT", "Transaction revenue in USD (negatives in raw)", "0.0 or 129.0 on purchase events"),
    # Clean star schema
    ("dim_date", "date_key", "INTEGER (PK)", "Surrogate integer date key (YYYYMMDD)", "20250101"),
    ("dim_date", "full_date", "TEXT (DATE)", "ISO calendar date", "2025-01-01"),
    ("dim_date", "year", "INTEGER", "Calendar year", "2025"),
    ("dim_date", "quarter", "INTEGER", "Calendar quarter (1-4)", "1..4"),
    ("dim_date", "month", "INTEGER", "Calendar month (1-12)", "1..12"),
    ("dim_date", "month_name", "TEXT", "Abbreviated month name", "Jan, Feb, ..., Dec"),
    ("dim_date", "day_of_week", "INTEGER", "ISO weekday (1=Mon, 7=Sun)", "1..7"),
    ("dim_date", "day_name", "TEXT", "Abbreviated weekday name", "Mon .. Sun"),
    ("dim_date", "is_weekend", "INTEGER", "Weekend indicator flag", "0 or 1"),
    ("dim_users", "user_id", "TEXT (PK)", "Unique deduplicated user identifier", "USR_0001"),
    ("dim_users", "country", "TEXT", "Standardized country name", "India, United States, United Kingdom, Germany, Canada, Australia"),
    ("dim_users", "region", "TEXT", "Standardized macro-region", "APAC, North America, Europe"),
    ("dim_users", "signup_date", "TEXT (DATE)", "Standardized ISO registration date", "2024-11-01"),
    ("dim_users", "user_segment", "TEXT", "Standardized customer segment", "New, Returning, VIP"),
    ("dim_users", "timezone_offset", "TEXT", "User local UTC offset", "+05:30, -05:00"),
    ("dim_pages", "page_id", "TEXT (PK)", "Unique page identifier", "PG_01 .. PG_12"),
    ("dim_pages", "page_url", "TEXT", "Canonical relative URL", "/products/analytics-pro"),
    ("dim_pages", "page_category", "TEXT", "Trimmed page category", "Landing, Product, Pricing, Conversion"),
    ("dim_pages", "funnel_step", "INTEGER", "Funnel stage rank (0-5)", "0..5"),
    ("dim_traffic_source", "traffic_source_id", "TEXT (PK)", "Surrogate channel key", "SRC_01 .. SRC_06"),
    ("dim_traffic_source", "traffic_source_name", "TEXT", "Canonical acquisition source", "Organic Search, Paid Search, Social Media, Email, Direct, Referral"),
    ("dim_traffic_source", "channel_group", "TEXT", "High-level marketing channel group", "Organic, Paid, Social, Owned/CRM, Direct, Referral"),
    ("fact_sessions", "session_id", "TEXT (PK)", "Session ID from 30-min UTC inactivity rule", "SES_000001"),
    ("fact_sessions", "user_id", "TEXT (FK)", "References dim_users(user_id)", "USR_0001"),
    ("fact_sessions", "date_key", "INTEGER (FK)", "UTC session start date key -> dim_date(date_key)", "20250101"),
    ("fact_sessions", "traffic_source_id", "TEXT (FK)", "First-touch source -> dim_traffic_source", "SRC_01"),
    ("fact_sessions", "entry_page_id", "TEXT (FK)", "First page viewed in session -> dim_pages", "PG_01"),
    ("fact_sessions", "exit_page_id", "TEXT (FK)", "Last page viewed in session -> dim_pages", "PG_08"),
    ("fact_sessions", "device_type", "TEXT", "Session primary device category", "Desktop, Mobile, Tablet"),
    ("fact_sessions", "session_start_utc", "TEXT (TIMESTAMP)", "UTC start timestamp of first event", "2025-01-01 07:18:27"),
    ("fact_sessions", "session_end_utc", "TEXT (TIMESTAMP)", "UTC end timestamp of last event", "2025-01-01 07:25:10"),
    ("fact_sessions", "session_duration_sec", "INTEGER", "Elapsed seconds (session_end - session_start)", "0 for single-page; >= 0"),
    ("fact_sessions", "page_views_count", "INTEGER", "Total events/page hits within session", ">= 1"),
    ("fact_sessions", "is_bounce", "INTEGER", "1 if page_views_count=1 and converted_flag=0", "0 or 1"),
    ("fact_sessions", "is_bot", "INTEGER", "1 if bot User-Agent or >30 hits/min burst", "0 or 1"),
    ("fact_sessions", "max_funnel_step", "INTEGER", "Deepest funnel step reached in session (0-5)", "0..5"),
    ("fact_sessions", "converted_flag", "INTEGER", "1 if session contains a purchase event", "0 or 1"),
    ("fact_sessions", "session_revenue_usd", "REAL", "Total USD revenue generated in session", "0.00 or 129.00"),
    ("fact_events", "event_id", "TEXT (PK)", "Unique deduplicated event identifier", "EVT_000001"),
    ("fact_events", "session_id", "TEXT (FK)", "Parent session -> fact_sessions(session_id)", "SES_000001"),
    ("fact_events", "user_id", "TEXT (FK)", "Visitor -> dim_users(user_id)", "USR_0452"),
    ("fact_events", "page_id", "TEXT (FK)", "Visited page -> dim_pages(page_id)", "PG_11"),
    ("fact_events", "date_key", "INTEGER (FK)", "UTC event date -> dim_date(date_key)", "20250101"),
    ("fact_events", "traffic_source_id", "TEXT (FK)", "Acquisition source -> dim_traffic_source", "SRC_05"),
    ("fact_events", "event_ts_utc", "TEXT (TIMESTAMP)", "Normalized UTC timestamp", "2025-01-01 07:18:27"),
    ("fact_events", "event_type", "TEXT", "Standardized lowercase event action", "page_view, product_view, add_to_cart, begin_checkout, purchase"),
    ("fact_events", "device_type", "TEXT", "Standardized device category", "Desktop, Mobile, Tablet"),
    ("fact_events", "time_on_page_sec", "INTEGER", "Cleaned dwell time clamped to [0, 1800]", "0..1800"),
    ("fact_events", "revenue_usd", "REAL", "Cleaned event revenue (>= 0)", "0.00 or 49.00..299.00"),
    ("fact_events", "is_bot_event", "INTEGER", "1 if event belongs to a flagged bot session", "0 or 1"),
    ("fact_events", "event_seq_in_session", "INTEGER", "1-based chronological order inside session", "1, 2, 3..."),
]

wb = openpyxl.Workbook()
ws = wb.active
ws.title = "Data Dictionary"

headers = ["Table", "Column", "Type", "Description", "Example / Rule"]
ws.append(headers)

header_fill = PatternFill(start_color="1F4E78", end_color="1F4E78", fill_type="solid")
header_font = Font(color="FFFFFF", bold=True, size=11)
thin = Side(border_style="thin", color="D9D9D9")
border = Border(left=thin, right=thin, top=thin, bottom=thin)

for col_idx in range(1, 6):
    cell = ws.cell(row=1, column=col_idx)
    cell.fill = header_fill
    cell.font = header_font
    cell.alignment = Alignment(horizontal="left", vertical="center")
    cell.border = border

raw_fill = PatternFill(start_color="FFF8E7", end_color="FFF8E7", fill_type="solid")
clean_fill = PatternFill(start_color="F4F8FB", end_color="F4F8FB", fill_type="solid")

for r_idx, row in enumerate(ROWS, start=2):
    ws.append(list(row))
    fill = raw_fill if row[0].startswith("raw_") else clean_fill
    for c_idx in range(1, 6):
        cell = ws.cell(row=r_idx, column=c_idx)
        cell.fill = fill
        cell.border = border
        cell.alignment = Alignment(horizontal="left", vertical="top", wrap_text=True)
        if c_idx in (1, 2):
            cell.font = Font(bold=(c_idx == 2), size=10)

widths = [20, 24, 18, 48, 48]
for i, w in enumerate(widths, start=1):
    ws.column_dimensions[openpyxl.utils.get_column_letter(i)].width = w

ws.freeze_panes = "A2"
ws.auto_filter.ref = f"A1:E{len(ROWS) + 1}"
os.makedirs(os.path.dirname(OUT_XLSX), exist_ok=True)
wb.save(OUT_XLSX)
print(f"Saved {OUT_XLSX} with {len(ROWS)} rows")
