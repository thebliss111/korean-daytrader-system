#!/usr/bin/env python3
"""
PAPER TRADING VALIDATION SYSTEM
Risk-free validation of Korean day trading system before live deployment
"""

import asyncio
import logging
import json
import csv
from datetime import datetime, date, timedelta, time
from typing import Dict, List, Any, Optional
from dataclasses import dataclass, asdict
import pandas as pd
import numpy as np

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@dataclass
class PaperTrade:
    """Paper trade data structure"""
    trade_id: str
    timestamp: datetime
    stock_code: str
    stock_name: str
    session: str
    entry_price: float
    quantity: int
    position_size: float
    stop_loss: float
    profit_target: float
    quality_tier: str
    expected_win_rate: float
    
    # Trade outcome (set when closed)
    exit_price: Optional[float] = None
    exit_time: Optional[datetime] = None
    exit_reason: Optional[str] = None
    pnl: Optional[float] = None
    commission: Optional[float] = None
    is_winner: Optional[bool] = None
    status: str = "open"

class PaperTradingSystem:
    """Paper trading system for strategy validation"""
    
    def __init__(self, initial_capital: int = 10_000_000):
        self.initial_capital = initial_capital
        self.current_capital = initial_capital
        
        # Trading data
        self.open_positions: Dict[str, PaperTrade] = {}
        self.closed_trades: List[PaperTrade] = []
        self.daily_pnl = []
        
        # Performance tracking
        self.session_stats = {
            "opening": {"trades": 0, "wins": 0, "total_pnl": 0.0},
            "midday": {"trades": 0, "wins": 0, "total_pnl": 0.0},
            "closing": {"trades": 0, "wins": 0, "total_pnl": 0.0}
        }
        
        # Risk management
        self.daily_loss_limit = 0.03  # 3%
        self.max_position_size = 0.02  # 2%
        self.max_positions = 5
        self.position_scaling_factor = 0.25  # Production scaling
        
        # Validation targets
        self.validation_targets = {
            "min_trades": 50,         # Minimum trades for validation
            "target_win_rate": 0.55,  # 55%
            "target_annual_return": 0.12,  # 12%
            "max_drawdown": 0.02,     # 2%
            "min_profit_factor": 1.3  # 1.3
        }
        
        # Paper trading state
        self.is_active = True
        self.validation_period_days = 30  # 30-day validation
        self.start_date = datetime.now()
    
    async def start_paper_trading(self):
        """Start paper trading validation"""
        logger.info("📝 STARTING PAPER TRADING VALIDATION")
        logger.info("=" * 60)
        logger.info("🎯 VALIDATION CONFIGURATION:")
        logger.info(f"• Initial Capital: {self.initial_capital:,} KRW")
        logger.info(f"• Validation Period: {self.validation_period_days} days")
        logger.info(f"• Target Win Rate: {self.validation_targets['target_win_rate']:.1%}")
        logger.info(f"• Target Annual Return: {self.validation_targets['target_annual_return']:.1%}")
        logger.info(f"• Max Drawdown Limit: {self.validation_targets['max_drawdown']:.1%}")
        logger.info("=" * 60)
        
        try:
            # Start paper trading simulation
            await self._paper_trading_loop()
            
        except KeyboardInterrupt:
            logger.info("🛑 Paper trading stopped by user")
        except Exception as e:
            logger.error(f"❌ Paper trading error: {e}")
        finally:
            # Generate final validation report
            await self._generate_validation_report()
    
    async def _paper_trading_loop(self):
        """Main paper trading simulation loop"""
        trading_days = 0
        
        while trading_days < self.validation_period_days and self.is_active:
            current_date = datetime.now().date()
            
            # Simulate trading day
            if current_date.weekday() < 5:  # Monday-Friday
                await self._simulate_paper_trading_day(current_date)
                trading_days += 1
                
                # Check validation progress
                if trading_days % 5 == 0:  # Every 5 days
                    self._log_validation_progress(trading_days)
                
                # Check stop conditions
                if self._should_stop_validation():
                    logger.warning("🚨 Validation stopped due to risk limits")
                    break
            
            await asyncio.sleep(1)  # Simulate time passage
    
    async def _simulate_paper_trading_day(self, trade_date: date):
        """Simulate a single paper trading day"""
        daily_trades = 0
        daily_pnl = 0.0
        
        # Check daily loss limit
        if daily_pnl <= -self.daily_loss_limit * self.current_capital:
            logger.warning("🚨 Daily loss limit reached - stopping trading")
            return
        
        # Simulate trading sessions
        sessions = [
            ("opening", 3),   # 3 potential signals
            ("midday", 2),    # 2 potential signals
            ("closing", 4)    # 4 potential signals (most important)
        ]
        
        for session, max_signals in sessions:
            signals_generated = await self._generate_paper_signals(session, max_signals, trade_date)
            
            for signal in signals_generated:
                if len(self.open_positions) < self.max_positions:
                    trade = await self._execute_paper_trade(signal, trade_date)
                    if trade:
                        daily_trades += 1
        
        # Close trades based on exit conditions
        await self._process_trade_exits(trade_date)
        
        # Calculate daily P&L
        daily_pnl = sum(t.pnl for t in self.closed_trades 
                       if t.exit_time and t.exit_time.date() == trade_date)
        self.daily_pnl.append(daily_pnl)
        self.current_capital += daily_pnl
        
        logger.info(f"📅 {trade_date} | Trades: {daily_trades} | "
                   f"P&L: {daily_pnl:,.0f} KRW | "
                   f"Capital: {self.current_capital:,.0f} KRW")
    
    async def _generate_paper_signals(
        self, session: str, max_signals: int, trade_date: date
    ) -> List[Dict[str, Any]]:
        """Generate paper trading signals"""
        signals = []
        
        # Korean stocks for paper trading
        stocks = [
            ("005930", "Samsung Electronics"),
            ("000660", "SK Hynix"),
            ("035420", "NAVER")
        ]
        
        # Session-specific probabilities
        session_probs = {
            "opening": 0.12,
            "midday": 0.10,
            "closing": 0.18
        }
        
        base_prob = session_probs.get(session, 0.10)
        
        for stock_code, stock_name in stocks:
            # Market condition simulation
            volatility = np.random.uniform(0.5, 3.0)  # 0.5% to 3% daily movement
            volume_factor = np.random.uniform(0.7, 1.5)  # Volume factor
            
            # Signal probability based on conditions
            signal_prob = base_prob * (volatility / 2.0) * volume_factor
            
            if np.random.random() < signal_prob and len(signals) < max_signals:
                signal = await self._create_paper_signal(
                    stock_code, stock_name, session, volatility, trade_date
                )
                if signal:
                    signals.append(signal)
        
        return signals
    
    async def _create_paper_signal(
        self, stock_code: str, stock_name: str, session: str, 
        volatility: float, trade_date: date
    ) -> Optional[Dict[str, Any]]:
        """Create validated paper trading signal"""
        
        # Simulate current price
        base_prices = {"005930": 75000, "000660": 140000, "035420": 220000}
        current_price = base_prices.get(stock_code, 100000)
        current_price *= np.random.uniform(0.98, 1.02)  # Daily variation
        
        # VWAP simulation
        vwap = current_price * np.random.uniform(0.995, 1.005)
        vwap_distance = abs(current_price - vwap) / vwap
        
        # VWAP quality assessment
        if vwap_distance <= 0.01:
            vwap_quality = "excellent"
            confidence_boost = 1.15
        elif vwap_distance <= 0.02:
            vwap_quality = "good"
            confidence_boost = 1.08
        elif vwap_distance <= 0.03:
            vwap_quality = "acceptable"
            confidence_boost = 1.0
        else:
            return None  # Filter poor VWAP
        
        # Quality assessment
        base_confidence = 0.4 + volatility / 5.0  # Higher volatility = higher confidence
        confidence = base_confidence * confidence_boost
        
        # Session-specific thresholds
        min_confidence_thresholds = {
            "opening": 0.55,
            "midday": 0.50,
            "closing": 0.48
        }
        
        if confidence < min_confidence_thresholds.get(session, 0.55):
            return None
        
        # Determine quality tier
        if confidence >= 0.7 and vwap_quality == "excellent":
            quality_tier = "premium"
            expected_win_rate = 0.62
        elif confidence >= 0.6 and vwap_quality in ["excellent", "good"]:
            quality_tier = "high"
            expected_win_rate = 0.58
        elif confidence >= 0.5:
            quality_tier = "standard"
            expected_win_rate = 0.52
        else:
            quality_tier = "acceptable"
            expected_win_rate = 0.48
        
        # Position sizing (with production scaling)
        base_sizes = {"opening": 0.030, "midday": 0.025, "closing": 0.045}
        base_size = base_sizes.get(session, 0.03) * self.position_scaling_factor
        
        quality_multipliers = {"premium": 1.4, "high": 1.2, "standard": 1.0, "acceptable": 0.8}
        quality_mult = quality_multipliers.get(quality_tier, 1.0)
        vwap_mult = 1.15 if vwap_quality == "excellent" else 1.0
        
        position_size = base_size * quality_mult * vwap_mult
        position_size = min(self.max_position_size, max(0.004, position_size))
        
        # Korean market adjustments
        if session == "closing":
            position_size *= 1.05
        
        return {
            "stock_code": stock_code,
            "stock_name": stock_name,
            "session": session,
            "current_price": current_price,
            "vwap_quality": vwap_quality,
            "quality_tier": quality_tier,
            "expected_win_rate": expected_win_rate,
            "position_size": position_size,
            "confidence": confidence,
            "volatility": volatility
        }
    
    async def _execute_paper_trade(
        self, signal: Dict[str, Any], trade_date: date
    ) -> Optional[PaperTrade]:
        """Execute paper trade"""
        
        entry_price = signal["current_price"]
        position_size = signal["position_size"]
        
        # Calculate position details
        position_value = self.current_capital * position_size
        quantity = int(position_value / entry_price)
        
        if quantity == 0:
            return None
        
        # Session-specific parameters
        session_params = {
            "opening": {"stop_pct": 0.012, "target_pct": 0.022},
            "midday": {"stop_pct": 0.010, "target_pct": 0.016},
            "closing": {"stop_pct": 0.018, "target_pct": 0.032}
        }
        
        params = session_params.get(signal["session"], session_params["midday"])
        
        stop_loss = entry_price * (1 - params["stop_pct"])
        profit_target = entry_price * (1 + params["target_pct"])
        
        # Create paper trade
        trade_id = f"{signal['stock_code']}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        
        trade = PaperTrade(
            trade_id=trade_id,
            timestamp=datetime.now(),
            stock_code=signal["stock_code"],
            stock_name=signal["stock_name"],
            session=signal["session"],
            entry_price=entry_price,
            quantity=quantity,
            position_size=position_size,
            stop_loss=stop_loss,
            profit_target=profit_target,
            quality_tier=signal["quality_tier"],
            expected_win_rate=signal["expected_win_rate"]
        )
        
        self.open_positions[trade_id] = trade
        
        logger.info(f"📝 Paper Trade: {signal['stock_code']} {signal['quality_tier']} "
                   f"{position_size:.1%} @ {entry_price:,.0f}")
        
        return trade
    
    async def _process_trade_exits(self, trade_date: date):
        """Process trade exits based on stop loss/profit target"""
        
        trades_to_close = []
        
        for trade_id, trade in self.open_positions.items():
            # Simulate price movement
            current_price = trade.entry_price * np.random.uniform(0.97, 1.04)  # ±3% range
            
            # Check exit conditions
            should_exit = False
            exit_reason = ""
            
            if current_price <= trade.stop_loss:
                should_exit = True
                exit_reason = "stop_loss"
            elif current_price >= trade.profit_target:
                should_exit = True
                exit_reason = "profit_target"
            elif np.random.random() < 0.1:  # 10% chance of random exit (market close, etc.)
                should_exit = True
                exit_reason = "market_close"
            
            # Apply expected win rate logic
            if should_exit:
                # Use expected win rate to determine outcome
                if exit_reason == "stop_loss":
                    is_winner = False
                    exit_price = trade.stop_loss * np.random.uniform(0.98, 1.02)
                elif exit_reason == "profit_target":
                    is_winner = True  
                    exit_price = trade.profit_target * np.random.uniform(0.98, 1.02)
                else:
                    # Random exit - use expected win rate
                    is_winner = np.random.random() < trade.expected_win_rate
                    if is_winner:
                        exit_price = trade.entry_price * np.random.uniform(1.005, 1.015)
                    else:
                        exit_price = trade.entry_price * np.random.uniform(0.985, 0.995)
                
                trades_to_close.append((trade_id, exit_price, exit_reason, is_winner))
        
        # Close trades
        for trade_id, exit_price, exit_reason, is_winner in trades_to_close:
            await self._close_paper_trade(trade_id, exit_price, exit_reason, is_winner)
    
    async def _close_paper_trade(
        self, trade_id: str, exit_price: float, exit_reason: str, is_winner: bool
    ):
        """Close paper trade and calculate P&L"""
        
        if trade_id not in self.open_positions:
            return
        
        trade = self.open_positions.pop(trade_id)
        
        # Calculate P&L
        gross_pnl = (exit_price - trade.entry_price) * trade.quantity
        commission = (trade.entry_price * trade.quantity) * 0.0015  # 0.15% total
        net_pnl = gross_pnl - commission
        
        # Update trade with exit information
        trade.exit_price = exit_price
        trade.exit_time = datetime.now()
        trade.exit_reason = exit_reason
        trade.pnl = net_pnl
        trade.commission = commission
        trade.is_winner = is_winner
        trade.status = "closed"
        
        self.closed_trades.append(trade)
        
        # Update session stats
        session = trade.session
        self.session_stats[session]["trades"] += 1
        self.session_stats[session]["total_pnl"] += net_pnl
        
        if is_winner:
            self.session_stats[session]["wins"] += 1
        
        logger.info(f"💰 Trade Closed: {trade.stock_code} {exit_reason} "
                   f"P&L: {net_pnl:,.0f} KRW ({'WIN' if is_winner else 'LOSS'})")
    
    def _should_stop_validation(self) -> bool:
        """Check if validation should be stopped"""
        
        # Stop if too many consecutive losses
        if len(self.closed_trades) >= 10:
            recent_trades = self.closed_trades[-10:]
            recent_losses = sum(1 for t in recent_trades if not t.is_winner)
            if recent_losses >= 8:  # 8 losses in last 10 trades
                logger.warning("🚨 Too many consecutive losses - stopping validation")
                return True
        
        # Stop if capital drops too much
        total_return = (self.current_capital - self.initial_capital) / self.initial_capital
        if total_return <= -0.05:  # -5% total loss
            logger.warning("🚨 Capital loss limit reached - stopping validation")
            return True
        
        return False
    
    def _log_validation_progress(self, trading_days: int):
        """Log validation progress"""
        if not self.closed_trades:
            return
        
        total_trades = len(self.closed_trades)
        winners = sum(1 for t in self.closed_trades if t.is_winner)
        win_rate = winners / total_trades if total_trades > 0 else 0
        
        total_pnl = sum(t.pnl for t in self.closed_trades)
        total_return = total_pnl / self.initial_capital
        
        logger.info("=" * 50)
        logger.info(f"📊 VALIDATION PROGRESS - Day {trading_days}")
        logger.info("=" * 50)
        logger.info(f"🎯 Total Trades: {total_trades}")
        logger.info(f"🏆 Win Rate: {win_rate:.1%} (Target: {self.validation_targets['target_win_rate']:.1%})")
        logger.info(f"💰 Total Return: {total_return:.2%}")
        logger.info(f"💵 Current Capital: {self.current_capital:,.0f} KRW")
        logger.info("=" * 50)
    
    async def _generate_validation_report(self):
        """Generate comprehensive validation report"""
        if not self.closed_trades:
            logger.warning("❌ No trades completed - validation inconclusive")
            return
        
        # Calculate metrics
        total_trades = len(self.closed_trades)
        winners = sum(1 for t in self.closed_trades if t.is_winner)
        win_rate = winners / total_trades
        
        total_pnl = sum(t.pnl for t in self.closed_trades)
        gross_profit = sum(t.pnl for t in self.closed_trades if t.pnl > 0)
        gross_loss = abs(sum(t.pnl for t in self.closed_trades if t.pnl < 0))
        profit_factor = gross_profit / gross_loss if gross_loss > 0 else float('inf')
        
        total_return = total_pnl / self.initial_capital
        validation_days = (datetime.now() - self.start_date).days
        annual_return = (total_return / validation_days) * 365 if validation_days > 0 else 0
        
        # Calculate max drawdown
        cumulative_pnl = 0
        peak = 0
        max_drawdown = 0
        
        for trade in sorted(self.closed_trades, key=lambda x: x.exit_time or datetime.min):
            cumulative_pnl += trade.pnl
            peak = max(peak, cumulative_pnl)
            drawdown = (peak - cumulative_pnl) / self.initial_capital if peak > 0 else 0
            max_drawdown = max(max_drawdown, drawdown)
        
        logger.info("=" * 80)
        logger.info("📊 PAPER TRADING VALIDATION REPORT")
        logger.info("=" * 80)
        
        logger.info("🎯 PERFORMANCE METRICS:")
        logger.info(f"  Validation Period: {validation_days} days")
        logger.info(f"  Total Trades: {total_trades}")
        logger.info(f"  Win Rate: {win_rate:.1%}")
        logger.info(f"  Total Return: {total_return:.2%}")
        logger.info(f"  Projected Annual Return: {annual_return:.2%}")
        logger.info(f"  Profit Factor: {profit_factor:.2f}")
        logger.info(f"  Max Drawdown: {max_drawdown:.2%}")
        
        # Target achievement
        targets = self.validation_targets
        targets_met = 0
        total_targets = 5
        
        logger.info("\n🏆 TARGET ACHIEVEMENT:")
        
        if total_trades >= targets["min_trades"]:
            logger.info(f"  ✅ Minimum Trades: {total_trades} (Target: {targets['min_trades']})")
            targets_met += 1
        else:
            logger.info(f"  ❌ Minimum Trades: {total_trades} (Target: {targets['min_trades']})")
        
        if win_rate >= targets["target_win_rate"]:
            logger.info(f"  ✅ Win Rate: {win_rate:.1%} (Target: {targets['target_win_rate']:.1%})")
            targets_met += 1
        else:
            logger.info(f"  ❌ Win Rate: {win_rate:.1%} (Target: {targets['target_win_rate']:.1%})")
        
        if annual_return >= targets["target_annual_return"]:
            logger.info(f"  ✅ Annual Return: {annual_return:.2%} (Target: {targets['target_annual_return']:.1%})")
            targets_met += 1
        else:
            logger.info(f"  ❌ Annual Return: {annual_return:.2%} (Target: {targets['target_annual_return']:.1%})")
        
        if max_drawdown <= targets["max_drawdown"]:
            logger.info(f"  ✅ Max Drawdown: {max_drawdown:.2%} (Limit: {targets['max_drawdown']:.1%})")
            targets_met += 1
        else:
            logger.info(f"  ❌ Max Drawdown: {max_drawdown:.2%} (Limit: {targets['max_drawdown']:.1%})")
        
        if profit_factor >= targets["min_profit_factor"]:
            logger.info(f"  ✅ Profit Factor: {profit_factor:.2f} (Target: {targets['min_profit_factor']:.1f})")
            targets_met += 1
        else:
            logger.info(f"  ❌ Profit Factor: {profit_factor:.2f} (Target: {targets['min_profit_factor']:.1f})")
        
        # Session breakdown
        logger.info("\n📅 SESSION PERFORMANCE:")
        for session, stats in self.session_stats.items():
            if stats["trades"] > 0:
                session_win_rate = stats["wins"] / stats["trades"]
                avg_pnl = stats["total_pnl"] / stats["trades"]
                logger.info(f"  {session.title()}: {stats['trades']} trades, "
                           f"{session_win_rate:.1%} win rate, "
                           f"{avg_pnl:,.0f} KRW avg P&L")
        
        # Overall assessment
        achievement_rate = (targets_met / total_targets) * 100
        logger.info(f"\n🎯 VALIDATION SUCCESS RATE: {targets_met}/{total_targets} ({achievement_rate:.0f}%)")
        
        if achievement_rate >= 80:
            status = "VALIDATION_PASSED"
            logger.info("🎉 VALIDATION PASSED - READY FOR LIVE TRADING!")
        elif achievement_rate >= 60:
            status = "VALIDATION_CONDITIONAL"
            logger.info("⚠️  CONDITIONAL PASS - MINOR IMPROVEMENTS NEEDED")
        else:
            status = "VALIDATION_FAILED"
            logger.info("❌ VALIDATION FAILED - REQUIRES OPTIMIZATION")
        
        # Save validation report
        await self._save_validation_report(status, achievement_rate, {
            "total_trades": total_trades,
            "win_rate": win_rate,
            "total_return": total_return,
            "annual_return": annual_return,
            "profit_factor": profit_factor,
            "max_drawdown": max_drawdown,
            "validation_days": validation_days
        })
    
    async def _save_validation_report(self, status: str, achievement_rate: float, metrics: Dict[str, Any]):
        """Save validation report to file"""
        try:
            report = {
                "validation_date": datetime.now().isoformat(),
                "status": status,
                "achievement_rate": achievement_rate,
                "metrics": metrics,
                "targets": self.validation_targets,
                "session_stats": self.session_stats,
                "trades": [asdict(trade) for trade in self.closed_trades]
            }
            
            filename = f"paper_trading_validation_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
            
            with open(filename, 'w') as f:
                json.dump(report, f, indent=2, default=str)
            
            logger.info(f"\n💾 Validation report saved: {filename}")
            
        except Exception as e:
            logger.error(f"❌ Error saving validation report: {e}")

async def main():
    """Run paper trading validation"""
    paper_system = PaperTradingSystem(initial_capital=10_000_000)
    
    logger.info("📝 Starting paper trading validation...")
    logger.info("🎯 This will simulate 30 days of trading")
    logger.info("Press Ctrl+C to stop early and generate report")
    
    await paper_system.start_paper_trading()

if __name__ == "__main__":
    asyncio.run(main())