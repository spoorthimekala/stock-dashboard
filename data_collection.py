"""
Phase 1: Data Collection
Fetches historical stock data using yfinance and saves to CSV
"""

import yfinance as yf
import pandas as pd
import os
from datetime import datetime, timedelta

# ── Stocks to track (mix of US + India for broader analysis) ──────────────────
STOCKS = {
    "Technology": ["AAPL", "MSFT", "GOOGL", "META", "NVDA"],
    "Finance":    ["JPM", "BAC", "GS"],
    "Energy":     ["XOM", "CVX"],
    "Healthcare": ["JNJ", "PFE"],
    "Retail":     ["AMZN", "WMT"],
}

START_DATE = (datetime.today() - timedelta(days=365 * 2)).strftime("%Y-%m-%d")
END_DATE   = datetime.today().strftime("%Y-%m-%d")

os.makedirs("data/raw", exist_ok=True)
os.makedirs("data/processed", exist_ok=True)


def fetch_stock_data(ticker: str, sector: str) -> pd.DataFrame:
    """Download OHLCV data for a single ticker."""
    print(f"  Fetching {ticker}...")
    stock = yf.Ticker(ticker)
    df = stock.history(start=START_DATE, end=END_DATE)
    df.reset_index(inplace=True)
    df["Ticker"] = ticker
    df["Sector"] = sector
    df["Date"]   = pd.to_datetime(df["Date"]).dt.date
    return df[["Date", "Ticker", "Sector", "Open", "High", "Low", "Close", "Volume"]]


def fetch_all_stocks() -> pd.DataFrame:
    """Loop through all sectors and collect data."""
    all_data = []
    for sector, tickers in STOCKS.items():
        print(f"\nSector: {sector}")
        for ticker in tickers:
            try:
                df = fetch_stock_data(ticker, sector)
                all_data.append(df)
            except Exception as e:
                print(f"  WARNING: Could not fetch {ticker} — {e}")

    combined = pd.concat(all_data, ignore_index=True)
    combined.dropna(inplace=True)
    return combined


def add_technical_indicators(df: pd.DataFrame) -> pd.DataFrame:
    """Add moving averages and daily return per ticker."""
    results = []
    for ticker, group in df.groupby("Ticker"):
        group = group.sort_values("Date").copy()
        group["MA_20"]         = group["Close"].rolling(20).mean().round(2)
        group["MA_50"]         = group["Close"].rolling(50).mean().round(2)
        group["Daily_Return"]  = group["Close"].pct_change().round(4)
        group["Volatility_20"] = group["Daily_Return"].rolling(20).std().round(4)
        results.append(group)
    return pd.concat(results, ignore_index=True)


if __name__ == "__main__":
    print("=" * 55)
    print("  Stock Market Intelligence — Data Collection")
    print("=" * 55)

    raw = fetch_all_stocks()
    raw.to_csv("data/raw/stock_prices_raw.csv", index=False)
    print(f"\nRaw data saved  → {len(raw):,} rows")

    processed = add_technical_indicators(raw)
    processed.to_csv("data/processed/stock_prices.csv", index=False)
    print(f"Processed data saved → {len(processed):,} rows")

    print("\nSample:")
    print(processed.tail(3).to_string(index=False))
    print("\nDone!")
