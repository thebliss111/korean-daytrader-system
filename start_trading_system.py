#!/usr/bin/env python3
"""
Start Korean Day Trading System - Complete Setup
Ensures all components are running with correct configuration
"""

import subprocess
import time
import os
import psutil
from datetime import datetime
import pytz

def kill_existing_processes():
    """Kill any existing trading system processes"""
    processes_to_kill = [
        "real_time_surge_detector.py",
        "integrated_live_trading.py", 
        "enhanced_web_dashboard.py"
    ]
    
    killed = False
    for proc in psutil.process_iter(['pid', 'name', 'cmdline']):
        try:
            cmdline = proc.info.get('cmdline', [])
            if cmdline and any(p in ' '.join(cmdline) for p in processes_to_kill):
                print(f"🛑 Killing existing process: {proc.info['name']} (PID: {proc.info['pid']})")
                proc.kill()
                killed = True
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            pass
    
    if killed:
        time.sleep(2)  # Wait for processes to die

def check_market_hours():
    """Check if Korean market is open"""
    kst = pytz.timezone('Asia/Seoul')
    current_time = datetime.now(kst)
    
    # Market hours: 09:00 - 15:30 KST, Monday-Friday
    if current_time.weekday() > 4:  # Weekend
        return False, "Weekend - Market Closed"
    
    market_open = current_time.replace(hour=9, minute=0, second=0)
    market_close = current_time.replace(hour=15, minute=30, second=0)
    
    if current_time < market_open:
        return False, f"Pre-market - Opens at 09:00 KST (in {(market_open - current_time).seconds // 60} minutes)"
    elif current_time > market_close:
        return False, "After-hours - Market Closed"
    else:
        return True, f"Market OPEN until 15:30 KST ({(market_close - current_time).seconds // 60} minutes remaining)"

def start_component(script_name, description):
    """Start a component in background"""
    print(f"\n🚀 Starting {description}...")
    process = subprocess.Popen(
        ['python3', script_name],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL
    )
    time.sleep(3)  # Give it time to start
    
    # Check if still running
    if process.poll() is None:
        print(f"✅ {description} started (PID: {process.pid})")
        return process
    else:
        print(f"❌ Failed to start {description}")
        return None

def main():
    print("=" * 70)
    print("🇰🇷 KOREAN DAY TRADING SYSTEM STARTUP")
    print("=" * 70)
    print(f"⏰ Current Time: {datetime.now(pytz.timezone('Asia/Seoul')).strftime('%Y-%m-%d %H:%M:%S KST')}")
    
    # Check market hours
    is_open, status = check_market_hours()
    print(f"📊 Market Status: {status}")
    
    if not is_open:
        print("\n⚠️ WARNING: Market is closed!")
        response = input("Start system anyway? (y/n): ")
        if response.lower() != 'y':
            print("Exiting...")
            return
    
    # Kill existing processes
    print("\n🧹 Cleaning up existing processes...")
    kill_existing_processes()
    
    # Start components in order
    processes = []
    
    # 1. Web Dashboard
    dashboard = start_component(
        'enhanced_web_dashboard.py',
        'Web Dashboard (http://localhost:8888)'
    )
    if dashboard:
        processes.append(dashboard)
    
    # 2. Surge Detector
    detector = start_component(
        'real_time_surge_detector.py',
        'Real-Time Surge Detector'
    )
    if detector:
        processes.append(detector)
    
    # 3. Integrated Trading System
    trader = start_component(
        'integrated_live_trading.py',
        'Integrated Live Trading System'
    )
    if trader:
        processes.append(trader)
    
    # Summary
    print("\n" + "=" * 70)
    print("📊 SYSTEM STATUS SUMMARY")
    print("=" * 70)
    
    if len(processes) == 3:
        print("✅ All components started successfully!")
        print("\n🎯 TRADING CONFIGURATION:")
        print("   • Account: ${KI_ACCOUNT_NO} (Paper)")
        print("   • Capital: ₩1,000,000 (10% allocation)")
        print("   • Universe: 19 optimized mid-cap stocks")
        print("   • Stop Loss: -1.5%")
        print("   • Take Profit: +2.0%")
        print("   • No trades after: 14:30 KST")
        print("\n📊 MONITOR YOUR TRADES:")
        print("   • Dashboard: http://localhost:8888")
        print("   • Surge Alerts: surge_alerts_*.json")
        print("   • Trading Log: integrated_live_trading_*.log")
        
        if is_open:
            print("\n🟢 SYSTEM READY FOR LIVE TRADING!")
        else:
            print("\n🟡 SYSTEM READY (Market currently closed)")
    else:
        print(f"⚠️ Only {len(processes)} of 3 components started")
        print("Check logs for errors")
    
    print("\n💡 TIP: Keep this terminal open. Press Ctrl+C to stop all components.")
    print("=" * 70)
    
    # Keep running and monitor
    try:
        while True:
            time.sleep(60)  # Check every minute
            # Could add health checks here
    except KeyboardInterrupt:
        print("\n\n🛑 Shutting down trading system...")
        for proc in processes:
            try:
                proc.terminate()
            except:
                pass
        print("✅ System stopped")

if __name__ == "__main__":
    main()