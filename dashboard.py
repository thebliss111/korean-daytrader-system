#!/usr/bin/env python3
"""
Real-Time Dashboard for Korean Day Trading System
Monitor system status, trading performance, and market conditions
"""

import os
import sys
import time
import json
import subprocess
import psutil
from datetime import datetime, timedelta
import pytz
from pathlib import Path
import threading
import signal
from collections import defaultdict, deque
import math

class TradingSystemDashboard:
    """Real-time dashboard for Korean day trading system monitoring"""
    
    def __init__(self):
        self.running = True
        self.refresh_interval = 5  # seconds
        self.kst = pytz.timezone('Asia/Seoul')
        self.start_time = datetime.now(self.kst)
        
        # Data storage
        self.system_status = {}
        self.trading_stats = {}
        self.surge_alerts = deque(maxlen=50)
        self.performance_history = deque(maxlen=100)
        
        # File monitoring
        self.log_files = {
            'surge_detection': self.find_latest_file('surge_detection_*.log'),
            'live_testing': self.find_latest_file('live_testing_*.log'),
            'paper_trading': self.find_latest_file('paper_trading_*.log'),
            'surge_alerts': self.find_latest_file('surge_alerts_*.json')
        }
        
        # Signal handlers
        signal.signal(signal.SIGINT, self.signal_handler)
        signal.signal(signal.SIGTERM, self.signal_handler)
    
    def signal_handler(self, signum, frame):
        """Handle shutdown signals"""
        self.running = False
        print("\n👋 Dashboard shutting down...")
        sys.exit(0)
    
    def find_latest_file(self, pattern):
        """Find latest file matching pattern"""
        try:
            files = list(Path('.').glob(pattern))
            if files:
                return max(files, key=os.path.getctime)
        except Exception:
            pass
        return None
    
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
            return "PRE-MARKET", "🟡", f"Opens in {60-minute} min"
        elif 9 <= hour < 15 or (hour == 15 and minute <= 30):
            if 9 <= hour < 10.5:
                session = "Opening"
            elif 10.5 <= hour < 14:
                session = "Midday"
            else:
                session = "Closing"
            return "OPEN", "🟢", session
        else:
            return "CLOSING", "🟡", "Market closing"
    
    def check_running_processes(self):
        """Check if trading system processes are running"""
        processes = {
            'screener': False,
            'surge_detector': False,
            'paper_trading': False,
            'live_testing': False
        }
        
        try:
            for proc in psutil.process_iter(['pid', 'name', 'cmdline']):
                try:
                    cmdline = ' '.join(proc.info['cmdline'] or [])
                    if 'ha_seunghoon_screener.py' in cmdline:
                        processes['screener'] = proc.info['pid']
                    elif 'real_time_surge_detector.py' in cmdline:
                        processes['surge_detector'] = proc.info['pid']
                    elif 'paper_trading_system.py' in cmdline:
                        processes['paper_trading'] = proc.info['pid']
                    elif 'start_live_testing.py' in cmdline:
                        processes['live_testing'] = proc.info['pid']
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    continue
        except Exception:
            pass
        
        return processes
    
    def get_system_performance(self):
        """Get system performance metrics"""
        try:
            cpu_percent = psutil.cpu_percent(interval=0.1)
            memory = psutil.virtual_memory()
            disk = psutil.disk_usage('.')
            
            return {
                'cpu': cpu_percent,
                'memory_percent': memory.percent,
                'memory_available': memory.available // (1024**3),  # GB
                'disk_free': disk.free // (1024**3),  # GB
                'load_avg': os.getloadavg()[0] if hasattr(os, 'getloadavg') else 0
            }
        except Exception:
            return {
                'cpu': 0, 'memory_percent': 0, 'memory_available': 0,
                'disk_free': 0, 'load_avg': 0
            }
    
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
                
                # Get recent alerts (last hour)
                now = datetime.now(self.kst)
                recent_alerts = []
                for alert in alerts[-20:]:  # Last 20 alerts
                    try:
                        alert_time = datetime.fromisoformat(alert.get('timestamp', ''))
                        if (now - alert_time).total_seconds() < 3600:  # Last hour
                            recent_alerts.append(alert)
                    except (ValueError, TypeError):
                        continue
                
                return recent_alerts
        except Exception:
            return []
    
    def read_log_tail(self, filename, lines=5):
        """Read last N lines from log file"""
        if not filename or not filename.exists():
            return []
        
        try:
            with open(filename, 'r', encoding='utf-8') as f:
                return f.readlines()[-lines:]
        except Exception:
            return []
    
    def format_time_ago(self, timestamp_str):
        """Format time ago from timestamp string"""
        try:
            timestamp = datetime.fromisoformat(timestamp_str.replace('Z', '+00:00'))
            now = datetime.now(self.kst)
            delta = now - timestamp.astimezone(self.kst)
            
            if delta.total_seconds() < 60:
                return f"{int(delta.total_seconds())}s ago"
            elif delta.total_seconds() < 3600:
                return f"{int(delta.total_seconds() // 60)}m ago"
            else:
                return f"{int(delta.total_seconds() // 3600)}h ago"
        except Exception:
            return "Unknown"
    
    def render_header(self):
        """Render dashboard header"""
        now = datetime.now(self.kst)
        uptime = now - self.start_time
        market_status, status_icon, session_info = self.get_market_status()
        
        print("🇰🇷 KOREAN DAY TRADING SYSTEM DASHBOARD")
        print("=" * 80)
        print(f"🕐 Current Time: {now.strftime('%Y-%m-%d %H:%M:%S KST')}")
        print(f"⏱️  System Uptime: {str(uptime).split('.')[0]}")
        print(f"📊 Market Status: {status_icon} {market_status} - {session_info}")
        print("=" * 80)
    
    def render_system_status(self):
        """Render system status section"""
        processes = self.check_running_processes()
        performance = self.get_system_performance()
        
        print("\n🖥️  SYSTEM STATUS")
        print("-" * 40)
        
        # Process status
        print("📋 Trading Processes:")
        for name, pid in processes.items():
            status = f"🟢 Running (PID: {pid})" if pid else "🔴 Stopped"
            display_name = name.replace('_', ' ').title()
            print(f"   {display_name:15} {status}")
        
        # System performance
        print(f"\n⚡ System Performance:")
        print(f"   CPU Usage:      {performance['cpu']:5.1f}%")
        print(f"   Memory Usage:   {performance['memory_percent']:5.1f}%")
        print(f"   Free RAM:       {performance['memory_available']:5.1f} GB")
        print(f"   Free Disk:      {performance['disk_free']:5.1f} GB")
    
    def render_trading_status(self):
        """Render trading status section"""
        print("\n💰 TRADING STATUS")
        print("-" * 40)
        
        # Account info
        print(f"🏦 Account: ${KI_ACCOUNT_NO}")
        print(f"💎 Capital: ₩10,000,000")
        print(f"📊 Position Size: 2.0% per trade")
        print(f"🛡️ Daily Loss Limit: 3.0%")
        print(f"📈 Mode: Paper Trading")
        
        # Today's performance (placeholder)
        print(f"\n📊 Today's Performance:")
        print(f"   Trades:         0")
        print(f"   Win Rate:       0.0%")
        print(f"   P&L:            ₩0")
        print(f"   Return:         0.00%")
    
    def render_surge_alerts(self):
        """Render recent surge alerts"""
        alerts = self.read_surge_alerts()
        
        print("\n🚨 RECENT SURGE ALERTS")
        print("-" * 40)
        
        if not alerts:
            print("   No recent alerts")
            return
        
        # Show last 5 alerts
        for alert in alerts[-5:]:
            try:
                stock_code = alert.get('stock_code', 'Unknown')
                stock_name = alert.get('stock_name', 'Unknown')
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
                
                time_ago = self.format_time_ago(timestamp)
                
                print(f"   {surge_icon} {stock_name} ({stock_code})")
                print(f"      Volume: {surge_ratio:.1f}x | Price: {price_change:+.1f}% | {time_ago}")
                
            except Exception:
                continue
    
    def render_market_data(self):
        """Render market data section"""
        print("\n📈 MARKET DATA")
        print("-" * 40)
        
        # Mock market data (would be real in production)
        market_data = [
            ("KOSPI", "2,580.45", "+0.85%", "🟢"),
            ("KOSDAQ", "785.23", "-0.32%", "🔴"),
            ("KRW/USD", "1,340.50", "+0.15%", "🟢"),
            ("VIX Korea", "18.45", "-1.2%", "🟢")
        ]
        
        for name, value, change, trend in market_data:
            print(f"   {trend} {name:10} {value:>10} ({change})")
    
    def render_logs(self):
        """Render recent log entries"""
        print("\n📝 RECENT LOGS")
        print("-" * 40)
        
        # Get recent log entries
        log_entries = []
        
        for log_type, filename in self.log_files.items():
            if filename:
                lines = self.read_log_tail(filename, 2)
                for line in lines:
                    if line.strip():
                        # Extract timestamp and message
                        parts = line.strip().split(' - ', 2)
                        if len(parts) >= 3:
                            timestamp = parts[0]
                            level = parts[1]
                            message = parts[2]
                            log_entries.append((timestamp, level, message, log_type))
        
        # Sort by timestamp and show recent
        if log_entries:
            for timestamp, level, message, source in log_entries[-3:]:
                # Format level with color
                if level == "ERROR":
                    level_icon = "❌"
                elif level == "WARNING":
                    level_icon = "⚠️"
                elif level == "INFO":
                    level_icon = "ℹ️"
                else:
                    level_icon = "📝"
                
                # Truncate long messages
                if len(message) > 50:
                    message = message[:47] + "..."
                
                print(f"   {level_icon} {message}")
        else:
            print("   No recent log entries")
    
    def render_footer(self):
        """Render dashboard footer"""
        print("\n" + "=" * 80)
        print("🎯 Commands: [Ctrl+C] Exit | [Space] Refresh | Auto-refresh every 5s")
        print("🚀 System: github.com/thebliss111/korean-daytrader-system")
    
    def render_dashboard(self):
        """Render complete dashboard"""
        self.clear_screen()
        
        self.render_header()
        self.render_system_status()
        self.render_trading_status()
        self.render_surge_alerts()
        self.render_market_data()
        self.render_logs()
        self.render_footer()
    
    def start_live_testing_if_needed(self):
        """Start live testing system if not running"""
        processes = self.check_running_processes()
        
        if not processes['live_testing'] and not processes['surge_detector']:
            market_status, _, _ = self.get_market_status()
            
            if market_status in ['PRE-MARKET', 'OPEN']:
                print("\n🚀 Starting live testing system...")
                try:
                    subprocess.Popen([
                        'python3', 'start_live_testing.py'
                    ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                    time.sleep(2)
                    print("✅ Live testing system started!")
                except Exception as e:
                    print(f"❌ Failed to start live testing: {e}")
    
    def run(self):
        """Run dashboard main loop"""
        print("🚀 Starting Korean Day Trading System Dashboard...")
        
        # Start live testing if market is open
        self.start_live_testing_if_needed()
        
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
    """Run dashboard"""
    dashboard = TradingSystemDashboard()
    dashboard.run()

if __name__ == "__main__":
    main()