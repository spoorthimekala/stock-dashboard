"""
Phase 4 & 5: Streamlit Dashboard
Run with:  streamlit run app.py
"""

import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
import sqlite3
import os
from datetime import datetime, timedelta

# ── Page config ───────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Stock Intelligence Dashboard",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Custom CSS ────────────────────────────────────────────────────────────────
st.markdown("""
<style>
  [data-testid="stAppViewContainer"] { background: #0d1117; }
  [data-testid="stSidebar"]          { background: #161b22; border-right: 1px solid #30363d; }
  .metric-card {
    background: #161b22; border: 1px solid #30363d;
    border-radius: 10px; padding: 16px; text-align: center;
  }
  .metric-card .label { color: #8b949e; font-size: 13px; margin-bottom: 6px; }
  .metric-card .value { color: #c9d1d9; font-size: 26px; font-weight: 700; }
  .metric-card .delta { font-size: 14px; margin-top: 4px; }
  .positive { color: #3fb950; }
  .negative { color: #f85149; }
  h1, h2, h3 { color: #f0f6fc !important; }
  .stSelectbox label, .stDateInput label, .stMultiSelect label { color: #8b949e !important; }
  footer { visibility: hidden; }
</style>
""", unsafe_allow_html=True)

# ── Data loading ──────────────────────────────────────────────────────────────
DB_PATH  = "data/stocks.db"
CSV_PATH = "data/processed/stock_prices.csv"

SECTOR_COLORS = {
    "Technology": "#58a6ff",
    "Finance":    "#3fb950",
    "Energy":     "#f0883e",
    "Healthcare": "#bc8cff",
    "Retail":     "#ff7b72",
}


@st.cache_data(ttl=3600)
def load_data():
    if os.path.exists(CSV_PATH):
        df = pd.read_csv(CSV_PATH, parse_dates=["Date"])
        df.sort_values(["Ticker", "Date"], inplace=True)
        return df
    st.error("No data found. Please run data_collection.py first.")
    st.stop()


@st.cache_data(ttl=3600)
def run_sql(query: str):
    if not os.path.exists(DB_PATH):
        return pd.DataFrame()
    conn = sqlite3.connect(DB_PATH)
    result = pd.read_sql_query(query, conn)
    conn.close()
    return result


def get_plotly_layout(title: str = "") -> dict:
    return dict(
        title=dict(text=title, font=dict(color="#f0f6fc", size=15)),
        paper_bgcolor="#161b22",
        plot_bgcolor="#0d1117",
        font=dict(color="#8b949e", size=12),
        xaxis=dict(gridcolor="#21262d", linecolor="#30363d"),
        yaxis=dict(gridcolor="#21262d", linecolor="#30363d"),
        margin=dict(l=40, r=20, t=50, b=40),
        hovermode="x unified",
    )


# ── Load ──────────────────────────────────────────────────────────────────────
df = load_data()
tickers = sorted(df["Ticker"].unique().tolist())
sectors = sorted(df["Sector"].unique().tolist())

# ── Sidebar ───────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("## 📈 Stock Intelligence")
    st.markdown("---")

    selected_tickers = st.multiselect(
        "Select stocks", tickers, default=tickers[:3]
    )
    selected_sector = st.selectbox(
        "Filter by sector", ["All"] + sectors
    )
    date_range = st.date_input(
        "Date range",
        value=[df["Date"].min(), df["Date"].max()],
        min_value=df["Date"].min(),
        max_value=df["Date"].max(),
    )
    show_ma = st.checkbox("Show moving averages", value=True)
    chart_type = st.radio("Chart type", ["Line", "Candlestick"])

    st.markdown("---")
    st.markdown("**About this project**")
    st.markdown(
        "Built with Python, SQL, and Streamlit. "
        "Data via yfinance API. "
        "Deployed on Streamlit Cloud."
    )

# ── Filter data ───────────────────────────────────────────────────────────────
if len(date_range) == 2:
    start, end = pd.Timestamp(date_range[0]), pd.Timestamp(date_range[1])
else:
    start, end = df["Date"].min(), df["Date"].max()

filtered = df[(df["Date"] >= start) & (df["Date"] <= end)]

if selected_sector != "All":
    filtered = filtered[filtered["Sector"] == selected_sector]
    if not selected_tickers:
        selected_tickers = filtered["Ticker"].unique().tolist()

view = filtered[filtered["Ticker"].isin(selected_tickers)] if selected_tickers else filtered

# ── Header ────────────────────────────────────────────────────────────────────
st.title("📊 Stock Market Intelligence Dashboard")
st.markdown(
    f"Showing **{len(selected_tickers)} stocks** | "
    f"Period: **{start.strftime('%d %b %Y')} – {end.strftime('%d %b %Y')}**"
)

# ── KPI cards ─────────────────────────────────────────────────────────────────
if selected_tickers:
    cols = st.columns(len(selected_tickers[:6]))
    for i, ticker in enumerate(selected_tickers[:6]):
        d = df[df["Ticker"] == ticker].sort_values("Date")
        if d.empty:
            continue
        latest = d.iloc[-1]
        prev   = d.iloc[-2] if len(d) > 1 else d.iloc[-1]
        chg    = (latest["Close"] - prev["Close"]) / prev["Close"] * 100
        cls    = "positive" if chg >= 0 else "negative"
        arrow  = "▲" if chg >= 0 else "▼"

        cols[i].markdown(f"""
        <div class="metric-card">
          <div class="label">{ticker}</div>
          <div class="value">${latest["Close"]:.2f}</div>
          <div class="delta {cls}">{arrow} {abs(chg):.2f}%</div>
        </div>
        """, unsafe_allow_html=True)

st.markdown("<br>", unsafe_allow_html=True)

# ── Main price chart ──────────────────────────────────────────────────────────
tab1, tab2, tab3, tab4 = st.tabs(
    ["📈 Price Chart", "📊 Sector Analysis", "🔥 Correlation", "🗃️ SQL Insights"]
)

with tab1:
    if selected_tickers:
        if chart_type == "Line":
            fig = go.Figure()
            for ticker in selected_tickers:
                d = view[view["Ticker"] == ticker]
                sector = d["Sector"].iloc[0] if not d.empty else "Technology"
                color  = SECTOR_COLORS.get(sector, "#58a6ff")
                fig.add_trace(go.Scatter(
                    x=d["Date"], y=d["Close"],
                    name=ticker, line=dict(color=color, width=2),
                    hovertemplate=f"<b>{ticker}</b><br>Date: %{{x}}<br>Price: $%{{y:.2f}}<extra></extra>"
                ))
                if show_ma and not d.empty:
                    fig.add_trace(go.Scatter(
                        x=d["Date"], y=d["MA_20"],
                        name=f"{ticker} MA20", line=dict(color=color, width=1, dash="dot"),
                        opacity=0.6, showlegend=False
                    ))
                    fig.add_trace(go.Scatter(
                        x=d["Date"], y=d["MA_50"],
                        name=f"{ticker} MA50", line=dict(color=color, width=1, dash="dash"),
                        opacity=0.4, showlegend=False
                    ))
        else:
            # Candlestick — first ticker only
            ticker = selected_tickers[0]
            d = view[view["Ticker"] == ticker]
            fig = go.Figure(go.Candlestick(
                x=d["Date"], open=d["Open"], high=d["High"],
                low=d["Low"],  close=d["Close"], name=ticker,
                increasing_line_color="#3fb950",
                decreasing_line_color="#f85149",
            ))

        fig.update_layout(**get_plotly_layout("Price history"), height=420)
        st.plotly_chart(fig, use_container_width=True)

        # Volume bar chart
        fig_v = go.Figure()
        for ticker in selected_tickers:
            d = view[view["Ticker"] == ticker]
            sector = d["Sector"].iloc[0] if not d.empty else "Technology"
            fig_v.add_trace(go.Bar(
                x=d["Date"], y=d["Volume"],
                name=ticker, marker_color=SECTOR_COLORS.get(sector, "#58a6ff"),
                opacity=0.7
            ))
        fig_v.update_layout(**get_plotly_layout("Trading volume"), height=220, barmode="overlay")
        st.plotly_chart(fig_v, use_container_width=True)

with tab2:
    col_a, col_b = st.columns(2)

    with col_a:
        sector_vol = (
            filtered.groupby("Sector")["Volatility_20"]
            .mean().dropna().reset_index()
        )
        sector_vol.columns = ["Sector", "Avg Volatility"]
        sector_vol["Avg Volatility"] = sector_vol["Avg Volatility"] * 100
        colors = [SECTOR_COLORS.get(s, "#58a6ff") for s in sector_vol["Sector"]]
        fig_sv = px.bar(
            sector_vol, x="Sector", y="Avg Volatility",
            color="Sector", color_discrete_map=SECTOR_COLORS,
        )
        fig_sv.update_layout(**get_plotly_layout("Avg 20-day volatility by sector (%)"), height=340)
        st.plotly_chart(fig_sv, use_container_width=True)

    with col_b:
        latest_date = df["Date"].max()
        latest_df = df[df["Date"] == latest_date].copy()
        latest_df["Bullish"] = latest_df["Close"] > latest_df["MA_50"]
        signal_counts = latest_df.groupby(["Sector", "Bullish"]).size().reset_index(name="count")
        fig_sig = px.bar(
            signal_counts, x="Sector", y="count",
            color="Bullish",
            color_discrete_map={True: "#3fb950", False: "#f85149"},
            labels={"Bullish": "Above MA50"},
        )
        fig_sig.update_layout(**get_plotly_layout("Bullish vs Bearish signals (vs MA50)"), height=340)
        st.plotly_chart(fig_sig, use_container_width=True)

    # Monthly return heatmap
    df2 = filtered.copy()
    df2["Month"] = df2["Date"].dt.to_period("M").astype(str)
    monthly = df2.groupby(["Ticker", "Month"])["Daily_Return"].sum().reset_index()
    monthly["Monthly_Return_Pct"] = monthly["Daily_Return"] * 100
    pivot = monthly.pivot(index="Ticker", columns="Month", values="Monthly_Return_Pct")

    fig_heat = px.imshow(
        pivot, color_continuous_scale="RdYlGn",
        color_continuous_midpoint=0, text_auto=".1f",
        aspect="auto",
    )
    fig_heat.update_layout(**get_plotly_layout("Monthly returns heatmap (%)"), height=380)
    st.plotly_chart(fig_heat, use_container_width=True)

with tab3:
    pivot_corr = (
        filtered.pivot_table(index="Date", columns="Ticker", values="Daily_Return")
        .dropna(axis=1, thresh=30)
    )
    if len(pivot_corr.columns) >= 2:
        corr = pivot_corr.corr().round(2)
        fig_corr = px.imshow(
            corr, color_continuous_scale="RdBu", color_continuous_midpoint=0,
            text_auto=True, aspect="auto",
        )
        fig_corr.update_layout(**get_plotly_layout("Return correlation heatmap"), height=480)
        st.plotly_chart(fig_corr, use_container_width=True)

        st.markdown("#### Key insight")
        max_corr = corr.unstack().drop_duplicates()
        max_corr = max_corr[max_corr < 1].idxmax()
        pair = max_corr
        st.info(
            f"📌 **{pair[0]}** and **{pair[1]}** have the highest correlation "
            f"(**{corr.loc[pair[0], pair[1]]:.2f}**), suggesting they move together — "
            "diversifying between them offers limited risk reduction."
        )

with tab4:
    st.markdown("### SQL-powered insights")
    st.markdown("These queries run live against the SQLite database.")

    queries = {
        "Top 5 stocks by 30-day return": """
            SELECT ticker,
                   ROUND(AVG(close), 2) AS avg_close,
                   ROUND(SUM(daily_return)*100, 2) AS total_return_30d_pct
            FROM   stocks
            WHERE  date >= DATE('now', '-30 days')
              AND  daily_return IS NOT NULL
            GROUP  BY ticker
            ORDER  BY total_return_30d_pct DESC
            LIMIT  5
        """,
        "Average volatility by sector (last 90 days)": """
            SELECT   sector,
                     COUNT(DISTINCT ticker) AS stocks,
                     ROUND(AVG(volatility_20)*100, 3) AS avg_volatility_pct
            FROM     stocks
            WHERE    date >= DATE('now', '-90 days')
              AND    volatility_20 IS NOT NULL
            GROUP BY sector
            ORDER BY avg_volatility_pct DESC
        """,
        "Latest bullish/bearish signals": """
            SELECT date, ticker, sector,
                   ROUND(close,2) AS close,
                   ROUND(ma_50,2) AS ma_50,
                   CASE WHEN close > ma_50 THEN '🟢 Bullish' ELSE '🔴 Bearish' END AS signal
            FROM   stocks
            WHERE  date = (SELECT MAX(date) FROM stocks)
              AND  ma_50 IS NOT NULL
            ORDER  BY signal, sector
        """,
    }

    for label, sql in queries.items():
        with st.expander(f"📋 {label}", expanded=False):
            st.code(sql.strip(), language="sql")
            result = run_sql(sql)
            if not result.empty:
                st.dataframe(result, use_container_width=True, hide_index=True)
            else:
                st.warning("No data — run database_setup.py first.")

# ── Footer ────────────────────────────────────────────────────────────────────
st.markdown("---")
st.markdown(
    "<p style='text-align:center;color:#444;font-size:12px;'>"
    "Stock Market Intelligence Dashboard · Built with Python, SQLite & Streamlit · "
    "Data: yfinance API</p>",
    unsafe_allow_html=True,
)
