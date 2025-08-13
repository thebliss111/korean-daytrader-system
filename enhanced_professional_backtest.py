#!/usr/bin/env python3
"""
Enhanced Professional Backtest with Signal Optimization
Integrates Volume and Momentum Analysis for Realistic Win Rates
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
import warnings
warnings.filterwarnings('ignore')

# Import our signal analyzers
import sys
sys.path.append('src')
from signals.volume_analyzer import VolumeAnalyzer, VolumeSignal
from signals.momentum_analyzer import MomentumAnalyzer, MomentumSignal
from signals.signal_combiner import SignalCombiner, CombinedSignal, SignalStrength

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
class EnhancedTrade:
    """Enhanced trade with signal details"""
    trade_id: str
    stock_code: str
    stock_name: str
    entry_time: datetime
    entry_price: float
    position_size: int
    position_value: float
    
    # Signal information
    signal_type: str
    signal_strength: float
    signal_confidence: float
    expected_win_prob: float
    
    # Exit details
    exit_time: Optional[datetime] = None
    exit_price: Optional[float] = None
    exit_reason: str = "open"
    
    # Performance
    gross_pnl: float = 0.0
    net_pnl: float = 0.0
    pnl_pct: float = 0.0
    holding_minutes: float = 0.0
    
    # Costs
    total_costs: float = 0.0
    
    # Quality
    session: str = "midday"
    
    @property
    def is_winner(self) -> bool:
        return self.net_pnl > 0
    
    @property
    def is_closed(self) -> bool:
        return self.exit_time is not None

class EnhancedProfessionalEngine:
    """
    Enhanced professional backtesting with signal optimization
    Targets 55%+ win rate through professional signal analysis
    """
    
    def __init__(self, initial_capital: float = 10_000_000):
        self.initial_capital = initial_capital
        self.current_capital = initial_capital
        self.current_positions: Dict[str, EnhancedTrade] = {}
        self.closed_trades: List[EnhancedTrade] = []
        self.daily_pnl: List[float] = []
        self.equity_curve: List[Tuple[datetime, float]] = []
        
        # Enhanced signal analyzers
        self.volume_analyzer = VolumeAnalyzer()
        self.momentum_analyzer = MomentumAnalyzer()
        self.signal_combiner = SignalCombiner()
        
        # Trading parameters (optimized for signals)
        self.max_positions = 4
        self.base_position_size = 2.5  # Will be adjusted by signal strength
        
        # Korean stock universe with enhanced data
        self.korean_stocks = self._initialize_stock_universe()
        
        # Historical data simulation
        self.historical_data_cache = {}
        
        self.logger = logging.getLogger("enhanced_backtest")
    
    def _initialize_stock_universe(self) -> List[Dict]:
        """Initialize Korean stock universe with enhanced parameters"""
        return [
            {
                "code": "005930", "name": "Samsung Electronics",
                "base_price": 70000, "volatility": 0.025, "avg_volume": 500_000_000_000,
                "market_cap": "large_cap", "sector": "technology"
            },
            {
                "code": "000660", "name": "SK Hynix", 
                "base_price": 120000, "volatility": 0.035, "avg_volume": 200_000_000_000,
                "market_cap": "large_cap", "sector": "technology"
            },
            {
                "code": "035420", "name": "NAVER",
                "base_price": 180000, "volatility": 0.030, "avg_volume": 150_000_000_000,
                "market_cap": "large_cap", "sector": "technology"
            },
            {
                "code": "051910", "name": "LG Chem",
                "base_price": 450000, "volatility": 0.028, "avg_volume": 100_000_000_000,
                "market_cap": "large_cap", "sector": "chemical"
            },
            {
                "code": "006400", "name": "Samsung SDI",
                "base_price": 280000, "volatility": 0.040, "avg_volume": 80_000_000_000,
                "market_cap": "mid_cap", "sector": "battery"
            },
            {
                "code": "035720", "name": "Kakao",
                "base_price": 45000, "volatility": 0.045, "avg_volume": 120_000_000_000,
                "market_cap": "mid_cap", "sector": "technology"
            }
        ]  
  
    def generate_historical_data(self, stock_info: Dict, start_date: datetime, 
                                end_date: datetime) -> Dict[str, pd.DataFrame]:
        """Generate realistic historical data for signal analysis"""
        try:
            # Generate minute-by-minute data
            dates = pd.date_range(start=start_date, end=end_date, freq='D')
            trading_dates = [d for d in dates if d.weekday() < 5]
            
            all_data_1min = []
            current_price = stock_info['base_price']
            
            for date in trading_dates:
                # Generate trading day data (9:00-15:20)
                market_minutes = pd.date_range(
                    start=date.replace(hour=9, minute=0),
                    end=date.replace(hour=15, minute=20),
                    freq='1min'
                )
                
                daily_vol = stock_info['volatility']
                minute_vol = daily_vol / np.sqrt(380)
                
                for minute in market_minutes:
                    # Realistic price movement with mean reversion
                    price_change = np.random.normal(0, minute_vol) * current_price
                    
                    # Add mean reversion
                    reversion = (stock_info['base_price'] - current_price) * 0.001
                    current_price += price_change + reversion
                    
                    # Ensure reasonable bounds
                    current_price = max(current_price, stock_info['base_price'] * 0.7)
                    current_price = min(current_price, stock_info['base_price'] * 1.3)
                    
                    # Generate volume with realistic patterns
                    hour = minute.hour
                    base_vol = stock_info['avg_volume'] / 380  # Per minute
                    
                    if hour == 9:  # Opening hour
                        vol_multiplier = np.random.uniform(2.0, 5.0)
                    elif hour >= 14:  # Closing hours
                        vol_multiplier = np.random.uniform(1.5, 3.0)
                    else:  # Midday
                        vol_multiplier = np.random.uniform(0.5, 1.5)
                    
                    volume = int(base_vol * vol_multiplier)
                    
                    all_data_1min.append({
                        'datetime': minute,
                        'open': current_price,
                        'high': current_price * (1 + abs(np.random.normal(0, minute_vol/2))),
                        'low': current_price * (1 - abs(np.random.normal(0, minute_vol/2))),
                        'close': current_price,
                        'volume': volume
                    })
            
            # Create 1-minute DataFrame
            df_1min = pd.DataFrame(all_data_1min)
            df_1min.set_index('datetime', inplace=True)
            
            # Create 5-minute and 15-minute data
            df_5min = df_1min.resample('5min').agg({
                'open': 'first',
                'high': 'max',
                'low': 'min',
                'close': 'last',
                'volume': 'sum'
            }).dropna()
            
            df_15min = df_1min.resample('15min').agg({
                'open': 'first',
                'high': 'max',
                'low': 'min',
                'close': 'last',
                'volume': 'sum'
            }).dropna()
            
            return {
                '1min': df_1min,
                '5min': df_5min,
                '15min': df_15min
            }
            
        except Exception as e:
            self.logger.error(f"Error generating historical data: {str(e)}")
            return {}
    
    def scan_for_enhanced_signals(self, trading_date: datetime, session: TradingSession) -> List[CombinedSignal]:
        """Scan for enhanced signals using professional analyzers"""
        try:
            signals = []
            
            # Scan each stock in universe
            for stock_info in self.korean_stocks:
                stock_code = stock_info['code']
                
                # Get or generate historical data
                if stock_code not in self.historical_data_cache:
                    self.historical_data_cache[stock_code] = self.generate_historical_data(
                        stock_info, trading_date - timedelta(days=30), trading_date
                    )
                
                historical_data = self.historical_data_cache[stock_code]
                if not historical_data:
                    continue
                
                # Generate current market data
                current_data = self._generate_current_data(stock_info, trading_date, session)
                
                # Volume analysis
                volume_signal = self.volume_analyzer.analyze_volume_surge(
                    stock_code, current_data, historical_data['1min']
                )
                
                # Momentum analysis
                momentum_signal = self.momentum_analyzer.analyze_momentum(
                    stock_code, historical_data, historical_data['1min'], current_data
                )
                
                # Combine signals
                if volume_signal or momentum_signal:
                    combined_signal = self.signal_combiner.combine_signals(
                        volume_signal, momentum_signal, current_data['price']
                    )
                    
                    if combined_signal and combined_signal.is_valid:
                        signals.append(combined_signal)
            
            return signals
            
        except Exception as e:
            self.logger.error(f"Error scanning for enhanced signals: {str(e)}")
            return []
    
    def _generate_current_data(self, stock_info: Dict, trading_date: datetime, 
                             session: TradingSession) -> Dict[str, Any]:
        """Generate realistic current market data"""
        try:
            # Base price with some variation
            base_price = stock_info['base_price']
            price_variation = np.random.uniform(-0.03, 0.03)  # ±3% variation
            current_price = base_price * (1 + price_variation)
            
            # Volume based on session
            base_volume = stock_info['avg_volume'] / 380  # Per minute
            
            session_multipliers = {
                TradingSession.OPENING: np.random.uniform(3.0, 8.0),  # High opening volume
                TradingSession.MIDDAY: np.random.uniform(0.8, 2.0),   # Normal midday
                TradingSession.CLOSING: np.random.uniform(2.0, 5.0)   # Elevated closing
            }
            
            volume_multiplier = session_multipliers.get(session, 1.0)
            current_volume = int(base_volume * volume_multiplier)
            
            return {
                'price': current_price,
                'volume': current_volume,
                'timestamp': trading_date.replace(
                    hour=9 + session.value.__hash__() % 6,
                    minute=np.random.randint(0, 60)
                )
            }
            
        except Exception as e:
            self.logger.error(f"Error generating current data: {str(e)}")
            return {'price': 50000, 'volume': 1000, 'timestamp': trading_date}
    
    def run_enhanced_backtest(self, start_date: datetime, end_date: datetime):
        """Run enhanced backtest with professional signals"""
        try:
            self.logger.info("🚀 Starting Enhanced Professional Backtest with Signal Optimization")
            
            # Generate trading days
            trading_days = self._generate_trading_days(start_date, end_date)
            total_days = len(trading_days)
            
            self.logger.info(f"📅 Enhanced backtesting {total_days} trading days")
            
            # Initialize equity curve
            self.equity_curve.append((start_date, self.current_capital))
            
            for day_num, trading_date in enumerate(trading_days, 1):
                # Progress logging
                if day_num % 25 == 0 or day_num == total_days:
                    progress = (day_num / total_days) * 100
                    self.logger.info(f"📊 Enhanced Progress: {progress:.1f}% ({day_num}/{total_days} days)")
                
                # Simulate enhanced trading day
                daily_pnl = self._simulate_enhanced_day(trading_date)
                self.daily_pnl.append(daily_pnl)
                
                # Update equity curve
                self.equity_curve.append((trading_date, self.current_capital))
                
                # Risk check
                if self.current_capital <= self.initial_capital * 0.6:
                    self.logger.warning(f"⚠️ Capital dropped to 60% - Stopping at {trading_date.date()}")
                    break
            
            # Calculate final metrics
            metrics = self._calculate_enhanced_metrics()
            
            self.logger.info("✅ Enhanced professional backtest completed")
            return metrics
            
        except Exception as e:
            self.logger.error(f"Enhanced backtest error: {str(e)}", exc_info=True)
            raise
    
    def _simulate_enhanced_day(self, trading_date: datetime) -> float:
        """Simulate trading day with enhanced signals"""
        try:
            daily_start_capital = self.current_capital
            
            # Close overnight positions
            self._close_overnight_positions()
            
            # Trade each session with enhanced signals
            for session in [TradingSession.OPENING, TradingSession.MIDDAY, TradingSession.CLOSING]:
                # Scan for enhanced signals
                signals = self.scan_for_enhanced_signals(trading_date, session)
                
                # Process top signals (limit to prevent overtrading)
                top_signals = sorted(signals, key=lambda s: s.validation_score, reverse=True)[:2]
                
                for signal in top_signals:
                    self._process_enhanced_signal(signal, trading_date)
                
                # Manage existing positions
                self._manage_enhanced_positions(trading_date)
            
            # EOD closure
            self._close_eod_positions(trading_date)
            
            return self.current_capital - daily_start_capital
            
        except Exception as e:
            self.logger.error(f"Error in enhanced trading day: {str(e)}")
            return 0.0