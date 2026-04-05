#!/usr/bin/env python3
"""
Practical Korean Trading System
Replaces the overly strict professional system with one that actually trades
"""

import sys
import os
from datetime import datetime
import json
import time

# Add the current directory to Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from active_trading_system import ActiveKoreanTradingSystem

def run_continuous_trading():
    """Run continuous trading with periodic checks"""
    print("🚀 Starting Practical Korean Trading System")
    print("=" * 60)
    print(f"📅 Started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("🎯 Mode: Continuous trading with practical criteria")
    print()
    
    system = ActiveKoreanTradingSystem()
    session_count = 0
    total_trades = 0
    
    try:
        while True:
            session_count += 1
            print(f"\n🔄 Trading Session #{session_count}")
            print("-" * 40)
            
            # Run trading session
            session_report = system.run_trading_session()
            
            # Update counters
            session_trades = session_report['buy_trades_executed'] + session_report['sell_trades_executed']
            total_trades += session_trades
            
            # Quick summary
            print(f"📊 Session Summary:")
            print(f"   • Trades executed: {session_trades}")
            print(f"   • Active positions: {session_report['active_positions']}")
            print(f"   • Portfolio value: ₩{session_report['portfolio_value']:,.0f}")
            if session_report['daily_pnl'] != 0:
                print(f"   • Daily P&L: ₩{session_report['daily_pnl']:+,.0f}")
            
            print(f"\n📈 Cumulative Stats:")
            print(f"   • Total sessions: {session_count}")
            print(f"   • Total trades: {total_trades}")
            
            # Save cumulative report
            cumulative_report = {
                'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                'session_count': session_count,
                'total_trades': total_trades,
                'current_positions': len(session_report['positions']),
                'portfolio_value': session_report['portfolio_value'],
                'last_session': session_report
            }
            
            with open('practical_trading_status.json', 'w', encoding='utf-8') as f:
                json.dump(cumulative_report, f, indent=2, ensure_ascii=False, default=str)
            
            # Wait before next session (simulate real trading intervals)
            print(f"\n⏳ Waiting 30 seconds before next session...")
            time.sleep(30)
            
    except KeyboardInterrupt:
        print(f"\n\n🛑 Trading stopped by user")
        print(f"📊 Final Stats:")
        print(f"   • Sessions completed: {session_count}")
        print(f"   • Total trades executed: {total_trades}")
        print(f"   • Active positions: {len(system.positions)}")
        print(f"   • Final portfolio value: ₩{system.portfolio_value:,.0f}")
        
    except Exception as e:
        print(f"\n❌ Error in trading system: {e}")
        import traceback
        traceback.print_exc()

def run_single_session():
    """Run a single trading session"""
    print("🚀 Running Single Trading Session")
    print("=" * 60)
    
    system = ActiveKoreanTradingSystem()
    session_report = system.run_trading_session()
    system.display_session_summary(session_report)
    
    return session_report

def main():
    """Main function with options"""
    if len(sys.argv) > 1 and sys.argv[1] == '--continuous':
        run_continuous_trading()
    else:
        run_single_session()

if __name__ == "__main__":
    main()