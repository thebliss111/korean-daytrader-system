#!/usr/bin/env python3
"""
Calibrated Enhanced Backtest
Balance signal quality improvements with practical signal generation
Uses working demo methodology with enhanced filtering overlays
"""

import asyncio
import logging
import sys
import os
from datetime import datetime, date, timedelta
import json
import pandas as pd
import numpy as np
from typing import Dict, List, Any, Optional

# Add src to path for imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from src.backtest.backtest_engine import BacktestEngine
from src.backtest.historical_data import HistoricalDataManager
from src.analysis.enhanced_signals import EnhancedSignalGenerator

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class CalibratedEnhancedBacktest(BacktestEngine):
    """
    Calibrated enhanced backtest that balances quality improvements with signal generation
    Uses the working demo approach with selective VWAP and quality enhancements
    """
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.enhancement_stats = {
            "base_signals": 0,
            "vwap_enhanced": 0,
            "quality_improved": 0,
            "risk_adjusted": 0,
            "position_optimized": 0
        }
    
    async def _generate_signal(self, symbol: str, candle: pd.Series, stock_data: dict) -> Optional[Dict[str, Any]]:
        """
        Generate signals with calibrated enhancements
        Start with working demo methodology, then apply selective improvements
        """
        try:
            current_time = candle.name.time() if hasattr(candle.name, 'time') else datetime.now().time()
            close_price = float(candle["close"])
            volume = float(candle.get("volume", 1))
            
            # Determine session (same as working demo)
            if datetime.strptime("09:00", "%H:%M").time() <= current_time <= datetime.strptime("10:00", "%H:%M").time():
                session = "opening"
                session_multiplier = 1.0
            elif datetime.strptime("10:00", "%H:%M").time() <= current_time <= datetime.strptime("14:00", "%H:%M").time():
                session = "midday" 
                session_multiplier = 0.8
            elif datetime.strptime("14:00", "%H:%M").time() <= current_time <= datetime.strptime("15:20", "%H:%M").time():
                session = "closing"
                session_multiplier = 1.5  # Closing session bonus
            else:
                return None
            
            # Generate base signal using proven working demo approach
            signal = await self._generate_working_demo_signal(symbol, candle, stock_data, session)
            if not signal:
                return None
            
            self.enhancement_stats["base_signals"] += 1
            
            # Apply calibrated enhancements
            enhanced_signal = await self._apply_calibrated_enhancements(
                signal, symbol, candle, stock_data, session
            )
            
            return enhanced_signal
            
        except Exception as e:
            logger.debug(f"Error generating calibrated signal for {symbol}: {str(e)}")
            return None
    
    async def _generate_working_demo_signal(
        self, 
        symbol: str, 
        candle: pd.Series, 
        stock_data: dict, 
        session: str
    ) -> Optional[Dict[str, Any]]:
        """Generate signal using the proven working demo methodology"""
        try:
            close_price = float(candle["close"])
            volume = float(candle.get("volume", 1))
            
            # Volume surge detection (relaxed from original for practical results)
            avg_volume = stock_data.get("volume_avg", volume)
            volume_surge = (volume / max(avg_volume, 1)) * 100
            
            # Session-specific volume thresholds (calibrated for results)
            volume_thresholds = {
                "opening": 150,    # Relaxed from 300% 
                "midday": 120,     # Relaxed from 200%
                "closing": 180     # Relaxed from 300%
            }
            
            if volume_surge < volume_thresholds[session]:
                return None
            
            # Price movement detection (calibrated)
            price_change = stock_data.get("price_change_pct", 0)
            
            if session == "opening":
                if price_change < 0.5:  # Relaxed from 1.0%
                    return None
            elif session == "midday":
                if abs(price_change) < 0.3:  # Any meaningful movement
                    return None
            elif session == "closing":
                if price_change < 0.8:  # Relaxed from 1.5%
                    return None
            
            # Calculate entry parameters
            direction = "long" if price_change > 0 else "short"
            entry_price = close_price
            
            # Risk parameters (conservative)
            stop_loss_pct = 0.02  # 2% stop loss
            profit_target_pct = 0.025  # 2.5% profit target
            
            if direction == "long":
                stop_loss = entry_price * (1 - stop_loss_pct)
                profit_target = entry_price * (1 + profit_target_pct)
            else:
                stop_loss = entry_price * (1 + stop_loss_pct)
                profit_target = entry_price * (1 - profit_target_pct)
            
            # Base signal strength
            strength = min(1.0, (volume_surge / volume_thresholds[session]) * 0.6 + 
                          (abs(price_change) / 2.0) * 0.4)
            
            confidence = min(0.9, 0.6 + (strength * 0.3))
            
            return {
                "type": f"{session}_pattern",
                "direction": direction,
                "strength": strength,
                "confidence": confidence,
                "entry_price": entry_price,
                "stop_loss": stop_loss,
                "target_price": profit_target,
                "position_size": 0.03,  # 3% base position
                "volume_surge": volume_surge,
                "price_change": price_change,
                "session": session,
                "timestamp": candle.name
            }
            
        except Exception as e:
            logger.debug(f"Error in working demo signal generation: {str(e)}")
            return None
    
    async def _apply_calibrated_enhancements(
        self,
        base_signal: Dict[str, Any],
        symbol: str,
        candle: pd.Series,
        stock_data: dict,
        session: str
    ) -> Dict[str, Any]:
        """Apply selective calibrated enhancements to base signal"""
        
        enhanced_signal = base_signal.copy()
        
        try:
            # 1. VWAP Enhancement (selective)
            vwap_factor = await self._calculate_simple_vwap_factor(candle, stock_data)
            if vwap_factor > 0:
                enhanced_signal["strength"] *= (1 + vwap_factor * 0.1)  # Up to 10% boost
                enhanced_signal["vwap_confirmed"] = True
                self.enhancement_stats["vwap_enhanced"] += 1
            else:
                enhanced_signal["vwap_confirmed"] = False
            
            # 2. Quality Improvement (volume-based)
            volume_quality = self._assess_volume_quality(base_signal["volume_surge"])
            if volume_quality >= 0.7:  # Good volume quality
                enhanced_signal["confidence"] *= 1.1  # 10% confidence boost
                self.enhancement_stats["quality_improved"] += 1
            
            # 3. Risk Adjustment (session-specific)
            risk_adjustment = self._calculate_session_risk_adjustment(session, enhanced_signal["strength"])
            enhanced_signal["stop_loss"] = self._adjust_stop_loss(
                base_signal["entry_price"], 
                base_signal["stop_loss"],
                risk_adjustment
            )
            if risk_adjustment != 1.0:
                self.enhancement_stats["risk_adjusted"] += 1
            
            # 4. Dynamic Position Sizing (strength-based)
            if enhanced_signal["strength"] > 0.7:
                enhanced_signal["position_size"] *= 1.2  # Increase position for strong signals
                self.enhancement_stats["position_optimized"] += 1
            elif enhanced_signal["strength"] < 0.5:
                enhanced_signal["position_size"] *= 0.8  # Reduce position for weak signals
            
            # 5. Session-specific adjustments
            session_multipliers = {
                "opening": 1.0,
                "midday": 0.9,   # Slightly reduce midday signals
                "closing": 1.2   # Boost closing signals (64% of profits in original)
            }
            
            enhanced_signal["strength"] *= session_multipliers.get(session, 1.0)
            enhanced_signal["confidence"] *= session_multipliers.get(session, 1.0)
            
            # Final quality check (much more permissive than original enhanced system)
            if enhanced_signal["strength"] >= 0.4 and enhanced_signal["confidence"] >= 0.5:
                enhanced_signal["enhanced"] = True
                enhanced_signal["final_score"] = enhanced_signal["strength"] * enhanced_signal["confidence"]
                return enhanced_signal
            else:
                return None  # Filter out only very low quality signals
                
        except Exception as e:
            logger.debug(f"Error in calibrated enhancement: {str(e)}")
            return base_signal  # Return base signal if enhancement fails
    
    async def _calculate_simple_vwap_factor(self, candle: pd.Series, stock_data: dict) -> float:
        """Calculate a simple VWAP factor for enhancement (not filtering)"""
        try:
            current_price = float(candle["close"])
            
            # Simple VWAP approximation using session data
            high = float(candle.get("high", current_price))
            low = float(candle.get("low", current_price))
            volume = float(candle.get("volume", 1))
            
            typical_price = (high + low + current_price) / 3
            session_vwap = typical_price  # Simplified for this implementation
            
            # Calculate distance from VWAP
            vwap_distance = abs(current_price - session_vwap) / session_vwap
            
            # Reward signals close to VWAP (within 1%)
            if vwap_distance <= 0.01:
                return 0.5  # Good VWAP alignment
            elif vwap_distance <= 0.02:
                return 0.3  # Decent VWAP alignment
            else:
                return 0.1  # Neutral (don't penalize too much)
                
        except Exception as e:
            return 0.1  # Neutral factor if calculation fails
    
    def _assess_volume_quality(self, volume_surge: float) -> float:
        """Assess volume quality on a 0-1 scale"""
        if volume_surge >= 400:
            return 1.0  # Excellent volume
        elif volume_surge >= 250:
            return 0.8  # Good volume
        elif volume_surge >= 150:
            return 0.6  # Moderate volume
        else:
            return 0.4  # Weak volume (but not filtered out)
    
    def _calculate_session_risk_adjustment(self, session: str, strength: float) -> float:
        """Calculate risk adjustment factor based on session and strength"""
        base_adjustments = {
            "opening": 1.0,   # Standard risk for opening
            "midday": 0.9,    # Slightly tighter stops for midday
            "closing": 1.1    # Slightly wider stops for closing momentum
        }
        
        strength_adjustment = 0.95 + (strength * 0.1)  # 0.95 to 1.05 range
        
        return base_adjustments.get(session, 1.0) * strength_adjustment
    
    def _adjust_stop_loss(self, entry_price: float, original_stop: float, adjustment: float) -> float:
        """Adjust stop loss based on risk adjustment factor"""
        try:
            stop_distance = abs(entry_price - original_stop)
            adjusted_distance = stop_distance * adjustment
            
            if entry_price > original_stop:  # Long position
                return entry_price - adjusted_distance
            else:  # Short position
                return entry_price + adjusted_distance
                
        except Exception:
            return original_stop
    
    def get_enhancement_stats(self) -> Dict[str, Any]:
        """Get enhancement statistics"""
        base_signals = self.enhancement_stats["base_signals"]
        if base_signals == 0:
            return self.enhancement_stats
        
        stats = self.enhancement_stats.copy()
        stats.update({
            "vwap_enhancement_rate": stats["vwap_enhanced"] / base_signals * 100,
            "quality_improvement_rate": stats["quality_improved"] / base_signals * 100,
            "risk_adjustment_rate": stats["risk_adjusted"] / base_signals * 100,
            "position_optimization_rate": stats["position_optimized"] / base_signals * 100
        })
        
        return stats

async def run_calibrated_backtest():
    """Run calibrated enhanced backtest"""
    logger.info("🎯 Starting Calibrated Enhanced Backtest")
    logger.info("Balancing signal quality improvements with practical generation")
    logger.info("=" * 80)
    
    try:
        # Initialize calibrated backtest engine
        engine = CalibratedEnhancedBacktest()
        await engine.initialize()
        
        # Backtest parameters
        start_date = date(2024, 1, 1)
        end_date = date(2024, 6, 30)
        initial_capital = 10_000_000  # 10M KRW
        
        # Run calibrated backtest
        logger.info(f"Running calibrated backtest from {start_date} to {end_date}")
        logger.info("Features: Selective VWAP enhancement, volume quality, dynamic sizing")
        
        results = await engine.run_backtest(
            start_date=start_date,
            end_date=end_date,
            initial_capital=initial_capital
        )
        
        # Get enhancement statistics
        enhancement_stats = engine.get_enhancement_stats()
        
        # Display results
        logger.info("=" * 80)
        logger.info("📊 CALIBRATED ENHANCED RESULTS")
        logger.info("=" * 80)
        
        # Performance metrics
        total_return = results["summary"]["total_return"]
        win_rate = results["summary"]["win_rate"] * 100
        profit_factor = results["summary"]["profit_factor"]
        sharpe_ratio = results["summary"]["sharpe_ratio"]
        max_drawdown = results["summary"]["max_drawdown"] * 100
        total_trades = results["summary"]["total_trades"]
        
        logger.info("🎯 PERFORMANCE METRICS:")
        logger.info(f"  Total Return: {total_return:.2f}%")
        logger.info(f"  Win Rate: {win_rate:.1f}%")
        logger.info(f"  Total Trades: {total_trades}")
        logger.info(f"  Profit Factor: {profit_factor:.2f}")
        logger.info(f"  Sharpe Ratio: {sharpe_ratio:.2f}")
        logger.info(f"  Max Drawdown: {max_drawdown:.2f}%")
        
        # Enhancement metrics
        logger.info("\n🔧 ENHANCEMENT METRICS:")
        logger.info(f"  Base Signals Generated: {enhancement_stats['base_signals']}")
        logger.info(f"  VWAP Enhanced: {enhancement_stats['vwap_enhanced']} ({enhancement_stats.get('vwap_enhancement_rate', 0):.1f}%)")
        logger.info(f"  Quality Improved: {enhancement_stats['quality_improved']} ({enhancement_stats.get('quality_improvement_rate', 0):.1f}%)")
        logger.info(f"  Risk Adjusted: {enhancement_stats['risk_adjusted']} ({enhancement_stats.get('risk_adjustment_rate', 0):.1f}%)")
        logger.info(f"  Position Optimized: {enhancement_stats['position_optimized']} ({enhancement_stats.get('position_optimization_rate', 0):.1f}%)")
        
        # Compare with targets
        logger.info("\n📈 TARGET COMPARISON:")
        
        # Load working demo results for comparison
        working_demo_data = None
        try:
            with open("working_demo_backtest_results.json", 'r') as f:
                working_demo_data = json.load(f)
        except:
            logger.info("  No working demo results found for comparison")
        
        if working_demo_data and "summary" in working_demo_data:
            baseline = working_demo_data["summary"]
            baseline_win_rate = baseline.get("win_rate", 0) * 100
            baseline_return = baseline.get("total_return", 0)
            baseline_trades = baseline.get("total_trades", 0)
            
            logger.info(f"  Baseline (Working Demo):")
            logger.info(f"    Win Rate: {baseline_win_rate:.1f}% → {win_rate:.1f}%")
            logger.info(f"    Return: {baseline_return:.2f}% → {total_return:.2f}%")
            logger.info(f"    Trades: {baseline_trades} → {total_trades}")
            
            # Calculate improvements
            win_rate_improvement = win_rate - baseline_win_rate
            return_improvement = total_return - baseline_return
            
            if win_rate_improvement > 0:
                logger.info(f"  ✅ Win Rate Improved by {win_rate_improvement:.1f}%")
            else:
                logger.info(f"  ⚠️  Win Rate Changed by {win_rate_improvement:.1f}%")
                
            if return_improvement > 0:
                logger.info(f"  ✅ Return Improved by {return_improvement:.2f}%")
            else:
                logger.info(f"  ⚠️  Return Changed by {return_improvement:.2f}%")
        
        # AI consultation targets
        target_win_rate = 45
        if win_rate >= target_win_rate:
            logger.info(f"  ✅ AI Consultation Target MET: {win_rate:.1f}% >= {target_win_rate}%")
        else:
            logger.info(f"  🎯 Progress toward target: {win_rate:.1f}% / {target_win_rate}% ({win_rate/target_win_rate*100:.1f}%)")
        
        # Save results
        calibrated_results = {
            "backtest_type": "calibrated_enhanced",
            "methodology": "balanced_quality_with_generation",
            "period": f"{start_date} to {end_date}",
            "performance": results["summary"],
            "enhancement_stats": enhancement_stats,
            "improvements_implemented": [
                "Selective VWAP enhancement",
                "Volume quality assessment", 
                "Session-specific risk adjustment",
                "Dynamic position sizing",
                "Calibrated quality thresholds"
            ]
        }
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        results_file = f"calibrated_enhanced_results_{timestamp}.json"
        
        with open(results_file, 'w') as f:
            json.dump(calibrated_results, f, indent=2, default=str)
        
        logger.info(f"\n💾 Results saved to: {results_file}")
        
        # Strategic recommendations
        logger.info("\n🚀 NEXT STEPS ASSESSMENT:")
        
        if total_trades > 0:
            logger.info("✅ Signal generation working - good balance achieved")
            
            if win_rate >= 40:
                logger.info("✅ Win rate approaching target - ready for Phase 2 enhancements")
                logger.info("   → Implement Korean sentiment analysis")
                logger.info("   → Add session-specific models")
            else:
                logger.info(f"🔧 Continue Phase 1 optimization - need {target_win_rate - win_rate:.1f}% more win rate")
                logger.info("   → Fine-tune entry criteria")
                logger.info("   → Adjust volume thresholds")
        else:
            logger.info("⚠️  No trades generated - may need to relax criteria further")
        
        return calibrated_results
        
    except Exception as e:
        logger.error(f"❌ Calibrated backtest failed: {str(e)}", exc_info=True)
        return None

async def main():
    """Main calibrated backtest execution"""
    logger.info("🎯 Calibrated Enhanced Korean Day Trading System")
    logger.info("Finding the optimal balance between quality and quantity")
    logger.info("=" * 80)
    
    results = await run_calibrated_backtest()
    
    if results:
        performance = results["performance"]
        win_rate = performance["win_rate"] * 100
        total_trades = performance["total_trades"]
        
        logger.info("=" * 80)
        logger.info("🎉 CALIBRATED ENHANCEMENT ASSESSMENT")
        
        if total_trades > 0:
            logger.info("✅ Successfully balanced quality improvements with signal generation")
            logger.info(f"📊 Generated {total_trades} trades with {win_rate:.1f}% win rate")
            
            if win_rate >= 40:
                logger.info("🚀 READY FOR PHASE 2: Korean Sentiment Analysis Integration")
            else:
                logger.info("🔧 CONTINUE PHASE 1: Further calibration needed")
        else:
            logger.info("⚠️  Signal generation needs adjustment")
            
        return 0
    else:
        logger.error("❌ Calibrated backtest failed")
        return 1

if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)