#!/usr/bin/env python3
"""
Launch Active Korean Trading System
Simple launcher for the active trading system that actually generates trades
"""

import sys
import os
from datetime import datetime
import json

# Add the current directory to Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from active_trading_system import ActiveKoreanTradingSystem

def main():
    """Launch the active trading system"""
    print("🚀 Launching Active Korean Trading System")
    print("=" * 60)
    print(f"📅 Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("🎯 Objective: Generate actual trading signals and execute trades")
    print()
    
    try:
        # Initialize the system
        system = ActiveKoreanTradingSystem()
        
        # Run trading session
        print("▶️  Starting trading session...")
        session_report = system.run_trading_session()
        
        # Display results
        system.display_session_summary(session_report)
        
        # Additional summary
        print(f"\n📋 QUICK SUMMARY")
        print("-" * 50)
        if session_report['buy_trades_executed'] > 0:
            print(f"✅ SUCCESS: {session_report['buy_trades_executed']} trades executed")
            print(f"💼 Active positions: {session_report['active_positions']}")
            print(f"💰 Capital deployed: ₩{sum([trade['value'] for trade in session_report['buy_trades']]):,.0f}")
        else:
            print("⚠️  No trades executed this session")
            print(f"🔍 Candidates found: {session_report['buy_candidates_found']}")
        
        print(f"\n📁 Detailed report saved to session file")
        print("🔄 Run again to check for sell signals and new opportunities")
        
        return session_report
        
    except Exception as e:
        print(f"❌ Error running trading system: {e}")
        import traceback
        traceback.print_exc()
        return None

if __name__ == "__main__":
    main()