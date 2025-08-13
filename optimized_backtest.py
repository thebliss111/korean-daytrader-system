#!/usr/bin/env python3
"""
Optimized Backtest with 2024-Calibrated Parameters
Adjusted Ha Seung-hoon strategy for modern Korean market conditions
"""

import asyncio
import sys
from datetime import datetime, date
from pathlib import Path

# Add src to path for imports
sys.path.append(str(Path(__file__).parent / "src"))

from src.backtest.backtest_engine import BacktestEngine
from src.backtest.historical_data import HistoricalDataManager

class OptimizedBacktestEngine(BacktestEngine):
    """Backtest engine with optimized Ha Seung-hoon parameters"""
    
    def _generate_morning_signal(self, symbol: str, candle, stock_data: dict):
        """Generate morning breakout signal with relaxed parameters"""
        # Reduced volume surge threshold for modern markets
        volume_surge = (stock_data["volume_1min"] / stock_data["volume_5min_avg"]) * 100
        
        # Reduced price breakout threshold
        price_breakout = candle.price_change_pct > 0.8  # Reduced from 1.5%
        
        # More permissive conditions
        if volume_surge > 150 and price_breakout:  # Reduced from 300%
            return self._create_morning_signal(symbol, candle, stock_data, volume_surge)
        
        return None
    
    def _generate_midday_signal(self, symbol: str, candle, stock_data: dict):
        """Generate midday scalping signal with relaxed parameters"""
        # Increased RSI threshold for trending markets
        rsi = stock_data["rsi_5min"]
        near_support = candle.close <= stock_data["support_1h"] * 1.01  # More permissive
        
        if rsi < 45 and near_support:  # Increased from RSI < 35
            return self._create_midday_signal(symbol, candle, stock_data)
        
        return None
    
    def _generate_closing_signal(self, symbol: str, candle, stock_data: dict):
        """Generate closing momentum signal with relaxed parameters"""
        # Reduced momentum threshold
        momentum = stock_data["price_change_1h_pct"]
        
        if momentum > 1.0:  # Reduced from 2.0%
            return self._create_closing_signal(symbol, candle, stock_data, momentum)
        
        return None
    
    def _create_morning_signal(self, symbol: str, candle, stock_data: dict, volume_surge: float):
        """Create morning signal with optimized parameters"""
        from src.strategies.ha_seunghoon_intraday import IntradaySignal, TradingSession
        
        return IntradaySignal(
            stock_code=symbol.replace(".KS", ""),
            stock_name=stock_data["name"],
            signal_type="morning_breakout_optimized",
            direction="long",
            strength=min(1.0, volume_surge / 300),  # Adjusted scaling
            confidence=0.75,  # Slightly lower confidence
            entry_price=candle.close,
            stop_loss=candle.close * 0.985,  # Tighter stop loss
            profit_target=candle.close * 1.015,  # More conservative target
            position_size_pct=2.5,  # Smaller position size
            volume_surge_pct=volume_surge,
            price_breakout_pct=candle.price_change_pct,
            pattern_confirmation=True,
            signal_time=candle.datetime,
            session=TradingSession.OPENING,
            regime=self.strategy.current_regime,
            risk_reward_ratio=2.0,
            max_holding_minutes=90  # Shorter holding time
        )
    
    def _create_midday_signal(self, symbol: str, candle, stock_data: dict):
        """Create midday signal with optimized parameters"""
        from src.strategies.ha_seunghoon_intraday import IntradaySignal, TradingSession
        
        return IntradaySignal(
            stock_code=symbol.replace(".KS", ""),
            stock_name=stock_data["name"],
            signal_type="midday_bounce_optimized",
            direction="long",
            strength=0.6,
            confidence=0.65,
            entry_price=candle.close,
            stop_loss=candle.close * 0.99,  # Tighter stop
            profit_target=candle.close * 1.01,  # Conservative target
            position_size_pct=2.0,  # Smaller size
            volume_surge_pct=150,
            price_breakout_pct=0,
            pattern_confirmation=True,
            signal_time=candle.datetime,
            session=TradingSession.MIDDAY,
            regime=self.strategy.current_regime,
            risk_reward_ratio=1.0,
            max_holding_minutes=45
        )
    
    def _create_closing_signal(self, symbol: str, candle, stock_data: dict, momentum: float):
        """Create closing signal with optimized parameters"""
        from src.strategies.ha_seunghoon_intraday import IntradaySignal, TradingSession
        
        return IntradaySignal(
            stock_code=symbol.replace(".KS", ""),
            stock_name=stock_data["name"],
            signal_type="closing_momentum_optimized",
            direction="long",
            strength=min(1.0, momentum / 2.0),
            confidence=0.70,
            entry_price=candle.close,
            stop_loss=candle.close * 0.99,
            profit_target=candle.close * 1.008,  # Very conservative
            position_size_pct=1.5,  # Smallest position
            volume_surge_pct=200,
            price_breakout_pct=momentum,
            pattern_confirmation=True,
            signal_time=candle.datetime,
            session=TradingSession.CLOSING,
            regime=self.strategy.current_regime,
            risk_reward_ratio=0.8,
            max_holding_minutes=20
        )

async def run_optimized_backtest():
    """Run backtest with optimized parameters"""
    print("🚀 OPTIMIZED Ha Seung-hoon Strategy Backtest")
    print("   2024-Calibrated Parameters for Korean Markets")
    print("="*60)
    
    print("🔧 OPTIMIZED PARAMETERS:")
    print("   Morning: Volume >150% (vs 300%), Price >0.8% (vs 1.5%)")  
    print("   Midday: RSI <45 (vs 35), More flexible support levels")
    print("   Closing: Momentum >1.0% (vs 2.0%)")
    print("   Risk: Tighter stops, smaller positions, shorter holds")
    print("")
    
    # Initialize optimized engine
    data_manager = HistoricalDataManager()
    backtest_engine = OptimizedBacktestEngine()
    
    await data_manager.initialize()
    await backtest_engine.initialize()
    
    # Run 6-month backtest
    print("🔄 Running optimized backtest...")
    results = await backtest_engine.run_backtest(
        start_date=date(2024, 1, 1),
        end_date=date(2024, 6, 30),
        symbols=["005930.KS", "000660.KS", "035420.KS"],  # Top 3 stocks
        initial_capital=10_000_000
    )
    
    # Display results
    print("\n" + "="*80)
    print("📊 OPTIMIZED BACKTEST RESULTS")
    print("="*80)
    
    if "error" not in results:
        summary = results.get("summary", {})
        metrics = results.get("metrics", {})
        session_analysis = results.get("session_analysis", {})
        
        print(f"📈 PERFORMANCE SUMMARY:")
        print(f"Initial Capital:     {summary.get('initial_capital', 0):>15,} KRW")
        print(f"Final Capital:       {summary.get('final_capital', 0):>15,} KRW")
        print(f"Total Return:        {summary.get('total_return', 0):>15.2f}%")
        print(f"Total Trades:        {summary.get('total_trades', 0):>15}")
        print(f"Win Rate:            {summary.get('win_rate', 0):>15.1f}%")
        
        if summary.get('total_trades', 0) > 0:
            print(f"\n💰 TRADE ANALYSIS:")
            print(f"Profit Factor:       {summary.get('profit_factor', 0):>15.2f}")
            print(f"Average Win:         {metrics.get('avg_win', 0):>15,.0f} KRW")
            print(f"Average Loss:        {metrics.get('avg_loss', 0):>15,.0f} KRW")
            print(f"Max Drawdown:        {summary.get('max_drawdown', 0):>15.2f}%")
            
            print(f"\n🕐 SESSION PERFORMANCE:")
            for session_name, session_data in session_analysis.items():
                trades = session_data.get('trades', 0)
                pnl = session_data.get('pnl', 0)
                print(f"{session_name.capitalize():12}: {trades:3} trades, {pnl:>10,.0f} KRW")
            
            # Performance assessment
            win_rate = summary.get('win_rate', 0)
            total_return = summary.get('total_return', 0)
            
            print(f"\n🏆 ASSESSMENT:")
            if win_rate >= 60 and total_return > 2:
                print("✅ EXCELLENT: Optimized parameters show strong performance!")
            elif win_rate >= 50 and total_return > 0:
                print("👍 GOOD: Positive results with room for further optimization")
            elif total_return > 0:
                print("⚖️  MIXED: Profitable but needs refinement")
            else:
                print("📊 DATA: Provides valuable insights for parameter tuning")
        else:
            print("\n⚠️  Still no trades - market conditions very challenging")
            print("💡 Consider: More aggressive parameter relaxation or different periods")
    else:
        print(f"❌ Error: {results['error']}")
    
    await data_manager.close()
    await backtest_engine.close()
    print(f"\n✅ Optimized backtest completed!")

if __name__ == "__main__":
    asyncio.run(run_optimized_backtest())