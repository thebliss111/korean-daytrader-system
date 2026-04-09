"""
Ha Seung-hoon Intraday Trading Strategy
Enhanced methodology for Korean day trading with regime adaptation
"""

from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass, field
from datetime import datetime, time, timedelta
from enum import Enum
import asyncio
import logging
import numpy as np
import pandas as pd

from ..config.daytrading_settings import daytrading_settings
from ..core.pattern_detector import PatternDetector, PatternSignal
from ..data.realtime_feed import RealtimeFeed
from ..data.market_microstructure import MarketMicrostructure
from ..analysis.enhanced_signals import EnhancedSignalGenerator, create_enhanced_signal

class TradingSession(Enum):
    PRE_MARKET = "pre_market"
    OPENING = "opening"
    MIDDAY = "midday"
    CLOSING = "closing"
    POST_MARKET = "post_market"
    CLOSED = "closed"

class MarketRegime(Enum):
    STRONG_BULL = "strong_bull"
    WEAK_BULL = "weak_bull"
    NEUTRAL = "neutral"
    WEAK_BEAR = "weak_bear"
    STRONG_BEAR = "strong_bear"

@dataclass
class IntradaySignal:
    """Ha Seung-hoon intraday trading signal"""
    stock_code: str
    stock_name: str
    signal_type: str  # "morning_breakout", "midday_bounce", "closing_momentum"
    direction: str    # "long", "short"
    strength: float   # 0.0 to 1.0
    confidence: float # 0.0 to 1.0
    
    # Entry parameters
    entry_price: float
    stop_loss: float
    profit_target: float
    position_size_pct: float
    
    # Pattern details
    volume_surge_pct: float
    price_breakout_pct: float
    pattern_confirmation: bool
    
    # Timing
    signal_time: datetime = field(default_factory=datetime.now)
    session: TradingSession = TradingSession.MIDDAY
    regime: MarketRegime = MarketRegime.NEUTRAL
    
    # Risk metrics
    risk_reward_ratio: float = 0.0
    max_holding_minutes: int = 60
    
    @property
    def is_valid(self) -> bool:
        """Check if signal is valid for trading"""
        return (
            self.strength >= 0.6 and
            self.confidence >= 0.5 and
            (self.pattern_confirmation or self.confidence >= 0.65) and
            self.risk_reward_ratio >= 1.2
        )

class HaSeungHoonIntraday:
    """
    Enhanced Ha Seung-hoon methodology for Korean day trading
    Adapts proven swing trading patterns to intraday timeframes
    """
    
    def __init__(self):
        self.settings = daytrading_settings
        self.logger = logging.getLogger("daytrading.ha_seunghoon")
        
        # Core components
        self.pattern_detector = PatternDetector()
        self.realtime_feed = RealtimeFeed()
        self.market_structure = MarketMicrostructure()
        self.enhanced_signal_generator = EnhancedSignalGenerator()
        
        # State tracking
        self.current_session = TradingSession.CLOSED
        self.current_regime = MarketRegime.NEUTRAL
        self.market_condition = "normal"
        
        # Performance tracking
        self.session_signals: List[IntradaySignal] = []
        self.session_stats = {
            "signals_generated": 0,
            "signals_traded": 0,
            "win_rate": 0.0,
            "avg_return": 0.0
        }
        
        # Pattern cache for performance
        self.pattern_cache = {}
        self.last_cache_update = datetime.now()
    
    async def initialize(self) -> bool:
        """Initialize the intraday strategy"""
        try:
            self.logger.info("Initializing Ha Seung-hoon Intraday Strategy...")
            
            # Initialize components
            await self.pattern_detector.initialize()
            await self.realtime_feed.initialize()
            await self.market_structure.initialize()
            
            # Update market regime
            await self._update_market_regime()
            
            # Set initial session
            self._update_trading_session()
            
            self.logger.info(
                f"Ha Seung-hoon Intraday Strategy initialized - "
                f"Session: {self.current_session.value}, "
                f"Regime: {self.current_regime.value}"
            )
            
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to initialize strategy: {str(e)}", exc_info=True)
            return False
    
    async def scan_for_signals(self, stock_codes: List[str]) -> List[IntradaySignal]:
        """
        Scan stocks for Ha Seung-hoon intraday signals with enhanced filtering
        
        Args:
            stock_codes: List of stocks to scan
            
        Returns:
            List of valid trading signals (enhanced quality filtering applied)
        """
        try:
            # Update session and regime
            self._update_trading_session()
            await self._update_market_regime()
            
            if self.current_session == TradingSession.CLOSED:
                return []
            
            self.logger.info(
                f"Scanning {len(stock_codes)} stocks for {self.current_session.value} signals with enhanced filtering"
            )
            
            # Generate enhanced signals with VWAP confirmation
            enhanced_signals = await self._scan_stocks_with_enhanced_filtering(stock_codes)
            
            # Convert enhanced signals back to IntradaySignal format for compatibility
            valid_signals = []
            for enhanced_signal in enhanced_signals:
                if enhanced_signal and enhanced_signal.is_high_quality:
                    intraday_signal = self._convert_to_intraday_signal(enhanced_signal)
                    valid_signals.append(intraday_signal)
            
            # Sort by enhanced final score
            valid_signals.sort(key=lambda x: getattr(x, 'final_score', x.strength * x.confidence), reverse=True)
            
            # Update session stats
            self.session_signals.extend(valid_signals)
            self.session_stats["signals_generated"] += len(valid_signals)
            
            self.logger.info(
                f"Generated {len(valid_signals)} high-quality signals with enhanced filtering"
            )
            
            return valid_signals[:5]  # Return top 5 high-quality signals
            
        except Exception as e:
            self.logger.error(f"Error scanning for signals: {str(e)}", exc_info=True)
            return []
    
    async def _scan_stocks_parallel(self, stock_codes: List[str]) -> List[IntradaySignal]:
        """Scan stocks in parallel for performance"""
        batch_size = 20
        batches = [stock_codes[i:i + batch_size] for i in range(0, len(stock_codes), batch_size)]
        
        all_signals = []
        
        for batch_num, batch in enumerate(batches, 1):
            self.logger.debug(f"Processing batch {batch_num}/{len(batches)}")
            
            # Process batch in parallel
            tasks = [self._analyze_stock_intraday(stock_code) for stock_code in batch]
            batch_results = await asyncio.gather(*tasks, return_exceptions=True)
            
            # Collect successful results
            for result in batch_results:
                if isinstance(result, IntradaySignal):
                    all_signals.append(result)
                elif isinstance(result, Exception):
                    self.logger.warning(f"Stock analysis failed: {str(result)}")
            
            # Brief pause to avoid overwhelming the system
            await asyncio.sleep(0.05)
        
        return all_signals
    
    async def _scan_stocks_with_enhanced_filtering(self, stock_codes: List[str]) -> List:
        """Scan stocks with enhanced signal filtering using VWAP and multi-factor analysis"""
        batch_size = 10  # Smaller batches for enhanced processing
        batches = [stock_codes[i:i + batch_size] for i in range(0, len(stock_codes), batch_size)]
        
        all_enhanced_signals = []
        
        for batch_num, batch in enumerate(batches, 1):
            self.logger.debug(f"Processing enhanced batch {batch_num}/{len(batches)}")
            
            # Process batch in parallel
            tasks = [self._analyze_stock_with_enhancement(stock_code) for stock_code in batch]
            batch_results = await asyncio.gather(*tasks, return_exceptions=True)
            
            # Collect successful results
            for result in batch_results:
                if result is not None and not isinstance(result, Exception):
                    all_enhanced_signals.append(result)
                elif isinstance(result, Exception):
                    self.logger.warning(f"Enhanced stock analysis failed: {str(result)}")
            
            # Brief pause between batches
            await asyncio.sleep(0.1)
        
        return all_enhanced_signals
    
    async def _analyze_stock_with_enhancement(self, stock_code: str):
        """Analyze stock with enhanced signal generation"""
        try:
            # Get basic signal first
            base_signal = await self._analyze_stock_intraday(stock_code)
            if not base_signal:
                return None
            
            # Get additional data for enhanced analysis
            stock_data = await self.realtime_feed.get_stock_data(stock_code)
            historical_data = await self.realtime_feed.get_historical_data(stock_code, periods=100)
            
            if not stock_data or historical_data.empty:
                return None
            
            # Convert base signal to dict format
            base_signal_dict = {
                "signal_type": base_signal.signal_type,
                "direction": base_signal.direction,
                "strength": base_signal.strength,
                "confidence": base_signal.confidence,
                "entry_price": base_signal.entry_price,
                "stop_loss": base_signal.stop_loss,
                "profit_target": base_signal.profit_target
            }
            
            # Generate enhanced signal
            enhanced_signal = await create_enhanced_signal(
                stock_code,
                base_signal_dict,
                stock_data,
                historical_data
            )
            
            return enhanced_signal
            
        except Exception as e:
            self.logger.warning(f"Error in enhanced analysis for {stock_code}: {str(e)}")
            return None
    
    def _convert_to_intraday_signal(self, enhanced_signal) -> IntradaySignal:
        """Convert enhanced signal back to IntradaySignal for compatibility"""
        try:
            return IntradaySignal(
                stock_code=enhanced_signal.stock_code,
                stock_name=enhanced_signal.stock_name,
                signal_type=enhanced_signal.signal_type,
                direction=enhanced_signal.direction,
                strength=enhanced_signal.enhanced_strength,
                confidence=enhanced_signal.confidence,
                entry_price=enhanced_signal.entry_price,
                stop_loss=enhanced_signal.stop_loss,
                profit_target=enhanced_signal.profit_target,
                position_size_pct=enhanced_signal.dynamic_position_size,
                volume_surge_pct=enhanced_signal.volume_surge_pct,
                price_breakout_pct=0,  # Not directly available in enhanced signal
                pattern_confirmation=enhanced_signal.vwap_confirmation,
                signal_time=enhanced_signal.signal_time,
                session=self.current_session,
                regime=self.current_regime,
                risk_reward_ratio=enhanced_signal.risk_reward_ratio,
                max_holding_minutes=enhanced_signal.max_wait_minutes
            )
        except Exception as e:
            self.logger.error(f"Error converting enhanced signal: {str(e)}")
            return None
    
    async def _analyze_stock_intraday(self, stock_code: str) -> Optional[IntradaySignal]:
        """Analyze individual stock for intraday Ha Seung-hoon patterns"""
        try:
            # Get real-time data
            stock_data = await self.realtime_feed.get_stock_data(stock_code)
            if not stock_data:
                return None
            
            # Check cache first
            cache_key = f"{stock_code}_{self.current_session.value}"
            if self._is_cache_valid(cache_key):
                return self.pattern_cache.get(cache_key)
            
            # Analyze based on current session
            signal = None
            
            if self.current_session == TradingSession.OPENING:
                signal = await self._analyze_morning_breakout(stock_code, stock_data)
            elif self.current_session == TradingSession.MIDDAY:
                signal = await self._analyze_midday_patterns(stock_code, stock_data)
            elif self.current_session == TradingSession.CLOSING:
                signal = await self._analyze_closing_momentum(stock_code, stock_data)
            
            # Cache result
            if signal:
                self.pattern_cache[cache_key] = signal
            
            return signal
            
        except Exception as e:
            self.logger.warning(f"Error analyzing {stock_code}: {str(e)}")
            return None
    
    async def _analyze_morning_breakout(self, stock_code: str, stock_data: Dict) -> Optional[IntradaySignal]:
        """
        Analyze morning breakout patterns (9:00-10:00 AM)
        Ha Seung-hoon's 장초반 급등주 포착 methodology
        """
        try:
            current_price = stock_data["current_price"]
            volume_1min = stock_data["volume_1min"]
            volume_5min_avg = stock_data["volume_5min_avg"]
            
            # Get market cap category
            market_cap = stock_data.get("market_cap", 0)
            cap_category = self._get_market_cap_category(market_cap)
            
            # Volume surge detection
            volume_threshold = self.settings.INTRADAY_VOLUME_THRESHOLDS["morning_breakout"][cap_category]
            volume_surge_pct = (volume_1min / max(volume_5min_avg, 1)) * 100
            
            if volume_surge_pct < volume_threshold:
                return None
            
            # Price breakout detection
            resistance_level = stock_data.get("resistance_1h", current_price)
            price_breakout_pct = ((current_price - resistance_level) / resistance_level) * 100
            
            if price_breakout_pct < self.settings.BREAKOUT_THRESHOLDS["price_move_pct"]:
                return None
            
            # Pattern confirmation
            pattern_signals = await self.pattern_detector.detect_breakout_pattern(stock_code, "1min")
            if not pattern_signals or not pattern_signals.is_confirmed:
                return None
            
            # Calculate entry parameters
            entry_price = current_price
            stop_loss = entry_price * (1 - abs(self.settings.STOP_LOSS_PCT) / 100)
            profit_target = entry_price * (1 + abs(self.settings.PROFIT_TARGET_PCT) / 100)
            
            # Position sizing based on regime
            base_size = self.settings.POSITION_SIZE_PCT
            regime_multiplier = self._get_regime_position_multiplier()
            position_size_pct = base_size * regime_multiplier
            
            # Calculate signal strength and confidence
            strength = min(1.0, (volume_surge_pct / volume_threshold) * 0.5 + 
                          (price_breakout_pct / 3.0) * 0.5)
            confidence = pattern_signals.confidence
            
            # Risk-reward ratio
            risk = abs(entry_price - stop_loss)
            reward = abs(profit_target - entry_price)
            risk_reward_ratio = reward / risk if risk > 0 else 0
            
            return IntradaySignal(
                stock_code=stock_code,
                stock_name=stock_data.get("name", stock_code),
                signal_type="morning_breakout",
                direction="long",
                strength=strength,
                confidence=confidence,
                entry_price=entry_price,
                stop_loss=stop_loss,
                profit_target=profit_target,
                position_size_pct=position_size_pct,
                volume_surge_pct=volume_surge_pct,
                price_breakout_pct=price_breakout_pct,
                pattern_confirmation=True,
                session=self.current_session,
                regime=self.current_regime,
                risk_reward_ratio=risk_reward_ratio,
                max_holding_minutes=120  # 2 hours max for morning breakouts
            )
            
        except Exception as e:
            self.logger.error(f"Error in morning breakout analysis for {stock_code}: {str(e)}")
            return None
    
    async def _analyze_midday_patterns(self, stock_code: str, stock_data: Dict) -> Optional[IntradaySignal]:
        """
        Analyze midday patterns (10:00-14:00)
        Focus on mean reversion and scalping opportunities
        """
        try:
            current_price = stock_data["current_price"]
            
            # Check for oversold bounce opportunity
            rsi_5min = stock_data.get("rsi_5min", 50)
            support_level = stock_data.get("support_1h", current_price * 0.98)
            
            # Oversold bounce signal
            if rsi_5min < 30 and current_price <= support_level * 1.005:  # Near support
                volume_surge_pct = self._calculate_volume_surge(stock_data, "midday_scalping")
                
                if volume_surge_pct > 200:  # Minimum volume for scalping
                    entry_price = current_price
                    stop_loss = entry_price * (1 - 0.015)  # 1.5% stop for scalping
                    profit_target = entry_price * (1 + 0.02)  # 2% target for scalping
                    
                    strength = min(1.0, (50 - rsi_5min) / 20)  # Stronger when more oversold
                    confidence = 0.7  # Moderate confidence for mean reversion
                    
                    return IntradaySignal(
                        stock_code=stock_code,
                        stock_name=stock_data.get("name", stock_code),
                        signal_type="midday_bounce",
                        direction="long",
                        strength=strength,
                        confidence=confidence,
                        entry_price=entry_price,
                        stop_loss=stop_loss,
                        profit_target=profit_target,
                        position_size_pct=self.settings.POSITION_SIZE_PCT * 0.8,  # Smaller size for scalping
                        volume_surge_pct=volume_surge_pct,
                        price_breakout_pct=0,
                        pattern_confirmation=True,
                        session=self.current_session,
                        regime=self.current_regime,
                        risk_reward_ratio=(profit_target - entry_price) / (entry_price - stop_loss),
                        max_holding_minutes=60  # 1 hour max for scalping
                    )
            
            return None
            
        except Exception as e:
            self.logger.error(f"Error in midday analysis for {stock_code}: {str(e)}")
            return None
    
    async def _analyze_closing_momentum(self, stock_code: str, stock_data: Dict) -> Optional[IntradaySignal]:
        """
        Analyze closing momentum patterns (14:00-15:20)
        Ha Seung-hoon's 오후장 마감 매매 methodology
        """
        try:
            current_price = stock_data["current_price"]
            
            # Check for final push momentum
            price_change_1h = stock_data.get("price_change_1h_pct", 0)
            volume_surge_pct = self._calculate_volume_surge(stock_data, "closing_momentum")
            
            # Strong momentum with volume confirmation
            if price_change_1h > 2.0 and volume_surge_pct > 300:
                # Momentum continuation signal
                entry_price = current_price
                stop_loss = entry_price * (1 - abs(self.settings.STOP_LOSS_PCT) / 100)
                profit_target = entry_price * (1 + 0.015)  # Smaller target for closing
                
                strength = min(1.0, price_change_1h / 5.0)
                confidence = min(1.0, volume_surge_pct / 500)
                
                return IntradaySignal(
                    stock_code=stock_code,
                    stock_name=stock_data.get("name", stock_code),
                    signal_type="closing_momentum",
                    direction="long",
                    strength=strength,
                    confidence=confidence,
                    entry_price=entry_price,
                    stop_loss=stop_loss,
                    profit_target=profit_target,
                    position_size_pct=self.settings.POSITION_SIZE_PCT * 0.7,  # Smaller size for closing
                    volume_surge_pct=volume_surge_pct,
                    price_breakout_pct=price_change_1h,
                    pattern_confirmation=True,
                    session=self.current_session,
                    regime=self.current_regime,
                    risk_reward_ratio=(profit_target - entry_price) / (entry_price - stop_loss),
                    max_holding_minutes=30  # Short holding for closing trades
                )
            
            return None
            
        except Exception as e:
            self.logger.error(f"Error in closing analysis for {stock_code}: {str(e)}")
            return None
    
    def _calculate_volume_surge(self, stock_data: Dict, session_type: str) -> float:
        """Calculate volume surge percentage for given session"""
        volume_1min = stock_data.get("volume_1min", 0)
        volume_5min_avg = stock_data.get("volume_5min_avg", 1)
        
        return (volume_1min / max(volume_5min_avg, 1)) * 100
    
    def _get_market_cap_category(self, market_cap: int) -> str:
        """Categorize stock by market cap"""
        if market_cap >= 10_000_000_000_000:  # 10조 이상
            return "large_cap"
        elif market_cap >= 1_000_000_000_000:  # 1조 이상
            return "mid_cap"
        else:
            return "small_cap"
    
    def _update_trading_session(self):
        """Update current trading session based on time"""
        now = datetime.now().time()
        
        if now < self.settings.PRE_MARKET_START:
            self.current_session = TradingSession.CLOSED
        elif now < self.settings.MARKET_OPEN:
            self.current_session = TradingSession.PRE_MARKET
        elif now < self.settings.OPENING_SESSION_END:
            self.current_session = TradingSession.OPENING
        elif now < self.settings.CLOSING_SESSION_START:
            self.current_session = TradingSession.MIDDAY
        elif now < self.settings.POSITION_CLOSURE_TIME:
            self.current_session = TradingSession.CLOSING
        elif now < self.settings.POST_MARKET_END:
            self.current_session = TradingSession.POST_MARKET
        else:
            self.current_session = TradingSession.CLOSED
    
    async def _update_market_regime(self):
        """Update market regime based on current conditions"""
        try:
            # Get market data
            market_data = await self.market_structure.get_current_market_data()
            
            kospi_change = market_data.get("kospi_change_pct", 0)
            volume_ratio = market_data.get("volume_vs_avg", 1.0)
            breadth = market_data.get("advance_decline_ratio", 0.5)
            
            # Determine regime
            if kospi_change > 1.5 and volume_ratio > 1.5 and breadth > 0.7:
                self.current_regime = MarketRegime.STRONG_BULL
            elif kospi_change > 0.5 and volume_ratio > 1.0 and breadth > 0.55:
                self.current_regime = MarketRegime.WEAK_BULL
            elif kospi_change < -1.5 and volume_ratio > 1.5 and breadth < 0.3:
                self.current_regime = MarketRegime.STRONG_BEAR
            elif kospi_change < -0.5 and breadth < 0.45:
                self.current_regime = MarketRegime.WEAK_BEAR
            else:
                self.current_regime = MarketRegime.NEUTRAL
                
        except Exception as e:
            self.logger.warning(f"Error updating market regime: {str(e)}")
            self.current_regime = MarketRegime.NEUTRAL
    
    def _get_regime_position_multiplier(self) -> float:
        """Get position size multiplier based on market regime"""
        multipliers = {
            MarketRegime.STRONG_BULL: 1.2,
            MarketRegime.WEAK_BULL: 1.0,
            MarketRegime.NEUTRAL: 0.8,
            MarketRegime.WEAK_BEAR: 0.7,
            MarketRegime.STRONG_BEAR: 0.6
        }
        return multipliers.get(self.current_regime, 0.8)
    
    def _is_cache_valid(self, cache_key: str) -> bool:
        """Check if cached pattern is still valid"""
        if cache_key not in self.pattern_cache:
            return False
        
        # Cache valid for 1 minute in day trading
        cache_age = datetime.now() - self.last_cache_update
        return cache_age.total_seconds() < 60
    
    def get_session_summary(self) -> Dict[str, Any]:
        """Get current session summary"""
        return {
            "current_session": self.current_session.value,
            "current_regime": self.current_regime.value,
            "signals_generated": len(self.session_signals),
            "valid_signals": len([s for s in self.session_signals if s.is_valid]),
            "avg_signal_strength": np.mean([s.strength for s in self.session_signals]) if self.session_signals else 0,
            "avg_confidence": np.mean([s.confidence for s in self.session_signals]) if self.session_signals else 0,
            "session_stats": self.session_stats
        }