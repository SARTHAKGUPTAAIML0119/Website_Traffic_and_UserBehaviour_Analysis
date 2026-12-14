"""
03_load_sql.py
Creates a SQLite database (data/web_analytics.db) from sql/schema.sql,
loads all cleaned star-schema CSVs from data/clean/, executes every named
query in sql/queries.sql, and saves each query result as a CSV inside
reports/sql_results/.
"""

from __future__ import annotations

import os
import re
import sqlite3
import pandas as pd

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CLEAN_DIR = os.path.join(BASE_DIR, "data", "clean")
DB_PATH = os.path.join(BASE_DIR, "data", "web_analytics.db")
SCHEMA_PATH = os.path.join(BASE_DIR, "sql", "schema.sql")
VIEWS_PATH = os.path.join(BASE_DIR, "sql", "views.sql")
QUERIES_PATH = os.path.join(BASE_DIR, "sql", "queries.sql")
OUT_DIR = os.path.join(BASE_DIR, "reports", "sql_results")

LOAD_ORDER = [
    "dim_date",
    "dim_users",
    "dim_pages",
    "dim_traffic_source",
    "fact_sessions",
    "fact_events",
]


def parse_named_queries(sql_text: str) -> list[tuple[str, str]]:
    """Split queries.sql into (query_name, sql_statement) pairs using -- @name tags."""
    pattern = re.compile(r"--\s*@name\s+([a-zA-Z0-9_]+)")
    matches = list(pattern.finditer(sql_text))
    queries = []
    for i, m in enumerate(matches):
        name = m.group(1)
        start = m.end()
        end = matches[i + 1].start() if i + 1 < len(matches) else len(sql_text)
        stmt = sql_text[start:end].strip()
        if stmt:
            queries.append((name, stmt))
    return queries


def main() -> None:
    os.makedirs(OUT_DIR, exist_ok=True)
    if os.path.exists(DB_PATH):
        os.remove(DB_PATH)

    conn = sqlite3.connect(DB_PATH)
    try:
        with open(SCHEMA_PATH, "r", encoding="utf-8") as f:
            schema_sql = f.read()
        conn.executescript(schema_sql)
        conn.execute("PRAGMA foreign_keys = ON;")

        for table_name in LOAD_ORDER:
            csv_path = os.path.join(CLEAN_DIR, f"{table_name}.csv")
            df = pd.read_csv(csv_path)
            df.to_sql(table_name, conn, if_exists="append", index=False)
            print(f"Loaded {table_name:<20} -> {len(df):,} rows")

        if os.path.exists(VIEWS_PATH):
            with open(VIEWS_PATH, "r", encoding="utf-8") as vf:
                conn.executescript(vf.read())
            print("Created SQLite analytical views from sql/views.sql")

        with open(QUERIES_PATH, "r", encoding="utf-8") as f:
            queries_sql = f.read()

        named_queries = parse_named_queries(queries_sql)
        for name, stmt in named_queries:
            res_df = pd.read_sql_query(stmt, conn)
            out_csv = os.path.join(OUT_DIR, f"{name}.csv")
            res_df.to_csv(out_csv, index=False)
            print(f"\n--- {name} ({len(res_df)} rows) ---")
            print(res_df.to_string(index=False))
    finally:
        conn.close()


if __name__ == "__main__":
    main()
