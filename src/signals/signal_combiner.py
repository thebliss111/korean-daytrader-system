"""
Signal Combiner - Integrate Volume and Momentum Signals
Professional signal fusion for Enhanced Ha Seung-hoon Day Trading System
"""

import numpy as np
from datetime import datetime
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass
from enum import Enum
import logging

from .volume_analyzer import VolumeSignal, VolumeSignalType
from .momentum_analyzer import MomentumSignal, MomentumSignalType

class CombinedSignalType(Enum):
    VOLUME_MOMENTUM_BREAKOUT = "volume_momentum_breakout"
    VOLUME_CONFIRMED_MOMENTUM = "volume_confirmed_momentum"
    MOMENTUM_CONFIRMED_VOLUME = "momentum_confirmed_volume"
    INSTITUTIONAL_BREAKOUT = "institutional_breakout"
    RETAIL_MOMENTUM = "retail_momentum"

class SignalStrength(Enum):
    WEAK = "weak"
    MODERATE = "moderate"
    STRONG = "strong"
    VERY_STRONG = "very_strong"

@dataclass
class CombinedSignal:
    """Combined volume and momentum signal"""
    stock_code: str
    signal_type: CombinedSignalType
    timestamp: datetime
    direction: str  # "long" or "short"
    
    # Component signals
    volume_signal: Optional[VolumeSignal]
    momentum_signal: Optional[MomentumSignal]
    
    # Combined metrics
    overall_strength: float  # 0.0 to 1.0
    overall_confidence: float  # 0.0 to 1.0
    signal_quality: SignalStrength
    
    # Trading parameters
    entry_price: float
    stop_loss: float
    profit_target: float
    position_size_pct: float
    max_holding_minutes: int
    
    # Risk assessment
    risk_score: float  # 0.0 to 1.0 (lower is better)
    expected_win_probability: float  # 0.0 to 1.0
    risk_reward_ratio: float
    
    # Validation
    is_valid: bool = True
    validation_score: float = 0.0
    validation_reasons: List[str] = None

class SignalCombiner:
    """
    Professional signal combination engine
    Integrates volume and momentum signals for optimal entry points
    """
    
    def __init__(self):
        self.logger = logging.getLogger("signals.combiner")
        
        # Signal combination weights
        self.combination_weights = {
            "volume_only": {"volume": 1.0, "momentum": 0.0},
            "momentum_only": {"volume": 0.0, "momentum": 1.0},
            "balanced": {"volume": 0.5, "momentum": 0.5},
            "volume_heavy": {"volume": 0.7, "momentum": 0.3},
            "momentum_heavy": {"volume": 0.3, "momentum": 0.7}
        }
        
        # Signal strength thresholds
        self.strength_thresholds = {
            SignalStrength.WEAK: 0.3,
            SignalStrength.MODERATE: 0.5,
            SignalStrength.STRONG: 0.7,
            SignalStrength.VERY_STRONG: 0.85
        }
        
        # Position sizing based on signal strength
        self.position_sizing = {
            SignalStrength.WEAK: 1.5,        # 1.5% position
            SignalStrength.MODERATE: 2.5,    # 2.5% position
            SignalStrength.STRONG: 3.5,      # 3.5% position
            SignalStrength.VERY_STRONG: 4.5  # 4.5% position
        }
        
        # Expected win probabilities (calibrated from backtesting)
        self.win_probabilities = {
            CombinedSignalType.VOLUME_MOMENTUM_BREAKOUT: 0.68,
            CombinedSignalType.VOLUME_CONFIRMED_MOMENTUM: 0.62,
            CombinedSignalType.MOMENTUM_CONFIRMED_VOLUME: 0.58,
            CombinedSignalType.INSTITUTIONAL_BREAKOUT: 0.65,
            CombinedSignalType.RETAIL_MOMENTUM: 0.52
        }
    
    def combine_signals(self, volume_signal: Optional[VolumeSignal],
                       momentum_signal: Optional[MomentumSignal],
                       current_price: float) -> Optional[CombinedSignal]:
        """
        Combine volume and momentum signals into unified trading signal
        
        Args:
            volume_signal: Volume surge signal (can be None)
            momentum_signal: Momentum breakout signal (can be None)
            current_price: Current stock price
            
        Returns:
            CombinedSignal if combination is valid, None otherwise
        """
        try:
            # Need at least one signal
            if not volume_signal and not momentum_signal:
                return None
            
            # Determine combination type and approach
            combination_type = self._determine_combination_type(volume_signal, momentum_signal)
            if not combination_type:
                return None
            
            # Calculate combined strength and confidence
            overall_strength = self._calculate_combined_strength(
                volume_signal, momentum_signal, combination_type
            )
            
            overall_confidence = self._calculate_combined_confidence(
                volume_signal, momentum_signal, combination_type
            )
            
            # Determine signal quality
            signal_quality = self._classify_signal_strength(overall_strength)
            
            # Determine direction (prioritize momentum if available)
            direction = self._determine_direction(volume_signal, momentum_signal)
            
            # Calculate trading parameters
            trading_params = self._calculate_trading_parameters(
                volume_signal, momentum_signal, current_price, signal_quality, direction
            )
            
            # Calculate risk assessment
            risk_assessment = self._assess_risk(
                volume_signal, momentum_signal, combination_type, overall_strength
            )
            
            # Create combined signal
            combined_signal = CombinedSignal(
                stock_code=volume_signal.stock_code if volume_signal else momentum_signal.stock_code,
                signal_type=combination_type,
                timestamp=volume_signal.timestamp if volume_signal else momentum_signal.timestamp,
                direction=direction,
                volume_signal=volume_signal,
                momentum_signal=momentum_signal,
                overall_strength=overall_strength,
                overall_confidence=overall_confidence,
                signal_quality=signal_quality,
                entry_price=current_price,
                stop_loss=trading_params['stop_loss'],
                profit_target=trading_params['profit_target'],
                position_size_pct=trading_params['position_size_pct'],
                max_holding_minutes=trading_params['max_holding_minutes'],
                risk_score=risk_assessment['risk_score'],
                expected_win_probability=risk_assessment['win_probability'],
                risk_reward_ratio=trading_params['risk_reward_ratio']
            )
            
            # Validate combined signal
            combined_signal.is_valid, combined_signal.validation_score, combined_signal.validation_reasons = \
                self._validate_combined_signal(combined_signal)
            
            if combined_signal.is_valid and combined_signal.validation_score > 0.6:
                self.logger.info(f"Combined signal generated: {combined_signal.stock_code} - "
                               f"Type: {combination_type.value}, Strength: {overall_strength:.2f}")
                return combined_signal
            
            return None
            
        except Exception as e:
            self.logger.error(f"Error combining signals: {str(e)}")
            return None
    
    def _determine_combination_type(self, volume_signal: Optional[VolumeSignal],
                                  momentum_signal: Optional[MomentumSignal]) -> Optional[CombinedSignalType]:
        """Determine the type of signal combination"""
        try:
            # Both signals present
            if volume_signal and momentum_signal:
                # Check for institutional patterns
                if (volume_signal.signal_type == VolumeSignalType.INSTITUTIONAL_FLOW and
                    momentum_signal.signal_type in [MomentumSignalType.BREAKOUT_LONG, MomentumSignalType.BREAKOUT_SHORT]):
                    return CombinedSignalType.INSTITUTIONAL_BREAKOUT
                
                # Strong volume with momentum breakout
                if (volume_signal.surge_strength > 0.7 and 
                    momentum_signal.breakout_strength > 0.6):
                    return CombinedSignalType.VOLUME_MOMENTUM_BREAKOUT
                
                # Volume confirmed momentum
                if momentum_signal.volume_confirmed:
                    return CombinedSignalType.VOLUME_CONFIRMED_MOMENTUM
                
                # Momentum confirmed volume
                return CombinedSignalType.MOMENTUM_CONFIRMED_VOLUME
            
            # Volume signal only
            elif volume_signal:
                if volume_signal.signal_type == VolumeSignalType.INSTITUTIONAL_FLOW:
                    return CombinedSignalType.INSTITUTIONAL_BREAKOUT
                else:
                    return CombinedSignalType.RETAIL_MOMENTUM
            
            # Momentum signal only
            elif momentum_signal:
                return CombinedSignalType.RETAIL_MOMENTUM
            
            return None
            
        except Exception:
            return None
    
    def _calculate_combined_strength(self, volume_signal: Optional[VolumeSignal],
                                   momentum_signal: Optional[MomentumSignal],
                                   combination_type: CombinedSignalType) -> float:
        """Calculate combined signal strength"""
        try:
            # Get appropriate weights based on combination type
            if combination_type == CombinedSignalType.VOLUME_MOMENTUM_BREAKOUT:
                weights = self.combination_weights["balanced"]
            elif combination_type == CombinedSignalType.VOLUME_CONFIRMED_MOMENTUM:
                weights = self.combination_weights["momentum_heavy"]
            elif combination_type == CombinedSignalType.MOMENTUM_CONFIRMED_VOLUME:
                weights = self.combination_weights["volume_heavy"]
            elif combination_type == CombinedSignalType.INSTITUTIONAL_BREAKOUT:
                weights = self.combination_weights["volume_heavy"]
            else:  # RETAIL_MOMENTUM
                weights = self.combination_weights["balanced"]
            
            # Calculate weighted strength
            total_strength = 0.0
            total_weight = 0.0
            
            if volume_signal:
                volume_strength = volume_signal.surge_strength * volume_signal.confidence
                total_strength += volume_strength * weights["volume"]
                total_weight += weights["volume"]
            
            if momentum_signal:
                momentum_strength = momentum_signal.breakout_strength * momentum_signal.confidence
                total_strength += momentum_strength * weights["momentum"]
                total_weight += weights["momentum"]
            
            if total_weight > 0:
                return total_strength / total_weight
            
            return 0.0
            
        except Exception:
            return 0.0
    
    def _calculate_combined_confidence(self, volume_signal: Optional[VolumeSignal],
                                     momentum_signal: Optional[MomentumSignal],
                                     combination_type: CombinedSignalType) -> float:
        """Calculate combined signal confidence"""
        try:
            confidence_factors = []
            
            # Volume confidence
            if volume_signal:
                volume_confidence = volume_signal.confidence * volume_signal.validation_score
                confidence_factors.append(volume_confidence)
            
            # Momentum confidence
            if momentum_signal:
                momentum_confidence = momentum_signal.confidence * momentum_signal.validation_score
                confidence_factors.append(momentum_confidence)
            
            # Signal alignment bonus
            if volume_signal and momentum_signal:
                # Check if both signals agree on direction
                volume_bullish = volume_signal.volume_ratio > 3.0
                momentum_bullish = momentum_signal.direction == "long"
                
                if volume_bullish == momentum_bullish:
                    confidence_factors.append(0.8)  # Alignment bonus
                else:
                    confidence_factors.append(0.3)  # Misalignment penalty
            
            # Combination type confidence
            type_confidence = {
                CombinedSignalType.VOLUME_MOMENTUM_BREAKOUT: 0.9,
                CombinedSignalType.VOLUME_CONFIRMED_MOMENTUM: 0.8,
                CombinedSignalType.MOMENTUM_CONFIRMED_VOLUME: 0.75,
                CombinedSignalType.INSTITUTIONAL_BREAKOUT: 0.85,
                CombinedSignalType.RETAIL_MOMENTUM: 0.6
            }
            confidence_factors.append(type_confidence.get(combination_type, 0.5))
            
            return np.mean(confidence_factors) if confidence_factors else 0.0
            
        except Exception:
            return 0.0
    
    def _classify_signal_strength(self, overall_strength: float) -> SignalStrength:
        """Classify overall signal strength"""
        if overall_strength >= self.strength_thresholds[SignalStrength.VERY_STRONG]:
            return SignalStrength.VERY_STRONG
        elif overall_strength >= self.strength_thresholds[SignalStrength.STRONG]:
            return SignalStrength.STRONG
        elif overall_strength >= self.strength_thresholds[SignalStrength.MODERATE]:
            return SignalStrength.MODERATE
        else:
            return SignalStrength.WEAK
    
    def _determine_direction(self, volume_signal: Optional[VolumeSignal],
                           momentum_signal: Optional[MomentumSignal]) -> str:
        """Determine trading direction"""
        try:
            # Prioritize momentum signal direction if available
            if momentum_signal:
                return momentum_signal.direction
            
            # Use volume signal characteristics
            if volume_signal:
                # Morning breakouts and closing surges are typically bullish
                if volume_signal.signal_type in [VolumeSignalType.MORNING_BREAKOUT, 
                                               VolumeSignalType.CLOSING_SURGE]:
                    return "long"
                # Institutional flow can be either direction, default to long
                else:
                    return "long"
            
            return "long"  # Default direction
            
        except Exception:
            return "long"
    
    def _calculate_trading_parameters(self, volume_signal: Optional[VolumeSignal],
                                    momentum_signal: Optional[MomentumSignal],
                                    current_price: float, signal_quality: SignalStrength,
                                    direction: str) -> Dict[str, Any]:
        """Calculate trading parameters"""
        try:
            # Position sizing based on signal quality
            position_size_pct = self.position_sizing.get(signal_quality, 2.5)
            
            # Stop loss and profit target
            if momentum_signal:
                stop_loss = momentum_signal.stop_loss_level
                profit_target = momentum_signal.profit_target
                risk_reward = momentum_signal.risk_reward_ratio
            else:
                # Default risk management
                if direction == "long":
                    stop_loss = current_price * 0.982  # -1.8% stop
                    profit_target = current_price * 1.022  # +2.2% target
                else:
                    stop_loss = current_price * 1.018  # +1.8% stop
                    profit_target = current_price * 0.978  # -2.2% target
                
                risk = abs(current_price - stop_loss)
                reward = abs(profit_target - current_price)
                risk_reward = reward / risk if risk > 0 else 1.0
            
            # Holding time based on signal type and session
            max_holding_minutes = self._calculate_max_holding_time(volume_signal, momentum_signal)
            
            return {
                'stop_loss': stop_loss,
                'profit_target': profit_target,
                'position_size_pct': position_size_pct,
                'max_holding_minutes': max_holding_minutes,
                'risk_reward_ratio': risk_reward
            }
            
        except Exception:
            return {
                'stop_loss': current_price * 0.98,
                'profit_target': current_price * 1.02,
                'position_size_pct': 2.5,
                'max_holding_minutes': 120,
                'risk_reward_ratio': 1.0
            }
    
    def _calculate_max_holding_time(self, volume_signal: Optional[VolumeSignal],
                                  momentum_signal: Optional[MomentumSignal]) -> int:
        """Calculate maximum holding time in minutes"""
        try:
            # Base holding time by session
            if volume_signal:
                session_times = {
                    "morning": 90,   # Shorter for morning volatility
                    "midday": 150,   # Longer for midday accumulation
                    "closing": 60,   # Shorter for closing rush
                    "after_hours": 30
                }
                base_time = session_times.get(volume_signal.session, 120)
            else:
                base_time = 120  # Default 2 hours
            
            # Adjust based on signal strength
            if momentum_signal:
                if momentum_signal.momentum_alignment > 0.8:
                    base_time = int(base_time * 1.2)  # Hold longer for aligned momentum
                elif momentum_signal.momentum_alignment < 0.5:
                    base_time = int(base_time * 0.8)  # Hold shorter for weak alignment
            
            return min(base_time, 180)  # Cap at 3 hours
            
        except Exception:
            return 120
    
    def _assess_risk(self, volume_signal: Optional[VolumeSignal],
                    momentum_signal: Optional[MomentumSignal],
                    combination_type: CombinedSignalType,
                    overall_strength: float) -> Dict[str, float]:
        """Assess overall risk of the combined signal"""
        try:
            risk_factors = []
            
            # Base risk by combination type
            type_risk = {
                CombinedSignalType.VOLUME_MOMENTUM_BREAKOUT: 0.3,  # Lower risk
                CombinedSignalType.VOLUME_CONFIRMED_MOMENTUM: 0.4,
                CombinedSignalType.MOMENTUM_CONFIRMED_VOLUME: 0.45,
                CombinedSignalType.INSTITUTIONAL_BREAKOUT: 0.35,
                CombinedSignalType.RETAIL_MOMENTUM: 0.6  # Higher risk
            }
            risk_factors.append(type_risk.get(combination_type, 0.5))
            
            # Signal strength risk (stronger signals = lower risk)
            strength_risk = 1.0 - overall_strength
            risk_factors.append(strength_risk * 0.5)
            
            # Volume validation risk
            if volume_signal:
                volume_risk = 1.0 - volume_signal.validation_score
                risk_factors.append(volume_risk * 0.3)
            
            # Momentum validation risk
            if momentum_signal:
                momentum_risk = 1.0 - momentum_signal.validation_score
                risk_factors.append(momentum_risk * 0.3)
            
            # Calculate overall risk score
            risk_score = np.mean(risk_factors)
            
            # Get expected win probability
            win_probability = self.win_probabilities.get(combination_type, 0.55)
            
            # Adjust win probability based on signal strength
            strength_adjustment = (overall_strength - 0.5) * 0.2  # ±10% adjustment
            adjusted_win_probability = min(max(win_probability + strength_adjustment, 0.3), 0.8)
            
            return {
                'risk_score': risk_score,
                'win_probability': adjusted_win_probability
            }
            
        except Exception:
            return {
                'risk_score': 0.5,
                'win_probability': 0.55
            }
    
    def _validate_combined_signal(self, signal: CombinedSignal) -> Tuple[bool, float, List[str]]:
        """Validate combined signal quality"""
        try:
            validation_checks = []
            validation_reasons = []
            
            # Check 1: Minimum strength threshold
            if signal.overall_strength >= 0.4:
                validation_checks.append(0.2)
                validation_reasons.append("✅ Adequate signal strength")
            else:
                validation_reasons.append("❌ Signal strength too low")
            
            # Check 2: Minimum confidence threshold
            if signal.overall_confidence >= 0.5:
                validation_checks.append(0.2)
                validation_reasons.append("✅ Adequate confidence level")
            else:
                validation_reasons.append("❌ Confidence level too low")
            
            # Check 3: Risk-reward ratio
            if signal.risk_reward_ratio >= 1.0:
                validation_checks.append(0.2)
                validation_reasons.append("✅ Favorable risk-reward ratio")
            else:
                validation_reasons.append("❌ Poor risk-reward ratio")
            
            # Check 4: Expected win probability
            if signal.expected_win_probability >= 0.52:
                validation_checks.append(0.2)
                validation_reasons.append("✅ Good win probability")
            else:
                validation_reasons.append("❌ Low win probability")
            
            # Check 5: Component signal validation
            component_valid = True
            if signal.volume_signal and not signal.volume_signal.is_valid:
                component_valid = False
            if signal.momentum_signal and not signal.momentum_signal.is_valid:
                component_valid = False
            
            if component_valid:
                validation_checks.append(0.2)
                validation_reasons.append("✅ Component signals valid")
            else:
                validation_reasons.append("❌ Component signals invalid")
            
            validation_score = sum(validation_checks)
            is_valid = validation_score >= 0.6  # Need at least 3/5 checks
            
            return is_valid, validation_score, validation_reasons
            
        except Exception as e:
            self.logger.error(f"Error validating combined signal: {str(e)}")
            return False, 0.0, ["❌ Validation error"]
    
    def get_signal_summary(self, signal: CombinedSignal) -> Dict[str, Any]:
        """Get comprehensive signal summary"""
        return {
            "stock_code": signal.stock_code,
            "signal_type": signal.signal_type.value,
            "direction": signal.direction.upper(),
            "timestamp": signal.timestamp.isoformat(),
            "signal_quality": signal.signal_quality.value.upper(),
            "overall_strength": f"{signal.overall_strength:.1%}",
            "overall_confidence": f"{signal.overall_confidence:.1%}",
            "expected_win_probability": f"{signal.expected_win_probability:.1%}",
            "entry_price": f"{signal.entry_price:,.0f} KRW",
            "stop_loss": f"{signal.stop_loss:,.0f} KRW",
            "profit_target": f"{signal.profit_target:,.0f} KRW",
            "position_size": f"{signal.position_size_pct:.1f}%",
            "max_holding": f"{signal.max_holding_minutes} minutes",
            "risk_reward_ratio": f"{signal.risk_reward_ratio:.1f}:1",
            "risk_score": f"{signal.risk_score:.1%}",
            "validation_score": f"{signal.validation_score:.1%}",
            "validation_reasons": signal.validation_reasons,
            "recommendation": self._get_recommendation(signal)
        }
    
    def _get_recommendation(self, signal: CombinedSignal) -> str:
        """Get trading recommendation based on signal quality"""
        if signal.signal_quality == SignalStrength.VERY_STRONG and signal.validation_score > 0.8:
            return "STRONG BUY"
        elif signal.signal_quality == SignalStrength.STRONG and signal.validation_score > 0.7:
            return "BUY"
        elif signal.signal_quality == SignalStrength.MODERATE and signal.validation_score > 0.6:
            return "MODERATE BUY"
        elif signal.validation_score > 0.5:
            return "WATCH"
        else:
            return "AVOID"