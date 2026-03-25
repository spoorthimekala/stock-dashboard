"""
Phase 3: Exploratory Data Analysis
Generates charts and statistical summaries saved to data/charts/
"""

import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import seaborn as sns
import numpy as np
import os

os.makedirs("data/charts", exist_ok=True)

# ── Style ─────────────────────────────────────────────────────────────────────
plt.rcParams.update({
    "figure.facecolor": "#0d1117",
    "axes.facecolor":   "#161b22",
    "axes.edgecolor":   "#30363d",
    "axes.labelcolor":  "#c9d1d9",
    "xtick.color":      "#8b949e",
    "ytick.color":      "#8b949e",
    "text.color":       "#c9d1d9",
    "grid.color":       "#21262d",
    "grid.linestyle":   "--",
    "grid.alpha":       0.6,
    "font.family":      "monospace",
})

SECTOR_COLORS = {
    "Technology": "#58a6ff",
    "Finance":    "#3fb950",
    "Energy":     "#f0883e",
    "Healthcare": "#bc8cff",
    "Retail":     "#ff7b72",
}


def load_data(path: str = "data/processed/stock_prices.csv") -> pd.DataFrame:
    df = pd.read_csv(path, parse_dates=["Date"])
    df.sort_values(["Ticker", "Date"], inplace=True)
    return df


# ── Chart 1: Normalised price trends ─────────────────────────────────────────
def plot_price_trends(df: pd.DataFrame):
    tickers = df["Ticker"].unique()
    fig, ax = plt.subplots(figsize=(14, 6))

    for ticker in tickers:
        d = df[df["Ticker"] == ticker].copy()
        sector = d["Sector"].iloc[0]
        base = d["Close"].iloc[0]
        ax.plot(d["Date"], d["Close"] / base * 100,
                label=ticker, color=SECTOR_COLORS.get(sector, "#58a6ff"),
                linewidth=1.2, alpha=0.85)

    ax.set_title("Normalised price trends (base = 100)", fontsize=14, pad=16)
    ax.set_xlabel("Date")
    ax.set_ylabel("Price (indexed)")
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %Y"))
    ax.axhline(100, color="#444", linewidth=0.8, linestyle="--")
    ax.legend(ncol=5, fontsize=8, framealpha=0.2)
    plt.tight_layout()
    plt.savefig("data/charts/01_price_trends.png", dpi=150)
    plt.close()
    print("  Saved: 01_price_trends.png")


# ── Chart 2: Sector volatility boxplot ────────────────────────────────────────
def plot_volatility(df: pd.DataFrame):
    fig, ax = plt.subplots(figsize=(10, 5))
    data = df.dropna(subset=["Volatility_20"])
    sectors = data["Sector"].unique()
    pos = list(range(len(sectors)))
    bp = ax.boxplot(
        [data[data["Sector"] == s]["Volatility_20"] * 100 for s in sectors],
        positions=pos, patch_artist=True, widths=0.5,
        medianprops=dict(color="white", linewidth=2)
    )
    colors = [SECTOR_COLORS.get(s, "#58a6ff") for s in sectors]
    for patch, color in zip(bp["boxes"], colors):
        patch.set_facecolor(color)
        patch.set_alpha(0.7)

    ax.set_xticks(pos)
    ax.set_xticklabels(sectors, rotation=20, ha="right")
    ax.set_title("20-day rolling volatility by sector (%)", fontsize=14, pad=16)
    ax.set_ylabel("Volatility (%)")
    plt.tight_layout()
    plt.savefig("data/charts/02_sector_volatility.png", dpi=150)
    plt.close()
    print("  Saved: 02_sector_volatility.png")


# ── Chart 3: Correlation heatmap ──────────────────────────────────────────────
def plot_correlation(df: pd.DataFrame):
    pivot = df.pivot_table(index="Date", columns="Ticker", values="Daily_Return")
    corr  = pivot.corr()

    fig, ax = plt.subplots(figsize=(10, 8))
    mask = np.triu(np.ones_like(corr, dtype=bool))
    sns.heatmap(corr, mask=mask, annot=True, fmt=".2f", cmap="coolwarm",
                center=0, ax=ax, linewidths=0.5,
                annot_kws={"size": 8}, cbar_kws={"shrink": 0.8})
    ax.set_title("Return correlation between stocks", fontsize=14, pad=16)
    plt.tight_layout()
    plt.savefig("data/charts/03_correlation_heatmap.png", dpi=150)
    plt.close()
    print("  Saved: 03_correlation_heatmap.png")


# ── Chart 4: Moving average crossover (AAPL) ─────────────────────────────────
def plot_ma_crossover(df: pd.DataFrame, ticker: str = "AAPL"):
    d = df[df["Ticker"] == ticker].dropna(subset=["MA_20", "MA_50"]).copy()
    fig, ax = plt.subplots(figsize=(14, 5))

    ax.plot(d["Date"], d["Close"], color="#c9d1d9", linewidth=1.0, label="Close", alpha=0.7)
    ax.plot(d["Date"], d["MA_20"], color="#58a6ff", linewidth=1.5, label="MA 20")
    ax.plot(d["Date"], d["MA_50"], color="#f0883e", linewidth=1.5, label="MA 50")

    # Highlight golden-cross / death-cross
    cross = d[(d["MA_20"] > d["MA_50"]) != (d["MA_20"].shift(1) > d["MA_50"].shift(1))]
    for _, row in cross.iterrows():
        color = "#3fb950" if row["MA_20"] > row["MA_50"] else "#ff7b72"
        ax.axvline(row["Date"], color=color, alpha=0.5, linewidth=1, linestyle="--")

    ax.set_title(f"{ticker} — Price with MA 20 / MA 50 crossover signals", fontsize=14, pad=16)
    ax.set_ylabel("Price (USD)")
    ax.legend(fontsize=9, framealpha=0.2)
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %Y"))
    plt.tight_layout()
    plt.savefig(f"data/charts/04_ma_crossover_{ticker}.png", dpi=150)
    plt.close()
    print(f"  Saved: 04_ma_crossover_{ticker}.png")


# ── Chart 5: Monthly returns heatmap ─────────────────────────────────────────
def plot_monthly_returns(df: pd.DataFrame):
    df2 = df.copy()
    df2["Month"] = df2["Date"].dt.to_period("M").astype(str)
    monthly = df2.groupby(["Ticker", "Month"])["Daily_Return"].sum().reset_index()
    pivot   = monthly.pivot(index="Ticker", columns="Month", values="Daily_Return") * 100

    fig, ax = plt.subplots(figsize=(16, 6))
    sns.heatmap(pivot, annot=True, fmt=".1f", cmap="RdYlGn",
                center=0, ax=ax, linewidths=0.3,
                annot_kws={"size": 7}, cbar_kws={"shrink": 0.6})
    ax.set_title("Monthly returns heatmap (%)", fontsize=14, pad=16)
    plt.xticks(rotation=45, ha="right", fontsize=8)
    plt.tight_layout()
    plt.savefig("data/charts/05_monthly_returns_heatmap.png", dpi=150)
    plt.close()
    print("  Saved: 05_monthly_returns_heatmap.png")


if __name__ == "__main__":
    print("=" * 55)
    print("  Stock Market Intelligence — EDA")
    print("=" * 55)

    df = load_data()
    print(f"\nLoaded {len(df):,} rows, {df['Ticker'].nunique()} tickers\n")

    print("Generating charts...")
    plot_price_trends(df)
    plot_volatility(df)
    plot_correlation(df)
    plot_ma_crossover(df)
    plot_monthly_returns(df)

    print("\nStatistical summary:")
    summary = df.groupby("Ticker").agg(
        avg_close=("Close", "mean"),
        avg_volume=("Volume", "mean"),
        avg_daily_return=("Daily_Return", "mean"),
        volatility=("Daily_Return", "std"),
    ).round(4)
    print(summary.to_string())
    print("\nAll charts saved to data/charts/")
