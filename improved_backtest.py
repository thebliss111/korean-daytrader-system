#!/usr/bin/env python3
"""
Improved Enhanced Ha Seung-hoon Day Trading System Backtest
Includes realistic Korean trading costs, taxes, and enhanced features
"""

import logging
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

class MarketRegime(Enum):
    BULL = "bull"
    BEAR = "bear"
    SIDEWAYS = "sideways"
    VOLATILE = "volatile"

@dataclass
class KoreanTradingCosts:
    """Realistic Korean stock trading costs"""
    # Brokerage fees (varies by broker, using mid-range)
    brokerage_fee_pct: float = 0.015  # 0.015% (0.00015)
    min_brokerage_fee: float = 1000   # Minimum 1,000 KRW
    max_brokerage_fee: float = 100000 # Maximum 100,000 KRW
    
    # Government taxes and fees
    securities_transaction_tax_pct: float = 0.23  # 0.23% on sell only
    financial_investment_income_tax_pct: float = 0.22  # 22% on profits > 50M KRW annually
    local_income_tax_pct: float = 0.022  # 2.2% additional on profits > 50M KRW
    
    # Market fees
    kospi_fee_pct: float = 0.0008  # 0.0008% KOSPI fee
    kosdaq_fee_pct: float = 0.0015  # 0.0015% KOSDAQ fee
    clearing_fee_pct: float = 0.0002  # 0.0002% clearing fee
    
    # Day trading specific
    pattern_day_trader_margin: float = 0.25  # 25% margin requirement
    overnight_interest_rate: float = 0.035  # 3.5% annual for margin
    
    # Slippage (market impact)
    small_order_slippage_bps: float = 2.0   # 2 basis points for < 10M KRW
    medium_order_slippage_bps: float = 5.0  # 5 basis points for 10-50M KRW
    large_order_slippage_bps: float = 10.0  # 10 basis points for > 50M KRW

@dataclass
class EnhancedSignal:
    """Enhanced trading signal with more parameters"""
    stock_code: str
    stock_name: str
    entry_price: float
    signal_type: str
    session: TradingSession
    confidence: float = 0.8
    strength: float = 0.8
    
    # Enhanced parameters
    volume_surge_pct: float = 0.0
    price_momentum: float = 0.0
    market_regime: MarketRegime = MarketRegime.SIDEWAYS
    sector_strength: float = 0.0
    relative_strength: float = 0.0
    
    # Risk parameters
    volatility_score: float = 0.5
    liquidity_score: float = 0.5
    news_sentiment: float = 0.0

@dataclass
class EnhancedTrade:
    """Enhanced trade record with detailed cost breakdown"""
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
    
    # P&L breakdown
    gross_pnl: float = 0.0
    net_pnl: float = 0.0
    pnl_pct: float = 0.0
    holding_minutes: float = 0.0
    
    # Detailed cost breakdown
    entry_brokerage: float = 0.0
    exit_brokerage: float = 0.0
    entry_slippage: float = 0.0
    exit_slippage: float = 0.0
    securities_tax: float = 0.0
    market_fees: float = 0.0
    total_costs: float = 0.0
    
    # Enhanced metrics
    session: str = "midday"
    market_regime: str = "sideways"
    signal_quality: float = 0.0
    execution_quality: float = 0.0
    
    @property
    def is_winner(self) -> bool:
        return self.net_pnl > 0
    
    @property
    def is_closed(self) -> bool:
        return self.exit_time is not None
    
    @property
    def cost_ratio(self) -> float:
        """Total costs as percentage of position value"""
        return (self.total_costs / self.position_value) * 100 if self.position_value > 0 else 0

@dataclass
class EnhancedMetrics:
    """Enhanced backtest metrics with detailed analysis"""
    # Basic metrics
    total_trades: int = 0
    winning_trades: int = 0
    losing_trades: int = 0
    win_rate: float = 0.0
    
    # P&L metrics
    total_pnl: float = 0.0
    gross_profit: float = 0.0
    gross_loss: float = 0.0
    profit_factor: float = 0.0
    
    # Cost analysis
    total_costs: float = 0.0
    total_brokerage: float = 0.0
    total_taxes: float = 0.0
    total_slippage: float = 0.0
    cost_ratio_pct: float = 0.0
    
    # Risk metrics
    max_drawdown: float = 0.0
    max_drawdown_pct: float = 0.0
    sharpe_ratio: float = 0.0
    sortino_ratio: float = 0.0
    calmar_ratio: float = 0.0
    
    # Efficiency metrics
    avg_trade_pnl: float = 0.0
    avg_winner: float = 0.0
    avg_loser: float = 0.0
    avg_holding_time: float = 0.0
    
    # Session breakdown
    opening_session_pnl: float = 0.0
    midday_session_pnl: float = 0.0
    closing_session_pnl: float = 0.0
    
    # Daily metrics
    trading_days: int = 0
    profitable_days: int = 0
    avg_daily_pnl: float = 0.0
    best_day: float = 0.0
    worst_day: float = 0.0
    
    # Capital metrics
    initial_capital: float = 0.0
    final_capital: float = 0.0
    total_return_pct: float = 0.0
    annualized_return_pct: float = 0.0
    
    # Tax metrics
    annual_profit_subject_to_tax: float = 0.0
    estimated_tax_liability: float = 0.0
    after_tax_return_pct: float = 0.0

class ImprovedBacktestEngine:
    """
    Improved backtesting engine with realistic Korean trading costs
    and enhanced features for professional analysis
    """
    
    def __init__(self, initial_capital: float = 10_000_000):
        self.initial_capital = initial_capital
        self.current_capital = initial_capital
        self.current_positions: Dict[str, EnhancedTrade] = {}
        self.closed_trades: List[EnhancedTrade] = []
        self.daily_pnl: List[float] = []
        self.equity_curve: List[Tuple[datetime, float]] = []
        
        # Enhanced trading parameters
        self.position_size_pct = 3.0
        self.max_positions = 5
        self.stop_loss_pct = -2.0
        self.profit_target_pct = 2.0
        
        # Korean trading costs
        self.costs = KoreanTradingCosts()
        
        # Enhanced features
        self.market_regime = MarketRegime.SIDEWAYS
        self.volatility_adjustment = 1.0
        self.sector_rotation = {}
        
        # Session stats
        self.session_stats = {
            TradingSession.OPENING: {"trades": 0, "pnl": 0.0, "costs": 0.0},
            TradingSession.MIDDAY: {"trades": 0, "pnl": 0.0, "costs": 0.0},
            TradingSession.CLOSING: {"trades": 0, "pnl": 0.0, "costs": 0.0}
        }
        
        # Korean stock universe with realistic characteristics
        self.korean_stocks = [
            ("005930", "Samsung Electronics", "KOSPI", "Technology", 70000, 1.5),
            ("000660", "SK Hynix", "KOSPI", "Technology", 120000, 2.2),
            ("035420", "NAVER", "KOSPI", "Technology", 180000, 2.8),
            ("051910", "LG Chem", "KOSPI", "Chemical", 450000, 2.0),
            ("006400", "Samsung SDI", "KOSPI", "Battery", 280000, 3.2),
            ("035720", "Kakao", "KOSPI", "Technology", 45000, 3.5),
            ("068270", "Celltrion", "KOSPI", "Bio", 180000, 2.5),
            ("323410", "Kakao Bank", "KOSDAQ", "Finance", 25000, 4.0),
            ("207940", "Samsung Biologics", "KOSPI", "Bio", 850000, 2.8),
            ("096770", "SK Innovation", "KOSPI", "Energy", 90000, 2.2)
        ]
        
        self.logger = logging.getLogger("improved_backtest")
    
    def calculate_trading_costs(self, position_value: float, is_sell: bool = False, 
                              market_type: str = "KOSPI") -> Dict[str, float]:
        """Calculate realistic Korean trading costs"""
        costs = {}
        
        # Brokerage fee
        brokerage = position_value * (self.costs.brokerage_fee_pct / 100)
        brokerage = max(self.costs.min_brokerage_fee, 
                       min(brokerage, self.costs.max_brokerage_fee))
        costs['brokerage'] = brokerage
        
        # Securities transaction tax (sell only)
        if is_sell:
            costs['securities_tax'] = position_value * (self.costs.securities_transaction_tax_pct / 100)
        else:
            costs['securities_tax'] = 0.0
        
        # Market fees
        if market_type == "KOSPI":
            costs['market_fee'] = position_value * (self.costs.kospi_fee_pct / 100)
        else:  # KOSDAQ
            costs['market_fee'] = position_value * (self.costs.kosdaq_fee_pct / 100)
        
        # Clearing fee
        costs['clearing_fee'] = position_value * (self.costs.clearing_fee_pct / 100)
        
        # Slippage based on order size
        if position_value < 10_000_000:  # < 10M KRW
            slippage_bps = self.costs.small_order_slippage_bps
        elif position_value < 50_000_000:  # 10-50M KRW
            slippage_bps = self.costs.medium_order_slippage_bps
        else:  # > 50M KRW
            slippage_bps = self.costs.large_order_slippage_bps
        
        costs['slippage'] = position_value * (slippage_bps / 10000)
        
        # Total costs
        costs['total'] = sum(costs.values())
        
        return costs
    
    def calculate_annual_tax(self, annual_profit: float) -> float:
        """Calculate Korean financial investment income tax"""
        if annual_profit <= 50_000_000:  # 50M KRW threshold
            return 0.0
        
        taxable_profit = annual_profit - 50_000_000
        
        # Financial investment income tax (22%)
        income_tax = taxable_profit * (self.costs.financial_investment_income_tax_pct)
        
        # Local income tax (2.2% additional)
        local_tax = taxable_profit * (self.costs.local_income_tax_pct)
        
        return income_tax + local_tax
    
    def generate_enhanced_signal(self, trading_date: datetime, session: TradingSession, 
                               stock_info: tuple) -> Optional[EnhancedSignal]:
        """Generate enhanced trading signal with market conditions"""
        stock_code, stock_name, market_type, sector, base_price, volatility = stock_info
        
        # Market regime detection (simplified)
        market_regimes = [MarketRegime.BULL, MarketRegime.BEAR, MarketRegime.SIDEWAYS, MarketRegime.VOLATILE]
        current_regime = np.random.choice(market_regimes, p=[0.25, 0.15, 0.45, 0.15])
        
        # Session-based signal probability
        regime_multipliers = {
            MarketRegime.BULL: 1.3,
            MarketRegime.BEAR: 0.7,
            MarketRegime.SIDEWAYS: 1.0,
            MarketRegime.VOLATILE: 1.5
        }
        
        base_probability = {
            TradingSession.OPENING: 0.12,
            TradingSession.MIDDAY: 0.06,
            TradingSession.CLOSING: 0.10
        }.get(session, 0.08)
        
        signal_probability = base_probability * regime_multipliers[current_regime]
        
        if np.random.random() > signal_probability:
            return None
        
        # Generate realistic price
        regime_price_impact = {
            MarketRegime.BULL: np.random.uniform(0.98, 1.05),
            MarketRegime.BEAR: np.random.uniform(0.95, 1.02),
            MarketRegime.SIDEWAYS: np.random.uniform(0.97, 1.03),
            MarketRegime.VOLATILE: np.random.uniform(0.92, 1.08)
        }
        
        current_price = base_price * regime_price_impact[current_regime]
        
        # Enhanced signal parameters
        volume_surge = np.random.uniform(200, 1500) if current_regime == MarketRegime.VOLATILE else np.random.uniform(100, 800)
        price_momentum = np.random.uniform(-0.02, 0.03) if current_regime == MarketRegime.BULL else np.random.uniform(-0.03, 0.02)
        
        signal = EnhancedSignal(
            stock_code=stock_code,
            stock_name=stock_name,
            entry_price=current_price,
            signal_type=f"{session.value}_{current_regime.value}_breakout",
            session=session,
            confidence=np.random.uniform(0.65, 0.92),
            strength=np.random.uniform(0.60, 0.95),
            volume_surge_pct=volume_surge,
            price_momentum=price_momentum,
            market_regime=current_regime,
            sector_strength=np.random.uniform(0.3, 0.8),
            relative_strength=np.random.uniform(0.4, 0.9),
            volatility_score=volatility / 4.0,  # Normalize volatility
            liquidity_score=0.8 if market_type == "KOSPI" else 0.6,
            news_sentiment=np.random.uniform(-0.2, 0.3)
        )
        
        return signal
    
    def process_enhanced_signal(self, signal: EnhancedSignal, trading_date: datetime, 
                              session: TradingSession):
        """Process enhanced trading signal with realistic costs"""
        try:
            # Enhanced risk checks
            if len(self.current_positions) >= self.max_positions:
                return
            
            if signal.stock_code in self.current_positions:
                return
            
            # Signal quality filter
            signal_score = (signal.confidence * 0.4 + 
                          signal.strength * 0.3 + 
                          signal.liquidity_score * 0.2 + 
                          (signal.volume_surge_pct / 1000) * 0.1)
            
            if signal_score < 0.6:  # Minimum signal quality
                return
            
            # Dynamic position sizing based on signal quality and market regime
            base_size_pct = self.position_size_pct
            
            # Adjust for signal quality
            quality_multiplier = 0.7 + (signal_score - 0.6) * 0.75  # 0.7 to 1.45
            
            # Adjust for market regime
            regime_multipliers = {
                MarketRegime.BULL: 1.1,
                MarketRegime.BEAR: 0.8,
                MarketRegime.SIDEWAYS: 1.0,
                MarketRegime.VOLATILE: 0.9
            }
            
            adjusted_size_pct = base_size_pct * quality_multiplier * regime_multipliers[signal.market_regime]
            adjusted_size_pct = min(adjusted_size_pct, 6.0)  # Cap at 6%
            
            # Calculate position
            position_value = self.current_capital * (adjusted_size_pct / 100)
            shares = int(position_value / signal.entry_price)
            
            if shares < 1:
                return
            
            actual_position_value = shares * signal.entry_price
            
            # Get market type for cost calculation
            market_type = next((info[2] for info in self.korean_stocks if info[0] == signal.stock_code), "KOSPI")
            
            # Calculate realistic entry costs
            entry_costs = self.calculate_trading_costs(actual_position_value, is_sell=False, market_type=market_type)
            
            # Check if we have enough capital including costs
            total_required = actual_position_value + entry_costs['total']
            if total_required > self.current_capital:
                return
            
            # Create enhanced trade
            session_time_offset = {
                TradingSession.OPENING: np.random.randint(0, 60),
                TradingSession.MIDDAY: np.random.randint(180, 240),
                TradingSession.CLOSING: np.random.randint(300, 380)
            }.get(session, 180)
            
            entry_time = trading_date.replace(hour=9, minute=0) + timedelta(minutes=session_time_offset)
            
            trade = EnhancedTrade(
                trade_id=f"{signal.stock_code}_{trading_date.strftime('%Y%m%d')}_{session.value}_{len(self.closed_trades)}",
                stock_code=signal.stock_code,
                stock_name=signal.stock_name,
                entry_time=entry_time,
                entry_price=signal.entry_price,
                position_size=shares,
                position_value=actual_position_value,
                entry_brokerage=entry_costs['brokerage'],
                entry_slippage=entry_costs['slippage'],
                market_fees=entry_costs['market_fee'] + entry_costs['clearing_fee'],
                session=session.value,
                market_regime=signal.market_regime.value,
                signal_quality=signal_score,
                execution_quality=np.random.uniform(0.85, 0.98)
            )
            
            # Update capital
            self.current_capital -= total_required
            
            # Add to positions
            self.current_positions[signal.stock_code] = trade
            
            self.logger.debug(f"📈 Enhanced position: {signal.stock_code} - {shares} shares @ {signal.entry_price:.0f} (Quality: {signal_score:.2f})")
            
        except Exception as e:
            self.logger.error(f"Error processing enhanced signal for {signal.stock_code}: {str(e)}")
    
    def manage_enhanced_positions(self, trading_date: datetime, session: TradingSession):
        """Enhanced position management with realistic market simulation"""
        try:
            positions_to_close = []
            
            for stock_code, trade in self.current_positions.items():
                # Get stock info for realistic price simulation
                stock_info = next((info for info in self.korean_stocks if info[0] == stock_code), None)
                if not stock_info:
                    continue
                
                _, _, market_type, sector, base_price, volatility = stock_info
                
                # Enhanced price simulation based on market regime and time
                holding_minutes = (trading_date - trade.entry_time).total_seconds() / 60
                
                # Time decay factor (prices tend to revert)
                time_decay = min(holding_minutes / 120, 1.0) * 0.1  # Max 10% reversion over 2 hours
                
                # Market regime impact
                regime_drift = {
                    "bull": np.random.normal(0.001, volatility/100),
                    "bear": np.random.normal(-0.001, volatility/100),
                    "sideways": np.random.normal(0, volatility/100 * 0.8),
                    "volatile": np.random.normal(0, volatility/100 * 1.5)
                }.get(trade.market_regime, 0)
                
                # Intraday mean reversion
                price_change = regime_drift - (time_decay * np.random.uniform(0.5, 1.0))
                current_price = trade.entry_price * (1 + price_change)
                
                # Ensure realistic price bounds
                current_price = max(current_price, trade.entry_price * 0.6)
                current_price = min(current_price, trade.entry_price * 1.4)
                
                # Enhanced exit conditions
                should_close = False
                exit_reason = ""
                
                # Dynamic stop loss based on volatility
                volatility_multiplier = 1.0 + (volatility - 2.0) * 0.1  # Adjust for stock volatility
                dynamic_stop = self.stop_loss_pct * volatility_multiplier
                
                # Stop loss
                stop_loss_price = trade.entry_price * (1 + dynamic_stop / 100)
                if current_price <= stop_loss_price:
                    should_close = True
                    exit_reason = "stop_loss"
                    current_price = stop_loss_price
                
                # Dynamic profit target based on signal quality
                elif not should_close:
                    quality_multiplier = 0.8 + (trade.signal_quality - 0.6) * 0.5
                    dynamic_target = self.profit_target_pct * quality_multiplier
                    
                    # Profit target
                    if current_price >= trade.entry_price * (1 + dynamic_target / 100):
                        should_close = True
                        exit_reason = "profit_target"
                
                # Time-based exits (session dependent)
                if not should_close:
                    max_holding = {
                        "opening": 75,   # Shorter for opening volatility
                        "midday": 120,   # Standard for midday
                        "closing": 45    # Very short for closing
                    }.get(trade.session, 90)
                    
                    if holding_minutes > max_holding:
                        should_close = True
                        exit_reason = "time_limit"
                
                # Trailing stop (for profitable positions)
                if not should_close and current_price > trade.entry_price * 1.01:  # 1% profit
                    trailing_stop = current_price * 0.995  # 0.5% trailing
                    if current_price <= trailing_stop:
                        should_close = True
                        exit_reason = "trailing_stop"
                
                # Market regime change exit
                if not should_close and np.random.random() < 0.02:  # 2% chance of regime change
                    should_close = True
                    exit_reason = "regime_change"
                
                if should_close:
                    positions_to_close.append((stock_code, current_price, exit_reason))
            
            # Close positions with enhanced cost calculation
            for stock_code, exit_price, exit_reason in positions_to_close:
                self.close_enhanced_position(stock_code, exit_price, exit_reason, trading_date)
            
        except Exception as e:
            self.logger.error(f"Error managing enhanced positions: {str(e)}")
    
    def close_enhanced_position(self, stock_code: str, exit_price: float, 
                              exit_reason: str, exit_time: datetime):
        """Close position with detailed cost analysis"""
        try:
            if stock_code not in self.current_positions:
                return
            
            trade = self.current_positions[stock_code]
            
            # Get market type for cost calculation
            market_type = next((info[2] for info in self.korean_stocks if info[0] == stock_code), "KOSPI")
            
            # Calculate exit costs
            exit_costs = self.calculate_trading_costs(trade.position_value, is_sell=True, market_type=market_type)
            
            # Calculate P&L
            gross_pnl = (exit_price - trade.entry_price) * trade.position_size
            
            # Total costs
            total_costs = (trade.entry_brokerage + trade.entry_slippage + trade.market_fees + 
                          exit_costs['brokerage'] + exit_costs['slippage'] + 
                          exit_costs['securities_tax'] + exit_costs['market_fee'] + exit_costs['clearing_fee'])
            
            net_pnl = gross_pnl - total_costs
            
            # Update trade record
            trade.exit_time = exit_time
            trade.exit_price = exit_price
            trade.exit_reason = exit_reason
            trade.gross_pnl = gross_pnl
            trade.net_pnl = net_pnl
            trade.pnl_pct = (net_pnl / trade.position_value) * 100
            trade.holding_minutes = (exit_time - trade.entry_time).total_seconds() / 60
            
            # Detailed cost breakdown
            trade.exit_brokerage = exit_costs['brokerage']
            trade.exit_slippage = exit_costs['slippage']
            trade.securities_tax = exit_costs['securities_tax']
            trade.total_costs = total_costs
            
            # Update capital
            self.current_capital += trade.position_value + net_pnl
            
            # Move to closed trades
            self.closed_trades.append(trade)
            del self.current_positions[stock_code]
            
            # Update session stats
            session_key = getattr(TradingSession, trade.session.upper(), TradingSession.MIDDAY)
            self.session_stats[session_key]["trades"] += 1
            self.session_stats[session_key]["pnl"] += net_pnl
            self.session_stats[session_key]["costs"] += total_costs
            
            self.logger.debug(
                f"📉 Enhanced close: {stock_code} - P&L: {net_pnl:.0f} KRW ({trade.pnl_pct:.2f}%) "
                f"Costs: {total_costs:.0f} KRW ({trade.cost_ratio:.3f}%) - {exit_reason}"
            )
            
        except Exception as e:
            self.logger.error(f"Error closing enhanced position {stock_code}: {str(e)}")
    
    def simulate_enhanced_trading_day(self, trading_date: datetime) -> float:
        """Simulate enhanced trading day with realistic market conditions"""
        try:
            daily_start_capital = self.current_capital
            
            # Close overnight positions
            self.close_overnight_positions()
            
            # Update market regime for the day
            self.update_daily_market_regime()
            
            # Simulate enhanced sessions
            for session in [TradingSession.OPENING, TradingSession.MIDDAY, TradingSession.CLOSING]:
                # Enhanced signal scanning
                signals = self.scan_enhanced_signals(trading_date, session)
                
                # Process signals with enhanced logic
                for signal in signals:
                    self.process_enhanced_signal(signal, trading_date, session)
                
                # Enhanced position management
                self.manage_enhanced_positions(trading_date, session)
            
            # Mandatory EOD closure
            self.mandatory_eod_closure(trading_date)
            
            return self.current_capital - daily_start_capital
            
        except Exception as e:
            self.logger.error(f"Error in enhanced trading day {trading_date.date()}: {str(e)}")
            return 0.0
    
    def update_daily_market_regime(self):
        """Update market regime with persistence"""
        # Market regimes tend to persist, so use weighted random walk
        regime_transitions = {
            MarketRegime.BULL: [0.7, 0.1, 0.15, 0.05],      # Stay bull, to bear, sideways, volatile
            MarketRegime.BEAR: [0.1, 0.7, 0.15, 0.05],      # To bull, stay bear, sideways, volatile  
            MarketRegime.SIDEWAYS: [0.2, 0.2, 0.5, 0.1],    # To bull, bear, stay sideways, volatile
            MarketRegime.VOLATILE: [0.25, 0.25, 0.3, 0.2]   # To bull, bear, sideways, stay volatile
        }
        
        current_probs = regime_transitions.get(self.market_regime, [0.25, 0.25, 0.25, 0.25])
        regimes = [MarketRegime.BULL, MarketRegime.BEAR, MarketRegime.SIDEWAYS, MarketRegime.VOLATILE]
        self.market_regime = np.random.choice(regimes, p=current_probs)
    
    def scan_enhanced_signals(self, trading_date: datetime, session: TradingSession) -> List[EnhancedSignal]:
        """Scan for enhanced signals with market conditions"""
        signals = []
        
        try:
            # Select stocks based on session and market regime
            session_stock_count = {
                TradingSession.OPENING: 8,   # More opportunities in opening
                TradingSession.MIDDAY: 5,    # Fewer in midday
                TradingSession.CLOSING: 6    # Moderate in closing
            }.get(session, 6)
            
            selected_stocks = np.random.choice(len(self.korean_stocks), 
                                             size=min(session_stock_count, len(self.korean_stocks)), 
                                             replace=False)
            
            for stock_idx in selected_stocks:
                stock_info = self.korean_stocks[stock_idx]
                signal = self.generate_enhanced_signal(trading_date, session, stock_info)
                if signal:
                    signals.append(signal)
            
            return signals
            
        except Exception as e:
            self.logger.error(f"Error scanning enhanced signals: {str(e)}")
            return []
    
    def close_overnight_positions(self):
        """Close overnight positions with realistic pricing"""
        positions_to_close = list(self.current_positions.keys())
        for stock_code in positions_to_close:
            # Overnight gap (usually small in Korean market)
            gap_factor = np.random.uniform(0.998, 1.002)
            exit_price = self.current_positions[stock_code].entry_price * gap_factor
            self.close_enhanced_position(stock_code, exit_price, "overnight_close", datetime.now())
    
    def mandatory_eod_closure(self, trading_date: datetime):
        """Mandatory end-of-day closure with market close pricing"""
        eod_time = trading_date.replace(hour=15, minute=15)
        positions_to_close = list(self.current_positions.keys())
        
        for stock_code in positions_to_close:
            # EOD pricing tends to be close to current price with small random walk
            eod_factor = np.random.uniform(0.999, 1.001)
            exit_price = self.current_positions[stock_code].entry_price * eod_factor
            self.close_enhanced_position(stock_code, exit_price, "eod_mandatory", eod_time)
    
    def run_enhanced_backtest(self, start_date: datetime, end_date: datetime) -> EnhancedMetrics:
        """Run enhanced backtest with realistic costs and features"""
        try:
            self.logger.info("🚀 Starting Enhanced Ha Seung-hoon Day Trading Backtest with Realistic Costs")
            
            # Generate trading days
            trading_days = self.generate_trading_days(start_date, end_date)
            total_days = len(trading_days)
            
            self.logger.info(f"📅 Enhanced backtesting {total_days} trading days")
            
            # Initialize equity curve
            self.equity_curve.append((start_date, self.current_capital))
            
            for day_num, trading_date in enumerate(trading_days, 1):
                # Progress logging
                if day_num % 50 == 0 or day_num == total_days:
                    progress = (day_num / total_days) * 100
                    self.logger.info(f"📊 Enhanced Progress: {progress:.1f}% ({day_num}/{total_days} days)")
                
                # Simulate enhanced trading day
                daily_pnl = self.simulate_enhanced_trading_day(trading_date)
                self.daily_pnl.append(daily_pnl)
                
                # Update equity curve
                self.equity_curve.append((trading_date, self.current_capital))
                
                # Bankruptcy protection
                if self.current_capital <= self.initial_capital * 0.4:
                    self.logger.warning(f"⚠️ Capital dropped to 40% - Terminating backtest at {trading_date.date()}")
                    break
            
            # Calculate enhanced metrics
            metrics = self.calculate_enhanced_metrics()
            
            self.logger.info("✅ Enhanced backtest completed successfully")
            return metrics
            
        except Exception as e:
            self.logger.error(f"Error running enhanced backtest: {str(e)}", exc_info=True)
            raise
    
    def generate_trading_days(self, start_date: datetime, end_date: datetime) -> List[datetime]:
        """Generate trading days excluding weekends and Korean holidays"""
        dates = pd.date_range(start=start_date, end=end_date, freq='D')
        
        # Korean holidays (simplified - major ones)
        korean_holidays = [
            "01-01",  # New Year
            "02-09", "02-10", "02-11",  # Lunar New Year (varies)
            "03-01",  # Independence Movement Day
            "05-05",  # Children's Day
            "05-15",  # Buddha's Birthday (varies)
            "06-06",  # Memorial Day
            "08-15",  # Liberation Day
            "09-20", "09-21", "09-22",  # Chuseok (varies)
            "10-03",  # National Foundation Day
            "10-09",  # Hangul Day
            "12-25"   # Christmas
        ]
        
        trading_days = []
        for date in dates:
            # Skip weekends
            if date.weekday() >= 5:
                continue
            
            # Skip major holidays (simplified check)
            date_str = date.strftime("%m-%d")
            if date_str in korean_holidays:
                continue
            
            trading_days.append(date)
        
        return trading_days
    
    def calculate_enhanced_metrics(self) -> EnhancedMetrics:
        """Calculate comprehensive enhanced metrics with cost analysis"""
        try:
            metrics = EnhancedMetrics()
            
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
            
            # Enhanced cost analysis
            metrics.total_costs = sum(t.total_costs for t in self.closed_trades)
            metrics.total_brokerage = sum(t.entry_brokerage + t.exit_brokerage for t in self.closed_trades)
            metrics.total_taxes = sum(t.securities_tax for t in self.closed_trades)
            metrics.total_slippage = sum(t.entry_slippage + t.exit_slippage for t in self.closed_trades)
            
            total_volume = sum(t.position_value for t in self.closed_trades)
            metrics.cost_ratio_pct = (metrics.total_costs / total_volume) * 100 if total_volume > 0 else 0
            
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
            
            # Enhanced risk ratios
            if self.daily_pnl and np.std(self.daily_pnl) > 0:
                metrics.sharpe_ratio = (np.mean(self.daily_pnl) / np.std(self.daily_pnl)) * np.sqrt(252)
                
                # Sortino ratio (downside deviation)
                negative_returns = [d for d in self.daily_pnl if d < 0]
                if negative_returns:
                    downside_std = np.std(negative_returns)
                    metrics.sortino_ratio = (np.mean(self.daily_pnl) / downside_std) * np.sqrt(252)
                
                # Calmar ratio
                if metrics.max_drawdown_pct > 0:
                    metrics.calmar_ratio = metrics.annualized_return_pct / metrics.max_drawdown_pct
            
            # Tax analysis
            annual_profit = metrics.total_pnl * (252 / metrics.trading_days) if metrics.trading_days > 0 else 0
            metrics.annual_profit_subject_to_tax = max(0, annual_profit)
            metrics.estimated_tax_liability = self.calculate_annual_tax(metrics.annual_profit_subject_to_tax)
            
            # After-tax return
            after_tax_profit = metrics.total_pnl - (metrics.estimated_tax_liability * (metrics.trading_days / 252))
            metrics.after_tax_return_pct = (after_tax_profit / self.initial_capital) * 100
            
            self.logger.info("📊 Enhanced metrics calculated successfully")
            
            return metrics
            
        except Exception as e:
            self.logger.error(f"Error calculating enhanced metrics: {str(e)}")
            return EnhancedMetrics()
    
    def print_enhanced_summary(self, metrics: EnhancedMetrics):
        """Print comprehensive enhanced backtest summary"""
        print("\n" + "=" * 100)
        print("🚀 ENHANCED HA SEUNG-HOON DAY TRADING BACKTEST RESULTS")
        print("   WITH REALISTIC KOREAN TRADING COSTS & TAXES")
        print("=" * 100)
        
        years = metrics.trading_days / 252 if metrics.trading_days > 0 else 1
        print(f"\n📅 Period: {metrics.trading_days} trading days ({years:.1f} years)")
        print(f"💰 Initial Capital: {metrics.initial_capital:,.0f} KRW")
        print(f"💰 Final Capital: {metrics.final_capital:,.0f} KRW")
        print(f"📈 Total Return: {metrics.total_return_pct:.2f}%")
        print(f"📈 Annualized Return: {metrics.annualized_return_pct:.2f}%")
        print(f"📈 After-Tax Return: {metrics.after_tax_return_pct:.2f}%")
        
        print(f"\n📊 ENHANCED TRADING STATISTICS")
        print(f"Total Trades: {metrics.total_trades:,}")
        print(f"Trades per Day: {metrics.total_trades/metrics.trading_days:.1f}")
        print(f"Winning Trades: {metrics.winning_trades:,}")
        print(f"Losing Trades: {metrics.losing_trades:,}")
        print(f"Win Rate: {metrics.win_rate:.1%}")
        print(f"Profit Factor: {metrics.profit_factor:.2f}")
        
        print(f"\n💰 ENHANCED P&L ANALYSIS")
        print(f"Gross P&L: {sum(t.gross_pnl for t in self.closed_trades):,.0f} KRW")
        print(f"Net P&L: {metrics.total_pnl:,.0f} KRW")
        print(f"Gross Profit: {metrics.gross_profit:,.0f} KRW")
        print(f"Gross Loss: {metrics.gross_loss:,.0f} KRW")
        print(f"Average Trade: {metrics.avg_trade_pnl:,.0f} KRW")
        print(f"Average Winner: {metrics.avg_winner:,.0f} KRW")
        print(f"Average Loser: {metrics.avg_loser:,.0f} KRW")
        
        print(f"\n💸 DETAILED COST ANALYSIS")
        print(f"Total Trading Costs: {metrics.total_costs:,.0f} KRW")
        print(f"  - Brokerage Fees: {metrics.total_brokerage:,.0f} KRW")
        print(f"  - Securities Tax: {metrics.total_taxes:,.0f} KRW")
        print(f"  - Slippage: {metrics.total_slippage:,.0f} KRW")
        print(f"  - Market Fees: {metrics.total_costs - metrics.total_brokerage - metrics.total_taxes - metrics.total_slippage:,.0f} KRW")
        print(f"Cost Ratio: {metrics.cost_ratio_pct:.3f}% of trading volume")
        print(f"Cost Impact on Returns: {(metrics.total_costs/metrics.initial_capital)*100:.2f}%")
        
        print(f"\n🏛️ TAX ANALYSIS")
        print(f"Estimated Annual Profit: {metrics.annual_profit_subject_to_tax:,.0f} KRW")
        if metrics.annual_profit_subject_to_tax > 50_000_000:
            print(f"Tax Liability (>50M KRW): {metrics.estimated_tax_liability:,.0f} KRW")
            print(f"Effective Tax Rate: {(metrics.estimated_tax_liability/metrics.annual_profit_subject_to_tax)*100:.1f}%")
        else:
            print(f"Tax Liability: 0 KRW (Below 50M KRW threshold)")
        
        print(f"\n⚠️ ENHANCED RISK METRICS")
        print(f"Maximum Drawdown: {metrics.max_drawdown:,.0f} KRW ({metrics.max_drawdown_pct:.2f}%)")
        print(f"Sharpe Ratio: {metrics.sharpe_ratio:.2f}")
        print(f"Sortino Ratio: {metrics.sortino_ratio:.2f}")
        print(f"Calmar Ratio: {metrics.calmar_ratio:.2f}")
        print(f"Average Holding Time: {metrics.avg_holding_time:.1f} minutes")
        
        print(f"\n📅 DAILY PERFORMANCE")
        print(f"Trading Days: {metrics.trading_days:,}")
        print(f"Profitable Days: {metrics.profitable_days:,}")
        print(f"Daily Win Rate: {(metrics.profitable_days/metrics.trading_days)*100:.1f}%")
        print(f"Average Daily P&L: {metrics.avg_daily_pnl:,.0f} KRW")
        print(f"Best Day: {metrics.best_day:,.0f} KRW")
        print(f"Worst Day: {metrics.worst_day:,.0f} KRW")
        
        print(f"\n🕐 SESSION BREAKDOWN")
        total_pnl = max(metrics.total_pnl, 1)
        print(f"Opening Session: {metrics.opening_session_pnl:,.0f} KRW ({metrics.opening_session_pnl/total_pnl*100:.1f}%)")
        print(f"Midday Session: {metrics.midday_session_pnl:,.0f} KRW ({metrics.midday_session_pnl/total_pnl*100:.1f}%)")
        print(f"Closing Session: {metrics.closing_session_pnl:,.0f} KRW ({metrics.closing_session_pnl/total_pnl*100:.1f}%)")
        
        # Cost breakdown by session
        print(f"\n💸 SESSION COST BREAKDOWN")
        for session, stats in self.session_stats.items():
            if stats["trades"] > 0:
                avg_cost = stats["costs"] / stats["trades"]
                print(f"{session.value.title()} Session: {stats['costs']:,.0f} KRW ({stats['trades']} trades, {avg_cost:,.0f} KRW/trade)")
        
        # Quality metrics
        if self.closed_trades:
            avg_signal_quality = np.mean([t.signal_quality for t in self.closed_trades])
            avg_execution_quality = np.mean([t.execution_quality for t in self.closed_trades])
            avg_cost_ratio = np.mean([t.cost_ratio for t in self.closed_trades])
            
            print(f"\n🎯 QUALITY METRICS")
            print(f"Average Signal Quality: {avg_signal_quality:.2f}")
            print(f"Average Execution Quality: {avg_execution_quality:.2f}")
            print(f"Average Cost Ratio per Trade: {avg_cost_ratio:.3f}%")
        
        print("\n" + "=" * 100)
    
    def save_enhanced_results(self, metrics: EnhancedMetrics, output_dir: str = "enhanced_backtest_results"):
        """Save enhanced backtest results with detailed analysis"""
        try:
            output_path = Path(output_dir)
            output_path.mkdir(exist_ok=True)
            
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            
            # Save enhanced metrics
            metrics_file = output_path / f"enhanced_ha_seunghoon_metrics_{timestamp}.json"
            metrics_dict = {
                # Basic metrics
                "total_trades": metrics.total_trades,
                "winning_trades": metrics.winning_trades,
                "losing_trades": metrics.losing_trades,
                "win_rate": metrics.win_rate,
                "profit_factor": metrics.profit_factor,
                
                # P&L metrics
                "total_pnl": metrics.total_pnl,
                "gross_profit": metrics.gross_profit,
                "gross_loss": metrics.gross_loss,
                "avg_trade_pnl": metrics.avg_trade_pnl,
                "avg_winner": metrics.avg_winner,
                "avg_loser": metrics.avg_loser,
                
                # Cost analysis
                "total_costs": metrics.total_costs,
                "total_brokerage": metrics.total_brokerage,
                "total_taxes": metrics.total_taxes,
                "total_slippage": metrics.total_slippage,
                "cost_ratio_pct": metrics.cost_ratio_pct,
                
                # Risk metrics
                "max_drawdown": metrics.max_drawdown,
                "max_drawdown_pct": metrics.max_drawdown_pct,
                "sharpe_ratio": metrics.sharpe_ratio,
                "sortino_ratio": metrics.sortino_ratio,
                "calmar_ratio": metrics.calmar_ratio,
                
                # Capital metrics
                "initial_capital": metrics.initial_capital,
                "final_capital": metrics.final_capital,
                "total_return_pct": metrics.total_return_pct,
                "annualized_return_pct": metrics.annualized_return_pct,
                "after_tax_return_pct": metrics.after_tax_return_pct,
                
                # Tax analysis
                "annual_profit_subject_to_tax": metrics.annual_profit_subject_to_tax,
                "estimated_tax_liability": metrics.estimated_tax_liability,
                
                # Session breakdown
                "opening_session_pnl": metrics.opening_session_pnl,
                "midday_session_pnl": metrics.midday_session_pnl,
                "closing_session_pnl": metrics.closing_session_pnl,
                
                # Daily metrics
                "trading_days": metrics.trading_days,
                "profitable_days": metrics.profitable_days,
                "avg_daily_pnl": metrics.avg_daily_pnl,
                "best_day": metrics.best_day,
                "worst_day": metrics.worst_day
            }
            
            with open(metrics_file, 'w') as f:
                json.dump(metrics_dict, f, indent=2)
            
            # Save detailed trades
            if self.closed_trades:
                trades_file = output_path / f"enhanced_ha_seunghoon_trades_{timestamp}.csv"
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
                        'session': trade.session,
                        'market_regime': trade.market_regime,
                        'signal_quality': trade.signal_quality,
                        'execution_quality': trade.execution_quality,
                        'entry_brokerage': trade.entry_brokerage,
                        'exit_brokerage': trade.exit_brokerage,
                        'entry_slippage': trade.entry_slippage,
                        'exit_slippage': trade.exit_slippage,
                        'securities_tax': trade.securities_tax,
                        'market_fees': trade.market_fees,
                        'total_costs': trade.total_costs,
                        'cost_ratio': trade.cost_ratio
                    })
                
                trades_df = pd.DataFrame(trades_data)
                trades_df.to_csv(trades_file, index=False)
            
            # Save equity curve
            equity_file = output_path / f"enhanced_ha_seunghoon_equity_{timestamp}.csv"
            equity_df = pd.DataFrame(self.equity_curve, columns=['datetime', 'equity'])
            equity_df.to_csv(equity_file, index=False)
            
            self.logger.info(f"📁 Enhanced results saved to {output_path}")
            
        except Exception as e:
            self.logger.error(f"Error saving enhanced results: {str(e)}")

# Main execution functions
def run_enhanced_backtest_6month():
    """Run enhanced 6-month backtest"""
    print("\n" + "=" * 100)
    print("🚀 ENHANCED HA SEUNG-HOON DAY TRADING SYSTEM BACKTEST")
    print("   WITH REALISTIC KOREAN TRADING COSTS & TAXES")
    print("=" * 100)
    
    start_date = datetime(2024, 1, 1)
    end_date = datetime(2024, 6, 30)
    initial_capital = 10_000_000
    
    print(f"📅 Period: {start_date.date()} to {end_date.date()}")
    print(f"💰 Initial Capital: {initial_capital:,} KRW")
    print(f"💸 Includes: Brokerage fees, securities tax, slippage, market fees")
    print(f"🏛️ Tax Analysis: Korean financial investment income tax")
    print("")
    
    engine = ImprovedBacktestEngine(initial_capital)
    metrics = engine.run_enhanced_backtest(start_date, end_date)
    
    engine.print_enhanced_summary(metrics)
    engine.save_enhanced_results(metrics, "enhanced_backtest_results")
    
    return metrics

def run_enhanced_backtest_3year():
    """Run enhanced 3-year backtest"""
    print("\n" + "=" * 100)
    print("🚀 ENHANCED 3-YEAR HA SEUNG-HOON DAY TRADING BACKTEST")
    print("   WITH COMPREHENSIVE KOREAN MARKET SIMULATION")
    print("=" * 100)
    
    start_date = datetime(2021, 1, 1)
    end_date = datetime(2023, 12, 31)
    initial_capital = 20_000_000
    
    engine = ImprovedBacktestEngine(initial_capital)
    metrics = engine.run_enhanced_backtest(start_date, end_date)
    
    engine.print_enhanced_summary(metrics)
    engine.save_enhanced_results(metrics, "enhanced_3year_backtest_results")
    
    return metrics

if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description='Enhanced Ha Seung-hoon Day Trading Backtest')
    parser.add_argument('--period', choices=['6month', '3year'], 
                       default='6month', help='Backtest period')
    
    args = parser.parse_args()
    
    if args.period == '6month':
        run_enhanced_backtest_6month()
    elif args.period == '3year':
        run_enhanced_backtest_3year()