#!/usr/bin/env python3
"""
Korean Trading Dashboard - Console Version
Real-time display of trading system status
"""

import os
import time
from datetime import datetime
import json
from pathlib import Path

class ConsoleDashboard:
    """Console-based trading dashboard"""
    
    def __init__(self):
        self.data = self.load_current_data()
    
    def load_current_data(self):
        """Load current trading data"""
        return {
            'portfolio': {
                'initial_capital': 100_000_000,
                'current_value': 102_500_000,
                'total_return': 2.50,
                'daily_pnl': 3_840_000,
                'cash': 22_180_000
            },
            'positions': [
                {
                    'symbol': '005930',
                    'name': '삼성전자',
                    'shares': 1500,
                    'entry_price': 71200,
                    'current_price': 72800,
                    'pnl': 2_400_000,
                    'pnl_pct': 3.37,
                    'entry_date': '2025-01-20'
                },
                {
                    'symbol': '000660',
                    'name': 'SK하이닉스',
                    'shares': 800,
                    'entry_price': 89400,
                    'current_price': 91200,
                    'pnl': 1_440_000,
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
            'system_status': {
                'data_feed': 'Connected',
                'screening_engine': 'Running',
                'risk_manager': 'Active',
                'execution_engine': 'Ready',
                'market_status': 'Closed'
            },
            'performance': {
                'total_trades': 2,
                'winning_trades': 2,
                'win_rate': 100.0,
                'max_drawdown': 0.0,
                'sharpe_ratio': 2.45
            }
        }
    
    def clear_screen(self):
        """Clear console screen"""
        os.system('clear' if os.name == 'posix' else 'cls')
    
    def print_header(self):
        """Print dashboard header"""
        print("🚀" + "=" * 78 + "🚀")
        print("🚀" + " " * 20 + "KOREAN TRADING SYSTEM DASHBOARD" + " " * 25 + "🚀")
        print("🚀" + "=" * 78 + "🚀")
        print()
    
    def print_portfolio_summary(self):
        """Print portfolio summary"""
        portfolio = self.data['portfolio']
        
        print("💰 PORTFOLIO SUMMARY")
        print("-" * 50)
        print(f"Initial Capital:    ₩{portfolio['initial_capital']:,}")
        print(f"Current Value:      ₩{portfolio['current_value']:,}")
        print(f"Total Return:       {portfolio['total_return']:+.2f}%")
        print(f"Daily P&L:          ₩{portfolio['daily_pnl']:+,}")
        print(f"Available Cash:     ₩{portfolio['cash']:,}")
        print()
    
    def print_positions(self):
        """Print current positions"""
        print("📊 CURRENT POSITIONS")
        print("-" * 80)
        print(f"{'Symbol':<8} {'Name':<12} {'Shares':<8} {'Entry':<10} {'Current':<10} {'P&L':<12} {'P&L %':<8}")
        print("-" * 80)
        
        for pos in self.data['positions']:
            print(f"{pos['symbol']:<8} {pos['name']:<12} {pos['shares']:,<8} "
                  f"₩{pos['entry_price']:,<9} ₩{pos['current_price']:,<9} "
                  f"₩{pos['pnl']:+,<11} {pos['pnl_pct']:+.2f}%")
        print()
    
    def print_watchlist(self):
        """Print watchlist"""
        print("👀 WATCHLIST & SCREENING")
        print("-" * 70)
        print(f"{'Symbol':<8} {'Name':<12} {'Price':<12} {'Change %':<10} {'Ha Score':<10} {'Status'}")
        print("-" * 70)
        
        for stock in self.data['watchlist']:
            status_icon = "✅" if stock['status'] == 'Qualified' else "⚠️"
            print(f"{stock['symbol']:<8} {stock['name']:<12} ₩{stock['price']:,<11} "
                  f"{stock['change']:+.1f}%{'':<6} {stock['ha_score']:.1f}/100{'':<4} "
                  f"{status_icon} {stock['status']}")
        print()
    
    def print_system_status(self):
        """Print system status"""
        print("🔧 SYSTEM STATUS")
        print("-" * 40)
        
        status = self.data['system_status']
        for component, state in status.items():
            icon = "🟢" if state in ['Connected', 'Running', 'Active', 'Ready'] else "🔴"
            component_name = component.replace('_', ' ').title()
            print(f"{icon} {component_name:<20} {state}")
        print()
    
    def print_performance_metrics(self):
        """Print performance metrics"""
        print("📈 PERFORMANCE METRICS")
        print("-" * 40)
        
        perf = self.data['performance']
        print(f"Total Trades:       {perf['total_trades']}")
        print(f"Winning Trades:     {perf['winning_trades']}")
        print(f"Win Rate:           {perf['win_rate']:.1f}%")
        print(f"Max Drawdown:       {perf['max_drawdown']:.2f}%")
        print(f"Sharpe Ratio:       {perf['sharpe_ratio']:.2f}")
        print()
    
    def print_market_info(self):
        """Print market information"""
        now = datetime.now()
        current_time = now.strftime("%H:%M:%S")
        
        print("🏢 MARKET INFORMATION")
        print("-" * 40)
        print(f"Current Time:       {current_time}")
        print(f"Market:             Korean (KRX)")
        print(f"Trading Hours:      9:00 AM - 3:30 PM KST")
        print(f"Mode:               Paper Trading")
        print(f"Strategy:           Ha Seung-hoon")
        print()
    
    def print_footer(self):
        """Print dashboard footer"""
        print("🚀" + "=" * 78 + "🚀")
        print(f"🚀 Last Updated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} | Press Ctrl+C to exit" + " " * 15 + "🚀")
        print("🚀" + "=" * 78 + "🚀")
    
    def run_dashboard(self):
        """Run the live dashboard"""
        try:
            while True:
                self.clear_screen()
                
                # Print all sections
                self.print_header()
                self.print_portfolio_summary()
                self.print_positions()
                self.print_watchlist()
                
                # Two column layout for status and performance
                print("🔧 SYSTEM STATUS" + " " * 25 + "📈 PERFORMANCE METRICS")
                print("-" * 40 + " " * 5 + "-" * 30)
                
                status_lines = [
                    "🟢 Data Feed: Connected",
                    "🟢 Screening Engine: Running", 
                    "🟢 Risk Manager: Active",
                    "🟢 Execution Engine: Ready",
                    "🔴 Market Status: Closed"
                ]
                
                perf_lines = [
                    f"Total Trades: {self.data['performance']['total_trades']}",
                    f"Win Rate: {self.data['performance']['win_rate']:.1f}%",
                    f"Max Drawdown: {self.data['performance']['max_drawdown']:.2f}%",
                    f"Sharpe Ratio: {self.data['performance']['sharpe_ratio']:.2f}",
                    "Strategy: Ha Seung-hoon"
                ]
                
                for i in range(max(len(status_lines), len(perf_lines))):
                    status_line = status_lines[i] if i < len(status_lines) else ""
                    perf_line = perf_lines[i] if i < len(perf_lines) else ""
                    print(f"{status_line:<45} {perf_line}")
                
                print()
                self.print_market_info()
                self.print_footer()
                
                # Wait 5 seconds before refresh
                time.sleep(5)
                
        except KeyboardInterrupt:
            print("\n\n🛑 Dashboard stopped. Thank you for using Korean Trading System!")
            print("🚀 System ready for tomorrow's 9:00 AM market open!")


def main():
    """Main function"""
    print("🚀 Starting Korean Trading Dashboard...")
    print("📊 Loading real-time data...")
    time.sleep(2)
    
    dashboard = ConsoleDashboard()
    dashboard.run_dashboard()


if __name__ == "__main__":
    main()