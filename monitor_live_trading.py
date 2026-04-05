#!/usr/bin/env python3
"""
Live Trading Monitor - Real-time dashboard for monitoring trading activity
"""

import os
import json
import time
from datetime import datetime, timezone, timedelta
from pathlib import Path
import subprocess

def get_korean_time():
    """Get current Korean time"""
    KST = timezone(timedelta(hours=9))
    return datetime.now(KST)

def check_market_status():
    """Check if Korean market is open"""
    now = get_korean_time()
    weekday = now.weekday()
    hour = now.hour
    minute = now.minute
    
    # Market closed on weekends
    if weekday >= 5:
        return False, f"CLOSED (Weekend - {['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday'][weekday]})"
    
    # Market hours: 09:00 - 15:30
    if hour < 9:
        hours_until = 9 - hour - (1 if minute > 0 else 0)
        return False, f"CLOSED (Opens in {hours_until}h {60-minute if minute > 0 else 0}m)"
    elif hour >= 16 or (hour == 15 and minute > 30):
        return False, "CLOSED (After hours)"
    else:
        return True, "OPEN"

def check_processes():
    """Check if all trading processes are running"""
    try:
        result = subprocess.run(['ps', 'aux'], capture_output=True, text=True)
        output = result.stdout
        
        processes = {
            'Surge Detector': 'real_time_surge_detector.py' in output,
            'Paper Trading': 'active_paper_trading.py' in output,
            'Live Trading API': 'integrated_live_trading.py' in output,
            'Dashboard': 'enhanced_web_dashboard.py' in output
        }
        
        return processes
    except:
        return {}

def read_trading_state():
    """Read current trading state"""
    try:
        with open('live_trading_state.json', 'r') as f:
            return json.load(f)
    except:
        return None

def read_surge_alerts():
    """Read today's surge alerts"""
    try:
        today = datetime.now().strftime('%Y%m%d')
        alerts_file = f'surge_alerts_{today}.json'
        
        if not Path(alerts_file).exists():
            return []
        
        alerts = []
        with open(alerts_file, 'r') as f:
            for line in f:
                if line.strip():
                    try:
                        alerts.append(json.loads(line))
                    except:
                        continue
        
        return alerts[-10:]  # Last 10 alerts
    except:
        return []

def read_recent_trades():
    """Read recent trades from log"""
    try:
        today = datetime.now().strftime('%Y%m%d')
        log_file = f'integrated_live_trading_{today}.log'
        
        if not Path(log_file).exists():
            return []
        
        trades = []
        with open(log_file, 'r') as f:
            for line in f:
                if 'PAPER ORDER' in line or 'CLOSED' in line:
                    trades.append(line.strip())
        
        return trades[-10:]  # Last 10 trades
    except:
        return []

def format_currency(amount):
    """Format currency with Korean Won symbol"""
    return f"₩{amount:,.0f}"

def print_dashboard():
    """Print monitoring dashboard"""
    os.system('clear' if os.name == 'posix' else 'cls')
    
    now = get_korean_time()
    market_open, market_status = check_market_status()
    processes = check_processes()
    state = read_trading_state()
    alerts = read_surge_alerts()
    trades = read_recent_trades()
    
    print("=" * 80)
    print(f"🇰🇷 KOREAN DAY TRADING SYSTEM - LIVE MONITOR")
    print(f"📅 {now.strftime('%Y-%m-%d %H:%M:%S KST')}")
    print("=" * 80)
    
    # Market Status
    status_emoji = "🟢" if market_open else "🔴"
    print(f"\n📊 MARKET STATUS: {status_emoji} {market_status}")
    
    # System Status
    print("\n🖥️  SYSTEM STATUS:")
    all_running = True
    for name, running in processes.items():
        status = "✅ Running" if running else "❌ Stopped"
        print(f"   {name}: {status}")
        if not running:
            all_running = False
    
    # Trading State
    if state:
        print(f"\n💰 TRADING STATE:")
        print(f"   Mode: {state['mode'].upper()}")
        print(f"   Available Cash: {format_currency(state['available_cash'])}")
        print(f"   Active Positions: {state['active_positions']}")
        print(f"   Daily P&L: {format_currency(state['daily_pnl'])}")
        print(f"   Trades Today: {state['trades_today']}")
    
    # Recent Surge Alerts
    if alerts:
        print(f"\n🚨 RECENT SURGE ALERTS:")
        for alert in alerts[-5:]:
            stock_name = alert.get('stock_name', 'Unknown')
            stock_code = alert.get('stock_code', '000000')
            volume_surge = alert.get('volume_surge', 0)
            price_change = alert.get('price_change_pct', 0)
            timestamp = alert.get('timestamp', '')
            
            print(f"   {timestamp[-8:-3]} - {stock_name} ({stock_code}): "
                  f"Volume {volume_surge:.1f}x | Price {price_change:+.1f}%")
    
    # Recent Trades
    if trades:
        print(f"\n📈 RECENT TRADES:")
        for trade in trades[-5:]:
            # Extract time from log line
            time_str = trade[11:19] if len(trade) > 19 else "00:00:00"
            trade_info = trade[28:] if len(trade) > 28 else trade
            print(f"   {time_str} - {trade_info}")
    
    # Quick Stats
    print(f"\n📊 MONITORED UNIVERSE:")
    print(f"   15 Mid-Cap Stocks (5-15% daily volatility)")
    print(f"   Very High: 위메이드, 파마리서치, 에코프로비엠, YG, 디어유")
    print(f"   High: 엔씨소프트, 넷마블, 루닛, 하이브, SM, +5 more")
    
    # Instructions
    if not all_running:
        print(f"\n⚠️  WARNING: Some components are not running!")
        print(f"   Run: python3 start_synchronized_system.py")
    
    if not market_open:
        print(f"\n💡 TIP: System will automatically start trading when market opens")
    
    print("\n" + "=" * 80)
    print("Press Ctrl+C to exit | Dashboard: http://localhost:8888")

def main():
    """Main monitoring loop"""
    print("Starting Live Trading Monitor...")
    
    try:
        while True:
            print_dashboard()
            time.sleep(10)  # Refresh every 10 seconds
            
    except KeyboardInterrupt:
        print("\n\n👋 Monitor stopped")

if __name__ == "__main__":
    main()