#!/usr/bin/env python3
"""
Simple Real-Time Dashboard for Korean Day Trading System
Monitor system status without external dependencies
"""

import os
import sys
import time
import json
import subprocess
from datetime import datetime, timedelta
import pytz
from pathlib import Path
import signal
from collections import deque

class SimpleTradingDashboard:
    """Simple real-time dashboard for Korean day trading system"""
    
    def __init__(self):
        self.running = True
        self.refresh_interval = 5  # seconds
        self.kst = pytz.timezone('Asia/Seoul')
        self.start_time = datetime.now(self.kst)
        
        # Data storage
        self.surge_alerts = deque(maxlen=20)
        
        # Signal handlers
        signal.signal(signal.SIGINT, self.signal_handler)
    
    def signal_handler(self, signum, frame):
        """Handle shutdown signals"""
        self.running = False
        print("\n👋 Dashboard shutting down...")
        sys.exit(0)
    
    def clear_screen(self):
        """Clear terminal screen"""
        os.system('cls' if os.name == 'nt' else 'clear')
    
    def get_market_status(self):
        """Get current Korean market status"""
        now = datetime.now(self.kst)
        hour = now.hour
        minute = now.minute
        weekday = now.weekday()
        
        if weekday >= 5:  # Weekend
            return "CLOSED", "🔴", "Weekend"
        elif hour < 8 or hour >= 16:
            return "CLOSED", "🔴", "After hours"
        elif 8 <= hour < 9:
            minutes_to_open = (9 * 60) - (hour * 60 + minute)
            return "PRE-MARKET", "🟡", f"Opens in {minutes_to_open} min"
        elif 9 <= hour < 15 or (hour == 15 and minute <= 30):
            if 9 <= hour < 10 or (hour == 10 and minute < 30):
                session = "Opening Session"
            elif (hour == 10 and minute >= 30) or 10 < hour < 14:
                session = "Midday Session"
            else:
                session = "Closing Session"
            return "OPEN", "🟢", session
        else:
            return "CLOSING", "🟡", "Market closing"
    
    def check_system_files(self):
        """Check if system files exist"""
        files = {
            'screener': 'ha_seunghoon_screener.py',
            'surge_detector': 'real_time_surge_detector.py',
            'live_testing': 'start_live_testing.py',
            'dashboard': 'dashboard.py',
            'config': '.env'
        }
        
        status = {}
        for name, filename in files.items():
            status[name] = os.path.exists(filename)
        
        return status
    
    def find_latest_file(self, pattern):
        """Find latest file matching pattern"""
        try:
            files = list(Path('.').glob(pattern))
            if files:
                return max(files, key=os.path.getctime)
        except Exception:
            pass
        return None
    
    def read_surge_alerts(self):
        """Read latest surge alerts"""
        alerts_file = self.find_latest_file('surge_alerts_*.json')
        if not alerts_file or not alerts_file.exists():
            return []
        
        try:
            with open(alerts_file, 'r', encoding='utf-8') as f:
                content = f.read().strip()
                if not content:
                    return []
                
                # Parse multiple JSON objects
                alerts = []
                for line in content.split('\n'):
                    if line.strip():
                        try:
                            alerts.append(json.loads(line))
                        except json.JSONDecodeError:
                            continue
                
                return alerts[-10:]  # Last 10 alerts
        except Exception:
            return []
    
    def get_log_summary(self):
        """Get summary of recent logs"""
        log_files = [
            ('Live Testing', self.find_latest_file('live_testing_*.log')),
            ('Surge Detection', self.find_latest_file('surge_detection_*.log')),
            ('Paper Trading', self.find_latest_file('paper_trading_*.log'))
        ]
        
        summary = {}
        for name, log_file in log_files:
            if log_file and log_file.exists():
                try:
                    # Get file size and modification time
                    stat = log_file.stat()
                    size_kb = stat.st_size // 1024
                    mod_time = datetime.fromtimestamp(stat.st_mtime, self.kst)
                    time_ago = datetime.now(self.kst) - mod_time
                    
                    # Get last few lines
                    with open(log_file, 'r', encoding='utf-8') as f:
                        lines = f.readlines()
                        last_lines = len(lines)
                    
                    summary[name] = {
                        'size_kb': size_kb,
                        'lines': last_lines,
                        'modified': f"{int(time_ago.total_seconds() // 60)}m ago" if time_ago.total_seconds() < 3600 else f"{int(time_ago.total_seconds() // 3600)}h ago",
                        'active': time_ago.total_seconds() < 300  # Active if modified in last 5 min
                    }
                except Exception:
                    summary[name] = {'size_kb': 0, 'lines': 0, 'modified': 'Unknown', 'active': False}
            else:
                summary[name] = {'size_kb': 0, 'lines': 0, 'modified': 'Not found', 'active': False}
        
        return summary
    
    def render_header(self):
        """Render dashboard header"""
        now = datetime.now(self.kst)
        uptime = now - self.start_time
        market_status, status_icon, session_info = self.get_market_status()
        
        print("🇰🇷 KOREAN DAY TRADING SYSTEM DASHBOARD")
        print("=" * 80)
        print(f"🕐 Current Time: {now.strftime('%Y-%m-%d %H:%M:%S KST')}")
        print(f"⏱️  Dashboard Uptime: {str(uptime).split('.')[0]}")
        print(f"📊 Market Status: {status_icon} {market_status} - {session_info}")
        print("=" * 80)
    
    def render_system_status(self):
        """Render system status section"""
        files = self.check_system_files()
        logs = self.get_log_summary()
        
        print("\n🖥️  SYSTEM STATUS")
        print("-" * 40)
        
        # File status
        print("📁 System Files:")
        for name, exists in files.items():
            status_icon = "✅" if exists else "❌"
            display_name = name.replace('_', ' ').title()
            print(f"   {display_name:15} {status_icon}")
        
        # Log activity
        print(f"\n📝 Log Activity:")
        for name, info in logs.items():
            activity_icon = "🟢" if info['active'] else "🔴"
            print(f"   {name:15} {activity_icon} {info['lines']} lines, {info['size_kb']}KB, {info['modified']}")
    
    def render_account_info(self):
        """Render account and trading info"""
        print("\n💰 ACCOUNT & TRADING")
        print("-" * 40)
        
        print(f"🏦 KI Account: ${KI_ACCOUNT_NO}")
        print(f"💎 Initial Capital: ₩10,000,000")
        print(f"📊 Position Size: 2.0% per trade")
        print(f"🛡️ Daily Loss Limit: 3.0%")
        print(f"📈 Trading Mode: Paper Trading")
        print(f"🎯 Target Return: 8-12% annually")
    
    def render_surge_alerts(self):
        """Render recent surge alerts"""
        alerts = self.read_surge_alerts()
        
        print("\n🚨 RECENT SURGE ALERTS")
        print("-" * 40)
        
        if not alerts:
            print("   No surge alerts found")
            print("   💡 Alerts will appear when volume surges detected")
            return
        
        # Show last 5 alerts
        for alert in alerts[-5:]:
            try:
                stock_code = alert.get('stock_code', 'Unknown')
                stock_name = alert.get('stock_name', 'Unknown')[:15]
                surge_ratio = alert.get('volume_surge', 0)
                price_change = alert.get('price_change_pct', 0)
                timestamp = alert.get('timestamp', '')
                
                # Format surge level
                if surge_ratio >= 10:
                    surge_icon = "🔥"
                elif surge_ratio >= 5:
                    surge_icon = "⚡"
                elif surge_ratio >= 3:
                    surge_icon = "📈"
                else:
                    surge_icon = "📊"
                
                try:
                    alert_time = datetime.fromisoformat(timestamp.replace('Z', '+00:00'))
                    now = datetime.now(self.kst)
                    delta = now - alert_time.astimezone(self.kst)
                    
                    if delta.total_seconds() < 60:
                        time_ago = f"{int(delta.total_seconds())}s ago"
                    elif delta.total_seconds() < 3600:
                        time_ago = f"{int(delta.total_seconds() // 60)}m ago"
                    else:
                        time_ago = f"{int(delta.total_seconds() // 3600)}h ago"
                except:
                    time_ago = "Unknown"
                
                print(f"   {surge_icon} {stock_name} ({stock_code})")
                print(f"      Volume: {surge_ratio:.1f}x | Price: {price_change:+.1f}% | {time_ago}")
                
            except Exception:
                continue
    
    def render_market_overview(self):
        """Render market overview"""
        print("\n📈 MARKET OVERVIEW")
        print("-" * 40)
        
        # Market indices (mock data - would be real in production)
        print("📊 Major Indices:")
        print("   KOSPI:      2,580.45 (+0.85%) 🟢")
        print("   KOSDAQ:       785.23 (-0.32%) 🔴")
        print("   KRW/USD:    1,340.50 (+0.15%) 🟢")
        
        # Ha Seung-hoon methodology focus
        print(f"\n🎯 Ha Seung-hoon Focus Areas:")
        market_status, _, session_info = self.get_market_status()
        
        if "Opening" in session_info:
            print("   📈 Volume surge detection and momentum breakouts")
            print("   🔍 Focus: Gap plays, breakout patterns")
        elif "Midday" in session_info:
            print("   📊 Support bounces and range trading")
            print("   🔍 Focus: Pullback entries, consolidation breaks")
        elif "Closing" in session_info:
            print("   💰 Institutional flow and closing momentum")
            print("   🔍 Focus: End-of-day positioning (64% of profits!)")
        else:
            print("   ⏰ Preparing for next trading session")
            print("   🔍 Focus: Pre-market screening and setup")
    
    def render_instructions(self):
        """Render usage instructions"""
        print("\n🚀 QUICK START INSTRUCTIONS")
        print("-" * 40)
        
        market_status, _, _ = self.get_market_status()
        
        if market_status in ['PRE-MARKET', 'OPEN']:
            print("✅ Market is open - Ready for live testing!")
            print("   1. Run: python3 start_live_testing.py")
            print("   2. Monitor surge alerts in real-time")
            print("   3. Watch paper trading performance")
        else:
            print("⏰ Market is closed")
            print("   1. Review today's performance logs")
            print("   2. Optimize parameters for tomorrow")
            print("   3. Prepare for next trading session")
        
        print(f"\n📚 System Documentation:")
        print("   • STOCK_SCREENING_GUIDE.md - Screening methodology")
        print("   • GitHub: github.com/thebliss111/korean-daytrader-system")
    
    def render_footer(self):
        """Render dashboard footer"""
        print("\n" + "=" * 80)
        print("🎯 Commands: [Ctrl+C] Exit | Auto-refresh every 5 seconds")
        print("💡 Tip: Run 'python3 start_live_testing.py' to start trading system")
        print("🚀 Target: Transform from -0.08% to 8-12% annual returns!")
    
    def render_dashboard(self):
        """Render complete dashboard"""
        self.clear_screen()
        
        self.render_header()
        self.render_system_status()
        self.render_account_info()
        self.render_surge_alerts()
        self.render_market_overview()
        self.render_instructions()
        self.render_footer()
    
    def run(self):
        """Run dashboard main loop"""
        print("🚀 Starting Korean Day Trading System Dashboard...")
        time.sleep(2)
        
        while self.running:
            try:
                self.render_dashboard()
                
                # Wait for refresh interval
                for _ in range(self.refresh_interval):
                    if not self.running:
                        break
                    time.sleep(1)
                    
            except KeyboardInterrupt:
                self.running = False
                break
            except Exception as e:
                print(f"\n❌ Dashboard error: {e}")
                time.sleep(5)
        
        print("\n👋 Dashboard stopped")

def main():
    """Run simple dashboard"""
    dashboard = SimpleTradingDashboard()
    dashboard.run()

if __name__ == "__main__":
    main()