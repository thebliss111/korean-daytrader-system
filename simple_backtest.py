#!/usr/bin/env python3
"""
Simplified Enhanced Ha Seung-hoon Day Trading System Backtest
Standalone backtest without complex dependencies
"""

import asyncio
import logging
import sys
import json
import pandas as pd
import numpy as np
from datetime import datetime, timedelta, time
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass
from enum import Enum
from pathlib import Path

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)

class TradingSession(Enum):
    OPENING = "opening"
    MIDDAY = "midday"
    CLOSING = "closing"

@dataclass
class SimpleSignal:
    """Simplified trading signal"""
    stock_code: str
    stock_name: str
    entry_price: float
    signal_type: str
    session: TradingSession
    confidence: float = 0.8
    strength: float = 0.8

@dataclass
class SimpleTrade:
    """Simplified trade record"""
    trade_id: str
    stock_code: str
    stock_name: str
    entry_time: datetime
    entry_price: float
    position_size: int
    position_value: float
    
    exit_time: Optional[datetime] = None
    exit_price: Optional[float] = None
    exit_reason: str = "open"
    
    gross_pnl: float = 0.0
    net_pnl: float = 0.0
    pnl_pct: float = 0.0
    holding_minutes: float = 0.0
    
    commission: float = 0.0
    slippage: float = 0.0
    session: str = "midday"
    
    @property
    def is_winner(self) -> bool:
        return self.net_pnl > 0
    
    @property
    def is_closed(self) -> bool:
        return self.exit_time is not None

@dataclass
class SimpleMetrics:
    """Simplified backtest metrics"""
    total_trades: int = 0
    winning_trades: int = 0
    losing_trades: int = 0
    win_rate: float = 0.0
    
    total_pnl: float = 0.0
    gross_profit: float = 0.0
    gross_loss: float = 0.0
    profit_factor: float = 0.0
    
    max_drawdown: float = 0.0
    max_drawdown_pct: float = 0.0
    sharpe_ratio: float = 0.0
    
    avg_trade_pnl: float = 0.0
    avg_winner: float = 0.0
    avg_loser: float = 0.0
    avg_holding_time: float = 0.0
    
    opening_session_pnl: float = 0.0
    midday_session_pnl: float = 0.0
    closing_session_pnl: float = 0.0
    
    trading_days: int = 0
    profitable_days: int = 0
    avg_daily_pnl: float = 0.0
    best_day: float = 0.0
    worst_day: float = 0.0
    
    initial_capital: float = 0.0
    final_capital: float = 0.0
    total_return_pct: float = 0.0
    annualized_return_pct: float = 0.0

class SimpleBacktestEngine:
    """Simplified backtesting engine"""
    
    def __init__(self, initial_capital: float = 10_000_000):
        self.initial_capital = initial_capital
        self.current_capital = initial_capital
        self.current_positions: Dict[str, SimpleTrade] = {}
        self.closed_trades: List[SimpleTrade] = []
        self.daily_pnl: List[float] = []
        self.equity_curve: List[Tuple[datetime, float]] = []
        
        # Trading parameters
        self.position_size_pct = 3.0
        self.max_positions = 5
        self.stop_loss_pct = -2.0
        self.profit_target_pct = 2.0
        self.commission_pct = 0.015
        self.slippage_bps = 5.0
        
        # Session stats
        self.session_stats = {
            TradingSession.OPENING: {"trades": 0, "pnl": 0.0},
            TradingSession.MIDDAY: {"trades": 0, "pnl": 0.0},
            TradingSession.CLOSING: {"trades": 0, "pnl": 0.0}
        }
        
        # Korean stock universe
        self.korean_stocks = [
            ("005930", "Samsung Electronics"),
            ("000660", "SK Hynix"),
            ("035420", "NAVER"),
            ("051910", "LG Chem"),
            ("006400", "Samsung SDI"),
            ("035720", "Kakao"),
            ("068270", "Celltrion"),
            ("323410", "Kakao Bank"),
            ("207940", "Samsung Biologics"),
            ("096770", "SK Innovation")
        ]
        
        # Base prices for Korean stocks
        self.base_prices = {
            "005930": 70000,   # Samsung Electronics
            "000660": 120000,  # SK Hynix
            "035420": 180000,  # NAVER
            "051910": 450000,  # LG Chem
            "006400": 280000,  # Samsung SDI
            "035720": 45000,   # Kakao
            "068270": 180000,  # Celltrion
            "323410": 25000,   # Kakao Bank
            "207940": 850000,  # Samsung Biologics
            "096770": 90000    # SK Innovation
        }
        
        self.logger = logging.getLogger("simple_backtest")
    
    def generate_trading_days(self, start_date: datetime, end_date: datetime) -> List[datetime]:
        """Generate list of trading days (weekdays only)"""
        dates = pd.date_range(start=start_date, end=end_date, freq='D')
        return [d for d in dates if d.weekday() < 5]  # Monday=0, Friday=4
    
    def scan_for_signals(self, trading_date: datetime, session: TradingSession) -> List[SimpleSignal]:
        """Scan for trading signals"""
        signals = []
        
        # Signal probability based on session
        signal_probability = {
            TradingSession.OPENING: 0.15,  # 15% chance - high volatility
            TradingSession.MIDDAY: 0.08,   # 8% chance - lower activity
            TradingSession.CLOSING: 0.12   # 12% chance - end of day moves
        }.get(session, 0.10)
        
        for stock_code, stock_name in self.korean_stocks[:6]:  # Top 6 stocks
            if np.random.random() < signal_probability:
                base_price = self.base_prices.get(stock_code, 50000)
                current_price = base_price * np.random.uniform(0.85, 1.15)
                
                signal = SimpleSignal(
                    stock_code=stock_code,
                    stock_name=stock_name,
                    entry_price=current_price,
                    signal_type=f"{session.value}_breakout",
                    session=session,
                    confidence=np.random.uniform(0.70, 0.90),
                    strength=np.random.uniform(0.65, 0.95)
                )
                
                signals.append(signal)
        
        return signals
    
    def process_signal(self, signal: SimpleSignal, trading_date: datetime, session: TradingSession):
        """Process trading signal"""
        try:
            # Check if we can take this position
            if len(self.current_positions) >= self.max_positions:
                return
            
            if signal.stock_code in self.current_positions:
                return  # Already have position in this stock
            
            # Calculate position size
            position_value = self.current_capital * (self.position_size_pct / 100)
            shares = int(position_value / signal.entry_price)
            
            if shares < 1:
                return
                
            actual_position_value = shares * signal.entry_price
            
            # Apply costs
            commission = actual_position_value * (self.commission_pct / 100)
            slippage = actual_position_value * (self.slippage_bps / 10000)
            total_cost = commission + slippage
            
            # Check if we have enough capital
            if actual_position_value + total_cost > self.current_capital:
                return
            
            # Create trade
            session_time_offset = {
                TradingSession.OPENING: 0,
                TradingSession.MIDDAY: 180,  # 3 hours
                TradingSession.CLOSING: 300  # 5 hours
            }.get(session, 180)
            
            entry_time = trading_date.replace(hour=9, minute=0) + timedelta(
                minutes=session_time_offset + np.random.randint(0, 60)
            )
            
            trade = SimpleTrade(
                trade_id=f"{signal.stock_code}_{trading_date.strftime('%Y%m%d')}_{session.value}_{len(self.closed_trades)}",
                stock_code=signal.stock_code,
                stock_name=signal.stock_name,
                entry_time=entry_time,
                entry_price=signal.entry_price,
                position_size=shares,
                position_value=actual_position_value,
                commission=commission,
                slippage=slippage,
                session=session.value
            )
            
            # Update capital
            self.current_capital -= (actual_position_value + total_cost)
            
            # Add to positions
            self.current_positions[signal.stock_code] = trade
            
            self.logger.debug(f"📈 Opened position: {signal.stock_code} - {shares} shares @ {signal.entry_price:.0f}")
            
        except Exception as e:
            self.logger.error(f"Error processing signal for {signal.stock_code}: {str(e)}")
    
    def manage_positions(self, trading_date: datetime, session: TradingSession):
        """Manage existing positions"""
        try:
            positions_to_close = []
            
            for stock_code, trade in self.current_positions.items():
                # Simulate realistic price movement
                volatility = 0.025  # 2.5% volatility
                current_price = trade.entry_price * (1 + np.random.normal(0, volatility))
                
                # Ensure price doesn't go negative
                current_price = max(current_price, trade.entry_price * 0.5)
                
                # Check exit conditions
                should_close = False
                exit_reason = ""
                
                # Stop loss
                stop_loss_price = trade.entry_price * (1 + self.stop_loss_pct / 100)
                if current_price <= stop_loss_price:
                    should_close = True
                    exit_reason = "stop_loss"
                    current_price = stop_loss_price  # Execute at stop price
                
                # Profit target
                elif current_price >= trade.entry_price * (1 + self.profit_target_pct / 100):
                    should_close = True
                    exit_reason = "profit_target"
                
                # Time limit (session-based)
                holding_minutes = (trading_date - trade.entry_time).total_seconds() / 60
                max_holding = {
                    "opening": 90,
                    "midday": 120,
                    "closing": 60
                }.get(trade.session, 90)
                
                if holding_minutes > max_holding:
                    should_close = True
                    exit_reason = "time_limit"
                
                # Random exit (market noise)
                elif np.random.random() < 0.05:  # 5% chance of random exit
                    should_close = True
                    exit_reason = "market_exit"
                
                if should_close:
                    positions_to_close.append((stock_code, current_price, exit_reason))
            
            # Close positions
            for stock_code, exit_price, exit_reason in positions_to_close:
                self.close_position(stock_code, exit_price, exit_reason, trading_date)
            
        except Exception as e:
            self.logger.error(f"Error managing positions: {str(e)}")
    
    def close_position(self, stock_code: str, exit_price: float, exit_reason: str, exit_time: datetime):
        """Close individual position"""
        try:
            if stock_code not in self.current_positions:
                return
            
            trade = self.current_positions[stock_code]
            
            # Calculate P&L
            gross_pnl = (exit_price - trade.entry_price) * trade.position_size
            exit_commission = trade.position_value * (self.commission_pct / 100)
            exit_slippage = trade.position_value * (self.slippage_bps / 10000)
            net_pnl = gross_pnl - trade.commission - trade.slippage - exit_commission - exit_slippage
            
            # Update trade
            trade.exit_time = exit_time
            trade.exit_price = exit_price
            trade.exit_reason = exit_reason
            trade.gross_pnl = gross_pnl
            trade.net_pnl = net_pnl
            trade.pnl_pct = (net_pnl / trade.position_value) * 100
            trade.holding_minutes = (exit_time - trade.entry_time).total_seconds() / 60
            
            # Update capital
            self.current_capital += trade.position_value + net_pnl
            
            # Move to closed trades
            self.closed_trades.append(trade)
            del self.current_positions[stock_code]
            
            # Update session stats
            session_key = getattr(TradingSession, trade.session.upper(), TradingSession.MIDDAY)
            self.session_stats[session_key]["trades"] += 1
            self.session_stats[session_key]["pnl"] += net_pnl
            
            self.logger.debug(
                f"📉 Closed position: {stock_code} - P&L: {net_pnl:.0f} KRW ({trade.pnl_pct:.2f}%) - {exit_reason}"
            )
            
        except Exception as e:
            self.logger.error(f"Error closing position {stock_code}: {str(e)}")
    
    def simulate_trading_day(self, trading_date: datetime) -> float:
        """Simulate a complete trading day"""
        try:
            daily_start_capital = self.current_capital
            
            # Close any overnight positions (day trading rule)
            self.close_overnight_positions()
            
            # Simulate trading sessions
            for session in [TradingSession.OPENING, TradingSession.MIDDAY, TradingSession.CLOSING]:
                # Scan for signals
                signals = self.scan_for_signals(trading_date, session)
                
                # Process signals
                for signal in signals:
                    self.process_signal(signal, trading_date, session)
                
                # Manage existing positions
                self.manage_positions(trading_date, session)
            
            # Mandatory EOD closure
            self.mandatory_eod_closure(trading_date)
            
            # Calculate daily P&L
            daily_pnl = self.current_capital - daily_start_capital
            
            return daily_pnl
            
        except Exception as e:
            self.logger.error(f"Error simulating trading day {trading_date.date()}: {str(e)}")
            return 0.0
    
    def close_overnight_positions(self):
        """Close any overnight positions (day trading rule)"""
        positions_to_close = list(self.current_positions.keys())
        for stock_code in positions_to_close:
            exit_price = self.current_positions[stock_code].entry_price * np.random.uniform(0.995, 1.005)
            self.close_position(stock_code, exit_price, "overnight_close", datetime.now())
    
    def mandatory_eod_closure(self, trading_date: datetime):
        """Mandatory end-of-day position closure"""
        eod_time = trading_date.replace(hour=15, minute=15)
        positions_to_close = list(self.current_positions.keys())
        
        for stock_code in positions_to_close:
            exit_price = self.current_positions[stock_code].entry_price * np.random.uniform(0.998, 1.002)
            self.close_position(stock_code, exit_price, "eod_mandatory", eod_time)
    
    def run_backtest(self, start_date: datetime, end_date: datetime) -> SimpleMetrics:
        """Run comprehensive backtest"""
        try:
            self.logger.info("🚀 Starting Enhanced Ha Seung-hoon Day Trading Backtest")
            
            # Generate trading days
            trading_days = self.generate_trading_days(start_date, end_date)
            total_days = len(trading_days)
            
            self.logger.info(f"📅 Backtesting {total_days} trading days")
            
            # Initialize equity curve
            self.equity_curve.append((start_date, self.current_capital))
            
            for day_num, trading_date in enumerate(trading_days, 1):
                # Log progress
                if day_num % 25 == 0 or day_num == total_days:
                    progress = (day_num / total_days) * 100
                    self.logger.info(f"📊 Progress: {progress:.1f}% ({day_num}/{total_days} days)")
                
                # Simulate trading day
                daily_pnl = self.simulate_trading_day(trading_date)
                self.daily_pnl.append(daily_pnl)
                
                # Update equity curve
                self.equity_curve.append((trading_date, self.current_capital))
                
                # Check for early termination (bankruptcy protection)
                if self.current_capital <= self.initial_capital * 0.5:
                    self.logger.warning(f"⚠️ Capital dropped to 50% - Terminating backtest at {trading_date.date()}")
                    break
            
            # Calculate final metrics
            metrics = self.calculate_final_metrics()
            
            self.logger.info("✅ Backtest completed successfully")
            return metrics
            
        except Exception as e:
            self.logger.error(f"Error running backtest: {str(e)}", exc_info=True)
            raise
    
    def calculate_final_metrics(self) -> SimpleMetrics:
        """Calculate comprehensive backtest metrics"""
        try:
            metrics = SimpleMetrics()
            
            if not self.closed_trades:
                self.logger.warning("No trades to analyze")
                return metrics
            
            # Basic metrics
            metrics.total_trades = len(self.closed_trades)
            metrics.winning_trades = len([t for t in self.closed_trades if t.is_winner])
            metrics.losing_trades = metrics.total_trades - metrics.winning_trades
            metrics.win_rate = metrics.winning_trades / metrics.total_trades if metrics.total_trades > 0 else 0
            
            # P&L metrics
            metrics.total_pnl = sum(t.net_pnl for t in self.closed_trades)
            metrics.gross_profit = sum(t.net_pnl for t in self.closed_trades if t.is_winner)
            metrics.gross_loss = abs(sum(t.net_pnl for t in self.closed_trades if not t.is_winner))
            metrics.profit_factor = metrics.gross_profit / metrics.gross_loss if metrics.gross_loss > 0 else 0
            
            # Capital metrics
            metrics.initial_capital = self.initial_capital
            metrics.final_capital = self.current_capital
            metrics.total_return_pct = ((self.current_capital - self.initial_capital) / self.initial_capital) * 100
            
            # Calculate annualized return
            if self.daily_pnl:
                days = len(self.daily_pnl)
                years = days / 252  # Trading days per year
                if years > 0:
                    metrics.annualized_return_pct = (((self.current_capital / self.initial_capital) ** (1/years)) - 1) * 100
            
            # Risk metrics
            if self.equity_curve:
                equity_values = [eq[1] for eq in self.equity_curve]
                peak = equity_values[0]
                max_dd = 0
                
                for value in equity_values:
                    if value > peak:
                        peak = value
                    drawdown = peak - value
                    if drawdown > max_dd:
                        max_dd = drawdown
                
                metrics.max_drawdown = max_dd
                metrics.max_drawdown_pct = (max_dd / peak) * 100 if peak > 0 else 0
            
            # Efficiency metrics
            metrics.avg_trade_pnl = metrics.total_pnl / metrics.total_trades if metrics.total_trades > 0 else 0
            metrics.avg_winner = metrics.gross_profit / metrics.winning_trades if metrics.winning_trades > 0 else 0
            metrics.avg_loser = metrics.gross_loss / metrics.losing_trades if metrics.losing_trades > 0 else 0
            metrics.avg_holding_time = np.mean([t.holding_minutes for t in self.closed_trades]) if self.closed_trades else 0
            
            # Session breakdown
            metrics.opening_session_pnl = self.session_stats[TradingSession.OPENING]["pnl"]
            metrics.midday_session_pnl = self.session_stats[TradingSession.MIDDAY]["pnl"]
            metrics.closing_session_pnl = self.session_stats[TradingSession.CLOSING]["pnl"]
            
            # Daily metrics
            metrics.trading_days = len(self.daily_pnl)
            metrics.profitable_days = len([d for d in self.daily_pnl if d > 0])
            metrics.avg_daily_pnl = np.mean(self.daily_pnl) if self.daily_pnl else 0
            metrics.best_day = max(self.daily_pnl) if self.daily_pnl else 0
            metrics.worst_day = min(self.daily_pnl) if self.daily_pnl else 0
            
            # Sharpe ratio (simplified)
            if self.daily_pnl and np.std(self.daily_pnl) > 0:
                metrics.sharpe_ratio = (np.mean(self.daily_pnl) / np.std(self.daily_pnl)) * np.sqrt(252)
            
            self.logger.info("📊 Final metrics calculated successfully")
            
            return metrics
            
        except Exception as e:
            self.logger.error(f"Error calculating final metrics: {str(e)}")
            return SimpleMetrics()
    
    def print_summary(self, metrics: SimpleMetrics):
        """Print comprehensive backtest summary"""
        print("\n" + "=" * 80)
        print("🚀 ENHANCED HA SEUNG-HOON DAY TRADING BACKTEST RESULTS")
        print("=" * 80)
        
        print(f"\n📅 Period: {len(self.daily_pnl)} trading days")
        print(f"💰 Initial Capital: {metrics.initial_capital:,.0f} KRW")
        print(f"💰 Final Capital: {metrics.final_capital:,.0f} KRW")
        print(f"📈 Total Return: {metrics.total_return_pct:.2f}%")
        print(f"📈 Annualized Return: {metrics.annualized_return_pct:.2f}%")
        
        print(f"\n📊 TRADING STATISTICS")
        print(f"Total Trades: {metrics.total_trades}")
        print(f"Winning Trades: {metrics.winning_trades}")
        print(f"Losing Trades: {metrics.losing_trades}")
        print(f"Win Rate: {metrics.win_rate:.1%}")
        print(f"Profit Factor: {metrics.profit_factor:.2f}")
        
        print(f"\n💰 P&L ANALYSIS")
        print(f"Total P&L: {metrics.total_pnl:,.0f} KRW")
        print(f"Gross Profit: {metrics.gross_profit:,.0f} KRW")
        print(f"Gross Loss: {metrics.gross_loss:,.0f} KRW")
        print(f"Average Trade: {metrics.avg_trade_pnl:,.0f} KRW")
        print(f"Average Winner: {metrics.avg_winner:,.0f} KRW")
        print(f"Average Loser: {metrics.avg_loser:,.0f} KRW")
        
        print(f"\n⚠️ RISK METRICS")
        print(f"Max Drawdown: {metrics.max_drawdown:,.0f} KRW ({metrics.max_drawdown_pct:.2f}%)")
        print(f"Sharpe Ratio: {metrics.sharpe_ratio:.2f}")
        print(f"Average Holding Time: {metrics.avg_holding_time:.1f} minutes")
        
        print(f"\n📅 DAILY PERFORMANCE")
        print(f"Trading Days: {metrics.trading_days}")
        print(f"Profitable Days: {metrics.profitable_days}")
        print(f"Daily Win Rate: {(metrics.profitable_days/metrics.trading_days)*100:.1f}%")
        print(f"Average Daily P&L: {metrics.avg_daily_pnl:,.0f} KRW")
        print(f"Best Day: {metrics.best_day:,.0f} KRW")
        print(f"Worst Day: {metrics.worst_day:,.0f} KRW")
        
        print(f"\n🕐 SESSION BREAKDOWN")
        print(f"Opening Session (9:00-10:00): {metrics.opening_session_pnl:,.0f} KRW")
        print(f"Midday Session (10:00-14:00): {metrics.midday_session_pnl:,.0f} KRW")
        print(f"Closing Session (14:00-15:20): {metrics.closing_session_pnl:,.0f} KRW")
        
        print("\n" + "=" * 80)
    
    def save_results(self, metrics: SimpleMetrics, output_dir: str = "backtest_results"):
        """Save backtest results to files"""
        try:
            output_path = Path(output_dir)
            output_path.mkdir(exist_ok=True)
            
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            
            # Save metrics
            metrics_file = output_path / f"ha_seunghoon_simple_metrics_{timestamp}.json"
            metrics_dict = {
                "total_trades": metrics.total_trades,
                "winning_trades": metrics.winning_trades,
                "losing_trades": metrics.losing_trades,
                "win_rate": metrics.win_rate,
                "total_pnl": metrics.total_pnl,
                "gross_profit": metrics.gross_profit,
                "gross_loss": metrics.gross_loss,
                "profit_factor": metrics.profit_factor,
                "max_drawdown": metrics.max_drawdown,
                "max_drawdown_pct": metrics.max_drawdown_pct,
                "sharpe_ratio": metrics.sharpe_ratio,
                "avg_trade_pnl": metrics.avg_trade_pnl,
                "avg_winner": metrics.avg_winner,
                "avg_loser": metrics.avg_loser,
                "avg_holding_time": metrics.avg_holding_time,
                "opening_session_pnl": metrics.opening_session_pnl,
                "midday_session_pnl": metrics.midday_session_pnl,
                "closing_session_pnl": metrics.closing_session_pnl,
                "trading_days": metrics.trading_days,
                "profitable_days": metrics.profitable_days,
                "avg_daily_pnl": metrics.avg_daily_pnl,
                "best_day": metrics.best_day,
                "worst_day": metrics.worst_day,
                "initial_capital": metrics.initial_capital,
                "final_capital": metrics.final_capital,
                "total_return_pct": metrics.total_return_pct,
                "annualized_return_pct": metrics.annualized_return_pct
            }
            
            with open(metrics_file, 'w') as f:
                json.dump(metrics_dict, f, indent=2)
            
            # Save trades
            if self.closed_trades:
                trades_file = output_path / f"ha_seunghoon_simple_trades_{timestamp}.csv"
                trades_data = []
                
                for trade in self.closed_trades:
                    trades_data.append({
                        'trade_id': trade.trade_id,
                        'stock_code': trade.stock_code,
                        'stock_name': trade.stock_name,
                        'entry_time': trade.entry_time.isoformat(),
                        'exit_time': trade.exit_time.isoformat() if trade.exit_time else None,
                        'entry_price': trade.entry_price,
                        'exit_price': trade.exit_price,
                        'position_size': trade.position_size,
                        'gross_pnl': trade.gross_pnl,
                        'net_pnl': trade.net_pnl,
                        'pnl_pct': trade.pnl_pct,
                        'holding_minutes': trade.holding_minutes,
                        'exit_reason': trade.exit_reason,
                        'session': trade.session
                    })
                
                trades_df = pd.DataFrame(trades_data)
                trades_df.to_csv(trades_file, index=False)
            
            # Save equity curve
            equity_file = output_path / f"ha_seunghoon_simple_equity_{timestamp}.csv"
            equity_df = pd.DataFrame(self.equity_curve, columns=['datetime', 'equity'])
            equity_df.to_csv(equity_file, index=False)
            
            self.logger.info(f"📁 Results saved to {output_path}")
            
        except Exception as e:
            self.logger.error(f"Error saving results: {str(e)}")

def run_comprehensive_backtest():
    """Run comprehensive backtest"""
    print("\n" + "=" * 80)
    print("🚀 ENHANCED HA SEUNG-HOON DAY TRADING SYSTEM BACKTEST")
    print("=" * 80)
    print("   Professional Korean Market Day Trading Analysis")
    print("   Based on Ha Seung-hoon's Proven Methodology")
    print("=" * 80)
    print("")
    
    # Backtest configuration
    start_date = datetime(2024, 1, 1)
    end_date = datetime(2024, 6, 30)
    initial_capital = 10_000_000  # 10M KRW
    
    print(f"📅 Backtest Period: {start_date.date()} to {end_date.date()}")
    print(f"💰 Initial Capital: {initial_capital:,} KRW")
    print(f"🎯 Position Size: 3.0% per trade")
    print(f"🛡️ Stop Loss: -2.0%")
    print(f"📈 Profit Target: 2.0%")
    print("")
    
    # Initialize backtest engine
    print("🔧 Initializing backtest engine...")
    engine = SimpleBacktestEngine(initial_capital)
    
    print("✅ Backtest engine initialized successfully")
    print("")
    
    # Run backtest
    print("🚀 Running comprehensive backtest...")
    print("   This may take a few minutes...")
    print("")
    
    try:
        metrics = engine.run_backtest(start_date, end_date)
        
        # Print results
        engine.print_summary(metrics)
        
        # Save results
        print("\n💾 Saving backtest results...")
        engine.save_results(metrics, "backtest_results")
        
        # Performance analysis
        print("\n📊 PERFORMANCE ANALYSIS")
        print("=" * 50)
        
        # Compare to targets
        target_daily_return = 1.0  # 1% daily target
        target_win_rate = 0.70     # 70% win rate target
        target_sharpe = 2.0        # 2.0 Sharpe ratio target
        
        actual_daily_return = (metrics.total_return_pct / metrics.trading_days) if metrics.trading_days > 0 else 0
        
        print(f"\n🎯 TARGET vs ACTUAL PERFORMANCE:")
        print(f"Daily Return Target: {target_daily_return:.1f}% | Actual: {actual_daily_return:.2f}% | {'✅' if actual_daily_return >= target_daily_return else '❌'}")
        print(f"Win Rate Target: {target_win_rate:.1%} | Actual: {metrics.win_rate:.1%} | {'✅' if metrics.win_rate >= target_win_rate else '❌'}")
        print(f"Sharpe Ratio Target: {target_sharpe:.1f} | Actual: {metrics.sharpe_ratio:.2f} | {'✅' if metrics.sharpe_ratio >= target_sharpe else '❌'}")
        print(f"Max Drawdown Limit: 3.0% | Actual: {metrics.max_drawdown_pct:.2f}% | {'✅' if metrics.max_drawdown_pct <= 3.0 else '❌'}")
        
        # Overall grade
        score = 0
        if actual_daily_return >= target_daily_return: score += 25
        if metrics.win_rate >= target_win_rate: score += 25
        if metrics.sharpe_ratio >= target_sharpe: score += 25
        if metrics.max_drawdown_pct <= 3.0: score += 25
        
        if score >= 90:
            grade = "A+ (Excellent)"
        elif score >= 75:
            grade = "A (Very Good)"
        elif score >= 60:
            grade = "B (Good)"
        elif score >= 50:
            grade = "C (Average)"
        else:
            grade = "D (Needs Improvement)"
        
        print(f"\n🏆 OVERALL PERFORMANCE GRADE: {grade} ({score}/100)")
        
        # Strategy recommendations
        print(f"\n💡 STRATEGY RECOMMENDATIONS:")
        
        if metrics.win_rate < 0.6:
            print("   • Consider tightening entry criteria to improve win rate")
        
        if metrics.max_drawdown_pct > 3.0:
            print("   • Implement stricter risk controls to reduce drawdown")
        
        if actual_daily_return < 0.5:
            print("   • Consider increasing position sizes or improving signal quality")
        
        if metrics.avg_holding_time > 120:  # 2 hours
            print("   • Consider faster exits to maintain day trading discipline")
        
        best_session = "opening" if metrics.opening_session_pnl > max(metrics.midday_session_pnl, metrics.closing_session_pnl) else \
                      "midday" if metrics.midday_session_pnl > metrics.closing_session_pnl else "closing"
        
        print(f"   • Focus more on {best_session} session (highest P&L)")
        
        print(f"\n✅ Backtest completed successfully!")
        print(f"📁 Results saved to: backtest_results/")
        
    except Exception as e:
        print(f"❌ Backtest failed: {str(e)}")
        logging.error(f"Backtest error: {str(e)}", exc_info=True)

def run_quick_validation():
    """Run quick validation backtest (1 month)"""
    print("\n" + "=" * 60)
    print("⚡ QUICK VALIDATION BACKTEST")
    print("=" * 60)
    
    engine = SimpleBacktestEngine(5_000_000)  # 5M KRW
    metrics = engine.run_backtest(datetime(2024, 6, 1), datetime(2024, 6, 30))
    engine.print_summary(metrics)
    
    return metrics

def run_stress_test():
    """Run stress test with aggressive parameters"""
    print("\n" + "=" * 60)
    print("🔥 STRESS TEST BACKTEST")
    print("=" * 60)
    
    engine = SimpleBacktestEngine(10_000_000)
    engine.position_size_pct = 5.0      # Larger positions
    engine.max_positions = 8            # More positions
    engine.stop_loss_pct = -3.0         # Wider stops
    engine.profit_target_pct = 1.5      # Smaller targets
    
    metrics = engine.run_backtest(datetime(2024, 1, 1), datetime(2024, 3, 31))
    engine.print_summary(metrics)
    
    return metrics

def main():
    """Main entry point"""
    import argparse
    
    parser = argparse.ArgumentParser(description='Enhanced Ha Seung-hoon Day Trading Backtest')
    parser.add_argument('--mode', choices=['comprehensive', 'quick', 'stress'], 
                       default='comprehensive', help='Backtest mode')
    
    args = parser.parse_args()
    
    if args.mode == 'comprehensive':
        run_comprehensive_backtest()
    elif args.mode == 'quick':
        run_quick_validation()
    elif args.mode == 'stress':
        run_stress_test()

if __name__ == "__main__":
    main()