#!/usr/bin/env python3
"""
Dashboard Snapshot - One-time view of Korean Day Trading System status
"""

import os
import sys
import json
from datetime import datetime, timezone, timedelta
from pathlib import Path
import subprocess

def get_korean_time():
    """Get current Korean time"""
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
        result = subprocess.run(['ps', 'aux'], capture_output=True, text=True)
        output = result.stdout
        
        # Extract process info
        processes = {}
        for line in output.split('\n'):
            if 'start_live_testing.py' in line:
                pid = line.split()[1]
                processes['Live Testing'] = f"Running (PID: {pid})"
            elif 'real_time_surge_detector.py' in line:
                pid = line.split()[1]
                processes['Surge Detector'] = f"Running (PID: {pid})"
            elif 'paper_trading_system.py' in line:
                pid = line.split()[1]
                processes['Paper Trading'] = f"Running (PID: {pid})"
            elif 'ha_seunghoon_screener.py' in line:
                pid = line.split()[1]
                processes['Screener'] = f"Running (PID: {pid})"
        
        # Add stopped status for missing processes
        for name in ['Live Testing', 'Surge Detector', 'Paper Trading', 'Screener']:
            if name not in processes:
                processes[name] = "Stopped"
                
        return processes
    except Exception as e:
        return {
            'Live Testing': f"Check failed: {e}",
            'Surge Detector': "Check failed",
            'Paper Trading': "Check failed",
            'Screener': "Check failed"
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

def get_log_summary():
    """Get summary of log files"""
    summary = []
    
    # Check each log type
    log_files = [
        ('Live Testing', find_latest_file('live_testing_*.log')),
        ('Surge Detection', find_latest_file('surge_detection_*.log')),
        ('Paper Trading', find_latest_file('paper_trading_*.log')),
        ('Surge Alerts', find_latest_file('surge_alerts_*.json'))
    ]
    
    for name, log_file in log_files:
        if log_file and log_file.exists():
            try:
                stat = log_file.stat()
                size_kb = stat.st_size // 1024
                
                # Get line count for log files
                if log_file.suffix == '.log':
                    with open(log_file, 'r', encoding='utf-8') as f:
                        line_count = sum(1 for _ in f)
                        # Get last line
                        f.seek(0)
                        lines = f.readlines()
                        last_line = lines[-1].strip() if lines else "Empty"
                else:
                    line_count = "N/A"
                    last_line = "JSON data file"
                
                # Calculate time since last update
                mod_time = datetime.fromtimestamp(stat.st_mtime)
                now = datetime.now()
                time_diff = now - mod_time
                
                if time_diff.total_seconds() < 60:
                    time_ago = f"{int(time_diff.total_seconds())}s ago"
                elif time_diff.total_seconds() < 3600:
                    time_ago = f"{int(time_diff.total_seconds() // 60)}m ago"
                else:
                    time_ago = f"{int(time_diff.total_seconds() // 3600)}h ago"
                
                summary.append({
                    'name': name,
                    'file': log_file.name,
                    'size_kb': size_kb,
                    'lines': line_count,
                    'modified': time_ago,
                    'last_entry': last_line[:60] + "..." if len(last_line) > 60 else last_line
                })
            except Exception as e:
                summary.append({
                    'name': name,
                    'file': log_file.name,
                    'error': str(e)
                })
        else:
            summary.append({
                'name': name,
                'file': 'Not found',
                'size_kb': 0,
                'lines': 0
            })
    
    return summary

def get_recent_alerts():
    """Get recent surge alerts"""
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
        
        # Return last 10 alerts
        return alerts[-10:] if alerts else []
    except Exception:
        return []

def main():
    """Display dashboard snapshot"""
    now = get_korean_time()
    market_status, status_icon, session_info = get_market_status()
    
    print("\n🇰🇷 KOREAN DAY TRADING SYSTEM - DASHBOARD SNAPSHOT")
    print("=" * 80)
    print(f"🕐 Current Time: {now.strftime('%Y-%m-%d %H:%M:%S KST')}")
    print(f"📊 Market Status: {status_icon} {market_status} - {session_info}")
    print("=" * 80)
    
    # System Processes
    print("\n🖥️  SYSTEM PROCESSES")
    print("-" * 40)
    processes = check_processes()
    for name, status in processes.items():
        icon = "🟢" if "Running" in status else "🔴"
        print(f"   {icon} {name:15} {status}")
    
    # Log Files
    print("\n📝 LOG FILE STATUS")
    print("-" * 40)
    logs = get_log_summary()
    for log in logs:
        if 'error' in log:
            print(f"   ❌ {log['name']:15} Error: {log['error']}")
        else:
            icon = "🟢" if 'm ago' in log.get('modified', '') or 's ago' in log.get('modified', '') else "🟡"
            print(f"   {icon} {log['name']:15} {log.get('lines', 0)} lines, {log.get('size_kb', 0)}KB, {log.get('modified', 'Unknown')}")
            if 'last_entry' in log and log['name'] != 'Surge Alerts':
                print(f"      Last: {log['last_entry']}")
    
    # Trading Configuration
    print("\n💰 TRADING CONFIGURATION")
    print("-" * 40)
    print("   🏦 KI Account:     ${KI_ACCOUNT_NO}")
    print("   💎 Capital:        ₩10,000,000")
    print("   📊 Position Size:  2.0% per trade")
    print("   🛡️ Loss Limit:     3.0% daily")
    print("   📈 Trading Mode:   Paper Trading")
    print("   🎯 Target Return:  8-12% annually")
    
    # Surge Alerts
    print("\n🚨 RECENT SURGE ALERTS")
    print("-" * 40)
    alerts = get_recent_alerts()
    if alerts:
        print(f"   Found {len(alerts)} alerts")
        for i, alert in enumerate(alerts[-5:], 1):  # Show last 5
            try:
                code = alert.get('stock_code', 'Unknown')
                name = alert.get('stock_name', 'Unknown')[:20]
                surge = alert.get('volume_surge', 0)
                price = alert.get('price_change_pct', 0)
                
                if surge >= 10:
                    icon = "🔥"
                elif surge >= 5:
                    icon = "⚡"
                else:
                    icon = "📈"
                
                print(f"   {i}. {icon} {name} ({code})")
                print(f"      Volume: {surge:.1f}x | Price: {price:+.1f}%")
            except:
                continue
    else:
        print("   No surge alerts detected yet")
        print("   System is monitoring for 3x/5x/10x volume surges")
    
    # System Status Summary
    print("\n📊 SYSTEM SUMMARY")
    print("-" * 40)
    
    # Check overall health
    running_processes = sum(1 for p in processes.values() if "Running" in p)
    total_processes = len(processes)
    
    if running_processes == total_processes:
        print("   ✅ All systems operational")
    elif running_processes > 0:
        print(f"   ⚠️  {running_processes}/{total_processes} systems running")
    else:
        print("   ❌ No systems running")
    
    if market_status == "OPEN":
        print("   🟢 Market is OPEN - Perfect for trading!")
        print("   📈 Strategy: " + ("Gap plays & breakouts" if "Opening" in session_info else 
                                    "Support bounces & range trading" if "Midday" in session_info else
                                    "Institutional flow & closing momentum"))
    else:
        print(f"   🔴 Market is {market_status}")
    
    # Commands
    print("\n🚀 QUICK COMMANDS")
    print("-" * 40)
    if running_processes < 2:
        print("   👉 python3 start_live_testing.py     # Start full system")
    print("   👉 python3 fixed_dashboard.py        # Live dashboard (refreshes)")
    print("   👉 python3 dashboard_snapshot.py     # This snapshot view")
    print("   👉 python3 ha_seunghoon_screener.py  # Manual screening")
    
    print("\n" + "=" * 80)
    print("💡 Ha Seung-hoon methodology | Target: -0.08% → 8-12% returns")
    print("📚 Documentation: STOCK_SCREENING_GUIDE.md")
    print("🔗 GitHub: github.com/thebliss111/korean-daytrader-system")
    print("=" * 80 + "\n")

if __name__ == "__main__":
    main()