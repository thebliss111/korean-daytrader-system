#!/usr/bin/env python3
"""
Start Synchronized Korean Day Trading System
Ensures all components use the same optimized mid-cap universe
"""

import subprocess
import time
import os
import signal
import sys
from datetime import datetime

def kill_existing_processes():
    """Kill any existing trading processes"""
    print("🔍 Checking for existing processes...")
    
    try:
        # Find and kill existing processes
        result = subprocess.run(['ps', 'aux'], capture_output=True, text=True)
        for line in result.stdout.splitlines():
            if any(proc in line for proc in ['active_paper_trading.py', 'real_time_surge_detector.py', 'enhanced_web_dashboard.py']):
                if 'grep' not in line:
                    pid = int(line.split()[1])
                    print(f"   Stopping process {pid}...")
                    try:
                        os.kill(pid, signal.SIGTERM)
                    except:
                        pass
    except Exception as e:
        print(f"   Error checking processes: {e}")
    
    time.sleep(2)  # Wait for processes to stop

def start_surge_detector():
    """Start the real-time surge detector with updated universe"""
    print("🚀 Starting Real-Time Surge Detector (Mid-Cap Universe)...")
    return subprocess.Popen(['python3', 'real_time_surge_detector.py'])

def start_paper_trading():
    """Start the paper trading engine"""
    print("📊 Starting Paper Trading Engine (Mid-Cap Universe)...")
    return subprocess.Popen(['python3', 'active_paper_trading.py'])

def start_dashboard():
    """Start the web dashboard"""
    print("🌐 Starting Web Dashboard...")
    return subprocess.Popen(['python3', 'enhanced_web_dashboard.py'])

def main():
    """Main launch sequence"""
    print("=" * 70)
    print("🇰🇷 KOREAN DAY TRADING SYSTEM - SYNCHRONIZED START")
    print("=" * 70)
    print(f"Launch Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S KST')}")
    print("Universe: Optimized Mid-Cap Day Trading Stocks")
    print("=" * 70)
    
    # Kill existing processes
    kill_existing_processes()
    
    # Start all components
    processes = []
    
    try:
        # Start surge detector first
        surge_proc = start_surge_detector()
        processes.append(surge_proc)
        time.sleep(3)
        
        # Start paper trading
        paper_proc = start_paper_trading()
        processes.append(paper_proc)
        time.sleep(3)
        
        # Start dashboard
        dash_proc = start_dashboard()
        processes.append(dash_proc)
        time.sleep(3)
        
        print("\n✅ ALL SYSTEMS LAUNCHED SUCCESSFULLY!")
        print("=" * 70)
        print("📊 MONITORING STOCKS:")
        print("   Very High Volatility: 위메이드, 파마리서치, 에코프로비엠")
        print("   High Volatility: 엔씨소프트, 루닛, 하이브")
        print("   23 total mid-cap stocks with 3-15% daily volatility")
        print("=" * 70)
        print("📊 Dashboard: http://localhost:8888")
        print("🛑 Press Ctrl+C to stop all systems")
        print("=" * 70)
        
        # Keep running until interrupted
        while True:
            time.sleep(1)
            
    except KeyboardInterrupt:
        print("\n\n🛑 Shutting down all systems...")
        for proc in processes:
            proc.terminate()
        time.sleep(2)
        print("✅ All systems stopped")
        
    except Exception as e:
        print(f"\n❌ Error: {e}")
        for proc in processes:
            proc.terminate()
        sys.exit(1)

if __name__ == "__main__":
    main()