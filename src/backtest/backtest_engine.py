"""
Backtesting Engine for Ha Seung-hoon Day Trading Strategies
High-performance backtesting with realistic execution simulation
"""

from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass, field
from datetime import datetime, date, timedelta
from enum import Enum
import asyncio
import logging
import pandas as pd
import numpy as np
from collections import defaultdict
import json

from .historical_data import HistoricalDataManager, HistoricalCandle, MarketData
from ..strategies.ha_seunghoon_intraday import HaSeungHoonIntraday, IntradaySignal, TradingSession, MarketRegime
from ..config.daytrading_settings import daytrading_settings

@dataclass
class BacktestTrade:
    """Individual backtest trade record"""
    trade_id: str
    symbol: str
    signal: IntradaySignal
    
    # Execution details
    entry_time: datetime
    entry_price: float
    quantity: int
    
    # Exit details
    exit_time: Optional[datetime] = None
    exit_price: Optional[float] = None
    exit_reason: str = "open"
    
    # Performance
    pnl: float = 0.0
    pnl_pct: float = 0.0
    commission: float = 0.0
    holding_time_minutes: int = 0
    
    # Metrics
    max_adverse_excursion: float = 0.0  # MAE - maximum loss during trade
    max_favorable_excursion: float = 0.0  # MFE - maximum gain during trade
    slippage: float = 0.0
    
    @property
    def is_winner(self) -> bool:
        """Check if trade was profitable"""
        return self.pnl > 0
    
    @property
    def holding_time_hours(self) -> float:
        """Holding time in hours"""
        return self.holding_time_minutes / 60

@dataclass
class BacktestPosition:
    """Active position during backtesting"""
    symbol: str
    trade: BacktestTrade
    quantity: int
    entry_price: float
    entry_time: datetime
    stop_loss: float
    take_profit: float
    max_holding_minutes: int
    
    # Tracking
    current_price: float = 0.0
    unrealized_pnl: float = 0.0
    max_adverse: float = 0.0
    max_favorable: float = 0.0
    
    def update_price(self, price: float, timestamp: datetime):
        """Update position with new price"""
        self.current_price = price
        
        # Calculate unrealized P&L
        self.unrealized_pnl = (price - self.entry_price) * self.quantity
        unrealized_pct = (price - self.entry_price) / self.entry_price
        
        # Track MAE/MFE
        if unrealized_pct < 0:
            self.max_adverse = min(self.max_adverse, unrealized_pct)
        else:
            self.max_favorable = max(self.max_favorable, unrealized_pct)
        
        # Update trade metrics
        self.trade.max_adverse_excursion = abs(self.max_adverse) * 100
        self.trade.max_favorable_excursion = self.max_favorable * 100
    
    def should_exit(self, current_time: datetime) -> Tuple[bool, str]:
        """Check if position should be exited"""
        # Stop loss
        if self.current_price <= self.stop_loss:
            return True, "stop_loss"
        
        # Take profit
        if self.current_price >= self.take_profit:
            return True, "take_profit"
        
        # Time limit
        holding_minutes = (current_time - self.entry_time).total_seconds() / 60
        if holding_minutes >= self.max_holding_minutes:
            return True, "time_limit"
        
        # End of day (mandatory closure)
        if current_time.time() >= datetime.strptime("15:15", "%H:%M").time():
            return True, "eod_closure"
        
        return False, ""

@dataclass
class BacktestMetrics:
    """Comprehensive backtesting performance metrics"""
    # Basic metrics
    total_trades: int = 0
    winning_trades: int = 0
    losing_trades: int = 0
    
    # P&L metrics
    total_pnl: float = 0.0
    gross_profit: float = 0.0
    gross_loss: float = 0.0
    
    # Performance ratios
    win_rate: float = 0.0
    profit_factor: float = 0.0
    sharpe_ratio: float = 0.0
    max_drawdown: float = 0.0
    
    # Trade analysis
    avg_win: float = 0.0
    avg_loss: float = 0.0
    largest_win: float = 0.0
    largest_loss: float = 0.0
    
    # Time analysis
    avg_holding_time_minutes: float = 0.0
    max_holding_time_minutes: float = 0.0
    
    # Session performance
    morning_trades: int = 0
    midday_trades: int = 0
    closing_trades: int = 0
    
    morning_pnl: float = 0.0
    midday_pnl: float = 0.0
    closing_pnl: float = 0.0
    
    # Risk metrics
    avg_mae: float = 0.0  # Average Maximum Adverse Excursion
    avg_mfe: float = 0.0  # Average Maximum Favorable Excursion
    
    def calculate_metrics(self, trades: List[BacktestTrade], equity_curve: List[float]):
        """Calculate all performance metrics"""
        if not trades:
            return
        
        # Basic counts
        self.total_trades = len(trades)
        self.winning_trades = sum(1 for t in trades if t.is_winner)
        self.losing_trades = self.total_trades - self.winning_trades
        
        # P&L calculations
        self.total_pnl = sum(t.pnl for t in trades)
        self.gross_profit = sum(t.pnl for t in trades if t.pnl > 0)
        self.gross_loss = abs(sum(t.pnl for t in trades if t.pnl < 0))
        
        # Ratios
        if self.total_trades > 0:
            self.win_rate = (self.winning_trades / self.total_trades) * 100
        
        if self.gross_loss > 0:
            self.profit_factor = self.gross_profit / self.gross_loss
        
        # Trade statistics
        if self.winning_trades > 0:
            self.avg_win = self.gross_profit / self.winning_trades
            self.largest_win = max(t.pnl for t in trades if t.pnl > 0)
        
        if self.losing_trades > 0:
            self.avg_loss = self.gross_loss / self.losing_trades
            self.largest_loss = abs(min(t.pnl for t in trades if t.pnl < 0))
        
        # Time analysis
        if trades:
            self.avg_holding_time_minutes = np.mean([t.holding_time_minutes for t in trades])
            self.max_holding_time_minutes = max(t.holding_time_minutes for t in trades)
        
        # Session analysis
        for trade in trades:
            session = trade.signal.session.value
            if session == "opening":
                self.morning_trades += 1
                self.morning_pnl += trade.pnl
            elif session == "midday":
                self.midday_trades += 1
                self.midday_pnl += trade.pnl
            elif session == "closing":
                self.closing_trades += 1
                self.closing_pnl += trade.pnl
        
        # Risk metrics
        self.avg_mae = np.mean([t.max_adverse_excursion for t in trades])
        self.avg_mfe = np.mean([t.max_favorable_excursion for t in trades])
        
        # Drawdown and Sharpe
        if equity_curve:
            self._calculate_drawdown_and_sharpe(equity_curve)
    
    def _calculate_drawdown_and_sharpe(self, equity_curve: List[float]):
        """Calculate maximum drawdown and Sharpe ratio"""
        if len(equity_curve) < 2:
            return
        
        # Maximum drawdown
        peak = equity_curve[0]
        max_dd = 0.0
        
        for value in equity_curve:
            if value > peak:
                peak = value
            drawdown = (peak - value) / peak if peak > 0 else 0
            max_dd = max(max_dd, drawdown)
        
        self.max_drawdown = max_dd * 100
        
        # Sharpe ratio (simplified - assumes daily returns)
        returns = [equity_curve[i] / equity_curve[i-1] - 1 
                  for i in range(1, len(equity_curve)) if equity_curve[i-1] > 0]
        
        if returns and len(returns) > 1:
            avg_return = np.mean(returns)
            std_return = np.std(returns)
            if std_return > 0:
                self.sharpe_ratio = (avg_return / std_return) * np.sqrt(252)  # Annualized

class BacktestEngine:
    """
    High-performance backtesting engine for Ha Seung-hoon strategies
    Provides realistic simulation of day trading execution
    """
    
    def __init__(self):
        self.logger = logging.getLogger("daytrading.backtest")
        self.settings = daytrading_settings
        
        # Components
        self.data_manager = HistoricalDataManager()
        self.strategy = HaSeungHoonIntraday()
        
        # State tracking
        self.active_positions: Dict[str, BacktestPosition] = {}
        self.completed_trades: List[BacktestTrade] = []
        self.equity_curve: List[float] = []
        
        # Performance tracking
        self.daily_pnl: Dict[date, float] = defaultdict(float)
        self.metrics = BacktestMetrics()
        
        # Simulation parameters
        self.initial_capital = 10_000_000  # 10M KRW
        self.current_capital = self.initial_capital
        self.commission_rate = 0.00015  # 0.015% per side
        self.slippage_bps = 2  # 2 basis points average slippage
        
    async def initialize(self) -> bool:
        """Initialize backtesting engine"""
        try:
            self.logger.info("Initializing Backtesting Engine...")
            
            # Initialize components
            if not await self.data_manager.initialize():
                raise Exception("Failed to initialize data manager")
            
            if not await self.strategy.initialize():
                raise Exception("Failed to initialize strategy")
            
            # Ensure we have historical data
            await self._ensure_historical_data()
            
            self.logger.info("Backtesting Engine initialized successfully")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to initialize backtesting engine: {str(e)}", exc_info=True)
            return False
    
    async def _ensure_historical_data(self):
        """Ensure we have sufficient historical data"""
        symbols = await self.data_manager.get_stock_universe()
        
        if not symbols:
            self.logger.warning("No stock universe found, downloading sample data...")
            await self.data_manager.download_historical_data()
    
    async def run_backtest(self, 
                          start_date: date, 
                          end_date: date,
                          symbols: Optional[List[str]] = None,
                          initial_capital: float = 10_000_000) -> Dict[str, Any]:
        """
        Run comprehensive backtest of Ha Seung-hoon strategies
        
        Args:
            start_date: Backtest start date
            end_date: Backtest end date  
            symbols: List of symbols to test (None for all)
            initial_capital: Starting capital in KRW
            
        Returns:
            Complete backtest results
        """
        try:
            self.logger.info(f"Starting backtest from {start_date} to {end_date}")
            
            # Reset state
            self._reset_backtest_state(initial_capital)
            
            # Get symbols to test
            if symbols is None:
                symbols = await self.data_manager.get_stock_universe()
                symbols = symbols[:10]  # Limit for demo
            
            # Run day by day
            current_date = start_date
            while current_date <= end_date:
                if current_date.weekday() < 5:  # Trading days only
                    await self._run_trading_day(current_date, symbols)
                
                current_date += timedelta(days=1)
            
            # Close any remaining positions
            await self._close_all_positions(datetime.combine(end_date, datetime.min.time()))
            
            # Calculate final metrics
            self.metrics.calculate_metrics(self.completed_trades, self.equity_curve)
            
            # Generate comprehensive results
            results = self._generate_backtest_results()
            
            self.logger.info(f"Backtest completed: {self.metrics.total_trades} trades, "
                           f"{self.metrics.win_rate:.1f}% win rate, "
                           f"{self.metrics.total_pnl:,.0f} KRW total P&L")
            
            return results
            
        except Exception as e:
            self.logger.error(f"Error running backtest: {str(e)}", exc_info=True)
            return {"error": str(e)}
    
    def _reset_backtest_state(self, initial_capital: float):
        """Reset backtest state for new run"""
        self.initial_capital = initial_capital
        self.current_capital = initial_capital
        self.active_positions.clear()
        self.completed_trades.clear()
        self.equity_curve = [initial_capital]
        self.daily_pnl.clear()
        self.metrics = BacktestMetrics()
    
    async def _run_trading_day(self, trading_date: date, symbols: List[str]):
        """Run simulation for a single trading day"""
        try:
            self.logger.debug(f"Simulating trading day: {trading_date}")
            
            # Get market data for the day
            market_data = await self.data_manager.get_market_data(trading_date)
            if not market_data:
                return
            
            # Update strategy with market regime
            self.strategy.current_regime = self._determine_market_regime(market_data)
            
            # Process each symbol
            for symbol in symbols:
                await self._process_symbol_day(symbol, trading_date, market_data)
            
            # Update equity curve
            current_equity = self._calculate_current_equity()
            self.equity_curve.append(current_equity)
            
        except Exception as e:
            self.logger.error(f"Error running trading day {trading_date}: {str(e)}")
    
    async def _process_symbol_day(self, symbol: str, trading_date: date, market_data: MarketData):
        """Process a single symbol for a trading day"""
        try:
            # Get intraday data
            candles = await self.data_manager.get_intraday_data(symbol, trading_date)
            if not candles:
                return
            
            # Process each minute
            for candle in candles:
                # Update existing positions
                await self._update_positions(symbol, candle)
                
                # Check for new signals
                await self._check_new_signals(symbol, candle, market_data)
            
        except Exception as e:
            self.logger.error(f"Error processing {symbol} on {trading_date}: {str(e)}")
    
    async def _update_positions(self, symbol: str, candle: HistoricalCandle):
        """Update existing positions with new price data"""
        position_key = f"{symbol}_{candle.datetime.date()}"
        
        if position_key in self.active_positions:
            position = self.active_positions[position_key]
            position.update_price(candle.close, candle.datetime)
            
            # Check exit conditions
            should_exit, exit_reason = position.should_exit(candle.datetime)
            
            if should_exit:
                await self._close_position(position, candle.close, candle.datetime, exit_reason)
    
    async def _check_new_signals(self, symbol: str, candle: HistoricalCandle, market_data: MarketData):
        """Check for new trading signals"""
        try:
            # Don't open new positions if already have one for this symbol today
            position_key = f"{symbol}_{candle.datetime.date()}"
            if position_key in self.active_positions:
                return
            
            # Create mock stock data for strategy
            stock_data = self._create_stock_data_from_candle(candle, market_data)
            
            # Get signal from strategy (simplified)
            signal = await self._generate_signal(symbol, candle, stock_data)
            
            if signal and signal.is_valid:
                await self._open_position(signal, candle)
            
        except Exception as e:
            self.logger.debug(f"Error checking signals for {symbol}: {str(e)}")
    
    def _create_stock_data_from_candle(self, candle: HistoricalCandle, market_data: MarketData) -> Dict[str, Any]:
        """Create stock data dictionary from candle for strategy"""
        return {
            "stock_code": candle.symbol.replace(".KS", ""),
            "current_price": candle.close,
            "volume_1min": candle.volume,
            "volume_5min_avg": candle.volume * 0.8,  # Simulated
            "rsi_5min": np.random.uniform(30, 70),
            "support_1h": candle.close * 0.98,
            "resistance_1h": candle.close * 1.02,
            "market_cap": np.random.randint(1_000_000_000_000, 10_000_000_000_000),
            "price_change_1h_pct": candle.price_change_pct,
            "name": candle.symbol
        }
    
    async def _generate_signal(self, symbol: str, candle: HistoricalCandle, stock_data: Dict[str, Any]) -> Optional[IntradaySignal]:
        """Generate trading signal (simplified for backtesting)"""
        try:
            # Determine trading session
            current_time = candle.datetime.time()
            
            if current_time < self.settings.OPENING_SESSION_END:
                session = TradingSession.OPENING
            elif current_time < self.settings.CLOSING_SESSION_START:
                session = TradingSession.MIDDAY
            elif current_time < self.settings.POSITION_CLOSURE_TIME:
                session = TradingSession.CLOSING
            else:
                return None
            
            # Simplified signal generation based on session
            if session == TradingSession.OPENING:
                return self._generate_morning_signal(symbol, candle, stock_data)
            elif session == TradingSession.MIDDAY:
                return self._generate_midday_signal(symbol, candle, stock_data)
            elif session == TradingSession.CLOSING:
                return self._generate_closing_signal(symbol, candle, stock_data)
            
            return None
            
        except Exception as e:
            self.logger.debug(f"Error generating signal: {str(e)}")
            return None
    
    def _generate_morning_signal(self, symbol: str, candle: HistoricalCandle, stock_data: Dict[str, Any]) -> Optional[IntradaySignal]:
        """Generate morning breakout signal"""
        # Volume surge check
        volume_surge = (stock_data["volume_1min"] / stock_data["volume_5min_avg"]) * 100
        
        # Price breakout check (simplified)
        price_breakout = candle.price_change_pct > 1.5
        
        if volume_surge > 300 and price_breakout:
            return IntradaySignal(
                stock_code=symbol.replace(".KS", ""),
                stock_name=stock_data["name"],
                signal_type="morning_breakout",
                direction="long",
                strength=min(1.0, volume_surge / 500),
                confidence=0.8,
                entry_price=candle.close,
                stop_loss=candle.close * (1 + self.settings.STOP_LOSS_PCT / 100),
                profit_target=candle.close * (1 + self.settings.PROFIT_TARGET_PCT / 100),
                position_size_pct=self.settings.POSITION_SIZE_PCT,
                volume_surge_pct=volume_surge,
                price_breakout_pct=candle.price_change_pct,
                pattern_confirmation=True,
                signal_time=candle.datetime,
                session=TradingSession.OPENING,
                regime=self.strategy.current_regime,
                risk_reward_ratio=2.0,
                max_holding_minutes=120
            )
        
        return None
    
    def _generate_midday_signal(self, symbol: str, candle: HistoricalCandle, stock_data: Dict[str, Any]) -> Optional[IntradaySignal]:
        """Generate midday scalping signal"""
        # RSI oversold check
        rsi = stock_data["rsi_5min"]
        near_support = candle.close <= stock_data["support_1h"] * 1.005
        
        if rsi < 35 and near_support:
            return IntradaySignal(
                stock_code=symbol.replace(".KS", ""),
                stock_name=stock_data["name"],
                signal_type="midday_bounce",
                direction="long",
                strength=max(0.5, (50 - rsi) / 20),
                confidence=0.7,
                entry_price=candle.close,
                stop_loss=candle.close * 0.985,
                profit_target=candle.close * 1.02,
                position_size_pct=self.settings.POSITION_SIZE_PCT * 0.8,
                volume_surge_pct=200,
                price_breakout_pct=0,
                pattern_confirmation=True,
                signal_time=candle.datetime,
                session=TradingSession.MIDDAY,
                regime=self.strategy.current_regime,
                risk_reward_ratio=1.5,
                max_holding_minutes=60
            )
        
        return None
    
    def _generate_closing_signal(self, symbol: str, candle: HistoricalCandle, stock_data: Dict[str, Any]) -> Optional[IntradaySignal]:
        """Generate closing momentum signal"""
        # Strong momentum check
        momentum = stock_data["price_change_1h_pct"]
        
        if momentum > 2.0:
            return IntradaySignal(
                stock_code=symbol.replace(".KS", ""),
                stock_name=stock_data["name"],
                signal_type="closing_momentum",
                direction="long",
                strength=min(1.0, momentum / 5.0),
                confidence=0.75,
                entry_price=candle.close,
                stop_loss=candle.close * (1 + self.settings.STOP_LOSS_PCT / 100),
                profit_target=candle.close * 1.015,
                position_size_pct=self.settings.POSITION_SIZE_PCT * 0.7,
                volume_surge_pct=300,
                price_breakout_pct=momentum,
                pattern_confirmation=True,
                signal_time=candle.datetime,
                session=TradingSession.CLOSING,
                regime=self.strategy.current_regime,
                risk_reward_ratio=1.0,
                max_holding_minutes=30
            )
        
        return None
    
    async def _open_position(self, signal: IntradaySignal, candle: HistoricalCandle):
        """Open new position based on signal"""
        try:
            # Calculate position size
            position_value = self.current_capital * (signal.position_size_pct / 100)
            quantity = int(position_value / signal.entry_price)
            
            if quantity <= 0:
                return
            
            # Apply slippage
            execution_price = signal.entry_price * (1 + self.slippage_bps / 10000)
            
            # Calculate commission
            trade_value = quantity * execution_price
            commission = trade_value * self.commission_rate
            
            # Create trade record
            trade_id = f"{signal.stock_code}_{candle.datetime.strftime('%Y%m%d_%H%M%S')}"
            trade = BacktestTrade(
                trade_id=trade_id,
                symbol=candle.symbol,
                signal=signal,
                entry_time=candle.datetime,
                entry_price=execution_price,
                quantity=quantity,
                commission=commission
            )
            
            # Create position
            position_key = f"{candle.symbol}_{candle.datetime.date()}"
            position = BacktestPosition(
                symbol=candle.symbol,
                trade=trade,
                quantity=quantity,
                entry_price=execution_price,
                entry_time=candle.datetime,
                stop_loss=signal.stop_loss,
                take_profit=signal.profit_target,
                max_holding_minutes=signal.max_holding_minutes
            )
            
            # Update capital
            self.current_capital -= (trade_value + commission)
            
            # Store position
            self.active_positions[position_key] = position
            
            self.logger.debug(f"Opened position: {trade_id} at {execution_price:.0f}")
            
        except Exception as e:
            self.logger.error(f"Error opening position: {str(e)}")
    
    async def _close_position(self, position: BacktestPosition, exit_price: float, exit_time: datetime, exit_reason: str):
        """Close position and record trade"""
        try:
            # Apply slippage to exit
            execution_price = exit_price * (1 - self.slippage_bps / 10000)
            
            # Calculate P&L
            trade_pnl = (execution_price - position.entry_price) * position.quantity
            commission_exit = position.quantity * execution_price * self.commission_rate
            net_pnl = trade_pnl - position.trade.commission - commission_exit
            
            # Update trade record
            trade = position.trade
            trade.exit_time = exit_time
            trade.exit_price = execution_price
            trade.exit_reason = exit_reason
            trade.pnl = net_pnl
            trade.pnl_pct = (net_pnl / (position.entry_price * position.quantity)) * 100
            trade.commission += commission_exit
            trade.holding_time_minutes = int((exit_time - position.entry_time).total_seconds() / 60)
            trade.slippage = self.slippage_bps
            
            # Update capital
            proceeds = position.quantity * execution_price
            self.current_capital += proceeds - commission_exit
            
            # Update daily P&L
            self.daily_pnl[exit_time.date()] += net_pnl
            
            # Move to completed trades
            self.completed_trades.append(trade)
            
            # Remove from active positions
            position_key = f"{position.symbol}_{position.entry_time.date()}"
            if position_key in self.active_positions:
                del self.active_positions[position_key]
            
            self.logger.debug(f"Closed position: {trade.trade_id} at {execution_price:.0f}, "
                            f"P&L: {net_pnl:,.0f} KRW ({exit_reason})")
            
        except Exception as e:
            self.logger.error(f"Error closing position: {str(e)}")
    
    async def _close_all_positions(self, close_time: datetime):
        """Close all remaining positions at end of backtest"""
        for position in list(self.active_positions.values()):
            # Use last known price
            await self._close_position(position, position.current_price, close_time, "backtest_end")
    
    def _determine_market_regime(self, market_data: MarketData) -> MarketRegime:
        """Determine market regime from market data"""
        # Simplified regime detection
        if market_data.kospi_volume > 20_000_000_000_000:  # 20 trillion
            return MarketRegime.STRONG_BULL
        elif market_data.kospi_volume > 15_000_000_000_000:  # 15 trillion
            return MarketRegime.WEAK_BULL
        elif market_data.kospi_volume < 8_000_000_000_000:   # 8 trillion
            return MarketRegime.WEAK_BEAR
        else:
            return MarketRegime.NEUTRAL
    
    def _calculate_current_equity(self) -> float:
        """Calculate current total equity"""
        equity = self.current_capital
        
        # Add unrealized P&L from open positions
        for position in self.active_positions.values():
            equity += position.unrealized_pnl
        
        return equity
    
    def _generate_backtest_results(self) -> Dict[str, Any]:
        """Generate comprehensive backtest results"""
        return {
            "summary": {
                "initial_capital": self.initial_capital,
                "final_capital": self.current_capital,
                "total_return": ((self.current_capital - self.initial_capital) / self.initial_capital) * 100,
                "total_trades": self.metrics.total_trades,
                "win_rate": self.metrics.win_rate,
                "profit_factor": self.metrics.profit_factor,
                "sharpe_ratio": self.metrics.sharpe_ratio,
                "max_drawdown": self.metrics.max_drawdown
            },
            "metrics": {
                "total_pnl": self.metrics.total_pnl,
                "gross_profit": self.metrics.gross_profit,
                "gross_loss": self.metrics.gross_loss,
                "avg_win": self.metrics.avg_win,
                "avg_loss": self.metrics.avg_loss,
                "largest_win": self.metrics.largest_win,
                "largest_loss": self.metrics.largest_loss,
                "avg_holding_time_hours": self.metrics.avg_holding_time_minutes / 60,
                "avg_mae": self.metrics.avg_mae,
                "avg_mfe": self.metrics.avg_mfe
            },
            "session_analysis": {
                "morning": {
                    "trades": self.metrics.morning_trades,
                    "pnl": self.metrics.morning_pnl,
                    "avg_pnl": self.metrics.morning_pnl / max(1, self.metrics.morning_trades)
                },
                "midday": {
                    "trades": self.metrics.midday_trades,
                    "pnl": self.metrics.midday_pnl,
                    "avg_pnl": self.metrics.midday_pnl / max(1, self.metrics.midday_trades)
                },
                "closing": {
                    "trades": self.metrics.closing_trades,
                    "pnl": self.metrics.closing_pnl,
                    "avg_pnl": self.metrics.closing_pnl / max(1, self.metrics.closing_trades)
                }
            },
            "trades": [
                {
                    "trade_id": t.trade_id,
                    "symbol": t.symbol,
                    "signal_type": t.signal.signal_type,
                    "entry_time": t.entry_time.isoformat(),
                    "exit_time": t.exit_time.isoformat() if t.exit_time else None,
                    "entry_price": t.entry_price,
                    "exit_price": t.exit_price,
                    "quantity": t.quantity,
                    "pnl": t.pnl,
                    "pnl_pct": t.pnl_pct,
                    "holding_time_minutes": t.holding_time_minutes,
                    "exit_reason": t.exit_reason,
                    "mae": t.max_adverse_excursion,
                    "mfe": t.max_favorable_excursion
                }
                for t in self.completed_trades
            ],
            "equity_curve": self.equity_curve,
            "daily_pnl": dict(self.daily_pnl)
        }
    
    async def close(self):
        """Close backtesting engine"""
        await self.data_manager.close()
        self.logger.info("Backtesting engine closed")