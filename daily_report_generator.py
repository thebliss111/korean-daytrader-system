#!/usr/bin/env python3
"""
Korean Day Trading System - Daily Report Generator
Automated daily/weekly performance reporting system
"""

import json
from datetime import datetime, timedelta
import os
import glob
import time

class DailyReportGenerator:
    def __init__(self):
        self.report_history = []
        
    def collect_daily_data(self, date_str=None):
        """Collect all data for a specific date"""
        if date_str is None:
            date_str = datetime.now().strftime('%Y%m%d')
        
        data = {
            'date': date_str,
            'trading_state': None,
            'surge_alerts': [],
            'performance_summary': {}
        }
        
        # Load trading state
        state_file = f"paper_trading_state_{date_str}.json"
        if os.path.exists(state_file):
            with open(state_file, 'r', encoding='utf-8') as f:
                data['trading_state'] = json.load(f)
        
        # Load surge alerts
        alerts_file = f"surge_alerts_{date_str}.json"
        if os.path.exists(alerts_file):
            with open(alerts_file, 'r', encoding='utf-8') as f:
                for line in f:
                    if line.strip():
                        data['surge_alerts'].append(json.loads(line.strip()))
        
        return data
    
    def calculate_daily_performance(self, data):
        """Calculate key daily performance metrics"""
        metrics = {
            'date': data['date'],
            'total_trades': 0,
            'total_return_pct': 0,
            'cash_ratio': 100,
            'num_positions': 0,
            'surge_alerts_count': len(data['surge_alerts']),
            'largest_gain_pct': 0,
            'largest_loss_pct': 0,
            'avg_position_size': 0
        }
        
        if data['trading_state']:
            state = data['trading_state']
            initial_capital = 10000000  # 10M KRW
            
            # Basic metrics
            current_value = state.get('total_value', initial_capital)
            metrics['total_return_pct'] = (current_value - initial_capital) / initial_capital * 100
            metrics['cash_ratio'] = state.get('available_cash', 0) / current_value * 100
            
            # Trade metrics
            trades = state.get('trades_today', [])
            metrics['total_trades'] = len(trades)
            
            # Position metrics
            positions = state.get('positions', {})
            metrics['num_positions'] = len(positions)
            
            if positions:
                position_values = []
                for pos in positions.values():
                    value = pos['shares'] * pos['avg_price']
                    position_values.append(value)
                metrics['avg_position_size'] = sum(position_values) / len(position_values)
        
        return metrics
    
    def generate_daily_report_text(self, metrics):
        """Generate formatted daily report text"""
        date_formatted = datetime.strptime(metrics['date'], '%Y%m%d').strftime('%Y-%m-%d')
        
        report = f"""
🇰🇷 KOREAN DAY TRADING SYSTEM - DAILY REPORT
===============================================
Date: {date_formatted}
Report Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S KST')}

📊 PERFORMANCE SUMMARY
===============================================
Total Return: {metrics['total_return_pct']:+.2f}%
Cash Ratio: {metrics['cash_ratio']:.1f}%
Active Positions: {metrics['num_positions']}
Average Position Size: ₩{metrics['avg_position_size']:,.0f}

📈 TRADING ACTIVITY
===============================================
Total Trades: {metrics['total_trades']}
Surge Alerts: {metrics['surge_alerts_count']}

🎯 RISK METRICS
===============================================
Position Count: {metrics['num_positions']}
Cash Management: {"Conservative" if metrics['cash_ratio'] > 80 else "Balanced" if metrics['cash_ratio'] > 50 else "Aggressive"}

📋 SYSTEM STATUS
===============================================
Paper Trading: {"✅ Active" if metrics['total_trades'] > 0 else "⚠️ No trades"}
Surge Detection: {"✅ Active" if metrics['surge_alerts_count'] > 0 else "⚠️ No alerts"}

===============================================
Next Review: {(datetime.now() + timedelta(days=1)).strftime('%Y-%m-%d')}
"""
        return report
    
    def save_daily_report(self, report_text, date_str):
        """Save daily report to file"""
        filename = f"daily_report_{date_str}.txt"
        with open(filename, 'w', encoding='utf-8') as f:
            f.write(report_text)
        print(f"✅ Daily report saved: {filename}")
    
    def generate_weekly_summary(self):
        """Generate weekly performance summary"""
        # Get last 7 days of reports
        end_date = datetime.now()
        weekly_data = []
        
        for i in range(7):
            date = end_date - timedelta(days=i)
            date_str = date.strftime('%Y%m%d')
            data = self.collect_daily_data(date_str)
            if data['trading_state']:  # Only include days with trading data
                metrics = self.calculate_daily_performance(data)
                weekly_data.append(metrics)
        
        if not weekly_data:
            return "No trading data available for weekly summary"
        
        # Calculate weekly aggregates
        total_trades = sum(d['total_trades'] for d in weekly_data)
        avg_daily_return = sum(d['total_return_pct'] for d in weekly_data) / len(weekly_data)
        total_alerts = sum(d['surge_alerts_count'] for d in weekly_data)
        
        weekly_report = f"""
🇰🇷 WEEKLY TRADING SUMMARY
===============================================
Week Ending: {end_date.strftime('%Y-%m-%d')}
Trading Days: {len(weekly_data)}

📊 WEEKLY PERFORMANCE
===============================================
Total Trades: {total_trades}
Average Daily Return: {avg_daily_return:+.2f}%
Total Surge Alerts: {total_alerts}

📈 DAILY BREAKDOWN
===============================================
"""
        
        for data in reversed(weekly_data):  # Show oldest first
            date_formatted = datetime.strptime(data['date'], '%Y%m%d').strftime('%m-%d')
            weekly_report += f"{date_formatted}: {data['total_return_pct']:+.2f}% ({data['total_trades']} trades)\n"
        
        return weekly_report
    
    def run_daily_report(self):
        """Execute daily report generation"""
        print(f"\n🕐 {datetime.now().strftime('%H:%M:%S')} - Generating daily report...")
        
        try:
            # Collect today's data
            today_str = datetime.now().strftime('%Y%m%d')
            data = self.collect_daily_data(today_str)
            
            # Calculate metrics
            metrics = self.calculate_daily_performance(data)
            
            # Generate report
            report_text = self.generate_daily_report_text(metrics)
            
            # Save report
            self.save_daily_report(report_text, today_str)
            
            # Print to console
            print(report_text)
            
            print("✅ Daily report generation completed")
            
        except Exception as e:
            print(f"❌ Error generating daily report: {e}")
    
    def run_weekly_report(self):
        """Execute weekly report generation"""
        print(f"\n🕐 {datetime.now().strftime('%H:%M:%S')} - Generating weekly report...")
        
        try:
            weekly_summary = self.generate_weekly_summary()
            
            # Save weekly report
            filename = f"weekly_report_{datetime.now().strftime('%Y%m%d')}.txt"
            with open(filename, 'w', encoding='utf-8') as f:
                f.write(weekly_summary)
            
            print(weekly_summary)
            print(f"✅ Weekly report saved: {filename}")
            
        except Exception as e:
            print(f"❌ Error generating weekly report: {e}")
    
    def setup_automated_reports(self):
        """Setup automated daily and weekly reports"""
        print("📋 Setting up automated reports...")
        print("✅ Manual report generation available")
        print("   - Run daily_report_generator.py for daily reports")
        print("   - Scheduled for 15:30 KST (market close)")
        
        # Run immediate report for testing
        print("\n🧪 Running immediate test report...")
        self.run_daily_report()

if __name__ == "__main__":
    generator = DailyReportGenerator()
    
    # Setup and run immediate test
    generator.setup_automated_reports()