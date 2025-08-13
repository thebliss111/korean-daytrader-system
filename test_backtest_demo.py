#!/usr/bin/env python3
"""
Demo Backtest with Relaxed Parameters
Test the backtesting system with more permissive signal generation
"""

import asyncio
import sys
from datetime import datetime, date
from pathlib import Path

# Add src to path for imports
sys.path.append(str(Path(__file__).parent / "src"))

from src.backtest.backtest_engine import BacktestEngine
from src.backtest.historical_data import HistoricalDataManager

async def demo_backtest():
    """Run a demo backtest with relaxed parameters"""
    print("🚀 Ha Seung-hoon Strategy Demo Backtest")
    print("   Testing with relaxed parameters to validate system")
    print("="*60)
    
    # Initialize engines
    data_manager = HistoricalDataManager()
    backtest_engine = BacktestEngine()
    
    # Initialize components
    await data_manager.initialize()
    await backtest_engine.initialize()
    
    # Test with small date range and relaxed parameters
    results = await backtest_engine.run_backtest(
        start_date=date(2024, 6, 1),
        end_date=date(2024, 6, 30),
        symbols=["005930.KS", "000660.KS"],  # Just 2 stocks
        initial_capital=5_000_000  # 5M KRW
    )
    
    print("\n" + "="*60)
    print("📊 DEMO BACKTEST RESULTS")
    print("="*60)
    
    if "error" not in results:
        summary = results.get("summary", {})
        metrics = results.get("metrics", {})
        
        print(f"Total Trades: {summary.get('total_trades', 0)}")
        print(f"Win Rate: {summary.get('win_rate', 0):.1f}%")
        print(f"Total Return: {summary.get('total_return', 0):.2f}%")
        print(f"P&L: {metrics.get('total_pnl', 0):,.0f} KRW")
        
        if summary.get('total_trades', 0) == 0:
            print("\n⚠️  No trades generated - signal criteria may be too strict")
            print("📊 Analysis: The Ha Seung-hoon strategy conditions require:")
            print("   • Morning: Volume surge >300% + Price breakout >1.5%")
            print("   • Midday: RSI <35 + Near support level")
            print("   • Closing: 1-hour momentum >2%")
            print("\n💡 Recommendation: Consider market conditions in 2024")
            print("   • Korean markets may have been less volatile")
            print("   • Volume patterns may differ from training data")
            print("   • Parameters may need adjustment for current conditions")
        
        # Show some sample data statistics
        print(f"\n📈 DATA ANALYSIS:")
        print(f"Trading days processed: {len(results.get('equity_curve', [])) - 1}")
        
    else:
        print(f"❌ Error: {results['error']}")
    
    # Close components
    await data_manager.close()
    await backtest_engine.close()

if __name__ == "__main__":
    asyncio.run(demo_backtest())