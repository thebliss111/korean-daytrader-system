#!/usr/bin/env python3
"""
Launch Korean Trading Dashboard
Simple web-based monitoring interface
"""

import subprocess
import sys
import os
from pathlib import Path

def install_requirements():
    """Install required packages"""
    packages = [
        'streamlit',
        'plotly',
        'pandas'
    ]
    
    for package in packages:
        try:
            __import__(package)
            print(f"✅ {package} already installed")
        except ImportError:
            print(f"📦 Installing {package}...")
            subprocess.check_call([sys.executable, '-m', 'pip', 'install', package])

def launch_dashboard():
    """Launch the Streamlit dashboard"""
    print("🚀 LAUNCHING KOREAN TRADING DASHBOARD")
    print("=" * 50)
    print("📊 Features:")
    print("   - Real-time portfolio monitoring")
    print("   - Watchlist and screening results")
    print("   - Performance analytics")
    print("   - Trade history")
    print("   - System status")
    print("=" * 50)
    
    # Install requirements
    install_requirements()
    
    # Launch Streamlit
    dashboard_file = Path(__file__).parent / "trading_dashboard.py"
    
    print(f"🌐 Starting dashboard at: http://localhost:8501")
    print("💡 Press Ctrl+C to stop the dashboard")
    
    try:
        subprocess.run([
            sys.executable, '-m', 'streamlit', 'run', 
            str(dashboard_file),
            '--server.port=8501',
            '--server.headless=true',
            '--browser.gatherUsageStats=false'
        ])
    except KeyboardInterrupt:
        print("\n🛑 Dashboard stopped")

if __name__ == "__main__":
    launch_dashboard()