#!/usr/bin/env python3
"""
Korean Day Trading System - Performance Analyzer
Analyzes paper trading results and optimizes parameters based on Ha Seung-hoon methodology
"""

import json
import pandas as pd
from datetime import datetime, timedelta
import numpy as np
import glob
import os
from typing import Dict, List, Tuple

class PerformanceAnalyzer:
    def __init__(self):
        self.trading_data = []
        self.surge_data = []
        self.performance_metrics = {}
        
    def load_trading_data(self):
        """Load all paper trading state files"""
        pattern = "paper_trading_state_*.json"
        files = glob.glob(pattern)
        
        for file in sorted(files):
            try:
                with open(file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    data['file'] = file
                    self.trading_data.append(data)
                    print(f"✅ Loaded: {file}")
            except Exception as e:
                print(f"❌ Error loading {file}: {e}")
    
    def load_surge_alerts(self):
        """Load surge alert data"""
        pattern = "surge_alerts_*.json"
        files = glob.glob(pattern)
        
        for file in sorted(files):
            try:
                with open(file, 'r', encoding='utf-8') as f:
                    for line in f:
                        if line.strip():
                            alert = json.loads(line.strip())
                            self.surge_data.append(alert)
                print(f"✅ Loaded surge alerts: {file}")
            except Exception as e:
                print(f"❌ Error loading {file}: {e}")
    
    def analyze_trade_performance(self):
        """Analyze individual trade performance"""
        if not self.trading_data:
            return
        
        latest_state = self.trading_data[-1]
        trades = latest_state.get('trades_today', [])
        
        print("\n📊 TRADE PERFORMANCE ANALYSIS")
        print("=" * 50)
        
        total_trades = len(trades)
        if total_trades == 0:
            print("No trades executed yet")
            return
        
        # Analyze each trade
        win_trades = 0
        total_pnl = 0
        
        for i, trade in enumerate(trades, 1):
            stock_code = trade['stock_code']
            stock_name = trade['stock_name']
            entry_price = trade['price']
            shares = trade['shares']
            reason = trade['reason']
            
            print(f"\n{i}. {stock_name} ({stock_code})")
            print(f"   Entry: ₩{entry_price:,} x {shares} shares")
            print(f"   Reason: {reason}")
            
            # Get current position if still held
            positions = latest_state.get('positions', {})
            if stock_code in positions:
                current_pos = positions[stock_code]
                # For real analysis, we'd need current market prices
                # For now, use entry price as placeholder
                print(f"   Status: HOLDING")
            else:
                print(f"   Status: CLOSED")
        
        self.performance_metrics['total_trades'] = total_trades
        print(f"\n📈 Total Trades Today: {total_trades}")
    
    def analyze_surge_effectiveness(self):
        """Analyze surge detection effectiveness"""
        print("\n🚀 SURGE DETECTION ANALYSIS")
        print("=" * 50)
        
        if not self.surge_data:
            print("No surge alerts found")
            return
        
        # Group by stock
        surge_by_stock = {}
        for alert in self.surge_data:
            code = alert['stock_code']
            if code not in surge_by_stock:
                surge_by_stock[code] = []
            surge_by_stock[code].append(alert)
        
        print(f"Total Surge Alerts: {len(self.surge_data)}")
        print(f"Unique Stocks with Surges: {len(surge_by_stock)}")
        
        for code, alerts in surge_by_stock.items():
            latest_alert = alerts[-1]
            avg_surge = np.mean([a['volume_surge'] for a in alerts])
            avg_price_change = np.mean([a['price_change_pct'] for a in alerts])
            
            print(f"\n{latest_alert['stock_name']} ({code}):")
            print(f"   Alerts: {len(alerts)}")
            print(f"   Avg Volume Surge: {avg_surge:.1f}x")
            print(f"   Avg Price Change: {avg_price_change:+.1f}%")
            print(f"   Latest Price: ₩{latest_alert['current_price']:,}")
    
    def calculate_risk_metrics(self):
        """Calculate risk and performance metrics"""
        print("\n⚡ RISK & PERFORMANCE METRICS")
        print("=" * 50)
        
        if not self.trading_data:
            return
        
        latest_state = self.trading_data[-1]
        initial_capital = 10000000  # 10M KRW
        current_value = latest_state.get('total_value', initial_capital)
        
        # Basic metrics
        total_return = (current_value - initial_capital) / initial_capital * 100
        cash_ratio = latest_state.get('available_cash', 0) / current_value * 100
        
        positions = latest_state.get('positions', {})
        num_positions = len(positions)
        
        if num_positions > 0:
            position_values = []
            for pos in positions.values():
                # Using avg_price as approximation for current value
                value = pos['shares'] * pos['avg_price']
                position_values.append(value)
            
            avg_position_size = np.mean(position_values)
            max_position_size = max(position_values)
            position_concentration = max_position_size / current_value * 100
        else:
            avg_position_size = 0
            position_concentration = 0
        
        print(f"Initial Capital: ₩{initial_capital:,}")
        print(f"Current Value: ₩{current_value:,}")
        print(f"Total Return: {total_return:+.2f}%")
        print(f"Cash Ratio: {cash_ratio:.1f}%")
        print(f"Active Positions: {num_positions}")
        
        if num_positions > 0:
            print(f"Avg Position Size: ₩{avg_position_size:,.0f}")
            print(f"Position Concentration: {position_concentration:.1f}%")
        
        # Store metrics
        self.performance_metrics.update({
            'total_return_pct': total_return,
            'cash_ratio': cash_ratio,
            'num_positions': num_positions,
            'position_concentration': position_concentration
        })
    
    def optimize_parameters(self):
        """Suggest parameter optimizations based on analysis"""
        print("\n🎯 PARAMETER OPTIMIZATION RECOMMENDATIONS")
        print("=" * 50)
        
        # Analyze surge threshold effectiveness
        if self.surge_data:
            surge_levels = [alert['volume_surge'] for alert in self.surge_data]
            avg_surge = np.mean(surge_levels)
            min_surge = min(surge_levels)
            max_surge = max(surge_levels)
            
            print(f"Current Surge Range: {min_surge:.1f}x - {max_surge:.1f}x")
            print(f"Average Surge: {avg_surge:.1f}x")
            
            if avg_surge > 5.0:
                print("💡 Consider raising surge threshold to reduce false signals")
            elif avg_surge < 3.0:
                print("💡 Consider lowering surge threshold to catch more opportunities")
            else:
                print("✅ Surge threshold appears well-calibrated")
        
        # Position sizing recommendations
        concentration = self.performance_metrics.get('position_concentration', 0)
        if concentration > 30:
            print("⚠️ High position concentration - consider smaller position sizes")
        elif concentration < 10:
            print("💡 Low position concentration - could increase position sizes")
        else:
            print("✅ Position sizing appears balanced")
        
        # Cash management
        cash_ratio = self.performance_metrics.get('cash_ratio', 100)
        if cash_ratio > 80:
            print("💡 High cash ratio - consider more aggressive position taking")
        elif cash_ratio < 20:
            print("⚠️ Low cash ratio - consider more conservative approach")
        else:
            print("✅ Cash management appears balanced")
    
    def generate_report(self):
        """Generate comprehensive performance report"""
        print("\n" + "=" * 80)
        print("🇰🇷 KOREAN DAY TRADING SYSTEM - PERFORMANCE REPORT")
        print("=" * 80)
        print(f"Report Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S KST')}")
        
        self.load_trading_data()
        self.load_surge_alerts()
        
        self.analyze_trade_performance()
        self.analyze_surge_effectiveness()
        self.calculate_risk_metrics()
        self.optimize_parameters()
        
        print("\n" + "=" * 80)
        print("📋 NEXT STEPS:")
        print("1. Continue monitoring through full trading session")
        print("2. Collect more trade data for statistical significance")
        print("3. Implement parameter adjustments if needed")
        print("4. Prepare for live trading transition")
        print("=" * 80)

if __name__ == "__main__":
    analyzer = PerformanceAnalyzer()
    analyzer.generate_report()