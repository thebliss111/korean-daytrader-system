"""
Price Momentum Analysis - Multi-timeframe Breakout Detection
Professional implementation of momentum-based signal generation
"""

import numpy as np
import pandas as pd
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass
from enum import Enum
import logging

class MomentumSignalType(Enum):
    BREAKOUT_LONG = "breakout_long"
    BREAKOUT_SHORT = "breakout_short"
    MOMENTUM_CONTINUATION = "momentum_continuation"
    REVERSAL_SETUP = "reversal_setup"

@dataclass
class MomentumSignal:
    """Momentum-based trading signal"""
    stock_code: str
    signal_type: MomentumSignalType
    timestamp: datetime
    direction: str  # "long" or "short"
    
    # Price metrics
    current_price: float
    breakout_level: float
    support_level: float
    resistance_level: float
    
    # Momentum metrics
    momentum_1min: float
    momentum_5min: float
    momentum_15min: float
    rsi_14: float
    
    # Signal strength
    breakout_strength: float  # 0.0 to 1.0
    momentum_alignment: float  # Multi-timeframe alignment
    confidence: float  # 0.0 to 1.0
    
    # Volume confirmation
    volume_confirmed: bool
    volume_ratio: float
    
    # Risk metrics
    stop_loss_level: float
    profit_target: float
    risk_reward_ratio: float
    
    # Validation
    is_valid: bool = True
    validation_score: float = 0.0

class MomentumAnalyzer:
    """
    Professional momentum analysis for Korean day trading
    Multi-timeframe approach with volume confirmation
    """
    
    def __init__(self):
        self.logger = logging.getLogger("signals.momentum")
        
        # Momentum calculation periods
        self.momentum_periods = {
            "1min": 5,    # 5-period momentum for 1-minute
            "5min": 3,    # 3-period momentum for 5-minute
            "15min": 2    # 2-period momentum for 15-minute
        }
        
        # Breakout thresholds (percentage moves)
        self.breakout_thresholds = {
            "large_cap": 0.8,    # 0.8% move for large caps
            "mid_cap": 1.2,      # 1.2% move for mid caps
            "small_cap": 1.8     # 1.8% move for small caps
        }
        
        # RSI parameters
        self.rsi_period = 14
        self.rsi_overbought = 70
        self.rsi_oversold = 30
        
        # Volume confirmation thresholds
        self.volume_confirmation_threshold = 1.5  # 1.5x average volume
    
    def analyze_momentum(self, stock_code: str, price_data: Dict[str, pd.DataFrame],
                        volume_data: pd.DataFrame, current_data: Dict) -> Optional[MomentumSignal]:
        """
        Analyze momentum across multiple timeframes
        
        Args:
            stock_code: Korean stock code
            price_data: Dict with '1min', '5min', '15min' DataFrames
            volume_data: Volume data for confirmation
            current_data: Current price and volume
            
        Returns:
            MomentumSignal if breakout detected, None otherwise
        """
        try:
            current_price = current_data.get('price', 0)
            current_volume = current_data.get('volume', 0)
            timestamp = current_data.get('timestamp', datetime.now())
            
            if current_price == 0:
                return None
            
            # Calculate momentum for each timeframe
            momentum_metrics = self._calculate_multi_timeframe_momentum(price_data, current_price)
            if not momentum_metrics:
                return None
            
            # Detect breakout
            breakout_info = self._detect_breakout(price_data, current_price, stock_code)
            if not breakout_info['is_breakout']:
                return None
            
            # Calculate RSI
            rsi = self._calculate_rsi(price_data.get('5min', pd.DataFrame()), current_price)
            
            # Volume confirmation
            volume_confirmation = self._confirm_with_volume(volume_data, current_volume)
            
            # Calculate signal strength and confidence
            signal_strength = self._calculate_signal_strength(
                momentum_metrics, breakout_info, volume_confirmation
            )
            
            momentum_alignment = self._calculate_momentum_alignment(momentum_metrics)
            confidence = self._calculate_confidence(
                momentum_metrics, breakout_info, volume_confirmation, rsi
            )
            
            # Determine signal type and direction
            signal_type, direction = self._classify_signal(
                momentum_metrics, breakout_info, rsi
            )
            
            # Calculate risk levels
            risk_levels = self._calculate_risk_levels(
                current_price, breakout_info, direction
            )
            
            # Create signal
            signal = MomentumSignal(
                stock_code=stock_code,
                signal_type=signal_type,
                timestamp=timestamp,
                direction=direction,
                current_price=current_price,
                breakout_level=breakout_info['breakout_level'],
                support_level=breakout_info['support_level'],
                resistance_level=breakout_info['resistance_level'],
                momentum_1min=momentum_metrics['1min'],
                momentum_5min=momentum_metrics['5min'],
                momentum_15min=momentum_metrics['15min'],
                rsi_14=rsi,
                breakout_strength=signal_strength,
                momentum_alignment=momentum_alignment,
                confidence=confidence,
                volume_confirmed=volume_confirmation['confirmed'],
                volume_ratio=volume_confirmation['ratio'],
                stop_loss_level=risk_levels['stop_loss'],
                profit_target=risk_levels['profit_target'],
                risk_reward_ratio=risk_levels['risk_reward']
            )
            
            # Validate signal
            signal.is_valid, signal.validation_score = self._validate_momentum_signal(signal)
            
            if signal.is_valid and signal.validation_score > 0.65:
                self.logger.info(f"Momentum breakout detected: {stock_code} - "
                               f"Direction: {direction}, Strength: {signal_strength:.2f}")
                return signal
            
            return None
            
        except Exception as e:
            self.logger.error(f"Error analyzing momentum for {stock_code}: {str(e)}")
            return None
    
    def _calculate_multi_timeframe_momentum(self, price_data: Dict[str, pd.DataFrame],
                                          current_price: float) -> Optional[Dict[str, float]]:
        """Calculate momentum across multiple timeframes"""
        try:
            momentum_metrics = {}
            
            for timeframe, period in self.momentum_periods.items():
                df = price_data.get(timeframe, pd.DataFrame())
                if df.empty or len(df) < period + 1:
                    continue
                
                # Calculate rate of change momentum
                if 'close' in df.columns:
                    prices = df['close'].values
                else:
                    continue
                
                # Current momentum vs N periods ago
                if len(prices) >= period:
                    past_price = prices[-(period + 1)]
                    momentum = ((current_price - past_price) / past_price) * 100
                    momentum_metrics[timeframe] = momentum
            
            # Need at least 2 timeframes for analysis
            if len(momentum_metrics) < 2:
                return None
            
            return momentum_metrics
            
        except Exception as e:
            self.logger.error(f"Error calculating momentum: {str(e)}")
            return None
    
    def _detect_breakout(self, price_data: Dict[str, pd.DataFrame], 
                        current_price: float, stock_code: str) -> Dict[str, Any]:
        """Detect price breakout from support/resistance levels"""
        try:
            # Use 5-minute data for breakout detection
            df = price_data.get('5min', pd.DataFrame())
            if df.empty or len(df) < 20:
                return {'is_breakout': False}
            
            # Calculate support and resistance levels (last 20 periods)
            recent_data = df.tail(20)
            high_prices = recent_data['high'].values if 'high' in recent_data.columns else recent_data['close'].values
            low_prices = recent_data['low'].values if 'low' in recent_data.columns else recent_data['close'].values
            
            # Resistance = recent high
            resistance_level = np.max(high_prices)
            
            # Support = recent low  
            support_level = np.min(low_prices)
            
            # Determine market cap category for threshold
            market_cap_category = self._classify_market_cap(stock_code)
            breakout_threshold = self.breakout_thresholds.get(market_cap_category, 1.2)
            
            # Check for breakout
            resistance_breakout = current_price > resistance_level * (1 + breakout_threshold / 100)
            support_breakdown = current_price < support_level * (1 - breakout_threshold / 100)
            
            is_breakout = resistance_breakout or support_breakdown
            breakout_direction = "long" if resistance_breakout else "short" if support_breakdown else "none"
            breakout_level = resistance_level if resistance_breakout else support_level if support_breakdown else current_price
            
            return {
                'is_breakout': is_breakout,
                'direction': breakout_direction,
                'breakout_level': breakout_level,
                'resistance_level': resistance_level,
                'support_level': support_level,
                'breakout_percentage': ((current_price - breakout_level) / breakout_level) * 100
            }
            
        except Exception as e:
            self.logger.error(f"Error detecting breakout: {str(e)}")
            return {'is_breakout': False}
    
    def _calculate_rsi(self, price_data: pd.DataFrame, current_price: float) -> float:
        """Calculate RSI (Relative Strength Index)"""
        try:
            if price_data.empty or len(price_data) < self.rsi_period + 1:
                return 50.0  # Neutral RSI
            
            # Get price series
            if 'close' in price_data.columns:
                prices = price_data['close'].values
            else:
                return 50.0
            
            # Add current price
            prices = np.append(prices, current_price)
            
            # Calculate price changes
            deltas = np.diff(prices)
            
            # Separate gains and losses
            gains = np.where(deltas > 0, deltas, 0)
            losses = np.where(deltas < 0, -deltas, 0)
            
            # Calculate average gains and losses
            if len(gains) >= self.rsi_period:
                avg_gain = np.mean(gains[-self.rsi_period:])
                avg_loss = np.mean(losses[-self.rsi_period:])
                
                if avg_loss == 0:
                    return 100.0
                
                rs = avg_gain / avg_loss
                rsi = 100 - (100 / (1 + rs))
                
                return rsi
            
            return 50.0
            
        except Exception as e:
            self.logger.error(f"Error calculating RSI: {str(e)}")
            return 50.0
    
    def _confirm_with_volume(self, volume_data: pd.DataFrame, 
                           current_volume: float) -> Dict[str, Any]:
        """Confirm momentum with volume analysis"""
        try:
            if volume_data.empty or current_volume == 0:
                return {'confirmed': False, 'ratio': 0.0}
            
            # Calculate average volume (last 20 periods)
            if len(volume_data) >= 20:
                avg_volume = volume_data['volume'].tail(20).mean()
            else:
                avg_volume = volume_data['volume'].mean()
            
            if avg_volume == 0:
                return {'confirmed': False, 'ratio': 0.0}
            
            volume_ratio = current_volume / avg_volume
            volume_confirmed = volume_ratio >= self.volume_confirmation_threshold
            
            return {
                'confirmed': volume_confirmed,
                'ratio': volume_ratio,
                'avg_volume': avg_volume
            }
            
        except Exception as e:
            self.logger.error(f"Error confirming with volume: {str(e)}")
            return {'confirmed': False, 'ratio': 0.0}
    
    def _calculate_signal_strength(self, momentum_metrics: Dict[str, float],
                                 breakout_info: Dict[str, Any],
                                 volume_confirmation: Dict[str, Any]) -> float:
        """Calculate overall signal strength"""
        try:
            strength_factors = []
            
            # Factor 1: Momentum magnitude
            momentum_values = list(momentum_metrics.values())
            avg_momentum = np.mean([abs(m) for m in momentum_values])
            momentum_strength = min(avg_momentum / 3.0, 1.0)  # Normalize to 0-1
            strength_factors.append(momentum_strength * 0.4)  # 40% weight
            
            # Factor 2: Breakout magnitude
            breakout_pct = abs(breakout_info.get('breakout_percentage', 0))
            breakout_strength = min(breakout_pct / 2.0, 1.0)  # Normalize to 0-1
            strength_factors.append(breakout_strength * 0.3)  # 30% weight
            
            # Factor 3: Volume confirmation
            volume_ratio = volume_confirmation.get('ratio', 1.0)
            volume_strength = min((volume_ratio - 1.0) / 2.0, 1.0)  # Normalize to 0-1
            strength_factors.append(volume_strength * 0.3)  # 30% weight
            
            return sum(strength_factors)
            
        except Exception:
            return 0.0
    
    def _calculate_momentum_alignment(self, momentum_metrics: Dict[str, float]) -> float:
        """Calculate multi-timeframe momentum alignment"""
        try:
            momentum_values = list(momentum_metrics.values())
            if len(momentum_values) < 2:
                return 0.0
            
            # Check if all momentum values have same sign (aligned)
            positive_count = sum(1 for m in momentum_values if m > 0)
            negative_count = sum(1 for m in momentum_values if m < 0)
            
            total_count = len(momentum_values)
            alignment = max(positive_count, negative_count) / total_count
            
            return alignment
            
        except Exception:
            return 0.0
    
    def _calculate_confidence(self, momentum_metrics: Dict[str, float],
                            breakout_info: Dict[str, Any],
                            volume_confirmation: Dict[str, Any],
                            rsi: float) -> float:
        """Calculate signal confidence"""
        try:
            confidence_factors = []
            
            # Factor 1: Momentum alignment
            alignment = self._calculate_momentum_alignment(momentum_metrics)
            confidence_factors.append(alignment * 0.3)
            
            # Factor 2: Volume confirmation
            if volume_confirmation.get('confirmed', False):
                confidence_factors.append(0.25)
            
            # Factor 3: RSI not extreme
            if 25 < rsi < 75:  # Not overbought/oversold
                confidence_factors.append(0.2)
            
            # Factor 4: Breakout strength
            breakout_pct = abs(breakout_info.get('breakout_percentage', 0))
            if breakout_pct > 1.0:  # Significant breakout
                confidence_factors.append(0.25)
            
            return sum(confidence_factors)
            
        except Exception:
            return 0.0
    
    def _classify_signal(self, momentum_metrics: Dict[str, float],
                        breakout_info: Dict[str, Any], rsi: float) -> Tuple[MomentumSignalType, str]:
        """Classify signal type and direction"""
        try:
            direction = breakout_info.get('direction', 'none')
            
            if direction == 'none':
                return MomentumSignalType.MOMENTUM_CONTINUATION, 'long'
            
            # Check momentum alignment
            momentum_values = list(momentum_metrics.values())
            avg_momentum = np.mean(momentum_values)
            
            if direction == 'long':
                if avg_momentum > 1.0:
                    return MomentumSignalType.BREAKOUT_LONG, 'long'
                else:
                    return MomentumSignalType.MOMENTUM_CONTINUATION, 'long'
            else:  # direction == 'short'
                if avg_momentum < -1.0:
                    return MomentumSignalType.BREAKOUT_SHORT, 'short'
                else:
                    return MomentumSignalType.REVERSAL_SETUP, 'short'
            
        except Exception:
            return MomentumSignalType.MOMENTUM_CONTINUATION, 'long'
    
    def _calculate_risk_levels(self, current_price: float, breakout_info: Dict[str, Any],
                             direction: str) -> Dict[str, float]:
        """Calculate stop loss and profit target levels"""
        try:
            if direction == 'long':
                # Stop loss below support
                stop_loss = breakout_info.get('support_level', current_price * 0.98)
                # Profit target above resistance
                profit_target = current_price * 1.025  # 2.5% target
            else:  # short
                # Stop loss above resistance
                stop_loss = breakout_info.get('resistance_level', current_price * 1.02)
                # Profit target below support
                profit_target = current_price * 0.975  # 2.5% target
            
            # Calculate risk-reward ratio
            risk = abs(current_price - stop_loss)
            reward = abs(profit_target - current_price)
            risk_reward = reward / risk if risk > 0 else 0
            
            return {
                'stop_loss': stop_loss,
                'profit_target': profit_target,
                'risk_reward': risk_reward
            }
            
        except Exception:
            return {
                'stop_loss': current_price * 0.98,
                'profit_target': current_price * 1.02,
                'risk_reward': 1.0
            }
    
    def _classify_market_cap(self, stock_code: str) -> str:
        """Classify stock by market cap (simplified)"""
        large_cap_codes = ['005930', '000660', '035420', '051910', '068270']
        mid_cap_codes = ['006400', '035720', '096770', '207940']
        
        if stock_code in large_cap_codes:
            return "large_cap"
        elif stock_code in mid_cap_codes:
            return "mid_cap"
        else:
            return "small_cap"
    
    def _validate_momentum_signal(self, signal: MomentumSignal) -> Tuple[bool, float]:
        """Validate momentum signal quality"""
        try:
            validation_checks = []
            
            # Check 1: Reasonable momentum values
            if -10 <= signal.momentum_5min <= 10:  # Not extreme
                validation_checks.append(0.2)
            
            # Check 2: Volume confirmation
            if signal.volume_confirmed:
                validation_checks.append(0.2)
            
            # Check 3: Risk-reward ratio
            if signal.risk_reward_ratio >= 1.0:
                validation_checks.append(0.2)
            
            # Check 4: Momentum alignment
            if signal.momentum_alignment >= 0.6:
                validation_checks.append(0.2)
            
            # Check 5: Confidence threshold
            if signal.confidence >= 0.5:
                validation_checks.append(0.2)
            
            validation_score = sum(validation_checks)
            is_valid = validation_score >= 0.6
            
            return is_valid, validation_score
            
        except Exception:
            return False, 0.0
    
    def get_signal_summary(self, signal: MomentumSignal) -> Dict[str, Any]:
        """Get human-readable signal summary"""
        return {
            "stock_code": signal.stock_code,
            "signal_type": signal.signal_type.value,
            "direction": signal.direction.upper(),
            "timestamp": signal.timestamp.isoformat(),
            "current_price": f"{signal.current_price:,.0f} KRW",
            "breakout_level": f"{signal.breakout_level:,.0f} KRW",
            "momentum_5min": f"{signal.momentum_5min:.2f}%",
            "rsi": f"{signal.rsi_14:.1f}",
            "volume_confirmed": "✅" if signal.volume_confirmed else "❌",
            "volume_ratio": f"{signal.volume_ratio:.1f}x",
            "strength": f"{signal.breakout_strength:.1%}",
            "confidence": f"{signal.confidence:.1%}",
            "stop_loss": f"{signal.stop_loss_level:,.0f} KRW",
            "profit_target": f"{signal.profit_target:,.0f} KRW",
            "risk_reward": f"{signal.risk_reward_ratio:.1f}:1",
            "recommendation": "STRONG BUY" if signal.validation_score > 0.8 else "BUY" if signal.validation_score > 0.65 else "WATCH"
        }