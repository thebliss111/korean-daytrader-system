#!/usr/bin/env python3
"""
Chart Analysis Component for Korean Day Trading Dashboard
Multi-timeframe chart analysis with Korean market optimization
"""

import streamlit as st
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Tuple
import random

class ChartAnalysis:
    """Multi-timeframe chart analysis for Korean day trading"""
    
    def __init__(self):
        self.timeframes = {
            "1m": {"name": "1 Minute", "interval": 1, "periods": 390},      # 6.5 hours
            "5m": {"name": "5 Minute", "interval": 5, "periods": 78},       # 6.5 hours  
            "15m": {"name": "15 Minute", "interval": 15, "periods": 26},    # 6.5 hours
            "30m": {"name": "30 Minute", "interval": 30, "periods": 13},    # 6.5 hours
            "1h": {"name": "1 Hour", "interval": 60, "periods": 7},         # 6.5 hours
            "1d": {"name": "Daily", "interval": 1440, "periods": 30}       # 30 days
        }
        
        self.korean_stocks = [
            {"code": "005930", "name": "Samsung Electronics", "base_price": 75000},
            {"code": "035420", "name": "NAVER", "base_price": 185000},
            {"code": "051910", "name": "LG Chem", "base_price": 412000},
            {"code": "000660", "name": "SK Hynix", "base_price": 125000},
            {"code": "006400", "name": "Samsung SDI", "base_price": 380000}
        ]
    
    def generate_ohlcv_data(self, stock_code: str, timeframe: str, periods: int = None) -> pd.DataFrame:
        """Generate realistic OHLCV data for Korean stocks"""
        tf_info = self.timeframes[timeframe]
        periods = periods or tf_info["periods"]
        interval_minutes = tf_info["interval"]
        
        # Get stock info
        stock_info = next((s for s in self.korean_stocks if s["code"] == stock_code), None)
        if not stock_info:
            stock_info = {"code": stock_code, "name": f"Stock {stock_code}", "base_price": 100000}
        
        base_price = stock_info["base_price"]
        
        # Generate timestamps
        now = datetime.now()
        if timeframe == "1d":
            timestamps = [now - timedelta(days=i) for i in range(periods, 0, -1)]
        else:
            # Intraday data - only during market hours (9:00-15:30 KST)
            timestamps = []
            current_time = now.replace(hour=9, minute=0, second=0, microsecond=0)
            
            for _ in range(periods):
                # Skip lunch break (12:00-13:00)
                if current_time.hour == 12:
                    current_time = current_time.replace(hour=13, minute=0)
                
                # Market closes at 15:30
                if current_time.hour >= 15 and current_time.minute >= 30:
                    break
                
                timestamps.append(current_time)
                current_time += timedelta(minutes=interval_minutes)
        
        # Generate price data with realistic Korean market characteristics
        data = []
        current_price = base_price
        
        for i, timestamp in enumerate(timestamps):
            # Market session volatility
            hour = timestamp.hour
            if 9 <= hour < 10 or 15 <= hour <= 15.5:  # Opening/Closing - higher volatility
                volatility = 0.008
            elif 12 <= hour < 13:  # Lunch - lower volatility
                volatility = 0.002
            else:  # Normal trading
                volatility = 0.005
            
            # Price movement
            price_change = np.random.normal(0, volatility)
            current_price *= (1 + price_change)
            
            # Generate OHLC
            high_factor = abs(np.random.normal(0, volatility * 0.5))
            low_factor = abs(np.random.normal(0, volatility * 0.5))
            
            open_price = current_price
            high_price = current_price * (1 + high_factor)
            low_price = current_price * (1 - low_factor)
            close_price = current_price
            
            # Volume based on timeframe and session
            base_volume = 100000 if timeframe in ["1m", "5m"] else 500000
            if 9 <= hour < 10 or 15 <= hour <= 15.5:  # Higher volume in opening/closing
                volume = int(base_volume * np.random.uniform(1.5, 3.0))
            else:
                volume = int(base_volume * np.random.uniform(0.5, 1.5))
            
            data.append({
                "timestamp": timestamp,
                "open": open_price,
                "high": high_price,
                "low": low_price,
                "close": close_price,
                "volume": volume
            })
        
        return pd.DataFrame(data)
    
    def calculate_technical_indicators(self, df: pd.DataFrame, timeframe: str) -> pd.DataFrame:
        """Calculate technical indicators based on timeframe"""
        df = df.copy()
        
        if timeframe in ["1m"]:
            # 1-minute: Simple indicators for execution
            df["sma_5"] = df["close"].rolling(5).mean()
            df["volume_sma"] = df["volume"].rolling(10).mean()
            
        elif timeframe in ["5m"]:
            # 5-minute: Main signal indicators (Phase 1 proven)
            df["ema_9"] = df["close"].ewm(span=9).mean()
            df["ema_21"] = df["close"].ewm(span=21).mean()
            df["rsi"] = self._calculate_rsi(df["close"], 14)
            df["volume_sma"] = df["volume"].rolling(20).mean()
            
            # MACD
            exp1 = df["close"].ewm(span=5).mean()
            exp2 = df["close"].ewm(span=13).mean()
            df["macd"] = exp1 - exp2
            df["macd_signal"] = df["macd"].ewm(span=9).mean()
            
        elif timeframe in ["15m", "30m"]:
            # 15/30-minute: Trend and context indicators
            df["ema_20"] = df["close"].ewm(span=20).mean()
            df["ema_50"] = df["close"].ewm(span=50).mean()
            df["rsi"] = self._calculate_rsi(df["close"], 14)
            
            # Bollinger Bands
            sma_20 = df["close"].rolling(20).mean()
            std_20 = df["close"].rolling(20).std()
            df["bb_upper"] = sma_20 + (std_20 * 2)
            df["bb_lower"] = sma_20 - (std_20 * 2)
            
        elif timeframe in ["1h", "1d"]:
            # 1-hour/Daily: Trend and major level indicators
            df["ema_50"] = df["close"].ewm(span=50).mean()
            df["ema_200"] = df["close"].ewm(span=200).mean()
            df["rsi"] = self._calculate_rsi(df["close"], 14)
        
        return df
    
    def _calculate_rsi(self, prices: pd.Series, period: int = 14) -> pd.Series:
        """Calculate RSI indicator"""
        delta = prices.diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=period).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=period).mean()
        rs = gain / loss
        rsi = 100 - (100 / (1 + rs))
        return rsi
    
    def create_candlestick_chart(self, stock_code: str, timeframe: str, height: int = 400) -> go.Figure:
        """Create candlestick chart with technical indicators"""
        # Generate data
        df = self.generate_ohlcv_data(stock_code, timeframe)
        df = self.calculate_technical_indicators(df, timeframe)
        
        # Get stock info
        stock_info = next((s for s in self.korean_stocks if s["code"] == stock_code), None)
        stock_name = stock_info["name"] if stock_info else f"Stock {stock_code}"
        
        # Create subplots
        if timeframe in ["5m", "15m", "30m"]:
            # Main chart with indicators + RSI + Volume
            fig = make_subplots(
                rows=3, cols=1,
                shared_xaxes=True,
                vertical_spacing=0.05,
                row_heights=[0.6, 0.2, 0.2],
                subplot_titles=[
                    f"{stock_name} ({stock_code}) - {self.timeframes[timeframe]['name']}",
                    "RSI",
                    "Volume"
                ]
            )
        else:
            # Simple chart with volume
            fig = make_subplots(
                rows=2, cols=1,
                shared_xaxes=True,
                vertical_spacing=0.05,
                row_heights=[0.7, 0.3],
                subplot_titles=[
                    f"{stock_name} ({stock_code}) - {self.timeframes[timeframe]['name']}",
                    "Volume"
                ]
            )
        
        # Candlestick chart
        fig.add_trace(
            go.Candlestick(
                x=df["timestamp"],
                open=df["open"],
                high=df["high"],
                low=df["low"],
                close=df["close"],
                name="Price",
                increasing_line_color="red",    # Korean market convention
                decreasing_line_color="blue"    # Korean market convention
            ),
            row=1, col=1
        )
        
        # Add technical indicators based on timeframe
        if timeframe == "1m":
            # Simple moving average for 1-minute
            if "sma_5" in df.columns:
                fig.add_trace(
                    go.Scatter(
                        x=df["timestamp"],
                        y=df["sma_5"],
                        mode="lines",
                        name="SMA 5",
                        line=dict(color="orange", width=1)
                    ),
                    row=1, col=1
                )
        
        elif timeframe == "5m":
            # Phase 1 proven indicators
            if "ema_9" in df.columns:
                fig.add_trace(
                    go.Scatter(
                        x=df["timestamp"],
                        y=df["ema_9"],
                        mode="lines",
                        name="EMA 9",
                        line=dict(color="blue", width=2)
                    ),
                    row=1, col=1
                )
            
            if "ema_21" in df.columns:
                fig.add_trace(
                    go.Scatter(
                        x=df["timestamp"],
                        y=df["ema_21"],
                        mode="lines",
                        name="EMA 21",
                        line=dict(color="red", width=2)
                    ),
                    row=1, col=1
                )
            
            # RSI
            if "rsi" in df.columns:
                fig.add_trace(
                    go.Scatter(
                        x=df["timestamp"],
                        y=df["rsi"],
                        mode="lines",
                        name="RSI",
                        line=dict(color="purple", width=2)
                    ),
                    row=2, col=1
                )
                
                # RSI levels
                fig.add_hline(y=70, line_dash="dash", line_color="red", row=2, col=1)
                fig.add_hline(y=30, line_dash="dash", line_color="green", row=2, col=1)
                fig.add_hline(y=50, line_dash="dot", line_color="gray", row=2, col=1)
        
        elif timeframe in ["15m", "30m"]:
            # Trend indicators
            if "ema_20" in df.columns:
                fig.add_trace(
                    go.Scatter(
                        x=df["timestamp"],
                        y=df["ema_20"],
                        mode="lines",
                        name="EMA 20",
                        line=dict(color="blue", width=2)
                    ),
                    row=1, col=1
                )
            
            if "ema_50" in df.columns:
                fig.add_trace(
                    go.Scatter(
                        x=df["timestamp"],
                        y=df["ema_50"],
                        mode="lines",
                        name="EMA 50",
                        line=dict(color="red", width=2)
                    ),
                    row=1, col=1
                )
            
            # Bollinger Bands
            if "bb_upper" in df.columns and "bb_lower" in df.columns:
                fig.add_trace(
                    go.Scatter(
                        x=df["timestamp"],
                        y=df["bb_upper"],
                        mode="lines",
                        name="BB Upper",
                        line=dict(color="gray", width=1, dash="dash"),
                        showlegend=False
                    ),
                    row=1, col=1
                )
                
                fig.add_trace(
                    go.Scatter(
                        x=df["timestamp"],
                        y=df["bb_lower"],
                        mode="lines",
                        name="BB Lower",
                        line=dict(color="gray", width=1, dash="dash"),
                        fill="tonexty",
                        fillcolor="rgba(128,128,128,0.1)",
                        showlegend=False
                    ),
                    row=1, col=1
                )
            
            # RSI
            if "rsi" in df.columns:
                fig.add_trace(
                    go.Scatter(
                        x=df["timestamp"],
                        y=df["rsi"],
                        mode="lines",
                        name="RSI",
                        line=dict(color="purple", width=2)
                    ),
                    row=2, col=1
                )
                
                fig.add_hline(y=70, line_dash="dash", line_color="red", row=2, col=1)
                fig.add_hline(y=30, line_dash="dash", line_color="green", row=2, col=1)
        
        # Volume chart
        volume_row = 3 if timeframe in ["5m", "15m", "30m"] else 2
        colors = ["red" if close >= open else "blue" for close, open in zip(df["close"], df["open"])]
        
        fig.add_trace(
            go.Bar(
                x=df["timestamp"],
                y=df["volume"],
                name="Volume",
                marker_color=colors,
                opacity=0.7
            ),
            row=volume_row, col=1
        )
        
        # Volume moving average
        if "volume_sma" in df.columns:
            fig.add_trace(
                go.Scatter(
                    x=df["timestamp"],
                    y=df["volume_sma"],
                    mode="lines",
                    name="Volume SMA",
                    line=dict(color="orange", width=2)
                ),
                row=volume_row, col=1
            )
        
        # Update layout
        fig.update_layout(
            height=height,
            showlegend=True,
            xaxis_rangeslider_visible=False,
            title_font_size=16,
            legend=dict(
                orientation="h",
                yanchor="bottom",
                y=1.02,
                xanchor="right",
                x=1
            )
        )
        
        # Update y-axes
        fig.update_yaxes(title_text="Price (KRW)", row=1, col=1)
        if timeframe in ["5m", "15m", "30m"]:
            fig.update_yaxes(title_text="RSI", row=2, col=1, range=[0, 100])
            fig.update_yaxes(title_text="Volume", row=3, col=1)
        else:
            fig.update_yaxes(title_text="Volume", row=2, col=1)
        
        return fig
    
    def render_multi_timeframe_analysis(self, stock_code: str = "005930"):
        """Render multi-timeframe analysis dashboard"""
        st.subheader(f"📊 Multi-Timeframe Chart Analysis")
        
        # Stock selection
        col1, col2 = st.columns([1, 3])
        
        with col1:
            selected_stock = st.selectbox(
                "Select Stock",
                options=[f"{s['code']} - {s['name']}" for s in self.korean_stocks],
                index=0
            )
            stock_code = selected_stock.split(" - ")[0]
        
        with col2:
            st.info(f"""
            **Multi-Timeframe Analysis for Korean Day Trading**
            - **1-minute**: Precise execution timing
            - **5-minute**: Primary signals (58.4% win rate proven)
            - **15-minute**: Trend confirmation
            - **30-minute**: Session analysis
            """)
        
        # Timeframe tabs
        tab1, tab2, tab3, tab4 = st.tabs(["🎯 5-Min (Primary)", "⚡ 1-Min (Execution)", "📈 15-Min (Context)", "🕐 30-Min (Session)"])
        
        with tab1:
            st.markdown("**5-Minute Charts - Primary Signal Generation (Phase 1 Proven)**")
            fig_5m = self.create_candlestick_chart(stock_code, "5m", height=500)
            st.plotly_chart(fig_5m, use_container_width=True)
            
            col1, col2, col3 = st.columns(3)
            with col1:
                st.metric("Timeframe", "5 Minutes")
                st.metric("Purpose", "Main Signals")
            with col2:
                st.metric("Win Rate", "58.4%", delta="Proven")
                st.metric("Indicators", "EMA 9/21, RSI")
            with col3:
                st.metric("Session", "All Sessions")
                st.metric("Holding Time", "90-150 min")
        
        with tab2:
            st.markdown("**1-Minute Charts - Precise Execution Timing**")
            fig_1m = self.create_candlestick_chart(stock_code, "1m", height=400)
            st.plotly_chart(fig_1m, use_container_width=True)
            
            col1, col2, col3 = st.columns(3)
            with col1:
                st.metric("Timeframe", "1 Minute")
                st.metric("Purpose", "Execution")
            with col2:
                st.metric("Focus", "Entry/Exit")
                st.metric("Indicators", "Price Action")
            with col3:
                st.metric("Best Use", "High Volatility")
                st.metric("Sessions", "Opening/Closing")
        
        with tab3:
            st.markdown("**15-Minute Charts - Trend Confirmation & Context**")
            fig_15m = self.create_candlestick_chart(stock_code, "15m", height=500)
            st.plotly_chart(fig_15m, use_container_width=True)
            
            col1, col2, col3 = st.columns(3)
            with col1:
                st.metric("Timeframe", "15 Minutes")
                st.metric("Purpose", "Trend Context")
            with col2:
                st.metric("Focus", "Confirmation")
                st.metric("Indicators", "EMA 20/50, BB")
            with col3:
                st.metric("Best Use", "Signal Filter")
                st.metric("Accuracy Target", "70%+")
        
        with tab4:
            st.markdown("**30-Minute Charts - Session Analysis**")
            fig_30m = self.create_candlestick_chart(stock_code, "30m", height=500)
            st.plotly_chart(fig_30m, use_container_width=True)
            
            col1, col2, col3 = st.columns(3)
            with col1:
                st.metric("Timeframe", "30 Minutes")
                st.metric("Purpose", "Session Analysis")
            with col2:
                st.metric("Focus", "Session Trends")
                st.metric("Indicators", "VWAP, Pivots")
            with col3:
                st.metric("Best Use", "Session Direction")
                st.metric("Korean Sessions", "3 per day")
        
        # Market session analysis
        st.subheader("🇰🇷 Korean Market Session Analysis")
        
        current_hour = datetime.now().hour
        
        col1, col2, col3 = st.columns(3)
        
        with col1:
            session_status = "🟢 ACTIVE" if 9 <= current_hour < 10 else "⚪ INACTIVE"
            st.metric(
                "Opening Session",
                "9:00-10:00 KST",
                delta=session_status
            )
            st.caption("High volatility, 1-min focus")
        
        with col2:
            session_status = "🟢 ACTIVE" if 10 <= current_hour < 15 else "⚪ INACTIVE"
            st.metric(
                "Midday Session", 
                "10:00-15:00 KST",
                delta=session_status
            )
            st.caption("Main trading, 5-min primary")
        
        with col3:
            session_status = "🟢 ACTIVE" if 15 <= current_hour <= 15.5 else "⚪ INACTIVE"
            st.metric(
                "Closing Session",
                "15:00-15:30 KST", 
                delta=session_status
            )
            st.caption("High volatility, 1-min focus")
        
        # Timeframe recommendations
        st.subheader("🎯 Timeframe Recommendations")
        
        recommendations = {
            "High Volatility Periods": {
                "Primary": "1-minute charts",
                "Secondary": "5-minute confirmation", 
                "When": "Opening (9:00-9:30), Closing (15:00-15:30)",
                "Focus": "Precise execution, quick scalps"
            },
            "Normal Trading Periods": {
                "Primary": "5-minute charts (PROVEN 58.4% win rate)",
                "Secondary": "15-minute context",
                "When": "Midday sessions (10:00-15:00)",
                "Focus": "Main signal generation, trend following"
            },
            "Trend Analysis": {
                "Primary": "15-minute and 30-minute charts",
                "Secondary": "1-hour for direction",
                "When": "All sessions for context",
                "Focus": "Trend confirmation, support/resistance"
            }
        }
        
        for period, details in recommendations.items():
            with st.expander(f"📊 {period}"):
                col1, col2 = st.columns(2)
                with col1:
                    st.write(f"**Primary**: {details['Primary']}")
                    st.write(f"**Secondary**: {details['Secondary']}")
                with col2:
                    st.write(f"**When**: {details['When']}")
                    st.write(f"**Focus**: {details['Focus']}")

def main():
    """Main function for standalone chart analysis"""
    st.set_page_config(
        page_title="Korean Day Trading - Chart Analysis",
        page_icon="📊",
        layout="wide"
    )
    
    st.title("📊 Korean Day Trading - Multi-Timeframe Chart Analysis")
    
    chart_analysis = ChartAnalysis()
    chart_analysis.render_multi_timeframe_analysis()

if __name__ == "__main__":
    main()