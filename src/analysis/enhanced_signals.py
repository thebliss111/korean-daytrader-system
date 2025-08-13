"""
Enhanced Signal Generation System with VWAP and Multi-Factor Analysis
Implementation of AI consultation recommendations for improved win rates
"""

from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass
from datetime import datetime, timedelta
import asyncio
import logging
import numpy as np
import pandas as pd
from enum import Enum

class SignalQuality(Enum):
    EXCELLENT = "excellent"      # >90% confidence
    GOOD = "good"               # 75-90% confidence
    MODERATE = "moderate"       # 60-75% confidence
    WEAK = "weak"              # <60% confidence

class MarketSentiment(Enum):
    VERY_BULLISH = "very_bullish"
    BULLISH = "bullish"
    NEUTRAL = "neutral"
    BEARISH = "bearish"
    VERY_BEARISH = "very_bearish"

@dataclass
class EnhancedSignal:
    """Enhanced signal with multi-factor analysis and VWAP confirmation"""
    stock_code: str
    stock_name: str
    signal_type: str
    direction: str
    
    # Core signal metrics
    base_strength: float        # Original signal strength
    enhanced_strength: float    # Enhanced with VWAP/sentiment
    confidence: float
    quality: SignalQuality
    
    # VWAP Analysis
    vwap_confirmation: bool
    vwap_distance_pct: float    # Distance from VWAP
    vwap_trend: str            # "bullish", "bearish", "neutral"
    
    # Multi-timeframe confirmation
    tf_5min_confirm: bool
    tf_15min_confirm: bool
    tf_1h_confirm: bool
    
    # Volume analysis
    volume_surge_pct: float
    volume_quality: str        # "excellent", "good", "moderate", "weak"
    relative_volume: float     # Volume vs 20-day average
    
    # Market sentiment
    market_sentiment: MarketSentiment
    sentiment_score: float     # -1.0 to 1.0
    sentiment_confirmation: bool
    
    # Entry parameters (enhanced)
    entry_price: float
    stop_loss: float
    profit_target: float
    dynamic_position_size: float  # Adjusted based on signal quality
    
    # Risk metrics
    risk_reward_ratio: float
    expected_return: float     # Probability-weighted return
    max_adverse_excursion: float  # Expected MAE
    
    # Timing
    signal_time: datetime
    urgency: str              # "immediate", "normal", "patient"
    max_wait_minutes: int     # How long to wait for entry
    
    @property
    def is_high_quality(self) -> bool:
        """Check if signal meets high-quality criteria"""
        return (
            self.enhanced_strength >= 0.75 and
            self.confidence >= 0.8 and
            self.vwap_confirmation and
            self.volume_quality in ["excellent", "good"] and
            self.risk_reward_ratio >= 2.0 and
            self.sentiment_confirmation
        )
    
    @property
    def final_score(self) -> float:
        """Calculate final signal score for ranking"""
        base_score = self.enhanced_strength * self.confidence
        
        # VWAP bonus
        vwap_bonus = 0.1 if self.vwap_confirmation else -0.05
        
        # Multi-timeframe bonus
        tf_confirms = sum([self.tf_5min_confirm, self.tf_15min_confirm, self.tf_1h_confirm])
        tf_bonus = tf_confirms * 0.05
        
        # Volume quality bonus
        volume_bonus = {
            "excellent": 0.15,
            "good": 0.1,
            "moderate": 0.05,
            "weak": -0.1
        }.get(self.volume_quality, 0)
        
        # Sentiment bonus
        sentiment_bonus = 0.1 if self.sentiment_confirmation else -0.05
        
        return min(1.0, base_score + vwap_bonus + tf_bonus + volume_bonus + sentiment_bonus)

class EnhancedSignalGenerator:
    """
    Enhanced signal generation system implementing AI consultation recommendations
    Focus on improving win rate through better signal quality and filtering
    """
    
    def __init__(self):
        self.logger = logging.getLogger("enhanced_signals")
        
        # VWAP calculation periods
        self.vwap_periods = {
            "5min": 5,
            "15min": 15,
            "1h": 60,
            "session": None  # Full session VWAP
        }
        
        # Signal quality thresholds
        self.quality_thresholds = {
            SignalQuality.EXCELLENT: 0.9,
            SignalQuality.GOOD: 0.75,
            SignalQuality.MODERATE: 0.6,
            SignalQuality.WEAK: 0.0
        }
        
        # Volume quality classification
        self.volume_thresholds = {
            "excellent": 5.0,   # 5x average volume
            "good": 3.0,        # 3x average volume
            "moderate": 1.5,    # 1.5x average volume
            "weak": 0.8         # Below average volume
        }
        
        # Multi-timeframe weights
        self.timeframe_weights = {
            "5min": 0.2,
            "15min": 0.3,
            "1h": 0.5
        }
    
    async def generate_enhanced_signal(
        self, 
        stock_code: str, 
        base_signal: Dict[str, Any],
        market_data: Dict[str, Any],
        historical_data: pd.DataFrame
    ) -> Optional[EnhancedSignal]:
        """
        Generate enhanced signal with VWAP confirmation and multi-factor analysis
        
        Args:
            stock_code: Stock symbol
            base_signal: Original signal data
            market_data: Current market data
            historical_data: Historical price/volume data
            
        Returns:
            Enhanced signal or None if filtering criteria not met
        """
        try:
            self.logger.debug(f"Generating enhanced signal for {stock_code}")
            
            # Calculate VWAP analysis
            vwap_analysis = await self._calculate_vwap_analysis(historical_data, market_data)
            if not vwap_analysis["confirmation"]:
                self.logger.debug(f"VWAP confirmation failed for {stock_code}")
                return None
            
            # Multi-timeframe confirmation
            tf_analysis = await self._analyze_multiple_timeframes(historical_data, base_signal)
            
            # Volume quality assessment
            volume_analysis = self._analyze_volume_quality(market_data, historical_data)
            
            # Market sentiment analysis
            sentiment_analysis = await self._analyze_market_sentiment(stock_code, market_data)
            
            # Calculate enhanced strength
            enhanced_strength = self._calculate_enhanced_strength(
                base_signal["strength"],
                vwap_analysis,
                tf_analysis,
                volume_analysis,
                sentiment_analysis
            )
            
            # Dynamic position sizing based on signal quality
            dynamic_position = self._calculate_dynamic_position_size(
                enhanced_strength,
                vwap_analysis,
                volume_analysis,
                sentiment_analysis
            )
            
            # Risk metrics calculation
            risk_metrics = self._calculate_enhanced_risk_metrics(
                base_signal,
                enhanced_strength,
                volume_analysis
            )
            
            # Signal quality classification
            quality = self._classify_signal_quality(enhanced_strength, vwap_analysis, tf_analysis)
            
            # Create enhanced signal
            enhanced_signal = EnhancedSignal(
                stock_code=stock_code,
                stock_name=market_data.get("name", stock_code),
                signal_type=base_signal["signal_type"],
                direction=base_signal["direction"],
                
                # Core metrics
                base_strength=base_signal["strength"],
                enhanced_strength=enhanced_strength,
                confidence=base_signal["confidence"],
                quality=quality,
                
                # VWAP Analysis
                vwap_confirmation=vwap_analysis["confirmation"],
                vwap_distance_pct=vwap_analysis["distance_pct"],
                vwap_trend=vwap_analysis["trend"],
                
                # Multi-timeframe
                tf_5min_confirm=tf_analysis["5min"],
                tf_15min_confirm=tf_analysis["15min"],
                tf_1h_confirm=tf_analysis["1h"],
                
                # Volume
                volume_surge_pct=volume_analysis["surge_pct"],
                volume_quality=volume_analysis["quality"],
                relative_volume=volume_analysis["relative_volume"],
                
                # Sentiment
                market_sentiment=sentiment_analysis["sentiment"],
                sentiment_score=sentiment_analysis["score"],
                sentiment_confirmation=sentiment_analysis["confirmation"],
                
                # Entry parameters
                entry_price=base_signal["entry_price"],
                stop_loss=risk_metrics["stop_loss"],
                profit_target=risk_metrics["profit_target"],
                dynamic_position_size=dynamic_position,
                
                # Risk
                risk_reward_ratio=risk_metrics["risk_reward_ratio"],
                expected_return=risk_metrics["expected_return"],
                max_adverse_excursion=risk_metrics["max_adverse_excursion"],
                
                # Timing
                signal_time=datetime.now(),
                urgency=self._determine_urgency(enhanced_strength, vwap_analysis),
                max_wait_minutes=self._calculate_max_wait_time(quality, base_signal["signal_type"])
            )
            
            # Final filtering - only return high-quality signals
            if enhanced_signal.final_score >= 0.7:  # Minimum threshold for trading
                self.logger.info(
                    f"High-quality signal generated for {stock_code}: "
                    f"Score={enhanced_signal.final_score:.3f}, "
                    f"Quality={quality.value}, "
                    f"VWAP={vwap_analysis['confirmation']}"
                )
                return enhanced_signal
            else:
                self.logger.debug(f"Signal filtered out for {stock_code}: Score={enhanced_signal.final_score:.3f}")
                return None
                
        except Exception as e:
            self.logger.error(f"Error generating enhanced signal for {stock_code}: {str(e)}", exc_info=True)
            return None
    
    async def _calculate_vwap_analysis(
        self, 
        historical_data: pd.DataFrame, 
        current_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Calculate VWAP analysis with multiple timeframes"""
        try:
            current_price = current_data["current_price"]
            
            # Calculate session VWAP (most important)
            session_vwap = self._calculate_session_vwap(historical_data)
            
            # Calculate distance from VWAP
            vwap_distance_pct = ((current_price - session_vwap) / session_vwap) * 100
            
            # VWAP trend analysis
            vwap_5min = self._calculate_period_vwap(historical_data, 5)
            vwap_15min = self._calculate_period_vwap(historical_data, 15)
            
            # Determine VWAP trend
            if vwap_5min > vwap_15min > session_vwap:
                vwap_trend = "bullish"
            elif vwap_5min < vwap_15min < session_vwap:
                vwap_trend = "bearish"
            else:
                vwap_trend = "neutral"
            
            # VWAP confirmation logic
            confirmation = False
            
            # For long signals: price should be above VWAP with upward trend
            if current_data.get("direction") == "long":
                confirmation = (
                    current_price > session_vwap and
                    vwap_trend in ["bullish", "neutral"] and
                    abs(vwap_distance_pct) <= 2.0  # Within 2% of VWAP
                )
            
            # For short signals: price should be below VWAP with downward trend
            elif current_data.get("direction") == "short":
                confirmation = (
                    current_price < session_vwap and
                    vwap_trend in ["bearish", "neutral"] and
                    abs(vwap_distance_pct) <= 2.0  # Within 2% of VWAP
                )
            
            return {
                "confirmation": confirmation,
                "distance_pct": vwap_distance_pct,
                "trend": vwap_trend,
                "session_vwap": session_vwap,
                "vwap_5min": vwap_5min,
                "vwap_15min": vwap_15min
            }
            
        except Exception as e:
            self.logger.error(f"Error calculating VWAP analysis: {str(e)}")
            return {
                "confirmation": False,
                "distance_pct": 0,
                "trend": "neutral",
                "session_vwap": 0,
                "vwap_5min": 0,
                "vwap_15min": 0
            }
    
    def _calculate_session_vwap(self, data: pd.DataFrame) -> float:
        """Calculate session VWAP from today's data"""
        if data.empty:
            return 0
        
        # Get today's data
        today = datetime.now().date()
        today_data = data[data.index.date == today].copy()
        
        if today_data.empty:
            return data["close"].iloc[-1]
        
        # Calculate VWAP: sum(price * volume) / sum(volume)
        typical_price = (today_data["high"] + today_data["low"] + today_data["close"]) / 3
        vwap = (typical_price * today_data["volume"]).sum() / today_data["volume"].sum()
        
        return vwap
    
    def _calculate_period_vwap(self, data: pd.DataFrame, periods: int) -> float:
        """Calculate VWAP for specified number of periods"""
        if data.empty or len(data) < periods:
            return 0
        
        recent_data = data.tail(periods).copy()
        typical_price = (recent_data["high"] + recent_data["low"] + recent_data["close"]) / 3
        
        if recent_data["volume"].sum() == 0:
            return recent_data["close"].iloc[-1]
        
        vwap = (typical_price * recent_data["volume"]).sum() / recent_data["volume"].sum()
        return vwap
    
    async def _analyze_multiple_timeframes(
        self, 
        historical_data: pd.DataFrame, 
        base_signal: Dict[str, Any]
    ) -> Dict[str, bool]:
        """Analyze signal confirmation across multiple timeframes"""
        try:
            direction = base_signal["direction"]
            
            # Resample data to different timeframes
            tf_5min = historical_data.resample("5T").agg({
                "open": "first",
                "high": "max",
                "low": "min",
                "close": "last",
                "volume": "sum"
            }).dropna()
            
            tf_15min = historical_data.resample("15T").agg({
                "open": "first",
                "high": "max",
                "low": "min",
                "close": "last",
                "volume": "sum"
            }).dropna()
            
            tf_1h = historical_data.resample("1H").agg({
                "open": "first",
                "high": "max",
                "low": "min",
                "close": "last",
                "volume": "sum"
            }).dropna()
            
            # Check trend confirmation for each timeframe
            confirmations = {}
            
            for name, data in [("5min", tf_5min), ("15min", tf_15min), ("1h", tf_1h)]:
                if len(data) >= 3:
                    # Simple trend check: last 3 candles
                    recent_closes = data["close"].tail(3)
                    
                    if direction == "long":
                        # For long: upward trend or consolidation above support
                        confirmations[name] = recent_closes.iloc[-1] >= recent_closes.iloc[0]
                    else:
                        # For short: downward trend or consolidation below resistance
                        confirmations[name] = recent_closes.iloc[-1] <= recent_closes.iloc[0]
                else:
                    confirmations[name] = True  # Default to confirmed if insufficient data
            
            return confirmations
            
        except Exception as e:
            self.logger.error(f"Error in multi-timeframe analysis: {str(e)}")
            return {"5min": False, "15min": False, "1h": False}
    
    def _analyze_volume_quality(
        self, 
        current_data: Dict[str, Any], 
        historical_data: pd.DataFrame
    ) -> Dict[str, Any]:
        """Analyze volume quality and characteristics"""
        try:
            current_volume = current_data.get("volume_1min", 0)
            
            # Calculate 20-day average volume
            if len(historical_data) >= 20:
                avg_volume_20d = historical_data["volume"].tail(20).mean()
            else:
                avg_volume_20d = historical_data["volume"].mean() if not historical_data.empty else 1
            
            # Relative volume
            relative_volume = current_volume / max(avg_volume_20d, 1)
            
            # Volume surge calculation
            volume_5min_avg = current_data.get("volume_5min_avg", current_volume)
            volume_surge_pct = (current_volume / max(volume_5min_avg, 1)) * 100
            
            # Quality classification
            if relative_volume >= self.volume_thresholds["excellent"]:
                quality = "excellent"
            elif relative_volume >= self.volume_thresholds["good"]:
                quality = "good"
            elif relative_volume >= self.volume_thresholds["moderate"]:
                quality = "moderate"
            else:
                quality = "weak"
            
            return {
                "surge_pct": volume_surge_pct,
                "relative_volume": relative_volume,
                "quality": quality,
                "avg_volume_20d": avg_volume_20d
            }
            
        except Exception as e:
            self.logger.error(f"Error analyzing volume quality: {str(e)}")
            return {
                "surge_pct": 0,
                "relative_volume": 1.0,
                "quality": "weak",
                "avg_volume_20d": 0
            }
    
    async def _analyze_market_sentiment(
        self, 
        stock_code: str, 
        market_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Analyze market sentiment (placeholder for Korean sentiment integration)"""
        try:
            # Placeholder implementation - in production, this would integrate with:
            # - Korean news APIs (Naver, Daum)
            # - Social media sentiment (KakaoStock, NaverCafe)
            # - Institutional flow data
            
            # For now, use market-based sentiment indicators
            kospi_change = market_data.get("kospi_change_pct", 0)
            sector_performance = market_data.get("sector_performance", 0)
            
            # Simple sentiment scoring
            sentiment_score = (kospi_change + sector_performance) / 2
            sentiment_score = max(-1.0, min(1.0, sentiment_score / 5.0))  # Normalize to -1 to 1
            
            # Classify sentiment
            if sentiment_score > 0.6:
                sentiment = MarketSentiment.VERY_BULLISH
            elif sentiment_score > 0.2:
                sentiment = MarketSentiment.BULLISH
            elif sentiment_score > -0.2:
                sentiment = MarketSentiment.NEUTRAL
            elif sentiment_score > -0.6:
                sentiment = MarketSentiment.BEARISH
            else:
                sentiment = MarketSentiment.VERY_BEARISH
            
            # Confirmation based on alignment with signal direction
            signal_direction = market_data.get("direction", "long")
            if signal_direction == "long":
                confirmation = sentiment_score > -0.3  # Not too bearish for long signals
            else:
                confirmation = sentiment_score < 0.3   # Not too bullish for short signals
            
            return {
                "sentiment": sentiment,
                "score": sentiment_score,
                "confirmation": confirmation
            }
            
        except Exception as e:
            self.logger.error(f"Error analyzing market sentiment: {str(e)}")
            return {
                "sentiment": MarketSentiment.NEUTRAL,
                "score": 0.0,
                "confirmation": True
            }
    
    def _calculate_enhanced_strength(
        self,
        base_strength: float,
        vwap_analysis: Dict[str, Any],
        tf_analysis: Dict[str, bool],
        volume_analysis: Dict[str, Any],
        sentiment_analysis: Dict[str, Any]
    ) -> float:
        """Calculate enhanced signal strength with all factors"""
        
        # Start with base strength
        enhanced = base_strength
        
        # VWAP enhancement
        if vwap_analysis["confirmation"]:
            enhanced *= 1.15  # 15% boost for VWAP confirmation
            
            # Additional boost based on VWAP distance (closer is better)
            distance_factor = max(0.9, 1.0 - abs(vwap_analysis["distance_pct"]) / 100)
            enhanced *= distance_factor
        else:
            enhanced *= 0.85  # 15% penalty for no VWAP confirmation
        
        # Multi-timeframe enhancement
        tf_confirmations = sum(tf_analysis.values())
        tf_multiplier = 1.0 + (tf_confirmations * 0.05)  # 5% per timeframe confirmation
        enhanced *= tf_multiplier
        
        # Volume quality enhancement
        volume_multipliers = {
            "excellent": 1.2,
            "good": 1.1,
            "moderate": 1.0,
            "weak": 0.8
        }
        enhanced *= volume_multipliers.get(volume_analysis["quality"], 1.0)
        
        # Sentiment enhancement
        if sentiment_analysis["confirmation"]:
            sentiment_factor = 1.0 + abs(sentiment_analysis["score"]) * 0.1  # Up to 10% boost
            enhanced *= sentiment_factor
        else:
            enhanced *= 0.9  # 10% penalty for sentiment misalignment
        
        return min(1.0, enhanced)  # Cap at 1.0
    
    def _calculate_dynamic_position_size(
        self,
        enhanced_strength: float,
        vwap_analysis: Dict[str, Any],
        volume_analysis: Dict[str, Any],
        sentiment_analysis: Dict[str, Any]
    ) -> float:
        """Calculate dynamic position size based on signal quality"""
        
        base_position = 0.03  # 3% base position
        
        # Strength-based scaling
        strength_multiplier = 0.5 + (enhanced_strength * 1.5)  # 0.5x to 2.0x based on strength
        
        # Volume-based scaling
        volume_multipliers = {
            "excellent": 1.3,
            "good": 1.15,
            "moderate": 1.0,
            "weak": 0.7
        }
        volume_multiplier = volume_multipliers.get(volume_analysis["quality"], 1.0)
        
        # VWAP-based scaling
        vwap_multiplier = 1.2 if vwap_analysis["confirmation"] else 0.8
        
        # Sentiment-based scaling
        sentiment_multiplier = 1.0 + abs(sentiment_analysis["score"]) * 0.2
        
        # Calculate final position size
        dynamic_position = base_position * strength_multiplier * volume_multiplier * vwap_multiplier * sentiment_multiplier
        
        # Cap position size at reasonable limits
        return min(0.08, max(0.01, dynamic_position))  # Between 1% and 8%
    
    def _calculate_enhanced_risk_metrics(
        self,
        base_signal: Dict[str, Any],
        enhanced_strength: float,
        volume_analysis: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Calculate enhanced risk metrics"""
        
        entry_price = base_signal["entry_price"]
        base_stop = base_signal.get("stop_loss", entry_price * 0.98)
        base_target = base_signal.get("profit_target", entry_price * 1.02)
        
        # Adjust stops based on volume quality (tighter stops for higher quality)
        stop_adjustments = {
            "excellent": 0.8,   # Tighter stop for excellent volume
            "good": 0.9,
            "moderate": 1.0,
            "weak": 1.2        # Wider stop for weak volume
        }
        
        stop_adjustment = stop_adjustments.get(volume_analysis["quality"], 1.0)
        adjusted_stop = entry_price - ((entry_price - base_stop) * stop_adjustment)
        
        # Adjust targets based on enhanced strength
        target_multiplier = 0.8 + (enhanced_strength * 0.4)  # 0.8x to 1.2x
        adjusted_target = entry_price + ((base_target - entry_price) * target_multiplier)
        
        # Calculate risk-reward ratio
        risk = abs(entry_price - adjusted_stop)
        reward = abs(adjusted_target - entry_price)
        risk_reward_ratio = reward / risk if risk > 0 else 0
        
        # Expected return (probability-weighted)
        win_probability = min(0.9, 0.4 + (enhanced_strength * 0.5))  # 40-90% based on strength
        expected_return = (win_probability * reward) - ((1 - win_probability) * risk)
        expected_return_pct = (expected_return / entry_price) * 100
        
        # Maximum Adverse Excursion estimate
        mae_estimate = risk * 0.6  # Typically 60% of stop distance
        
        return {
            "stop_loss": adjusted_stop,
            "profit_target": adjusted_target,
            "risk_reward_ratio": risk_reward_ratio,
            "expected_return": expected_return_pct,
            "max_adverse_excursion": mae_estimate,
            "win_probability": win_probability
        }
    
    def _classify_signal_quality(
        self,
        enhanced_strength: float,
        vwap_analysis: Dict[str, Any],
        tf_analysis: Dict[str, bool]
    ) -> SignalQuality:
        """Classify signal quality based on all factors"""
        
        # Base quality from strength
        if enhanced_strength >= 0.9:
            quality = SignalQuality.EXCELLENT
        elif enhanced_strength >= 0.75:
            quality = SignalQuality.GOOD
        elif enhanced_strength >= 0.6:
            quality = SignalQuality.MODERATE
        else:
            quality = SignalQuality.WEAK
        
        # Downgrade if missing key confirmations
        if not vwap_analysis["confirmation"]:
            if quality == SignalQuality.EXCELLENT:
                quality = SignalQuality.GOOD
            elif quality == SignalQuality.GOOD:
                quality = SignalQuality.MODERATE
        
        # Downgrade if insufficient timeframe confirmation
        tf_confirmations = sum(tf_analysis.values())
        if tf_confirmations < 2:
            if quality == SignalQuality.EXCELLENT:
                quality = SignalQuality.GOOD
        
        return quality
    
    def _determine_urgency(self, enhanced_strength: float, vwap_analysis: Dict[str, Any]) -> str:
        """Determine signal urgency"""
        if enhanced_strength >= 0.85 and vwap_analysis["confirmation"]:
            return "immediate"
        elif enhanced_strength >= 0.7:
            return "normal"
        else:
            return "patient"
    
    def _calculate_max_wait_time(self, quality: SignalQuality, signal_type: str) -> int:
        """Calculate maximum wait time for entry"""
        base_times = {
            "morning_breakout": 10,   # Fast-moving morning signals
            "midday_bounce": 30,      # More patient for bounce signals
            "closing_momentum": 5     # Very time-sensitive closing signals
        }
        
        base_time = base_times.get(signal_type, 15)
        
        # Adjust based on quality
        quality_multipliers = {
            SignalQuality.EXCELLENT: 2.0,
            SignalQuality.GOOD: 1.5,
            SignalQuality.MODERATE: 1.0,
            SignalQuality.WEAK: 0.5
        }
        
        return int(base_time * quality_multipliers.get(quality, 1.0))

# Factory function for easy integration
async def create_enhanced_signal(
    stock_code: str,
    base_signal: Dict[str, Any],
    market_data: Dict[str, Any],
    historical_data: pd.DataFrame
) -> Optional[EnhancedSignal]:
    """Factory function to create enhanced signals"""
    generator = EnhancedSignalGenerator()
    return await generator.generate_enhanced_signal(
        stock_code, base_signal, market_data, historical_data
    )