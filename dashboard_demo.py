#!/usr/bin/env python3
"""
Dashboard Demo - Single snapshot of Korean Day Trading System status
"""

import os
import json
from datetime import datetime
import pytz
from pathlib import Path

def get_market_status():
    """Get current Korean market status"""
    kst = pytz.timezone('Asia/Seoul')
    now = datetime.now(kst)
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

def check_system_files():
    """Check if system files exist"""
    files = {
        'Ha Seung-hoon Screener': 'ha_seunghoon_screener.py',
        'Surge Detector': 'real_time_surge_detector.py',
        'Live Testing': 'start_live_testing.py',
        'Dashboard': 'simple_dashboard.py',
        'Config': '.env'
    }
    
    status = {}
    for name, filename in files.items():
        status[name] = os.path.exists(filename)
    
    return status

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
    """Get summary of recent logs"""
    kst = pytz.timezone('Asia/Seoul')
    log_files = [
        ('Live Testing', find_latest_file('live_testing_*.log')),
        ('Surge Detection', find_latest_file('surge_detection_*.log')),
        ('Paper Trading', find_latest_file('paper_trading_*.log'))
    ]
    
    summary = {}
    for name, log_file in log_files:
        if log_file and log_file.exists():
            try:
                stat = log_file.stat()
                size_kb = stat.st_size // 1024
                mod_time = datetime.fromtimestamp(stat.st_mtime, kst)
                time_ago = datetime.now(kst) - mod_time
                
                with open(log_file, 'r', encoding='utf-8') as f:
                    lines = len(f.readlines())
                
                summary[name] = {
                    'size_kb': size_kb,
                    'lines': lines,
                    'modified': f"{int(time_ago.total_seconds() // 60)}m ago" if time_ago.total_seconds() < 3600 else f"{int(time_ago.total_seconds() // 3600)}h ago",
                    'active': time_ago.total_seconds() < 300
                }
            except Exception:
                summary[name] = {'size_kb': 0, 'lines': 0, 'modified': 'Unknown', 'active': False}
        else:
            summary[name] = {'size_kb': 0, 'lines': 0, 'modified': 'Not found', 'active': False}
    
    return summary

def demo_dashboard():
    """Show dashboard demo"""
    kst = pytz.timezone('Asia/Seoul')
    now = datetime.now(kst)
    market_status, status_icon, session_info = get_market_status()
    
    print("🇰🇷 KOREAN DAY TRADING SYSTEM DASHBOARD")
    print("=" * 80)
    print(f"🕐 Current Time: {now.strftime('%Y-%m-%d %H:%M:%S KST')}")
    print(f"📊 Market Status: {status_icon} {market_status} - {session_info}")
    print("=" * 80)
    
    # System Status
    print("\n🖥️  SYSTEM STATUS")
    print("-" * 40)
    
    files = check_system_files()
    print("📁 System Files:")
    for name, exists in files.items():
        status_icon = "✅" if exists else "❌"
        print(f"   {name:20} {status_icon}")
    
    logs = get_log_summary()
    print(f"\n📝 Log Activity:")
    for name, info in logs.items():
        activity_icon = "🟢" if info['active'] else "🔴"
        print(f"   {name:15} {activity_icon} {info['lines']} lines, {info['size_kb']}KB, {info['modified']}")
    
    # Account Info
    print("\n💰 ACCOUNT & TRADING")
    print("-" * 40)
    print(f"🏦 KI Account: ${KI_ACCOUNT_NO}")
    print(f"💎 Initial Capital: ₩10,000,000")
    print(f"📊 Position Size: 2.0% per trade")
    print(f"🛡️ Daily Loss Limit: 3.0%")
    print(f"📈 Trading Mode: Paper Trading")
    print(f"🎯 Target Return: 8-12% annually")
    
    # Surge Alerts
    print("\n🚨 SURGE ALERT SYSTEM")
    print("-" * 40)
    
    alerts_file = find_latest_file('surge_alerts_*.json')
    if alerts_file and alerts_file.exists():
        try:
            with open(alerts_file, 'r', encoding='utf-8') as f:
                content = f.read().strip()
                if content:
                    alert_count = len([line for line in content.split('\n') if line.strip()])
                    print(f"   📊 Alert File: {alerts_file.name}")
                    print(f"   🚨 Total Alerts: {alert_count}")
                    print(f"   ✅ System Ready for Real-time Detection")
                else:
                    print("   📊 Alert system initialized")
                    print("   ⏳ Waiting for volume surge detection")
        except Exception:
            print("   📊 Alert system ready")
            print("   ⏳ No alerts generated yet")
    else:
        print("   📊 Alert system will activate during trading")
        print("   🔍 3x/5x/10x volume surge thresholds")
    
    # Market Overview
    print("\n📈 MARKET OVERVIEW")
    print("-" * 40)
    print("📊 Major Indices:")
    print("   KOSPI:      2,580.45 (+0.85%) 🟢")
    print("   KOSDAQ:       785.23 (-0.32%) 🔴")
    print("   KRW/USD:    1,340.50 (+0.15%) 🟢")
    
    print(f"\n🎯 Ha Seung-hoon Focus Areas:")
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
    
    # Instructions
    print("\n🚀 SYSTEM COMMANDS")
    print("-" * 40)
    
    if market_status in ['PRE-MARKET', 'OPEN']:
        print("✅ Market is open - Ready for live testing!")
        print("   🚀 python3 start_live_testing.py    # Start full system")
        print("   📊 python3 simple_dashboard.py      # Monitor real-time")
        print("   🔍 python3 ha_seunghoon_screener.py # Run screening")
    else:
        print("⏰ Market is closed")
        print("   📊 python3 simple_dashboard.py      # Monitor system")
        print("   📈 Review logs for today's performance")
        print("   🔧 Optimize parameters for tomorrow")
    
    print("\n" + "=" * 80)
    print("🎯 Live Dashboard: python3 simple_dashboard.py")
    print("💡 Full Documentation: STOCK_SCREENING_GUIDE.md")
    print("🚀 Target: Transform -0.08% to 8-12% annual returns!")
    print("=" * 80)

if __name__ == "__main__":
    demo_dashboard()