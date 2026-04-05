#!/usr/bin/env python3
"""
Fixed Dashboard for Korean Day Trading System
Simple, reliable monitoring without external dependencies
"""

import os
import sys
import time
import json
from datetime import datetime
from pathlib import Path

def clear_screen():
    """Clear terminal screen"""
    os.system('clear')

def get_korean_time():
    """Get current Korean time"""
    from datetime import timezone, timedelta
    KST = timezone(timedelta(hours=9))
    return datetime.now(KST)

def get_market_status():
    """Get current Korean market status"""
    now = get_korean_time()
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

def check_processes():
    """Check if system processes are running"""
    try:
        # Check for running python processes
        import subprocess
        result = subprocess.run(['ps', 'aux'], capture_output=True, text=True)
        output = result.stdout
        
        processes = {
            'Live Testing': 'start_live_testing.py' in output,
            'Surge Detector': 'real_time_surge_detector.py' in output,
            'Paper Trading': 'paper_trading_system.py' in output,
            'Screener': 'ha_seunghoon_screener.py' in output
        }
        
        return processes
    except Exception:
        return {
            'Live Testing': False,
            'Surge Detector': False,
            'Paper Trading': False,
            'Screener': False
        }

def find_latest_file(pattern):
    """Find latest file matching pattern"""
    try:
        files = list(Path('.').glob(pattern))
        if files:
            return max(files, key=os.path.getctime)
    except Exception:
        pass
    return None

def get_log_info():
    """Get information about log files"""
    logs = {}
    
    log_patterns = [
        ('Live Testing', 'live_testing_*.log'),
        ('Surge Detection', 'surge_detection_*.log'),
        ('Paper Trading', 'paper_trading_*.log')
    ]
    
    for name, pattern in log_patterns:
        log_file = find_latest_file(pattern)
        if log_file and log_file.exists():
            try:
                stat = log_file.stat()
                size_kb = stat.st_size // 1024
                
                # Count lines
                with open(log_file, 'r', encoding='utf-8') as f:
                    line_count = sum(1 for _ in f)
                
                # Get last modified time
                mod_time = datetime.fromtimestamp(stat.st_mtime)
                now = datetime.now()
                time_diff = now - mod_time
                
                if time_diff.total_seconds() < 60:
                    time_ago = f"{int(time_diff.total_seconds())}s"
                elif time_diff.total_seconds() < 3600:
                    time_ago = f"{int(time_diff.total_seconds() // 60)}m"
                else:
                    time_ago = f"{int(time_diff.total_seconds() // 3600)}h"
                
                logs[name] = {
                    'exists': True,
                    'lines': line_count,
                    'size_kb': size_kb,
                    'modified': time_ago,
                    'active': time_diff.total_seconds() < 300
                }
            except Exception:
                logs[name] = {'exists': False}
        else:
            logs[name] = {'exists': False}
    
    return logs

def get_recent_alerts():
    """Get recent surge alerts if any"""
    alerts_file = find_latest_file('surge_alerts_*.json')
    if not alerts_file or not alerts_file.exists():
        return []
    
    try:
        alerts = []
        with open(alerts_file, 'r', encoding='utf-8') as f:
            for line in f:
                if line.strip():
                    try:
                        alerts.append(json.loads(line))
                    except:
                        continue
        
        # Return last 5 alerts
        return alerts[-5:] if alerts else []
    except Exception:
        return []

def render_dashboard():
    """Render the dashboard"""
    clear_screen()
    
    # Header
    now = get_korean_time()
    market_status, status_icon, session_info = get_market_status()
    
    print("🇰🇷 KOREAN DAY TRADING SYSTEM DASHBOARD")
    print("=" * 80)
    print(f"🕐 Time: {now.strftime('%Y-%m-%d %H:%M:%S KST')}")
    print(f"📊 Market: {status_icon} {market_status} - {session_info}")
    print("=" * 80)
    
    # System Status
    print("\n🖥️  SYSTEM STATUS")
    print("-" * 40)
    
    processes = check_processes()
    for name, running in processes.items():
        icon = "🟢" if running else "🔴"
        status = "Running" if running else "Stopped"
        print(f"   {name:15} {icon} {status}")
    
    # Log Activity
    print("\n📝 LOG ACTIVITY")
    print("-" * 40)
    
    logs = get_log_info()
    for name, info in logs.items():
        if info['exists']:
            icon = "🟢" if info['active'] else "🟡"
            print(f"   {name:15} {icon} {info['lines']} lines, {info['size_kb']}KB, {info['modified']} ago")
        else:
            print(f"   {name:15} 🔴 Not found")
    
    # Account Info
    print("\n💰 TRADING CONFIGURATION")
    print("-" * 40)
    print("   Account:        ${KI_ACCOUNT_NO}")
    print("   Capital:        ₩10,000,000")
    print("   Position Size:  2.0% per trade")
    print("   Loss Limit:     3.0% daily")
    print("   Mode:           Paper Trading")
    
    # Recent Alerts
    print("\n🚨 RECENT SURGE ALERTS")
    print("-" * 40)
    
    alerts = get_recent_alerts()
    if alerts:
        for alert in alerts:
            try:
                code = alert.get('stock_code', 'Unknown')
                name = alert.get('stock_name', 'Unknown')[:15]
                surge = alert.get('volume_surge', 0)
                price = alert.get('price_change_pct', 0)
                
                if surge >= 10:
                    icon = "🔥"
                elif surge >= 5:
                    icon = "⚡"
                else:
                    icon = "📈"
                
                print(f"   {icon} {name} ({code}) - Volume: {surge:.1f}x, Price: {price:+.1f}%")
            except:
                continue
    else:
        print("   No alerts yet - monitoring for 3x/5x/10x volume surges")
    
    # Quick Commands
    print("\n🚀 COMMANDS")
    print("-" * 40)
    
    if market_status == "OPEN":
        print("   ✅ Market is OPEN - Perfect for trading!")
        if not processes['Live Testing']:
            print("   👉 python3 start_live_testing.py  # Start system")
    else:
        print(f"   ⏰ Market is {market_status}")
        print("   👉 Review logs and prepare for next session")
    
    # Footer
    print("\n" + "=" * 80)
    print("🎯 Target: 8-12% annual returns | Ha Seung-hoon methodology")
    print("🔄 Refreshes every 5 seconds | Press Ctrl+C to exit")
    print("=" * 80)

def main():
    """Main dashboard loop"""
    print("🚀 Starting Korean Day Trading Dashboard...")
    time.sleep(2)
    
    try:
        while True:
            render_dashboard()
            time.sleep(5)  # Refresh every 5 seconds
    except KeyboardInterrupt:
        print("\n\n👋 Dashboard stopped")
        sys.exit(0)

if __name__ == "__main__":
    main()