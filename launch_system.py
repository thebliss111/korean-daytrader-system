#!/usr/bin/env python3
"""
Launch Complete Korean Day Trading System with Dashboard
"""

import subprocess
import time
import sys
import os

def main():
    print("🚀 LAUNCHING KOREAN DAY TRADING SYSTEM")
    print("=" * 80)
    
    # First, kill any existing processes
    print("🧹 Cleaning up any existing processes...")
    subprocess.run(['pkill', '-f', 'start_live_testing.py'], stderr=subprocess.DEVNULL)
    subprocess.run(['pkill', '-f', 'real_time_surge_detector.py'], stderr=subprocess.DEVNULL)
    subprocess.run(['pkill', '-f', 'simple_dashboard.py'], stderr=subprocess.DEVNULL)
    subprocess.run(['pkill', '-f', 'fixed_dashboard.py'], stderr=subprocess.DEVNULL)
    time.sleep(2)
    
    # Start the trading system
    print("\n🔥 Starting Live Trading System...")
    trading_process = subprocess.Popen([
        'python3', 'start_live_testing.py'
    ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    
    print("✅ Trading system started (PID: {})".format(trading_process.pid))
    time.sleep(3)
    
    # Show initial dashboard snapshot
    print("\n📊 Current System Status:")
    print("-" * 80)
    subprocess.run(['python3', 'dashboard_snapshot.py'])
    
    print("\n" + "=" * 80)
    print("🎯 SYSTEM IS NOW RUNNING!")
    print("=" * 80)
    print("\n📊 TO VIEW LIVE DASHBOARD:")
    print("   Option 1: Open a new terminal and run:")
    print("   👉 cd {}".format(os.getcwd()))
    print("   👉 python3 fixed_dashboard.py")
    print("\n   Option 2: Check status anytime with:")
    print("   👉 python3 dashboard_snapshot.py")
    print("\n🛑 TO STOP SYSTEM:")
    print("   👉 Press Ctrl+C")
    print("\n💡 WHAT'S HAPPENING:")
    print("   • Monitoring all Korean stocks for volume surges")
    print("   • Looking for 3x/5x/10x volume spikes")
    print("   • Opening session strategy: Gap plays & breakouts")
    print("   • Logs: live_testing_*.log and surge_detection_*.log")
    print("\n🎯 Target: Transform -0.08% → 8-12% annual returns!")
    print("=" * 80)

if __name__ == "__main__":
    main()