import streamlit as st
import yfinance as yf
import pandas as pd
import pandas_ta as ta
import plotly.graph_objects as go
from plotly.subplots import make_subplots

# ----------------------------------------
# 1. Page Configuration
# ----------------------------------------
st.set_page_config(
    page_title="Real-Time Stock Dashboard & TA",
    page_icon="📈",
    layout="wide"
)

st.title("📈 Advanced Stock Dashboard with Technical Analysis")
st.markdown("Track live stock data, view automated technical analysis reports, and analyze trends.")

# ----------------------------------------
# 2. Sidebar Controls
# ----------------------------------------
st.sidebar.header("Dashboard Configuration")

# Stock Ticker Selection
ticker_list = ["AAPL", "MSFT", "GOOGL", "AMZN", "NVDA", "TSLA", "RELIANCE.NS", "TCS.NS"]
selected_ticker = st.sidebar.selectbox("Select Stock Ticker", ticker_list)

# Time Frame Selection (Ensuring enough historical data for indicators)
time_intervals = {
    "3 Months (1d interval)": ("3mo", "1d"),
    "6 Months (1d interval)": ("6mo", "1d"),
    "1 Year (1d interval)": ("1y", "1d"),
    "1 Month (1d interval - Note: TA report may disable)": ("1mo", "1d")
}
selected_period_label = st.sidebar.selectbox("Select Time Frame", list(time_intervals.keys()))
period, interval = time_intervals[selected_period_label]

st.sidebar.button("🔄 Refresh Data")

# ----------------------------------------
# 3. Data Fetching & Indicator Processing
# ----------------------------------------
@st.cache_data(ttl=10)
def fetch_and_analyze_stock(ticker, period, interval):
    try:
        stock = yf.Ticker(ticker)
        df = stock.history(period=period, interval=interval)
        info = stock.info
        
        # Calculate Technical Indicators if enough data exists
        if not df.empty and len(df) > 20:
            df['RSI'] = ta.rsi(df['Close'], length=14)
            
            macd_df = ta.macd(df['Close'], fast=12, slow=26, signal=9)
            if macd_df is not None:
                df = pd.concat([df, macd_df], axis=1)
            
            df['SMA_20'] = ta.sma(df['Close'], length=20)
            df['EMA_50'] = ta.ema(df['Close'], length=50)
            
        return df, info
    except Exception as e:
        st.error(f"Error fetching data: {e}")
        return pd.DataFrame(), {}

df, info = fetch_and_analyze_stock(selected_ticker, period, interval)

# ----------------------------------------
# 4. Main Dashboard Layout
# ----------------------------------------
if not df.empty and info:
    
    # --- KEY FINANCIAL METRICS SUMMARY ---
    st.subheader(f"{info.get('longName', selected_ticker)} Summary")
    
    current_price = info.get("currentPrice", df['Close'].iloc[-1])
    previous_close = info.get("previousClose", df['Close'].iloc[0])
    price_change = current_price - previous_close
    price_change_pct = (price_change / previous_close) * 100
    
    col1, col2, col3, col4 = st.columns(4)
    currency_symbol = "₹" if "NS" in selected_ticker else "$"
    
    col1.metric("Current Price", f"{currency_symbol}{current_price:,.2f}", f"{price_change:+.2f} ({price_change_pct:+.2f}%)")
    col2.metric("20 Day SMA", f"{currency_symbol}{df['SMA_20'].iloc[-1]:,.2f}" if 'SMA_20' in df and not pd.isna(df['SMA_20'].iloc[-1]) else "N/A")
    col3.metric("50 Day EMA", f"{currency_symbol}{df['EMA_50'].iloc[-1]:,.2f}" if 'EMA_50' in df and not pd.isna(df['EMA_50'].iloc[-1]) else "N/A")
    col4.metric("Current RSI (14)", f"{df['RSI'].iloc[-1]:.2f}" if 'RSI' in df and not pd.isna(df['RSI'].iloc[-1]) else "N/A")
    
    st.markdown("---")
    
    # --- AUTOMATED TECHNICAL ANALYSIS REPORT ---
    st.subheader("📊 Automated Technical Analysis Report")
    
    # Safely extract latest indicators
    latest_rsi = df['RSI'].iloc[-1] if 'RSI' in df else None
    latest_close = df['Close'].iloc[-1]
    latest_sma20 = df['SMA_20'].iloc[-1] if 'SMA_20' in df else None
    latest_ema50 = df['EMA_50'].iloc[-1] if 'EMA_50' in df else None
    
    # Data safety validation check
    if pd.isna(latest_rsi) or pd.isna(latest_sma20) or pd.isna(latest_ema50):
        st.warning("⚠️ **Not enough data to generate a full technical report.** Please select a longer time frame (e.g., 3 Months or 6 Months) in the sidebar to allow the moving averages to compute correctly.")
    else:
        rsi_status = "Neutral"
        rsi_desc = "The stock is currently trading in a balanced range."
        if latest_rsi > 70:
            rsi_status = "⚠️ Overbought (Bearish Risk)"
            rsi_desc = "RSI is above 70, indicating the asset may be overvalued and primed for a trend reversal or pullback."
        elif latest_rsi < 30:
            rsi_status = "✅ Oversold (Bullish Opportunity)"
            rsi_desc = "RSI is below 30, suggesting the asset might be undervalued or heavily oversold, presenting a potential buying opportunity."

        trend_status = "Neutral"
        trend_desc = "Price is consolidating between major moving averages."
        if latest_close > latest_sma20 and latest_sma20 > latest_ema50:
            trend_status = "🚀 Strong Bullish Trend"
            trend_desc = "The price is comfortably above its 20-day SMA and 50-day EMA, confirming strong short-to-mid term upward momentum."
        elif latest_close < latest_sma20 and latest_sma20 < latest_ema50:
            trend_status = "📉 Strong Bearish Trend"
            trend_desc = "The price is trading below its key moving averages, indicating sustained downward selling pressure."

        # Display analysis reports cleanly side-by-side
        ta_col1, ta_col2 = st.columns(2)
        with ta_col1:
            st.info(f"**Momentum Indicator (RSI):** {rsi_status}\n\n{rsi_desc}")
        with ta_col2:
            st.success(f"**Trend Indicator (Moving Averages):** {trend_status}\n\n{trend_desc}")
        
    st.markdown("---")
    
    # --- CHARTS VISUALIZATION (Price & RSI Subplot) ---
    st.subheader("Price & Momentum Visualization")
    
    fig = make_subplots(rows=2, cols=1, shared_xaxes=True, 
                        vertical_spacing=0.08, 
                        row_width=[0.3, 0.7])
    
    # Add Candlestick Chart
    fig.add_trace(go.Candlestick(
        x=df.index, open=df['Open'], high=df['High'], low=df['Low'], close=df['Close'],
        name="Price Data"
    ), row=1, col=1)
    
    # Add Moving Averages if they exist
    if 'SMA_20' in df and not df['SMA_20'].isna().all():
        fig.add_trace(go.Scatter(x=df.index, y=df['SMA_20'], name='20 SMA', line=dict(color='orange', width=1.5)), row=1, col=1)
    if 'EMA_50' in df and not df['EMA_50'].isna().all():
        fig.add_trace(go.Scatter(x=df.index, y=df['EMA_50'], name='50 EMA', line=dict(color='cyan', width=1.5)), row=1, col=1)
    
    # Add RSI Subplot
    if 'RSI' in df and not df['RSI'].isna().all():
        fig.add_trace(go.Scatter(x=df.index, y=df['RSI'], name='RSI', line=dict(color='purple', width=1.5)), row=2, col=1)
        fig.add_hline(y=70, line_dash="dash", line_color="red", row=2, col=1)
        fig.add_hline(y=30, line_dash="dash", line_color="green", row=2, col=1)

    fig.update_layout(
        xaxis_rangeslider_visible=False,
        template="plotly_dark",
        height=650,
        margin=dict(t=20, b=20, l=20, r=20)
    )
    fig.update_yaxes(title_text=f"Price ({currency_symbol})", row=1, col=1)
    fig.update_yaxes(title_text="RSI (0-100)", row=2, col=1, range=[10, 90])
    
    st.plotly_chart(fig, use_container_width=True)
    
    # --- INDUSTRIAL DATA VIEW & COMPANY PROFILE ---
    st.markdown("---")
    c1, c2 = st.columns([1, 1])
    
    with c1:
        st.subheader("Recent Historical Data")
        st.dataframe(df.tail(10)[['Open', 'High', 'Low', 'Close', 'Volume']].sort_index(ascending=False))
        
    with c2:
        st.subheader("Company Profile")
        st.markdown(f"**Sector:** {info.get('sector', 'N/A')}")
        st.markdown(f"**Industry:** {info.get('industry', 'N/A')}")
        st.markdown(f"**Business Summary:** {info.get('longBusinessSummary', 'No profile overview available.')[:450]}...")

else:
    st.warning("Please ensure a valid stock ticker is selected and that the historical window is sufficient.")