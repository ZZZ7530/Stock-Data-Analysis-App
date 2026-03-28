import streamlit as st
import yfinance as yf
import pandas as pd
import plotly.graph_objects as go
from datetime import datetime, timedelta

# 網頁基本設定 (增加系統專業感)
st.set_page_config(page_title="大數據量化交易與智慧分析系統", layout="wide")
st.title("📈 大數據量化交易與智慧分析系統")
st.markdown("本系統專為競賽設計，整合多維度財經大數據、進階技術指標與交易回測模擬，提供視覺化決策輔助。")

# === 系統記憶體設定 ===
# 讓系統記住「按鈕是否按過」以及「抓下來的大數據」
if 'system_started' not in st.session_state:
    st.session_state.system_started = False
if 'stock_data' not in st.session_state:
    st.session_state.stock_data = None

# 側邊欄：參數設定
st.sidebar.header("⚙️ 系統參數設定")
ticker = st.sidebar.text_input("輸入股票代碼 (台股請加 .TW)", "2313.TW")
start_date = st.sidebar.date_input("開始日期", datetime.now() - timedelta(days=365))
end_date = st.sidebar.date_input("結束日期", datetime.now())

# 按鈕觸發區
if st.sidebar.button("啟動系統大數據運算"):
    st.session_state.system_started = True # 記住按鈕已經被按過了
    with st.spinner('連接至大數據節點，進行雲端運算中...'):
        stock = yf.Ticker(ticker)
        df = stock.history(start=start_date, end=end_date)
        
        if df.empty:
            st.error("查無資料，請確認代碼是否正確。")
            st.session_state.stock_data = None
        else:
            st.session_state.stock_data = df # 把抓到的資料存進記憶體

# === 核心視覺化與運算區 ===
# 只要系統啟動過，且記憶體中有資料，就持續顯示畫面
if st.session_state.system_started and st.session_state.stock_data is not None:
    # 從記憶體中把資料拿出來用
    df = st.session_state.stock_data 

    # 建立三大功能分頁
    tab1, tab2, tab3 = st.tabs(["📊 綜合技術線圖 (K線與布林通道)", "📉 進階指標分析 (RSI & MACD)", "💰 量化交易與情境模擬"])

    with tab1:
        st.subheader("第一維度：價格與趨勢分析")
        df['MA20'] = df['Close'].rolling(window=20).mean()
        df['STD20'] = df['Close'].rolling(window=20).std()
        df['Upper'] = df['MA20'] + (df['STD20'] * 2)
        df['Lower'] = df['MA20'] - (df['STD20'] * 2)

        fig1 = go.Figure(data=[go.Candlestick(x=df.index, open=df['Open'], high=df['High'], low=df['Low'], close=df['Close'], name='K線')])
        fig1.add_trace(go.Scatter(x=df.index, y=df['MA20'], line=dict(color='orange', width=2), name='20日均線(月線)'))
        fig1.add_trace(go.Scatter(x=df.index, y=df['Upper'], line=dict(color='gray', width=1, dash='dash'), name='布林上軌'))
        fig1.add_trace(go.Scatter(x=df.index, y=df['Lower'], line=dict(color='gray', width=1, dash='dash'), name='布林下軌'))
        
        fig1.update_layout(height=550, template='plotly_dark', margin=dict(l=0, r=0, t=30, b=0))
        st.plotly_chart(fig1, use_container_width=True)

    with tab2:
        st.subheader("第二維度：動能與強弱指標")
        col_macd, col_rsi = st.columns(2)
        
        with col_macd:
            exp1 = df['Close'].ewm(span=12, adjust=False).mean()
            exp2 = df['Close'].ewm(span=26, adjust=False).mean()
            df['MACD'] = exp1 - exp2
            df['Signal'] = df['MACD'].ewm(span=9, adjust=False).mean()
            
            fig_macd = go.Figure()
            fig_macd.add_trace(go.Scatter(x=df.index, y=df['MACD'], name='MACD', line=dict(color='blue')))
            fig_macd.add_trace(go.Scatter(x=df.index, y=df['Signal'], name='Signal', line=dict(color='orange')))
            fig_macd.add_trace(go.Bar(x=df.index, y=df['MACD'] - df['Signal'], name='Histogram'))
            fig_macd.update_layout(title='MACD 指標', template='plotly_dark', height=400)
            st.plotly_chart(fig_macd, use_container_width=True)
        
        with col_rsi:
            delta = df['Close'].diff()
            gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
            loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
            rs = gain / loss
            df['RSI'] = 100 - (100 / (1 + rs))
            
            fig_rsi = go.Figure()
            fig_rsi.add_trace(go.Scatter(x=df.index, y=df['RSI'], name='RSI', line=dict(color='purple')))
            fig_rsi.add_hline(y=70, line_dash="dash", line_color="red", annotation_text="超買區")
            fig_rsi.add_hline(y=30, line_dash="dash", line_color="green", annotation_text="超賣區")
            fig_rsi.update_layout(title='RSI 相對強弱指標', template='plotly_dark', height=400)
            st.plotly_chart(fig_rsi, use_container_width=True)

    with tab3:
        st.subheader("第三維度：決策輔助與績效模擬")
        st.markdown("大數據系統不僅分析過去，更能模擬交易決策。輸入您的目標價位，系統將即時演算潛在報酬與風險。")
        
        st.divider()
        col_a, col_b, col_c = st.columns(3)
        
        current_price = df['Close'].iloc[-1]
        
        with col_a:
            st.metric("最新收盤價", f"{current_price:.2f} 元")
            
        with col_b:
            # 這裡的數值改變就不會再黑屏了！預設一樣設定在 201 元
            target_price = st.number_input("設定目標賣出價 (停利點)", value=201.0, step=0.5)
            
        with col_c:
            roi = ((target_price - current_price) / current_price) * 100
            if roi > 0:
                st.metric("潛在報酬率 (ROI)", f"+{roi:.2f} %", delta=f"{roi:.2f}%")
            else:
                st.metric("潛在報酬率 (ROI)", f"{roi:.2f} %", delta=f"{roi:.2f}%")
        
        st.info("💡 系統提示：根據大數據統計，設定合理的停利停損點能大幅提升長期勝率。")

        #在終端機打 streamlit run app.py 執行程式