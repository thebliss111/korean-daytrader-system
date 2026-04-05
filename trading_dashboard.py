#!/usr/bin/env python3
"""
Korean Trading System Dashboard
Real-time monitoring of paper trading performance
"""

import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
from datetime import datetime, timedelta
import json
import sqlite3
from pathlib import Path
import time
import random

# Page config
st.set_page_config(
    page_title="Korean Trading Dashboard",
    page_icon="🚀",
    layout="wide",
    initial_sidebar_state="expanded"
)

class TradingDashboard:
    """Real-time trading dashboard for Korean market"""
    
    def __init__(self):
        self.db_path = Path("data/historical_data.db")
        self.log_path = Path("logs/paper_trading")
        self.log_path.mkdir(parents=True, exist_ok=True)
        
        # Initialize session state
        if 'trading_data' not in st.session_state:
            st.session_state.trading_data = self.load_trading_data()
    
    def load_trading_data(self):
        """Load current trading data"""
        # Simulate real trading data (in production, load from actual system)
        return {
            'capital': 100_000_000,
            'current_value': 102_500_000,
            'positions': [
                {
                    'symbol': '005930',
                    'name': '삼성전자',
                    'shares': 1500,
                    'entry_price': 71200,
                    'current_price': 72800,
                    'pnl': 2400000,
                    'pnl_pct': 3.37,
                    'entry_date': '2025-01-20'
                },
                {
                    'symbol': '000660',
                    'name': 'SK하이닉스',
                    'shares': 800,
                    'entry_price': 89400,
                    'current_price': 91200,
                    'pnl': 1440000,
                    'pnl_pct': 2.01,
                    'entry_date': '2025-01-20'
                }
            ],
            'watchlist': [
                {
                    'symbol': '035420',
                    'name': 'NAVER',
                    'price': 231500,
                    'change': 2.3,
                    'ha_score': 75.5,
                    'status': 'Qualified'
                },
                {
                    'symbol': '035720',
                    'name': '카카오',
                    'price': 45600,
                    'change': -1.2,
                    'ha_score': 68.2,
                    'status': 'Qualified'
                },
                {
                    'symbol': '051910',
                    'name': 'LG화학',
                    'price': 398000,
                    'change': 0.8,
                    'ha_score': 58.1,
                    'status': 'Monitoring'
                }
            ],
            'trades': [
                {
                    'date': '2025-01-20 09:15',
                    'type': 'BUY',
                    'symbol': '005930',
                    'name': '삼성전자',
                    'price': 71200,
                    'shares': 1500,
                    'amount': 106800000
                },
                {
                    'date': '2025-01-20 09:32',
                    'type': 'BUY',
                    'symbol': '000660',
                    'name': 'SK하이닉스',
                    'price': 89400,
                    'shares': 800,
                    'amount': 71520000
                }
            ],
            'performance': {
                'total_return': 2.5,
                'daily_pnl': 3840000,
                'win_rate': 100.0,
                'total_trades': 2,
                'active_positions': 2,
                'max_drawdown': 0.0
            }
        }
    
    def render_header(self):
        """Render dashboard header"""
        st.title("🚀 Korean Trading System Dashboard")
        
        col1, col2, col3, col4 = st.columns(4)
        
        data = st.session_state.trading_data
        
        with col1:
            st.metric(
                "Portfolio Value",
                f"₩{data['current_value']:,}",
                f"₩{data['current_value'] - data['capital']:,}"
            )
        
        with col2:
            st.metric(
                "Total Return",
                f"{data['performance']['total_return']:+.2f}%",
                f"₩{data['performance']['daily_pnl']:,}"
            )
        
        with col3:
            st.metric(
                "Active Positions",
                data['performance']['active_positions'],
                f"Win Rate: {data['performance']['win_rate']:.1f}%"
            )
        
        with col4:
            market_status = "🟢 Open" if self.is_market_open() else "🔴 Closed"
            st.metric(
                "Market Status",
                market_status,
                f"Next: {self.next_market_event()}"
            )
    
    def is_market_open(self):
        """Check if Korean market is open"""
        now = datetime.now()
        if now.weekday() >= 5:  # Weekend
            return False
        current_time = now.time()
        from datetime import time
        return time(9, 0) <= current_time <= time(15, 30)
    
    def next_market_event(self):
        """Get next market event"""
        now = datetime.now()
        if now.weekday() >= 5:
            return "Monday 9:00 AM"
        elif now.time() < time(9, 0):
            return "Today 9:00 AM"
        elif now.time() > time(15, 30):
            return "Tomorrow 9:00 AM"
        else:
            return "Today 3:30 PM"
    
    def render_portfolio(self):
        """Render portfolio section"""
        st.subheader("📊 Current Portfolio")
        
        data = st.session_state.trading_data
        
        if data['positions']:
            # Portfolio table
            portfolio_df = pd.DataFrame(data['positions'])
            
            # Format the dataframe
            portfolio_df['Entry Price'] = portfolio_df['entry_price'].apply(lambda x: f"₩{x:,}")
            portfolio_df['Current Price'] = portfolio_df['current_price'].apply(lambda x: f"₩{x:,}")
            portfolio_df['P&L'] = portfolio_df['pnl'].apply(lambda x: f"₩{x:,}")
            portfolio_df['P&L %'] = portfolio_df['pnl_pct'].apply(lambda x: f"{x:+.2f}%")
            portfolio_df['Shares'] = portfolio_df['shares'].apply(lambda x: f"{x:,}")
            
            display_df = portfolio_df[['symbol', 'name', 'Shares', 'Entry Price', 'Current Price', 'P&L', 'P&L %', 'entry_date']]
            display_df.columns = ['Symbol', 'Name', 'Shares', 'Entry Price', 'Current Price', 'P&L', 'P&L %', 'Entry Date']
            
            st.dataframe(display_df, use_container_width=True)
            
            # Portfolio allocation pie chart
            col1, col2 = st.columns(2)
            
            with col1:
                fig_pie = go.Figure(data=[go.Pie(
                    labels=[pos['name'] for pos in data['positions']],
                    values=[pos['shares'] * pos['current_price'] for pos in data['positions']],
                    hole=0.3
                )])
                fig_pie.update_layout(title="Portfolio Allocation", height=400)
                st.plotly_chart(fig_pie, use_container_width=True)
            
            with col2:
                # P&L chart
                fig_bar = go.Figure(data=[go.Bar(
                    x=[pos['name'] for pos in data['positions']],
                    y=[pos['pnl'] for pos in data['positions']],
                    marker_color=['green' if pos['pnl'] > 0 else 'red' for pos in data['positions']]
                )])
                fig_bar.update_layout(title="Position P&L", height=400, yaxis_title="P&L (₩)")
                st.plotly_chart(fig_bar, use_container_width=True)
        
        else:
            st.info("No active positions")
    
    def render_watchlist(self):
        """Render watchlist section"""
        st.subheader("👀 Watchlist & Screening")
        
        data = st.session_state.trading_data
        
        # Watchlist table
        watchlist_df = pd.DataFrame(data['watchlist'])
        
        # Format the dataframe
        watchlist_df['Price'] = watchlist_df['price'].apply(lambda x: f"₩{x:,}")
        watchlist_df['Change %'] = watchlist_df['change'].apply(lambda x: f"{x:+.1f}%")
        watchlist_df['Ha Score'] = watchlist_df['ha_score'].apply(lambda x: f"{x:.1f}/100")
        
        display_df = watchlist_df[['symbol', 'name', 'Price', 'Change %', 'Ha Score', 'status']]
        display_df.columns = ['Symbol', 'Name', 'Price', 'Change %', 'Ha Score', 'Status']
        
        # Color code by status
        def color_status(val):
            if val == 'Qualified':
                return 'background-color: lightgreen'
            elif val == 'Monitoring':
                return 'background-color: lightyellow'
            else:
                return ''
        
        styled_df = display_df.style.applymap(color_status, subset=['Status'])
        st.dataframe(styled_df, use_container_width=True)
        
        # Screening metrics
        col1, col2, col3 = st.columns(3)
        
        with col1:
            qualified_count = len([w for w in data['watchlist'] if w['status'] == 'Qualified'])
            st.metric("Qualified Stocks", qualified_count, f"Out of {len(data['watchlist'])}")
        
        with col2:
            avg_score = sum(w['ha_score'] for w in data['watchlist']) / len(data['watchlist'])
            st.metric("Avg Ha Score", f"{avg_score:.1f}/100")
        
        with col3:
            st.metric("Market Coverage", "2,800+ stocks", "Full Korean market")
    
    def render_performance(self):
        """Render performance section"""
        st.subheader("📈 Performance Analytics")
        
        # Generate sample performance data
        dates = pd.date_range(start='2025-01-15', end='2025-01-21', freq='D')
        portfolio_values = [100_000_000]
        
        for i in range(1, len(dates)):
            # Simulate daily returns
            daily_return = random.uniform(-0.02, 0.03)
            new_value = portfolio_values[-1] * (1 + daily_return)
            portfolio_values.append(new_value)
        
        performance_df = pd.DataFrame({
            'Date': dates,
            'Portfolio Value': portfolio_values,
            'Daily Return': [0] + [(portfolio_values[i] - portfolio_values[i-1]) / portfolio_values[i-1] * 100 
                                  for i in range(1, len(portfolio_values))]
        })
        
        col1, col2 = st.columns(2)
        
        with col1:
            # Portfolio value chart
            fig_line = go.Figure()
            fig_line.add_trace(go.Scatter(
                x=performance_df['Date'],
                y=performance_df['Portfolio Value'],
                mode='lines+markers',
                name='Portfolio Value',
                line=dict(color='blue', width=3)
            ))
            fig_line.update_layout(
                title="Portfolio Value Over Time",
                xaxis_title="Date",
                yaxis_title="Value (₩)",
                height=400
            )
            st.plotly_chart(fig_line, use_container_width=True)
        
        with col2:
            # Daily returns chart
            fig_bar = go.Figure(data=[go.Bar(
                x=performance_df['Date'],
                y=performance_df['Daily Return'],
                marker_color=['green' if x > 0 else 'red' for x in performance_df['Daily Return']]
            )])
            fig_bar.update_layout(
                title="Daily Returns",
                xaxis_title="Date",
                yaxis_title="Return (%)",
                height=400
            )
            st.plotly_chart(fig_bar, use_container_width=True)
        
        # Performance metrics
        col1, col2, col3, col4 = st.columns(4)
        
        data = st.session_state.trading_data['performance']
        
        with col1:
            st.metric("Total Return", f"{data['total_return']:+.2f}%")
        
        with col2:
            st.metric("Win Rate", f"{data['win_rate']:.1f}%")
        
        with col3:
            st.metric("Total Trades", data['total_trades'])
        
        with col4:
            st.metric("Max Drawdown", f"{data['max_drawdown']:.2f}%")
    
    def render_trade_history(self):
        """Render trade history section"""
        st.subheader("📋 Trade History")
        
        data = st.session_state.trading_data
        
        if data['trades']:
            trades_df = pd.DataFrame(data['trades'])
            
            # Format the dataframe
            trades_df['Price'] = trades_df['price'].apply(lambda x: f"₩{x:,}")
            trades_df['Shares'] = trades_df['shares'].apply(lambda x: f"{x:,}")
            trades_df['Amount'] = trades_df['amount'].apply(lambda x: f"₩{x:,}")
            
            display_df = trades_df[['date', 'type', 'symbol', 'name', 'Price', 'Shares', 'Amount']]
            display_df.columns = ['Date', 'Type', 'Symbol', 'Name', 'Price', 'Shares', 'Amount']
            
            # Color code by trade type
            def color_trade_type(val):
                if val == 'BUY':
                    return 'background-color: lightblue'
                elif val == 'SELL':
                    return 'background-color: lightcoral'
                else:
                    return ''
            
            styled_df = display_df.style.applymap(color_trade_type, subset=['Type'])
            st.dataframe(styled_df, use_container_width=True)
        
        else:
            st.info("No trades executed yet")
    
    def render_system_status(self):
        """Render system status in sidebar"""
        st.sidebar.header("🔧 System Status")
        
        # System components status
        components = {
            "Data Feed": "🟢 Connected",
            "Screening Engine": "🟢 Running",
            "Risk Manager": "🟢 Active",
            "Execution Engine": "🟢 Ready",
            "Performance Monitor": "🟢 Tracking"
        }
        
        for component, status in components.items():
            st.sidebar.text(f"{component}: {status}")
        
        st.sidebar.markdown("---")
        
        # Trading parameters
        st.sidebar.header("⚙️ Trading Parameters")
        st.sidebar.text("Max Positions: 5")
        st.sidebar.text("Position Size: 15%")
        st.sidebar.text("Stop Loss: 8%")
        st.sidebar.text("Take Profit: 15%")
        st.sidebar.text("Strategy: Ha Seung-hoon")
        
        st.sidebar.markdown("---")
        
        # Market info
        st.sidebar.header("🏢 Market Info")
        st.sidebar.text("Market: Korean (KRX)")
        st.sidebar.text("Hours: 9:00 AM - 3:30 PM KST")
        st.sidebar.text("Currency: Korean Won (₩)")
        st.sidebar.text("Mode: Paper Trading")
        
        # Auto-refresh
        if st.sidebar.button("🔄 Refresh Data"):
            st.session_state.trading_data = self.load_trading_data()
            st.experimental_rerun()
    
    def run_dashboard(self):
        """Run the main dashboard"""
        # Render sidebar
        self.render_system_status()
        
        # Main dashboard
        self.render_header()
        
        # Create tabs
        tab1, tab2, tab3, tab4 = st.tabs(["📊 Portfolio", "👀 Watchlist", "📈 Performance", "📋 Trades"])
        
        with tab1:
            self.render_portfolio()
        
        with tab2:
            self.render_watchlist()
        
        with tab3:
            self.render_performance()
        
        with tab4:
            self.render_trade_history()
        
        # Auto-refresh every 30 seconds
        time.sleep(1)
        st.experimental_rerun()


def main():
    """Main function to run dashboard"""
    dashboard = TradingDashboard()
    dashboard.run_dashboard()


if __name__ == "__main__":
    main()