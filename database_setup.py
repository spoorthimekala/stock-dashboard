"""
Phase 2: SQL Database Design
Loads processed CSV into SQLite and runs analytical queries
"""

import sqlite3
import pandas as pd
import os

DB_PATH  = "data/stocks.db"
CSV_PATH = "data/processed/stock_prices.csv"


# ── Schema ────────────────────────────────────────────────────────────────────
SCHEMA = """
CREATE TABLE IF NOT EXISTS stocks (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    date        TEXT    NOT NULL,
    ticker      TEXT    NOT NULL,
    sector      TEXT    NOT NULL,
    open        REAL,
    high        REAL,
    low         REAL,
    close       REAL,
    volume      INTEGER,
    ma_20       REAL,
    ma_50       REAL,
    daily_return REAL,
    volatility_20 REAL
);

CREATE INDEX IF NOT EXISTS idx_ticker ON stocks(ticker);
CREATE INDEX IF NOT EXISTS idx_date   ON stocks(date);
CREATE INDEX IF NOT EXISTS idx_sector ON stocks(sector);
"""

# ── Analytical queries (great for resume) ─────────────────────────────────────
QUERIES = {
    "top_5_by_30d_return": """
        WITH latest AS (
            SELECT ticker, close,
                   ROW_NUMBER() OVER (PARTITION BY ticker ORDER BY date DESC) AS rn
            FROM stocks
        ),
        past_30 AS (
            SELECT ticker, close,
                   ROW_NUMBER() OVER (PARTITION BY ticker ORDER BY date DESC) AS rn
            FROM stocks
            WHERE date >= DATE('now', '-30 days')
        )
        SELECT l.ticker,
               ROUND(l.close, 2)  AS current_price,
               ROUND(p.close, 2)  AS price_30d_ago,
               ROUND((l.close - p.close) / p.close * 100, 2) AS return_30d_pct
        FROM   latest l
        JOIN   past_30 p ON l.ticker = p.ticker AND l.rn = 1 AND p.rn >= 20
        GROUP  BY l.ticker
        ORDER  BY return_30d_pct DESC
        LIMIT  5;
    """,

    "avg_volume_by_sector": """
        SELECT   sector,
                 COUNT(DISTINCT ticker)     AS num_stocks,
                 ROUND(AVG(volume), 0)      AS avg_daily_volume,
                 ROUND(AVG(volatility_20)*100, 2) AS avg_volatility_pct
        FROM     stocks
        WHERE    date >= DATE('now', '-90 days')
        GROUP BY sector
        ORDER BY avg_daily_volume DESC;
    """,

    "monthly_returns": """
        SELECT   ticker,
                 STRFTIME('%Y-%m', date)  AS month,
                 ROUND(SUM(daily_return) * 100, 2) AS monthly_return_pct
        FROM     stocks
        WHERE    daily_return IS NOT NULL
        GROUP BY ticker, month
        ORDER BY ticker, month;
    """,

    "best_worst_day": """
        SELECT ticker,
               MAX(daily_return) AS best_day_return,
               MIN(daily_return) AS worst_day_return,
               ROUND(AVG(daily_return)*100, 4) AS avg_daily_return_pct
        FROM   stocks
        GROUP  BY ticker
        ORDER  BY avg_daily_return_pct DESC;
    """,

    "above_ma50": """
        SELECT date, ticker, sector,
               ROUND(close, 2)  AS close,
               ROUND(ma_50, 2)  AS ma_50,
               CASE WHEN close > ma_50 THEN 'Bullish' ELSE 'Bearish' END AS signal
        FROM   stocks
        WHERE  date = (SELECT MAX(date) FROM stocks)
          AND  ma_50 IS NOT NULL
        ORDER  BY signal, sector;
    """,
}


def setup_database(csv_path: str = CSV_PATH, db_path: str = DB_PATH):
    """Create the SQLite DB and load data from CSV."""
    os.makedirs("data", exist_ok=True)
    conn = sqlite3.connect(db_path)
    conn.executescript(SCHEMA)

    df = pd.read_csv(csv_path)
    df.columns = [c.lower() for c in df.columns]
    df.to_sql("stocks", conn, if_exists="replace", index=False)
    conn.commit()

    count = conn.execute("SELECT COUNT(*) FROM stocks").fetchone()[0]
    print(f"Database ready  → {count:,} rows in '{db_path}'")
    conn.close()


def run_queries(db_path: str = DB_PATH) -> dict:
    """Run all analytical queries and return results as DataFrames."""
    conn = sqlite3.connect(db_path)
    results = {}
    print("\nRunning analytical queries...")
    for name, sql in QUERIES.items():
        try:
            df = pd.read_sql_query(sql, conn)
            results[name] = df
            print(f"  ✓ {name}: {len(df)} rows")
        except Exception as e:
            print(f"  ✗ {name}: {e}")
    conn.close()
    return results


def export_excel(results: dict, path: str = "data/processed/insights.xlsx"):
    """Export each query result to a separate Excel sheet."""
    with pd.ExcelWriter(path, engine="openpyxl") as writer:
        for sheet_name, df in results.items():
            df.to_excel(writer, sheet_name=sheet_name[:31], index=False)
    print(f"\nExcel report saved → {path}")


if __name__ == "__main__":
    print("=" * 55)
    print("  Stock Market Intelligence — SQL Setup & Analysis")
    print("=" * 55)

    setup_database()
    results = run_queries()
    export_excel(results)

    print("\nTop 5 stocks by 30-day return:")
    if "top_5_by_30d_return" in results:
        print(results["top_5_by_30d_return"].to_string(index=False))

    print("\nBullish / Bearish signals (vs MA50):")
    if "above_ma50" in results:
        print(results["above_ma50"].to_string(index=False))
