"""
Session-Specific Trading Models for Korean Market
Optimization based on AI consultation findings that closing session generates 64% of profits
"""

from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass
from datetime import datetime, time, timedelta
from enum import Enum
import asyncio
import logging
import numpy as np
import pandas as pd

class TradingSession(Enum):
    PRE_MARKET = "pre_market"      # 08:00-09:00
    OPENING = "opening"            # 09:00-10:00 (장초반 급등주 포착)
    MORNING = "morning"            # 10:00-11:30
    MIDDAY = "midday"              # 11:30-14:00 (지지선 반등 매매)
    CLOSING = "closing"            # 14:00-15:20 (오후장 마감 매매)
    POST_MARKET = "post_market"    # 15:20-16:00
    AFTER_HOURS = "after_hours"    # 16:00+

@dataclass
class SessionCharacteristics:
    """Characteristics and parameters for each trading session"""
    session: TradingSession
    
    # Performance metrics from historical analysis
    profit_contribution_pct: float    # Historical profit contribution
    win_rate_adjustment: float        # Session-specific win rate modifier
    avg_trade_duration_minutes: int   # Typical holding time
    
    # Volume and volatility patterns
    volume_multiplier: float          # Relative to daily average
    volatility_multiplier: float      # Intraday volatility characteristics
    
    # Trading parameters
    position_size_multiplier: float   # Session-specific position sizing
    stop_loss_multiplier: float       # Tighter or wider stops
    profit_target_multiplier: float   # Conservative or aggressive targets
    
    # Signal generation parameters
    volume_threshold_multiplier: float    # Session-specific volume requirements
    price_movement_threshold: float       # Minimum price movement to consider
    confidence_threshold: float           # Minimum confidence for signals
    
    # Risk characteristics
    max_trades_per_session: int          # Limit concurrent positions
    risk_appetite: float                 # 0.0 to 1.0 risk tolerance
    
    # Market microstructure
    institutional_activity: float       # Expected institutional participation
    retail_activity: float             # Expected retail participation
    
    @property
    def is_high_profit_session(self) -> bool:
        """Check if this is a high-profit contributing session"""
        return self.profit_contribution_pct > 30.0

@dataclass
class SessionSignalParameters:
    """Signal parameters optimized for specific session"""
    entry_aggressiveness: float        # How quickly to enter positions
    exit_strategy: str                 # "momentum", "reversion", "time_based"
    risk_management_style: str         # "tight", "normal", "wide"
    pattern_preferences: List[str]     # Preferred patterns for this session
    
    # Korean market specific
    retail_sentiment_weight: float     # How much to consider retail sentiment
    institutional_flow_weight: float  # How much to consider institutional flow
    news_impact_weight: float         # How much to weight news sentiment

class SessionOptimizer:
    """
    Session-specific trading model optimizer for Korean markets
    Based on AI consultation finding that closing session generates 64% of profits
    """
    
    def __init__(self):
        self.logger = logging.getLogger("session_optimizer")
        
        # Initialize session characteristics based on historical analysis
        self.session_configs = self._initialize_session_configurations()
        
        # Track session performance for dynamic optimization
        self.session_performance = {
            session: {"trades": 0, "wins": 0, "total_pnl": 0.0, "avg_duration": 0}
            for session in TradingSession
        }
    
    def _initialize_session_configurations(self) -> Dict[TradingSession, SessionCharacteristics]:
        """Initialize session-specific configurations based on Korean market analysis"""
        
        configs = {}
        
        # OPENING SESSION (09:00-10:00) - 장초반 급등주 포착
        configs[TradingSession.OPENING] = SessionCharacteristics(
            session=TradingSession.OPENING,
            profit_contribution_pct=15.0,       # Moderate contribution
            win_rate_adjustment=0.9,             # Slightly lower win rate
            avg_trade_duration_minutes=45,      # Quick scalps
            volume_multiplier=2.5,               # High opening volume
            volatility_multiplier=1.8,           # High volatility
            position_size_multiplier=1.0,       # Standard position size
            stop_loss_multiplier=0.8,            # Tighter stops (high volatility)
            profit_target_multiplier=0.9,       # Conservative targets
            volume_threshold_multiplier=1.5,    # Higher volume requirements
            price_movement_threshold=0.8,       # 0.8% minimum movement
            confidence_threshold=0.7,           # Higher confidence required
            max_trades_per_session=3,           # Limit risk exposure
            risk_appetite=0.7,                  # Moderate risk
            institutional_activity=0.6,         # Moderate institutional
            retail_activity=0.9                 # High retail activity
        )
        
        # MORNING SESSION (10:00-11:30)
        configs[TradingSession.MORNING] = SessionCharacteristics(
            session=TradingSession.MORNING,
            profit_contribution_pct=20.0,       # Good contribution
            win_rate_adjustment=1.0,             # Neutral
            avg_trade_duration_minutes=60,      # Medium duration
            volume_multiplier=1.8,               # Above average volume
            volatility_multiplier=1.4,           # Moderate volatility
            position_size_multiplier=1.1,       # Slightly larger positions
            stop_loss_multiplier=0.9,            # Slightly tighter stops
            profit_target_multiplier=1.0,       # Standard targets
            volume_threshold_multiplier=1.2,    # Moderate volume requirements
            price_movement_threshold=0.6,       # 0.6% minimum movement
            confidence_threshold=0.65,          # Moderate confidence
            max_trades_per_session=4,           # Allow more trades
            risk_appetite=0.8,                  # Higher risk tolerance
            institutional_activity=0.7,         # Higher institutional
            retail_activity=0.7                 # Moderate retail
        )
        
        # MIDDAY SESSION (11:30-14:00) - 지지선 반등 매매
        configs[TradingSession.MIDDAY] = SessionCharacteristics(
            session=TradingSession.MIDDAY,
            profit_contribution_pct=25.0,       # Significant contribution
            win_rate_adjustment=0.95,            # Slightly lower (ranging market)
            avg_trade_duration_minutes=90,      # Longer holds
            volume_multiplier=1.2,               # Lower volume period
            volatility_multiplier=1.0,           # Lower volatility
            position_size_multiplier=0.9,       # Smaller positions
            stop_loss_multiplier=1.1,            # Wider stops (ranging)
            profit_target_multiplier=0.85,      # Conservative targets
            volume_threshold_multiplier=1.0,    # Standard volume requirements
            price_movement_threshold=0.4,       # Lower movement threshold
            confidence_threshold=0.6,           # Lower confidence (more opportunities)
            max_trades_per_session=5,           # More opportunities
            risk_appetite=0.6,                  # Conservative
            institutional_activity=0.5,         # Lower institutional
            retail_activity=0.6                 # Moderate retail
        )
        
        # CLOSING SESSION (14:00-15:20) - 오후장 마감 매매 (64% of profits!)
        configs[TradingSession.CLOSING] = SessionCharacteristics(
            session=TradingSession.CLOSING,
            profit_contribution_pct=64.0,       # HIGHEST contribution
            win_rate_adjustment=1.3,             # Higher win rate
            avg_trade_duration_minutes=30,      # Quick momentum trades
            volume_multiplier=3.2,               # Highest volume
            volatility_multiplier=2.0,           # High closing volatility
            position_size_multiplier=1.4,       # LARGER positions (most profitable)
            stop_loss_multiplier=0.7,            # Tighter stops (momentum)
            profit_target_multiplier=1.2,       # More aggressive targets
            volume_threshold_multiplier=1.8,    # High volume requirements
            price_movement_threshold=1.0,       # 1.0% minimum movement
            confidence_threshold=0.75,          # High confidence
            max_trades_per_session=2,           # Focus on quality
            risk_appetite=0.9,                  # HIGH risk tolerance (high reward)
            institutional_activity=0.9,         # High institutional (closing auctions)
            retail_activity=0.8                 # High retail (FOMO)
        )
        
        # POST_MARKET SESSION (15:20-16:00)
        configs[TradingSession.POST_MARKET] = SessionCharacteristics(
            session=TradingSession.POST_MARKET,
            profit_contribution_pct=5.0,        # Low contribution
            win_rate_adjustment=0.8,             # Lower win rate
            avg_trade_duration_minutes=20,      # Very quick
            volume_multiplier=0.8,               # Lower volume
            volatility_multiplier=1.2,           # Moderate volatility
            position_size_multiplier=0.6,       # Small positions
            stop_loss_multiplier=0.9,            # Tight stops
            profit_target_multiplier=0.8,       # Conservative
            volume_threshold_multiplier=1.3,    # Higher requirements (low volume)
            price_movement_threshold=0.5,       # Moderate movement
            confidence_threshold=0.8,           # High confidence required
            max_trades_per_session=1,           # Very selective
            risk_appetite=0.5,                  # Conservative
            institutional_activity=0.3,         # Low institutional
            retail_activity=0.4                 # Low retail
        )
        
        return configs
    
    def get_session_for_time(self, current_time: time) -> TradingSession:
        """Determine current trading session based on time"""
        
        if current_time < time(8, 0):
            return TradingSession.AFTER_HOURS
        elif current_time < time(9, 0):
            return TradingSession.PRE_MARKET
        elif current_time < time(10, 0):
            return TradingSession.OPENING
        elif current_time < time(11, 30):
            return TradingSession.MORNING
        elif current_time < time(14, 0):
            return TradingSession.MIDDAY
        elif current_time < time(15, 20):
            return TradingSession.CLOSING
        elif current_time < time(16, 0):
            return TradingSession.POST_MARKET
        else:
            return TradingSession.AFTER_HOURS
    
    def optimize_signal_for_session(
        self,
        base_signal: Dict[str, Any],
        current_session: TradingSession,
        market_conditions: Dict[str, Any] = None
    ) -> Dict[str, Any]:
        """
        Optimize trading signal parameters based on current session characteristics
        
        Args:
            base_signal: Original trading signal
            current_session: Current trading session
            market_conditions: Additional market context
            
        Returns:
            Session-optimized trading signal
        """
        
        if current_session not in self.session_configs:
            self.logger.warning(f"No configuration for session {current_session.value}")
            return base_signal
        
        config = self.session_configs[current_session]
        
        # Skip sessions with very low profit contribution
        if config.profit_contribution_pct < 10.0:
            return None  # Filter out low-profit sessions
        
        optimized_signal = base_signal.copy()
        
        # Session-specific adjustments
        optimized_signal.update({
            "session": current_session.value,
            "session_profit_contribution": config.profit_contribution_pct,
            
            # Adjust signal strength based on session characteristics
            "strength": base_signal.get("strength", 0.5) * config.win_rate_adjustment,
            
            # Adjust confidence
            "confidence": min(1.0, base_signal.get("confidence", 0.5) * 
                             (1.0 + (config.profit_contribution_pct - 20) / 100)),
            
            # Position sizing optimization
            "position_size": base_signal.get("position_size", 0.03) * config.position_size_multiplier,
            
            # Risk management adjustments
            "stop_loss_multiplier": config.stop_loss_multiplier,
            "profit_target_multiplier": config.profit_target_multiplier,
            
            # Volume requirements
            "min_volume_surge": base_signal.get("volume_surge", 200) * config.volume_threshold_multiplier,
            
            # Session-specific metadata
            "expected_duration_minutes": config.avg_trade_duration_minutes,
            "max_session_trades": config.max_trades_per_session,
            "session_risk_appetite": config.risk_appetite,
            
            # Market microstructure context
            "institutional_weight": config.institutional_activity,
            "retail_weight": config.retail_activity,
            "volatility_expectation": config.volatility_multiplier
        })
        
        # Apply session-specific price and stop adjustments
        if "entry_price" in optimized_signal:
            entry_price = optimized_signal["entry_price"]
            
            # Adjust stops based on session volatility
            if "stop_loss" in optimized_signal:
                original_stop = optimized_signal["stop_loss"]
                stop_distance = abs(entry_price - original_stop)
                adjusted_stop_distance = stop_distance * config.stop_loss_multiplier
                
                if entry_price > original_stop:  # Long position
                    optimized_signal["stop_loss"] = entry_price - adjusted_stop_distance
                else:  # Short position
                    optimized_signal["stop_loss"] = entry_price + adjusted_stop_distance
            
            # Adjust profit targets
            if "target_price" in optimized_signal:
                original_target = optimized_signal["target_price"]
                target_distance = abs(original_target - entry_price)
                adjusted_target_distance = target_distance * config.profit_target_multiplier
                
                if original_target > entry_price:  # Long position
                    optimized_signal["target_price"] = entry_price + adjusted_target_distance
                else:  # Short position
                    optimized_signal["target_price"] = entry_price - adjusted_target_distance
        
        # Add session-specific signal parameters
        optimized_signal["session_params"] = self._get_session_signal_parameters(current_session)
        
        # Quality check - ensure signal still meets session requirements
        if (optimized_signal.get("strength", 0) < config.confidence_threshold or
            optimized_signal.get("min_volume_surge", 0) < config.volume_threshold_multiplier * 100):
            return None  # Filter out signals that don't meet session standards
        
        self.logger.debug(
            f"Optimized signal for {current_session.value}: "
            f"strength={optimized_signal.get('strength', 0):.3f}, "
            f"position_size={optimized_signal.get('position_size', 0):.3f}"
        )
        
        return optimized_signal
    
    def _get_session_signal_parameters(self, session: TradingSession) -> SessionSignalParameters:
        """Get session-specific signal generation parameters"""
        
        session_params = {
            TradingSession.OPENING: SessionSignalParameters(
                entry_aggressiveness=0.8,          # Quick entries for momentum
                exit_strategy="momentum",          # Follow momentum
                risk_management_style="tight",     # Tight stops
                pattern_preferences=["breakout", "momentum", "gap_up"],
                retail_sentiment_weight=0.3,      # High retail impact
                institutional_flow_weight=0.2,    # Lower institutional
                news_impact_weight=0.5            # High news impact
            ),
            
            TradingSession.MORNING: SessionSignalParameters(
                entry_aggressiveness=0.7,          # Moderate aggression
                exit_strategy="momentum",          # Trend following
                risk_management_style="normal",    # Standard stops
                pattern_preferences=["trend_continuation", "breakout"],
                retail_sentiment_weight=0.25,     # Moderate retail
                institutional_flow_weight=0.35,   # Higher institutional
                news_impact_weight=0.4            # Moderate news impact
            ),
            
            TradingSession.MIDDAY: SessionSignalParameters(
                entry_aggressiveness=0.5,          # Patient entries
                exit_strategy="reversion",         # Mean reversion
                risk_management_style="wide",      # Wider stops
                pattern_preferences=["support_bounce", "oversold_bounce", "range_trading"],
                retail_sentiment_weight=0.2,      # Lower retail impact
                institutional_flow_weight=0.3,    # Moderate institutional
                news_impact_weight=0.5            # News-driven moves
            ),
            
            TradingSession.CLOSING: SessionSignalParameters(
                entry_aggressiveness=0.9,          # VERY aggressive (64% of profits!)
                exit_strategy="momentum",          # Strong momentum focus
                risk_management_style="tight",     # Tight stops for momentum
                pattern_preferences=["closing_momentum", "volume_spike", "institutional_flow"],
                retail_sentiment_weight=0.25,     # FOMO factor
                institutional_flow_weight=0.5,    # HIGH institutional (closing auctions)
                news_impact_weight=0.25           # Lower news impact
            ),
            
            TradingSession.POST_MARKET: SessionSignalParameters(
                entry_aggressiveness=0.3,          # Very conservative
                exit_strategy="time_based",        # Quick exits
                risk_management_style="tight",     # Very tight stops
                pattern_preferences=["continuation", "earnings_reaction"],
                retail_sentiment_weight=0.2,      # Low retail
                institutional_flow_weight=0.3,    # Low institutional
                news_impact_weight=0.5            # News reactions
            )
        }
        
        return session_params.get(session, SessionSignalParameters(
            entry_aggressiveness=0.5, exit_strategy="momentum", 
            risk_management_style="normal", pattern_preferences=[],
            retail_sentiment_weight=0.3, institutional_flow_weight=0.3, news_impact_weight=0.4
        ))
    
    def get_session_allocation_weights(self) -> Dict[TradingSession, float]:
        """Get recommended capital allocation weights by session"""
        
        # Base allocation on historical profit contribution
        weights = {}
        total_contribution = sum(config.profit_contribution_pct 
                               for config in self.session_configs.values())
        
        for session, config in self.session_configs.items():
            # Weight based on profit contribution with some smoothing
            base_weight = config.profit_contribution_pct / total_contribution
            
            # Adjust for risk appetite
            risk_adjusted_weight = base_weight * config.risk_appetite
            
            weights[session] = risk_adjusted_weight
        
        # Normalize weights
        total_weight = sum(weights.values())
        if total_weight > 0:
            for session in weights:
                weights[session] /= total_weight
        
        return weights
    
    def track_session_performance(
        self, 
        session: TradingSession, 
        trade_result: Dict[str, Any]
    ):
        """Track performance by session for dynamic optimization"""
        
        if session not in self.session_performance:
            return
        
        self.session_performance[session]["trades"] += 1
        
        if trade_result.get("profit", 0) > 0:
            self.session_performance[session]["wins"] += 1
        
        self.session_performance[session]["total_pnl"] += trade_result.get("profit", 0)
        
        # Update average duration
        if "duration_minutes" in trade_result:
            current_avg = self.session_performance[session]["avg_duration"]
            trades = self.session_performance[session]["trades"]
            new_duration = trade_result["duration_minutes"]
            
            self.session_performance[session]["avg_duration"] = (
                (current_avg * (trades - 1) + new_duration) / trades
            )
    
    def get_session_performance_summary(self) -> Dict[TradingSession, Dict[str, Any]]:
        """Get performance summary by session"""
        
        summary = {}
        
        for session, perf in self.session_performance.items():
            trades = perf["trades"]
            
            if trades > 0:
                win_rate = perf["wins"] / trades * 100
                avg_pnl = perf["total_pnl"] / trades
            else:
                win_rate = 0.0
                avg_pnl = 0.0
            
            summary[session] = {
                "trades": trades,
                "win_rate": win_rate,
                "total_pnl": perf["total_pnl"],
                "avg_pnl": avg_pnl,
                "avg_duration": perf["avg_duration"],
                "profit_contribution": self.session_configs[session].profit_contribution_pct,
                "expected_vs_actual": win_rate / (self.session_configs[session].win_rate_adjustment * 50) if trades > 0 else 0
            }
        
        return summary

# Factory functions for easy integration
def create_session_optimizer() -> SessionOptimizer:
    """Factory function to create session optimizer"""
    return SessionOptimizer()

def optimize_signal_for_current_session(
    base_signal: Dict[str, Any], 
    market_conditions: Dict[str, Any] = None
) -> Dict[str, Any]:
    """Factory function to optimize signal for current session"""
    optimizer = SessionOptimizer()
    current_session = optimizer.get_session_for_time(datetime.now().time())
    return optimizer.optimize_signal_for_session(base_signal, current_session, market_conditions)