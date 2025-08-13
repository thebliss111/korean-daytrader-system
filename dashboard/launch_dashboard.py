#!/usr/bin/env python3
"""
Korean Day Trading Dashboard Launcher
Professional launcher with system checks and configuration
"""

import subprocess
import sys
import os
from pathlib import Path
import pkg_resources
import webbrowser
import time

def check_python_version():
    """Check if Python version is compatible"""
    if sys.version_info < (3, 8):
        print("❌ Error: Python 3.8 or higher is required")
        print(f"Current version: {sys.version}")
        return False
    print(f"✅ Python version: {sys.version.split()[0]}")
    return True

def check_dependencies():
    """Check if required packages are installed"""
    required_packages = [
        'streamlit>=1.28.0',
        'plotly>=5.15.0',
        'pandas>=2.0.0',
        'numpy>=1.24.0'
    ]
    
    missing_packages = []
    
    for package in required_packages:
        package_name = package.split('>=')[0]
        try:
            pkg_resources.get_distribution(package_name)
            print(f"✅ {package_name} is installed")
        except pkg_resources.DistributionNotFound:
            missing_packages.append(package)
            print(f"❌ {package_name} is missing")
    
    return missing_packages

def install_dependencies(missing_packages):
    """Install missing dependencies"""
    if not missing_packages:
        return True
    
    print(f"\n📦 Installing {len(missing_packages)} missing packages...")
    
    try:
        # Install from requirements.txt
        requirements_path = Path(__file__).parent / "requirements.txt"
        subprocess.check_call([
            sys.executable, "-m", "pip", "install", "-r", str(requirements_path)
        ])
        print("✅ All dependencies installed successfully")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ Error installing dependencies: {e}")
        return False

def launch_dashboard():
    """Launch the Streamlit dashboard"""
    dashboard_path = Path(__file__).parent / "trading_dashboard.py"
    
    if not dashboard_path.exists():
        print(f"❌ Error: Dashboard file not found at {dashboard_path}")
        return False
    
    print("\n🚀 Launching Korean Day Trading Dashboard...")
    print("📊 Dashboard will open in your default web browser")
    print("🔄 Use Ctrl+C to stop the dashboard")
    
    try:
        # Launch Streamlit
        subprocess.run([
            sys.executable, "-m", "streamlit", "run", 
            str(dashboard_path),
            "--server.port", "8501",
            "--server.address", "localhost",
            "--browser.gatherUsageStats", "false"
        ])
    except KeyboardInterrupt:
        print("\n👋 Dashboard stopped by user")
    except Exception as e:
        print(f"❌ Error launching dashboard: {e}")
        return False
    
    return True

def print_banner():
    """Print welcome banner"""
    banner = """
╔══════════════════════════════════════════════════════════════╗
║                                                              ║
║        🇰🇷 KOREAN DAY TRADING SYSTEM DASHBOARD 🇰🇷           ║
║                                                              ║
║  📈 Professional Trading Dashboard                           ║
║  💼 Real-time Portfolio Monitoring                           ║
║  📊 Live Performance Metrics                                 ║
║  👀 Korean Market Watchlist                                  ║
║  ⚡ System Health Monitoring                                 ║
║                                                              ║
║  Phase 1 Performance: 58.4% Win Rate | 12.35% Annual Return ║
║                                                              ║
╚══════════════════════════════════════════════════════════════╝
    """
    print(banner)

def print_system_info():
    """Print system information"""
    print("\n📋 SYSTEM INFORMATION")
    print("=" * 50)
    print(f"🐍 Python: {sys.version.split()[0]}")
    print(f"📁 Working Directory: {os.getcwd()}")
    print(f"🖥️  Platform: {sys.platform}")
    print(f"📊 Dashboard Port: 8501")
    print(f"🌐 Dashboard URL: http://localhost:8501")

def main():
    """Main launcher function"""
    print_banner()
    print_system_info()
    
    print("\n🔍 SYSTEM CHECKS")
    print("=" * 50)
    
    # Check Python version
    if not check_python_version():
        sys.exit(1)
    
    # Check dependencies
    missing_packages = check_dependencies()
    
    # Install missing dependencies if needed
    if missing_packages:
        install_choice = input(f"\n❓ Install {len(missing_packages)} missing packages? (y/n): ").lower()
        if install_choice in ['y', 'yes']:
            if not install_dependencies(missing_packages):
                sys.exit(1)
        else:
            print("❌ Cannot launch dashboard without required dependencies")
            sys.exit(1)
    
    print("\n✅ All system checks passed!")
    
    # Launch dashboard
    input("\n🚀 Press Enter to launch the dashboard...")
    launch_dashboard()

if __name__ == "__main__":
    main()