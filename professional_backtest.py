#!/usr/bin/env python3
"""
Professional Ha Seung-hoon Day Trading Backtest System
Realistic Korean market simulation with proper calibration
"""

import logging
import json
import pandas as pd
import numpy as np
from datetime import datetime, timedelta, time
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
import warnings
warnings.filterwarnings('ignore')

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)

class TradingSession(Enum):
    OPENING = "opening"
    MIDDAY = "midday" 
    CLOSING = "closing"

class MarketRegime(Enum):
    BULL = "bull"
    BEAR = "bear"
    SIDEWAYS = "sideways"
    VOLATILE = "volatile"

@dataclass
class KoreanCosts:
    """Realistic Korean trading costs"""
    # Brokerage (negotiable, using competitive rates)
    brokerage_rate: float = 0.012  # 0.012% (competitive rate)
    min_brokerage: float = 1000    # 1,000 KRW minimum
    max_brokerage: float = 50000   # 50,000 KRW maximum
    
    # Government taxes
    securities_tax_rate: float = 0.0023  # 0.23% on sells
    
    # Market fees
    kospi_fee_rate: float = 0.000008     # 0.0008%
    kosdaq_fee_rate: float = 0.000015    # 0.0015%
    clearing_fee_rate: float = 0.000002  # 0.0002%
    
    # Slippage (market impact)
    base_slippage_bps: float = 1.5       # 1.5 bps base
    size_impact_factor: float = 0.1      # Additional impact per 10M KRW

@dataclass
class ProfessionalTrade:
    """Professional trade record with detailed metrics"""
    trade_id: str
    stock_code: str
    stock_name: str
    entry_time: datetime
    entry_price: float
    position_size: int
    position_value: float
    
    # Exit details
    exit_time: Optional[datetime] = None
    exit_price: Optional[float] = None
    exit_reason: str = "open"
    
    # P&L
    gross_pnl: float = 0.0
    net_pnl: float = 0.0
    pnl_pct: float = 0.0
    holding_minutes: float = 0.0
    
    # Costs
    entry_costs: float = 0.0
    exit_costs: float = 0.0
    total_costs: float = 0.0
    
    # Quality metrics
    session: str = "midday"
    signal_strength: float = 0.0
    market_regime: str = "sideways"
    
    @property
    def is_winner(self) -> bool:
        return self.net_pnl > 0
    
    @property
    def is_closed(self) -> bool:
        return self.exit_time is not None

@dataclass
class BacktestMetrics:
    """Comprehensive backtest metrics"""
    # Basic stats
    total_trades: int = 0
    winning_trades: int = 0
    losing_trades: int = 0
    win_rate: float = 0.0
    
    # P&L
    total_pnl: float = 0.0
    gross_profit: float = 0.0
    gross_loss: float = 0.0
    profit_factor: float = 0.0
    
    # Costs
    total_costs: float = 0.0
    cost_pct_of_volume: float = 0.0
    
    # Risk
    max_drawdown: float = 0.0
    max_drawdown_pct: float = 0.0
    sharpe_ratio: float = 0.0
    
    # Performance
    initial_capital: float = 0.0
    final_capital: float = 0.0
    total_return_pct: float = 0.0
    annualized_return_pct: float = 0.0
    
    # Daily
    trading_days: int = 0
    profitable_days: int = 0
    avg_daily_pnl: float = 0.0
    best_day: float = 0.0
    worst_day: float = 0.0

class ProfessionalBacktestEngine:
    """
    Professional backtesting engine with realistic Korean market simulation
    """
    
    def __init__(self, initial_capital: float = 10_000_000):
        self.initial_capital = initial_capital
        self.current_capital = initial_capital
        self.current_positions: Dict[str, ProfessionalTrade] = {}
        self.closed_trades: List[ProfessionalTrade] = []
        self.daily_pnl: List[float] = []
        self.equity_curve: List[Tuple[datetime, float]] = []
        
        # Trading parameters
        self.position_size_pct = 2.5  # Conservative 2.5%
        self.max_positions = 4        # Max 4 positions
        self.stop_loss_pct = -1.8     # -1.8% stop
        self.profit_target_pct = 2.2  # 2.2% target
        
        # Korean costs
        self.costs = KoreanCosts()
        
        # Market state
        self.current_regime = MarketRegime.SIDEWAYS
        self.volatility_factor = 1.0
        
        # Korean stocks with realistic parameters
        self.korean_stocks = [
            # (code, name, base_price, daily_vol, avg_volume_krw)
            ("005930", "Samsung Electronics", 70000, 0.025, 500_000_000_000),
            ("000660", "SK Hynix", 120000, 0.035, 200_000_000_000),
            ("035420", "NAVER", 180000, 0.030, 150_000_000_000),
            ("051910", "LG Chem", 450000, 0.028, 100_000_000_000),
            ("006400", "Samsung SDI", 280000, 0.040, 80_000_000_000),
            ("035720", "Kakao", 45000, 0.045, 120_000_000_000),
            ("068270", "Celltrion", 180000, 0.032, 90_000_000_000),
            ("207940", "Samsung Biologics", 850000, 0.038, 70_000_000_000)
        ]
        
        self.logger = logging.getLogger("professional_backtest")
    
    def calculate_realistic_costs(self, position_value: float, is_sell: bool = False) -> float:
        """Calculate realistic Korean trading costs"""
        total_cost = 0.0
        
        # Brokerage fee
        brokerage = position_value * self.costs.brokerage_rate
        brokerage = max(self.costs.min_brokerage, min(brokerage, self.costs.max_brokerage))
        total_cost += brokerage
        
        # Securities tax (sell only)
        if is_sell:
            total_cost += position_value * self.costs.securities_tax_rate
        
        # Market fees (simplified)
        total_cost += position_value * (self.costs.kospi_fee_rate + self.costs.clearing_fee_rate)
        
        # Slippage based on position size
        size_factor = position_value / 10_000_000  # Per 10M KRW
        slippage_bps = self.costs.base_slippage_bps + (size_factor * self.costs.size_impact_factor)
        slippage = position_value * (slippage_bps / 10000)
        total_cost += slippage
        
        return total_cost
    
    def generate_realistic_signal(self, trading_date: datetime, session: TradingSession) -> Optional[Dict]:
        """Generate realistic trading signal"""
        
        # Session-based signal probability (calibrated for realism)
        base_probabilities = {
            TradingSession.OPENING: 0.08,   # 8% chance
            TradingSession.MIDDAY: 0.04,    # 4% chance  
            TradingSession.CLOSING: 0.06    # 6% chance
        }
        
        # Market regime adjustment
        regime_multipliers = {
            MarketRegime.BULL: 1.2,
            MarketRegime.BEAR: 0.8,
            MarketRegime.SIDEWAYS: 1.0,
            MarketRegime.VOLATILE: 1.4
        }
        
        signal_prob = base_probabilities[session] * regime_multipliers[self.current_regime]
        
        if np.random.random() > signal_prob:
            return None
        
        # Select random stock
        stock_idx = np.random.randint(0, len(self.korean_stocks))
        stock_info = self.korean_stocks[stock_idx]
        code, name, base_price, volatility, avg_volume = stock_info
        
        # Generate realistic price with regime bias
        regime_bias = {
            MarketRegime.BULL: np.random.uniform(0.002, 0.008),
            MarketRegime.BEAR: np.random.uniform(-0.008, -0.002),
            MarketRegime.SIDEWAYS: np.random.uniform(-0.003, 0.003),
            MarketRegime.VOLATILE: np.random.uniform(-0.015, 0.015)
        }
        
        price_change = regime_bias[self.current_regime]
        current_price = base_price * (1 + price_change)
        
        # Signal strength (affects position sizing)
        strength = np.random.uniform(0.6, 0.9)
        
        return {
            'stock_code': code,
            'stock_name': name,
            'entry_price': current_price,
            'strength': strength,
            'session': session,
            'volatility': volatility
        }
    
    def process_signal(self, signal: Dict, trading_date: datetime):
        """Process trading signal with realistic execution"""
        try:
            # Check position limits
            if len(self.current_positions) >= self.max_positions:
                return
            
            if signal['stock_code'] in self.current_positions:
                return
            
            # Dynamic position sizing based on signal strength
            base_size = self.position_size_pct
            strength_multiplier = 0.7 + (signal['strength'] - 0.6) * 1.0  # 0.7 to 1.3x
            adjusted_size = base_size * strength_multiplier
            adjusted_size = min(adjusted_size, 4.0)  # Cap at 4%
            
            # Calculate position
            position_value = self.current_capital * (adjusted_size / 100)
            shares = int(position_value / signal['entry_price'])
            
            if shares < 1:
                return
            
            actual_position_value = shares * signal['entry_price']
            
            # Calculate entry costs
            entry_costs = self.calculate_realistic_costs(actual_position_value, is_sell=False)
            
            # Check capital availability
            total_required = actual_position_value + entry_costs
            if total_required > self.current_capital:
                return
            
            # Create trade
            session_offset = {
                TradingSession.OPENING: np.random.randint(0, 60),
                TradingSession.MIDDAY: np.random.randint(180, 240),
                TradingSession.CLOSING: np.random.randint(300, 360)
            }.get(signal['session'], 180)
            
            entry_time = trading_date.replace(hour=9, minute=0) + timedelta(minutes=session_offset)
            
            trade = ProfessionalTrade(
                trade_id=f"{signal['stock_code']}_{trading_date.strftime('%Y%m%d')}_{signal['session'].value}_{len(self.closed_trades)}",
                stock_code=signal['stock_code'],
                stock_name=signal['stock_name'],
                entry_time=entry_time,
                entry_price=signal['entry_price'],
                position_size=shares,
                position_value=actual_position_value,
                entry_costs=entry_costs,
                session=signal['session'].value,
                signal_strength=signal['strength'],
                market_regime=self.current_regime.value
            )
            
            # Update capital
            self.current_capital -= total_required
            
            # Add to positions
            self.current_positions[signal['stock_code']] = trade
            
            self.logger.debug(f"📈 Position opened: {signal['stock_code']} - {shares} shares @ {signal['entry_price']:.0f}")
            
        except Exception as e:
            self.logger.error(f"Error processing signal: {str(e)}")
    
    def manage_positions(self, trading_date: datetime):
        """Manage positions with realistic price movements"""
        try:
            positions_to_close = []
            
            for stock_code, trade in self.current_positions.items():
                # Get stock volatility
                stock_info = next((s for s in self.korean_stocks if s[0] == stock_code), None)
                if not stock_info:
                    continue
                
                _, _, base_price, volatility, _ = stock_info
                
                # Realistic price simulation
                holding_minutes = (trading_date - trade.entry_time).total_seconds() / 60
                
                # Mean reversion factor (prices tend to revert)
                mean_reversion = -0.1 * ((trade.entry_price - base_price) / base_price)
                
                # Random walk with regime bias
                regime_drift = {
                    "bull": np.random.normal(0.0005, volatility/100),
                    "bear": np.random.normal(-0.0005, volatility/100),
                    "sideways": np.random.normal(0, volatility/100 * 0.8),
                    "volatile": np.random.normal(0, volatility/100 * 1.3)
                }.get(trade.market_regime, 0)
                
                # Time decay (intraday mean reversion)
                time_decay = min(holding_minutes / 240, 1.0) * 0.05  # 5% max reversion over 4 hours
                
                # Combined price change
                total_change = regime_drift + mean_reversion * time_decay + np.random.normal(0, volatility/200)
                current_price = trade.entry_price * (1 + total_change)
                
                # Ensure reasonable bounds
                current_price = max(current_price, trade.entry_price * 0.92)  # Max 8% loss
                current_price = min(current_price, trade.entry_price * 1.08)  # Max 8% gain
                
                # Exit conditions
                should_close = False
                exit_reason = ""
                
                # Stop loss
                if current_price <= trade.entry_price * (1 + self.stop_loss_pct / 100):
                    should_close = True
                    exit_reason = "stop_loss"
                    current_price = trade.entry_price * (1 + self.stop_loss_pct / 100)
                
                # Profit target
                elif current_price >= trade.entry_price * (1 + self.profit_target_pct / 100):
                    should_close = True
                    exit_reason = "profit_target"
                
                # Time limits (session-based)
                max_holding = {
                    "opening": 90,
                    "midday": 150,
                    "closing": 60
                }.get(trade.session, 120)
                
                if holding_minutes > max_holding:
                    should_close = True
                    exit_reason = "time_limit"
                
                # Random market exit (simulates news, etc.)
                elif np.random.random() < 0.015:  # 1.5% chance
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
        """Close position with realistic cost calculation"""
        try:
            if stock_code not in self.current_positions:
                return
            
            trade = self.current_positions[stock_code]
            
            # Calculate exit costs
            exit_costs = self.calculate_realistic_costs(trade.position_value, is_sell=True)
            
            # Calculate P&L
            gross_pnl = (exit_price - trade.entry_price) * trade.position_size
            total_costs = trade.entry_costs + exit_costs
            net_pnl = gross_pnl - total_costs
            
            # Update trade
            trade.exit_time = exit_time
            trade.exit_price = exit_price
            trade.exit_reason = exit_reason
            trade.gross_pnl = gross_pnl
            trade.net_pnl = net_pnl
            trade.pnl_pct = (net_pnl / trade.position_value) * 100
            trade.holding_minutes = (exit_time - trade.entry_time).total_seconds() / 60
            trade.exit_costs = exit_costs
            trade.total_costs = total_costs
            
            # Update capital
            self.current_capital += trade.position_value + net_pnl
            
            # Move to closed trades
            self.closed_trades.append(trade)
            del self.current_positions[stock_code]
            
            self.logger.debug(f"📉 Position closed: {stock_code} - P&L: {net_pnl:.0f} KRW ({trade.pnl_pct:.2f}%) - {exit_reason}")
            
        except Exception as e:
            self.logger.error(f"Error closing position {stock_code}: {str(e)}")
    
    def update_market_regime(self):
        """Update market regime with persistence"""
        # Regime transition probabilities (realistic persistence)
        transitions = {
            MarketRegime.BULL: [0.85, 0.05, 0.08, 0.02],      # Stay bull, to bear, sideways, volatile
            MarketRegime.BEAR: [0.05, 0.85, 0.08, 0.02],      # To bull, stay bear, sideways, volatile
            MarketRegime.SIDEWAYS: [0.15, 0.15, 0.65, 0.05],  # To bull, bear, stay sideways, volatile
            MarketRegime.VOLATILE: [0.20, 0.20, 0.40, 0.20]   # To bull, bear, sideways, stay volatile
        }
        
        probs = transitions.get(self.current_regime, [0.25, 0.25, 0.25, 0.25])
        regimes = [MarketRegime.BULL, MarketRegime.BEAR, MarketRegime.SIDEWAYS, MarketRegime.VOLATILE]
        regime_idx = np.random.choice(len(regimes), p=probs)
        self.current_regime = regimes[regime_idx]
    
    def simulate_trading_day(self, trading_date: datetime) -> float:
        """Simulate realistic trading day"""
        try:
            daily_start_capital = self.current_capital
            
            # Close overnight positions
            self.close_overnight_positions()
            
            # Update market regime
            self.update_market_regime()
            
            # Trade each session
            for session in [TradingSession.OPENING, TradingSession.MIDDAY, TradingSession.CLOSING]:
                # Generate signals
                for _ in range(3):  # Max 3 signal checks per session
                    signal = self.generate_realistic_signal(trading_date, session)
                    if signal:
                        self.process_signal(signal, trading_date)
                
                # Manage positions
                self.manage_positions(trading_date)
            
            # Mandatory EOD closure
            self.close_eod_positions(trading_date)
            
            return self.current_capital - daily_start_capital
            
        except Exception as e:
            self.logger.error(f"Error in trading day {trading_date.date()}: {str(e)}")
            return 0.0
    
    def close_overnight_positions(self):
        """Close overnight positions"""
        positions_to_close = list(self.current_positions.keys())
        for stock_code in positions_to_close:
            # Small overnight gap
            gap_factor = np.random.uniform(0.999, 1.001)
            exit_price = self.current_positions[stock_code].entry_price * gap_factor
            self.close_position(stock_code, exit_price, "overnight_close", datetime.now())
    
    def close_eod_positions(self, trading_date: datetime):
        """Close end-of-day positions"""
        eod_time = trading_date.replace(hour=15, minute=15)
        positions_to_close = list(self.current_positions.keys())
        
        for stock_code in positions_to_close:
            # EOD pricing
            eod_factor = np.random.uniform(0.9995, 1.0005)
            exit_price = self.current_positions[stock_code].entry_price * eod_factor
            self.close_position(stock_code, exit_price, "eod_mandatory", eod_time)
    
    def generate_trading_days(self, start_date: datetime, end_date: datetime) -> List[datetime]:
        """Generate Korean trading days"""
        dates = pd.date_range(start=start_date, end=end_date, freq='D')
        trading_days = []
        
        for date in dates:
            # Skip weekends
            if date.weekday() >= 5:
                continue
            
            # Skip major Korean holidays (simplified)
            if date.strftime("%m-%d") in ["01-01", "02-10", "03-01", "05-05", "08-15", "10-03", "12-25"]:
                continue
            
            trading_days.append(date)
        
        return trading_days
    
    def run_backtest(self, start_date: datetime, end_date: datetime) -> BacktestMetrics:
        """Run professional backtest"""
        try:
            self.logger.info("🚀 Starting Professional Ha Seung-hoon Day Trading Backtest")
            
            trading_days = self.generate_trading_days(start_date, end_date)
            total_days = len(trading_days)
            
            self.logger.info(f"📅 Backtesting {total_days} trading days")
            
            # Initialize
            self.equity_curve.append((start_date, self.current_capital))
            
            for day_num, trading_date in enumerate(trading_days, 1):
                # Progress
                if day_num % 50 == 0 or day_num == total_days:
                    progress = (day_num / total_days) * 100
                    self.logger.info(f"📊 Progress: {progress:.1f}% ({day_num}/{total_days} days)")
                
                # Simulate day
                daily_pnl = self.simulate_trading_day(trading_date)
                self.daily_pnl.append(daily_pnl)
                
                # Update equity curve
                self.equity_curve.append((trading_date, self.current_capital))
                
                # Risk check
                if self.current_capital <= self.initial_capital * 0.5:
                    self.logger.warning(f"⚠️ Capital dropped to 50% - Stopping at {trading_date.date()}")
                    break
            
            # Calculate metrics
            metrics = self.calculate_metrics()
            
            self.logger.info("✅ Professional backtest completed")
            return metrics
            
        except Exception as e:
            self.logger.error(f"Backtest error: {str(e)}", exc_info=True)
            raise 
   
    def calculate_metrics(self) -> BacktestMetrics:
        """Calculate comprehensive metrics"""
        try:
            metrics = BacktestMetrics()
            
            if not self.closed_trades:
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
            
            # Cost analysis
            metrics.total_costs = sum(t.total_costs for t in self.closed_trades)
            total_volume = sum(t.position_value for t in self.closed_trades)
            metrics.cost_pct_of_volume = (metrics.total_costs / total_volume) * 100 if total_volume > 0 else 0
            
            # Capital metrics
            metrics.initial_capital = self.initial_capital
            metrics.final_capital = self.current_capital
            metrics.total_return_pct = ((self.current_capital - self.initial_capital) / self.initial_capital) * 100
            
            # Annualized return
            if self.daily_pnl:
                days = len(self.daily_pnl)
                years = days / 252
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
            
            # Sharpe ratio
            if self.daily_pnl and np.std(self.daily_pnl) > 0:
                metrics.sharpe_ratio = (np.mean(self.daily_pnl) / np.std(self.daily_pnl)) * np.sqrt(252)
            
            # Daily metrics
            metrics.trading_days = len(self.daily_pnl)
            metrics.profitable_days = len([d for d in self.daily_pnl if d > 0])
            metrics.avg_daily_pnl = np.mean(self.daily_pnl) if self.daily_pnl else 0
            metrics.best_day = max(self.daily_pnl) if self.daily_pnl else 0
            metrics.worst_day = min(self.daily_pnl) if self.daily_pnl else 0
            
            return metrics
            
        except Exception as e:
            self.logger.error(f"Error calculating metrics: {str(e)}")
            return BacktestMetrics()
    
    def print_results(self, metrics: BacktestMetrics):
        """Print professional backtest results"""
        print("\n" + "=" * 100)
        print("🚀 PROFESSIONAL HA SEUNG-HOON DAY TRADING BACKTEST RESULTS")
        print("   Realistic Korean Market Simulation with Proper Calibration")
        print("=" * 100)
        
        years = metrics.trading_days / 252 if metrics.trading_days > 0 else 1
        print(f"\n📅 Period: {metrics.trading_days} trading days ({years:.1f} years)")
        print(f"💰 Initial Capital: {metrics.initial_capital:,.0f} KRW")
        print(f"💰 Final Capital: {metrics.final_capital:,.0f} KRW")
        print(f"📈 Total Return: {metrics.total_return_pct:.2f}%")
        print(f"📈 Annualized Return: {metrics.annualized_return_pct:.2f}%")
        
        print(f"\n📊 TRADING STATISTICS")
        print(f"Total Trades: {metrics.total_trades:,}")
        trades_per_day = metrics.total_trades/metrics.trading_days if metrics.trading_days > 0 else 0
        print(f"Trades per Day: {trades_per_day:.1f}")
        print(f"Winning Trades: {metrics.winning_trades:,}")
        print(f"Losing Trades: {metrics.losing_trades:,}")
        print(f"Win Rate: {metrics.win_rate:.1%}")
        print(f"Profit Factor: {metrics.profit_factor:.2f}")
        
        print(f"\n💰 P&L ANALYSIS")
        print(f"Total P&L: {metrics.total_pnl:,.0f} KRW")
        print(f"Gross Profit: {metrics.gross_profit:,.0f} KRW")
        print(f"Gross Loss: {metrics.gross_loss:,.0f} KRW")
        
        if metrics.total_trades > 0:
            avg_trade = metrics.total_pnl / metrics.total_trades
            avg_winner = metrics.gross_profit / metrics.winning_trades if metrics.winning_trades > 0 else 0
            avg_loser = metrics.gross_loss / metrics.losing_trades if metrics.losing_trades > 0 else 0
            print(f"Average Trade: {avg_trade:,.0f} KRW")
            print(f"Average Winner: {avg_winner:,.0f} KRW")
            print(f"Average Loser: {avg_loser:,.0f} KRW")
        
        print(f"\n💸 COST ANALYSIS")
        print(f"Total Trading Costs: {metrics.total_costs:,.0f} KRW")
        print(f"Cost as % of Volume: {metrics.cost_pct_of_volume:.3f}%")
        print(f"Cost Impact on Returns: {(metrics.total_costs/metrics.initial_capital)*100:.2f}%")
        
        print(f"\n⚠️ RISK METRICS")
        print(f"Maximum Drawdown: {metrics.max_drawdown:,.0f} KRW ({metrics.max_drawdown_pct:.2f}%)")
        print(f"Sharpe Ratio: {metrics.sharpe_ratio:.2f}")
        
        print(f"\n📅 DAILY PERFORMANCE")
        print(f"Trading Days: {metrics.trading_days:,}")
        print(f"Profitable Days: {metrics.profitable_days:,}")
        print(f"Daily Win Rate: {(metrics.profitable_days/metrics.trading_days)*100:.1f}%")
        print(f"Average Daily P&L: {metrics.avg_daily_pnl:,.0f} KRW")
        print(f"Best Day: {metrics.best_day:,.0f} KRW")
        print(f"Worst Day: {metrics.worst_day:,.0f} KRW")
        
        # Session analysis
        if self.closed_trades:
            session_stats = {}
            for trade in self.closed_trades:
                session = trade.session
                if session not in session_stats:
                    session_stats[session] = {'trades': 0, 'pnl': 0.0}
                session_stats[session]['trades'] += 1
                session_stats[session]['pnl'] += trade.net_pnl
            
            print(f"\n🕐 SESSION BREAKDOWN")
            for session, stats in session_stats.items():
                pct = (stats['pnl'] / metrics.total_pnl * 100) if metrics.total_pnl != 0 else 0
                print(f"{session.title()} Session: {stats['pnl']:,.0f} KRW ({stats['trades']} trades, {pct:.1f}%)")
        
        # Quality analysis
        if self.closed_trades:
            avg_strength = np.mean([t.signal_strength for t in self.closed_trades])
            avg_holding = np.mean([t.holding_minutes for t in self.closed_trades])
            
            print(f"\n🎯 QUALITY METRICS")
            print(f"Average Signal Strength: {avg_strength:.2f}")
            print(f"Average Holding Time: {avg_holding:.1f} minutes")
        
        # Performance grade
        print(f"\n🏆 PERFORMANCE ASSESSMENT")
        
        # Realistic targets for Korean day trading
        target_annual_return = 12.0
        target_win_rate = 0.55
        target_sharpe = 1.5
        target_max_dd = 5.0
        
        score = 0
        if metrics.annualized_return_pct >= target_annual_return: score += 25
        if metrics.win_rate >= target_win_rate: score += 25
        if metrics.sharpe_ratio >= target_sharpe: score += 25
        if metrics.max_drawdown_pct <= target_max_dd: score += 25
        
        grade = "A+" if score >= 90 else "A" if score >= 75 else "B" if score >= 60 else "C" if score >= 50 else "D"
        
        print(f"Annual Return Target: {target_annual_return:.1f}% | Actual: {metrics.annualized_return_pct:.2f}% | {'✅' if metrics.annualized_return_pct >= target_annual_return else '❌'}")
        print(f"Win Rate Target: {target_win_rate:.1%} | Actual: {metrics.win_rate:.1%} | {'✅' if metrics.win_rate >= target_win_rate else '❌'}")
        print(f"Sharpe Ratio Target: {target_sharpe:.1f} | Actual: {metrics.sharpe_ratio:.2f} | {'✅' if metrics.sharpe_ratio >= target_sharpe else '❌'}")
        print(f"Max Drawdown Limit: {target_max_dd:.1f}% | Actual: {metrics.max_drawdown_pct:.2f}% | {'✅' if metrics.max_drawdown_pct <= target_max_dd else '❌'}")
        
        print(f"\n🏆 OVERALL GRADE: {grade} ({score}/100)")
        
        print("\n" + "=" * 100)
    
    def save_results(self, metrics: BacktestMetrics, output_dir: str = "professional_backtest_results"):
        """Save professional backtest results"""
        try:
            output_path = Path(output_dir)
            output_path.mkdir(exist_ok=True)
            
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            
            # Save metrics
            metrics_file = output_path / f"professional_metrics_{timestamp}.json"
            metrics_dict = {
                "total_trades": metrics.total_trades,
                "winning_trades": metrics.winning_trades,
                "losing_trades": metrics.losing_trades,
                "win_rate": metrics.win_rate,
                "total_pnl": metrics.total_pnl,
                "gross_profit": metrics.gross_profit,
                "gross_loss": metrics.gross_loss,
                "profit_factor": metrics.profit_factor,
                "total_costs": metrics.total_costs,
                "cost_pct_of_volume": metrics.cost_pct_of_volume,
                "max_drawdown": metrics.max_drawdown,
                "max_drawdown_pct": metrics.max_drawdown_pct,
                "sharpe_ratio": metrics.sharpe_ratio,
                "initial_capital": metrics.initial_capital,
                "final_capital": metrics.final_capital,
                "total_return_pct": metrics.total_return_pct,
                "annualized_return_pct": metrics.annualized_return_pct,
                "trading_days": metrics.trading_days,
                "profitable_days": metrics.profitable_days,
                "avg_daily_pnl": metrics.avg_daily_pnl,
                "best_day": metrics.best_day,
                "worst_day": metrics.worst_day
            }
            
            with open(metrics_file, 'w') as f:
                json.dump(metrics_dict, f, indent=2)
            
            # Save trades
            if self.closed_trades:
                trades_file = output_path / f"professional_trades_{timestamp}.csv"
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
                        'position_value': trade.position_value,
                        'gross_pnl': trade.gross_pnl,
                        'net_pnl': trade.net_pnl,
                        'pnl_pct': trade.pnl_pct,
                        'holding_minutes': trade.holding_minutes,
                        'exit_reason': trade.exit_reason,
                        'entry_costs': trade.entry_costs,
                        'exit_costs': trade.exit_costs,
                        'total_costs': trade.total_costs,
                        'session': trade.session,
                        'signal_strength': trade.signal_strength,
                        'market_regime': trade.market_regime
                    })
                
                trades_df = pd.DataFrame(trades_data)
                trades_df.to_csv(trades_file, index=False)
            
            # Save equity curve
            equity_file = output_path / f"professional_equity_{timestamp}.csv"
            equity_df = pd.DataFrame(self.equity_curve, columns=['datetime', 'equity'])
            equity_df.to_csv(equity_file, index=False)
            
            self.logger.info(f"📁 Results saved to {output_path}")
            
        except Exception as e:
            self.logger.error(f"Error saving results: {str(e)}")

# Main execution functions
def run_professional_6month():
    """Run professional 6-month backtest"""
    print("\n" + "=" * 100)
    print("🚀 PROFESSIONAL HA SEUNG-HOON DAY TRADING BACKTEST")
    print("   Realistic Korean Market Simulation")
    print("=" * 100)
    
    start_date = datetime(2024, 1, 1)
    end_date = datetime(2024, 6, 30)
    initial_capital = 10_000_000
    
    print(f"📅 Period: {start_date.date()} to {end_date.date()}")
    print(f"💰 Initial Capital: {initial_capital:,} KRW")
    print(f"🎯 Conservative Parameters: 2.5% position size, 4 max positions")
    print(f"💸 Realistic Costs: Korean brokerage, taxes, slippage")
    print("")
    
    engine = ProfessionalBacktestEngine(initial_capital)
    metrics = engine.run_backtest(start_date, end_date)
    
    engine.print_results(metrics)
    engine.save_results(metrics)
    
    return metrics

def run_professional_1year():
    """Run professional 1-year backtest"""
    print("\n" + "=" * 100)
    print("🚀 PROFESSIONAL 1-YEAR HA SEUNG-HOON DAY TRADING BACKTEST")
    print("   Extended Realistic Korean Market Simulation")
    print("=" * 100)
    
    start_date = datetime(2023, 1, 1)
    end_date = datetime(2023, 12, 31)
    initial_capital = 20_000_000
    
    engine = ProfessionalBacktestEngine(initial_capital)
    metrics = engine.run_backtest(start_date, end_date)
    
    engine.print_results(metrics)
    engine.save_results(metrics, "professional_1year_results")
    
    return metrics

def run_professional_3year():
    """Run professional 3-year backtest"""
    print("\n" + "=" * 100)
    print("🚀 PROFESSIONAL 3-YEAR HA SEUNG-HOON DAY TRADING BACKTEST")
    print("   Long-term Realistic Korean Market Simulation")
    print("=" * 100)
    
    start_date = datetime(2021, 1, 1)
    end_date = datetime(2023, 12, 31)
    initial_capital = 50_000_000
    
    engine = ProfessionalBacktestEngine(initial_capital)
    metrics = engine.run_backtest(start_date, end_date)
    
    engine.print_results(metrics)
    engine.save_results(metrics, "professional_3year_results")
    
    return metrics

if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description='Professional Ha Seung-hoon Day Trading Backtest')
    parser.add_argument('--period', choices=['6month', '1year', '3year'], 
                       default='6month', help='Backtest period')
    
    args = parser.parse_args()
    
    if args.period == '6month':
        run_professional_6month()
    elif args.period == '1year':
        run_professional_1year()
    elif args.period == '3year':
        run_professional_3year()