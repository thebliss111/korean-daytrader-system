"""
Volume Surge Detection - Ha Seung-hoon Core Methodology
Professional implementation of volume-based signal generation
"""

import numpy as np
import pandas as pd
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional, Tuple
from dataclasses import dataclass
from enum import Enum
import logging

class VolumeSignalType(Enum):
    MORNING_BREAKOUT = "morning_breakout"
    MIDDAY_ACCUMULATION = "midday_accumulation"
    CLOSING_SURGE = "closing_surge"
    INSTITUTIONAL_FLOW = "institutional_flow"

@dataclass
class VolumeSignal:
    """Volume-based trading signal"""
    stock_code: str
    signal_type: VolumeSignalType
    timestamp: datetime
    
    # Volume metrics
    current_volume: float
    avg_volume_5min: float
    avg_volume_1hour: float
    avg_volume_daily: float
    
    # Signal strength
    volume_ratio: float  # Current vs average
    surge_strength: float  # 0.0 to 1.0
    confidence: float  # 0.0 to 1.0
    
    # Context
    session: str
    price_at_signal: float
    market_cap_category: str  # large, mid, small
    
    # Validation
    is_valid: bool = True
    validation_score: float = 0.0

class VolumeAnalyzer:
    """
    Professional volume surge detection based on Ha Seung-hoon methodology
    Focuses on identifying institutional money flow and retail breakouts
    """
    
    def __init__(self):
        self.logger = logging.getLogger("signals.volume")
        
        # Ha Seung-hoon volume thresholds (calibrated for Korean market)
        self.surge_thresholds = {
            # Morning session (9:00-10:00) - High volatility period
            "morning": {
                "large_cap": 3.0,    # 300% above 5-min average
                "mid_cap": 4.0,      # 400% above 5-min average  
                "small_cap": 5.0     # 500% above 5-min average
            },
            # Midday session (10:00-14:00) - Accumulation period
            "midday": {
                "large_cap": 2.5,    # 250% above 5-min average
                "mid_cap": 3.5,      # 350% above 5-min average
                "small_cap": 4.5     # 450% above 5-min average
            },
            # Closing session (14:00-15:20) - Momentum period
            "closing": {
                "large_cap": 3.5,    # 350% above 5-min average
                "mid_cap": 4.5,      # 450% above 5-min average
                "small_cap": 6.0     # 600% above 5-min average
            }
        }
        
        # Market cap categories (Korean market)
        self.market_cap_thresholds = {
            "large_cap": 10_000_000_000_000,  # 10 trillion KRW
            "mid_cap": 1_000_000_000_000,     # 1 trillion KRW
            # small_cap: below 1 trillion KRW
        }
        
        # Volume pattern recognition
        self.pattern_weights = {
            "sustained_surge": 1.2,      # Volume stays high for 3+ minutes
            "accelerating": 1.3,         # Volume increasing each minute
            "institutional_block": 1.5,  # Large single transactions
            "retail_frenzy": 1.1         # Many small transactions
        }
    
    def analyze_volume_surge(self, stock_code: str, current_data: Dict, 
                           historical_data: pd.DataFrame) -> Optional[VolumeSignal]:
        """
        Analyze current volume for surge patterns
        
        Args:
            stock_code: Korean stock code (e.g., "005930")
            current_data: Real-time data with volume, price, timestamp
            historical_data: Historical volume data for comparison
            
        Returns:
            VolumeSignal if surge detected, None otherwise
        """
        try:
            # Extract current metrics
            current_volume = current_data.get('volume', 0)
            current_price = current_data.get('price', 0)
            timestamp = current_data.get('timestamp', datetime.now())
            
            if current_volume == 0 or current_price == 0:
                return None
            
            # Calculate volume averages
            volume_averages = self._calculate_volume_averages(historical_data, timestamp)
            if not volume_averages:
                return None
            
            # Determine session and market cap
            session = self._get_trading_session(timestamp)
            market_cap_category = self._classify_market_cap(stock_code, current_price)
            
            # Check for volume surge
            surge_detected = self._detect_volume_surge(
                current_volume, volume_averages, session, market_cap_category
            )
            
            if not surge_detected:
                return None
            
            # Calculate signal strength and confidence
            volume_ratio = current_volume / volume_averages['avg_5min']
            surge_strength = self._calculate_surge_strength(
                volume_ratio, session, market_cap_category
            )
            confidence = self._calculate_confidence(
                current_volume, volume_averages, historical_data, timestamp
            )
            
            # Determine signal type
            signal_type = self._classify_signal_type(
                volume_ratio, session, historical_data, timestamp
            )
            
            # Create signal
            signal = VolumeSignal(
                stock_code=stock_code,
                signal_type=signal_type,
                timestamp=timestamp,
                current_volume=current_volume,
                avg_volume_5min=volume_averages['avg_5min'],
                avg_volume_1hour=volume_averages['avg_1hour'],
                avg_volume_daily=volume_averages['avg_daily'],
                volume_ratio=volume_ratio,
                surge_strength=surge_strength,
                confidence=confidence,
                session=session,
                price_at_signal=current_price,
                market_cap_category=market_cap_category
            )
            
            # Validate signal
            signal.is_valid, signal.validation_score = self._validate_signal(
                signal, historical_data
            )
            
            if signal.is_valid and signal.validation_score > 0.6:
                self.logger.info(f"Volume surge detected: {stock_code} - "
                               f"Ratio: {volume_ratio:.1f}x, Strength: {surge_strength:.2f}")
                return signal
            
            return None
            
        except Exception as e:
            self.logger.error(f"Error analyzing volume surge for {stock_code}: {str(e)}")
            return None
    
    def _calculate_volume_averages(self, historical_data: pd.DataFrame, 
                                 current_time: datetime) -> Optional[Dict[str, float]]:
        """Calculate volume averages for comparison"""
        try:
            if historical_data.empty:
                return None
            
            # Ensure datetime index
            if not isinstance(historical_data.index, pd.DatetimeIndex):
                historical_data.index = pd.to_datetime(historical_data.index)
            
            # Filter recent data
            cutoff_time = current_time - timedelta(days=5)  # Last 5 days
            recent_data = historical_data[historical_data.index >= cutoff_time]
            
            if recent_data.empty:
                return None
            
            # Calculate averages
            avg_5min = recent_data['volume'].rolling(window=5, min_periods=3).mean().iloc[-1]
            avg_1hour = recent_data['volume'].rolling(window=60, min_periods=30).mean().iloc[-1]
            avg_daily = recent_data.groupby(recent_data.index.date)['volume'].sum().mean()
            
            return {
                'avg_5min': avg_5min if not pd.isna(avg_5min) else 0,
                'avg_1hour': avg_1hour if not pd.isna(avg_1hour) else 0,
                'avg_daily': avg_daily if not pd.isna(avg_daily) else 0
            }
            
        except Exception as e:
            self.logger.error(f"Error calculating volume averages: {str(e)}")
            return None
    
    def _get_trading_session(self, timestamp: datetime) -> str:
        """Determine current trading session"""
        hour = timestamp.hour
        minute = timestamp.minute
        time_minutes = hour * 60 + minute
        
        # Korean market hours (9:00-15:20)
        if 540 <= time_minutes < 600:  # 9:00-10:00
            return "morning"
        elif 600 <= time_minutes < 840:  # 10:00-14:00
            return "midday"
        elif 840 <= time_minutes <= 920:  # 14:00-15:20
            return "closing"
        else:
            return "after_hours"
    
    def _classify_market_cap(self, stock_code: str, current_price: float,
                             market_cap: Optional[int] = None) -> str:
        """Classify stock by market cap using real data or price-based heuristic"""
        # Use actual market cap if available (from KI API or cached data)
        if market_cap and market_cap > 0:
            if market_cap >= 10_000_000_000_000:   # 10조+
                return "large_cap"
            elif market_cap >= 1_000_000_000_000:   # 1조+
                return "mid_cap"
            else:
                return "small_cap"

        # Fallback: price-based heuristic (less accurate but no hardcoded lists)
        if current_price >= 200_000:      # 20만원+ → 대형주 경향
            return "large_cap"
        elif current_price >= 30_000:     # 3만~20만 → 중형주 경향
            return "mid_cap"
        else:
            return "small_cap"
    
    def _detect_volume_surge(self, current_volume: float, volume_averages: Dict[str, float],
                           session: str, market_cap_category: str) -> bool:
        """Detect if current volume constitutes a surge"""
        try:
            avg_5min = volume_averages.get('avg_5min', 0)
            if avg_5min == 0:
                return False
            
            volume_ratio = current_volume / avg_5min
            threshold = self.surge_thresholds.get(session, {}).get(market_cap_category, 5.0)
            
            return volume_ratio >= threshold
            
        except Exception:
            return False
    
    def _calculate_surge_strength(self, volume_ratio: float, session: str, 
                                market_cap_category: str) -> float:
        """Calculate surge strength (0.0 to 1.0)"""
        try:
            threshold = self.surge_thresholds.get(session, {}).get(market_cap_category, 5.0)
            
            # Normalize strength based on how much above threshold
            if volume_ratio < threshold:
                return 0.0
            
            # Logarithmic scaling to prevent extreme values
            excess_ratio = volume_ratio / threshold
            strength = min(np.log(excess_ratio + 1) / np.log(10), 1.0)  # Cap at 1.0
            
            return strength
            
        except Exception:
            return 0.0
    
    def _calculate_confidence(self, current_volume: float, volume_averages: Dict[str, float],
                            historical_data: pd.DataFrame, timestamp: datetime) -> float:
        """Calculate signal confidence based on multiple factors"""
        try:
            confidence_factors = []
            
            # Factor 1: Volume consistency (is this sustained?)
            if len(historical_data) >= 3:
                recent_volumes = historical_data['volume'].tail(3).values
                volume_trend = np.polyfit(range(3), recent_volumes, 1)[0]  # Slope
                if volume_trend > 0:  # Increasing volume
                    confidence_factors.append(0.8)
                else:
                    confidence_factors.append(0.4)
            
            # Factor 2: Time of day reliability
            session = self._get_trading_session(timestamp)
            session_reliability = {
                "morning": 0.9,    # High reliability in opening
                "midday": 0.6,     # Lower reliability in midday
                "closing": 0.8,    # Good reliability in closing
                "after_hours": 0.2 # Low reliability after hours
            }
            confidence_factors.append(session_reliability.get(session, 0.5))
            
            # Factor 3: Volume magnitude (higher = more confident)
            avg_5min = volume_averages.get('avg_5min', 1)
            volume_ratio = current_volume / avg_5min
            magnitude_confidence = min(volume_ratio / 10.0, 1.0)  # Cap at 1.0
            confidence_factors.append(magnitude_confidence)
            
            # Factor 4: Historical pattern consistency
            if len(historical_data) >= 20:
                # Check if similar volume surges led to price movements
                volume_threshold = volume_averages['avg_5min'] * 2.0
                surge_days = historical_data[historical_data['volume'] > volume_threshold]
                if len(surge_days) > 0:
                    # This is simplified - in production would analyze price movements
                    pattern_confidence = min(len(surge_days) / 10.0, 0.9)
                    confidence_factors.append(pattern_confidence)
            
            # Combine factors (weighted average)
            if confidence_factors:
                return np.mean(confidence_factors)
            else:
                return 0.5  # Default confidence
                
        except Exception as e:
            self.logger.error(f"Error calculating confidence: {str(e)}")
            return 0.5
    
    def _classify_signal_type(self, volume_ratio: float, session: str,
                            historical_data: pd.DataFrame, timestamp: datetime) -> VolumeSignalType:
        """Classify the type of volume signal"""
        try:
            # Session-based classification
            if session == "morning":
                if volume_ratio > 8.0:
                    return VolumeSignalType.MORNING_BREAKOUT
                else:
                    return VolumeSignalType.INSTITUTIONAL_FLOW
            
            elif session == "midday":
                # Check for accumulation pattern
                if len(historical_data) >= 10:
                    recent_volumes = historical_data['volume'].tail(10).values
                    if np.mean(recent_volumes[-5:]) > np.mean(recent_volumes[:5]):
                        return VolumeSignalType.MIDDAY_ACCUMULATION
                
                return VolumeSignalType.INSTITUTIONAL_FLOW
            
            elif session == "closing":
                return VolumeSignalType.CLOSING_SURGE
            
            else:
                return VolumeSignalType.INSTITUTIONAL_FLOW
                
        except Exception:
            return VolumeSignalType.INSTITUTIONAL_FLOW
    
    def _validate_signal(self, signal: VolumeSignal, 
                        historical_data: pd.DataFrame) -> Tuple[bool, float]:
        """Validate signal quality and calculate validation score"""
        try:
            validation_checks = []
            
            # Check 1: Minimum volume threshold
            if signal.current_volume > 1000:  # Minimum volume
                validation_checks.append(0.2)
            
            # Check 2: Reasonable volume ratio (not too extreme)
            if 2.0 <= signal.volume_ratio <= 50.0:
                validation_checks.append(0.2)
            
            # Check 3: Session appropriateness
            if signal.session in ["morning", "midday", "closing"]:
                validation_checks.append(0.2)
            
            # Check 4: Confidence threshold
            if signal.confidence >= 0.5:
                validation_checks.append(0.2)
            
            # Check 5: Historical context
            if len(historical_data) >= 5:
                validation_checks.append(0.2)
            
            # Calculate validation score
            validation_score = sum(validation_checks)
            is_valid = validation_score >= 0.6  # Need at least 3/5 checks
            
            return is_valid, validation_score
            
        except Exception as e:
            self.logger.error(f"Error validating signal: {str(e)}")
            return False, 0.0
    
    def get_signal_summary(self, signal: VolumeSignal) -> Dict[str, Any]:
        """Get human-readable signal summary"""
        return {
            "stock_code": signal.stock_code,
            "signal_type": signal.signal_type.value,
            "timestamp": signal.timestamp.isoformat(),
            "volume_surge": f"{signal.volume_ratio:.1f}x normal",
            "strength": f"{signal.surge_strength:.1%}",
            "confidence": f"{signal.confidence:.1%}",
            "session": signal.session,
            "market_cap": signal.market_cap_category,
            "validation_score": f"{signal.validation_score:.1%}",
            "recommendation": "BUY" if signal.is_valid and signal.validation_score > 0.7 else "WATCH"
        }