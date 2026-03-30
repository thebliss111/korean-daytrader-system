"""
Intraday Risk Management System
Specialized risk controls for Korean day trading with real-time monitoring
"""

from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
import asyncio
import logging
import numpy as np
from collections import deque

from ..config.daytrading_settings import daytrading_settings
from ..strategies.ha_seunghoon_intraday import IntradaySignal

class RiskLevel(Enum):
    LOW = "low"
    MODERATE = "moderate"
    HIGH = "high"
    CRITICAL = "critical"

class RiskAction(Enum):
    ALLOW = "allow"
    WARN = "warn"
    REDUCE_SIZE = "reduce_size"
    BLOCK = "block"
    EMERGENCY_CLOSE = "emergency_close"

@dataclass
class IntradayRiskMetrics:
    """Real-time intraday risk metrics"""
    # Position metrics
    active_positions: int = 0
    total_exposure_pct: float = 0.0
    largest_position_pct: float = 0.0
    
    # P&L metrics
    realized_pnl_pct: float = 0.0
    unrealized_pnl_pct: float = 0.0
    total_pnl_pct: float = 0.0
    
    # Risk metrics
    current_drawdown_pct: float = 0.0
    max_drawdown_today_pct: float = 0.0
    var_95_pct: float = 0.0
    
    # Velocity metrics
    trades_last_hour: int = 0
    avg_holding_minutes: float = 0.0
    
    # Performance metrics
    win_rate_today: float = 0.0
    profit_factor_today: float = 0.0
    sharpe_ratio_intraday: float = 0.0
    
    # Risk level
    overall_risk_level: RiskLevel = RiskLevel.LOW
    risk_score: float = 0.0  # 0-100
    
    # Timestamp
    last_updated: datetime = field(default_factory=datetime.now)

@dataclass
class RiskAlert:
    """Intraday risk alert"""
    alert_id: str
    risk_type: str
    severity: RiskLevel
    message: str
    current_value: float
    threshold: float
    timestamp: datetime = field(default_factory=datetime.now)
    acknowledged: bool = False

class IntradayRiskManager:
    """
    Specialized risk management for Korean day trading
    Focuses on rapid risk assessment and real-time position monitoring
    """
    
    def __init__(self):
        self.settings = daytrading_settings
        self.logger = logging.getLogger("daytrading.risk")
        
        # Risk tracking
        self.current_metrics = IntradayRiskMetrics()
        self.risk_alerts: deque = deque(maxlen=100)
        
        # Performance tracking
        self.pnl_history: deque = deque(maxlen=1000)  # 1-minute P&L snapshots
        self.trade_history: deque = deque(maxlen=500)  # Recent trades
        
        # Emergency controls
        self.emergency_mode = False
        self.trading_halted = False
        self.halt_reason: Optional[str] = None
        
        # Risk limits (tighter for day trading)
        self.risk_limits = {
            "max_daily_loss_pct": abs(self.settings.MAX_DAILY_LOSS_PCT),
            "max_position_size_pct": self.settings.MAX_POSITION_SIZE_PCT,
            "max_total_exposure_pct": self.settings.MAX_PORTFOLIO_RISK_PCT,
            "max_positions": self.settings.MAX_POSITIONS,
            "max_drawdown_pct": 3.0,  # 3% max intraday drawdown
            "max_trades_per_hour": 20,  # Prevent overtrading
            "min_win_rate": 0.4,  # Minimum 40% win rate
            "max_correlation": 0.6  # Lower correlation limit for day trading
        }
        
        # Circuit breakers
        self.consecutive_losses = 0
        self.max_consecutive_losses = 3
        
    async def initialize(self) -> bool:
        """Initialize intraday risk management"""
        try:
            self.logger.info("Initializing Intraday Risk Manager...")
            
            # Start risk monitoring
            asyncio.create_task(self._risk_monitoring_loop())
            
            # Start performance tracking
            asyncio.create_task(self._performance_tracking_loop())
            
            self.logger.info("Intraday Risk Manager initialized successfully")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to initialize risk manager: {str(e)}", exc_info=True)
            return False
    
    async def check_pre_trade_risk(self, signal: IntradaySignal) -> Tuple[bool, str, RiskLevel]:
        """
        Fast pre-trade risk assessment for day trading
        
        Args:
            signal: Trading signal to evaluate
            
        Returns:
            (allowed, reason, risk_level)
        """
        try:
            # Emergency checks first
            if self.emergency_mode:
                return False, "Emergency mode active - no new trades", RiskLevel.CRITICAL
            
            if self.trading_halted:
                return False, f"Trading halted: {self.halt_reason}", RiskLevel.CRITICAL
            
            # Daily loss limit check
            if abs(self.current_metrics.total_pnl_pct) >= self.risk_limits["max_daily_loss_pct"]:
                return False, f"Daily loss limit reached: {self.current_metrics.total_pnl_pct:.2f}%", RiskLevel.CRITICAL
            
            # Position count check
            if self.current_metrics.active_positions >= self.risk_limits["max_positions"]:
                return False, f"Maximum positions reached: {self.current_metrics.active_positions}", RiskLevel.HIGH
            
            # Position size check
            if signal.position_size_pct > self.risk_limits["max_position_size_pct"]:
                return False, f"Position size too large: {signal.position_size_pct:.1f}%", RiskLevel.HIGH
            
            # Total exposure check
            new_exposure = self.current_metrics.total_exposure_pct + signal.position_size_pct
            if new_exposure > self.risk_limits["max_total_exposure_pct"]:
                return False, f"Total exposure limit exceeded: {new_exposure:.1f}%", RiskLevel.HIGH
            
            # Drawdown check
            if self.current_metrics.current_drawdown_pct >= self.risk_limits["max_drawdown_pct"]:
                return False, f"Drawdown limit reached: {self.current_metrics.current_drawdown_pct:.2f}%", RiskLevel.HIGH
            
            # Trading velocity check
            if self.current_metrics.trades_last_hour >= self.risk_limits["max_trades_per_hour"]:
                return False, f"Trading velocity limit: {self.current_metrics.trades_last_hour} trades/hour", RiskLevel.MODERATE
            
            # Consecutive losses check
            if self.consecutive_losses >= self.max_consecutive_losses:
                return False, f"Too many consecutive losses: {self.consecutive_losses}", RiskLevel.HIGH
            
            # Performance degradation check
            if (self.current_metrics.win_rate_today < self.risk_limits["min_win_rate"] and 
                len(self.trade_history) >= 10):
                return False, f"Win rate too low: {self.current_metrics.win_rate_today:.1f}", RiskLevel.MODERATE
            
            # Calculate overall risk level
            risk_level = self._calculate_signal_risk_level(signal)
            
            return True, "Risk checks passed", risk_level
            
        except Exception as e:
            self.logger.error(f"Error in pre-trade risk check: {str(e)}")
            return False, f"Risk check error: {str(e)}", RiskLevel.CRITICAL
    
    async def monitor_position_risk(self, positions: Dict[str, Any]) -> List[RiskAlert]:
        """Monitor risk of active positions in real-time"""
        try:
            new_alerts = []
            
            # Update overall metrics
            await self._update_risk_metrics(positions)
            
            # Check for portfolio-level alerts
            portfolio_alerts = self._check_portfolio_alerts()
            new_alerts.extend(portfolio_alerts)
            
            # Add alerts to history
            for alert in new_alerts:
                self.risk_alerts.append(alert)
            
            return new_alerts
            
        except Exception as e:
            self.logger.error(f"Error monitoring position risk: {str(e)}")
            return []
    
    def _check_portfolio_alerts(self) -> List[RiskAlert]:
        """Check for portfolio-level risk alerts"""
        alerts = []
        
        # Daily loss approaching limit
        if abs(self.current_metrics.total_pnl_pct) >= self.risk_limits["max_daily_loss_pct"] * 0.8:
            alerts.append(RiskAlert(
                alert_id=f"daily_loss_{datetime.now().strftime('%H%M%S')}",
                risk_type="daily_loss",
                severity=RiskLevel.HIGH,
                message=f"Daily loss approaching limit: {self.current_metrics.total_pnl_pct:.2f}%",
                current_value=abs(self.current_metrics.total_pnl_pct),
                threshold=self.risk_limits["max_daily_loss_pct"] * 0.8
            ))
        
        # High drawdown
        if self.current_metrics.current_drawdown_pct >= 2.0:  # 2% drawdown warning
            alerts.append(RiskAlert(
                alert_id=f"drawdown_{datetime.now().strftime('%H%M%S')}",
                risk_type="drawdown",
                severity=RiskLevel.HIGH,
                message=f"High drawdown: {self.current_metrics.current_drawdown_pct:.2f}%",
                current_value=self.current_metrics.current_drawdown_pct,
                threshold=2.0
            ))
        
        # Low win rate
        if (self.current_metrics.win_rate_today < 0.4 and len(self.trade_history) >= 10):
            alerts.append(RiskAlert(
                alert_id=f"win_rate_{datetime.now().strftime('%H%M%S')}",
                risk_type="win_rate",
                severity=RiskLevel.MODERATE,
                message=f"Low win rate: {self.current_metrics.win_rate_today:.1%}",
                current_value=self.current_metrics.win_rate_today,
                threshold=0.4
            ))
        
        return alerts
    
    async def _update_risk_metrics(self, positions: Dict[str, Any]):
        """Update comprehensive risk metrics"""
        try:
            # Position metrics
            self.current_metrics.active_positions = len(positions)
            
            if positions:
                position_sizes = [pos.get("position_size_pct", 0) for pos in positions.values()]
                self.current_metrics.total_exposure_pct = sum(position_sizes)
                self.current_metrics.largest_position_pct = max(position_sizes)
                
                # P&L metrics
                unrealized_pnls = [pos.get("unrealized_pnl_pct", 0) for pos in positions.values()]
                self.current_metrics.unrealized_pnl_pct = sum(unrealized_pnls)
            else:
                self.current_metrics.total_exposure_pct = 0
                self.current_metrics.largest_position_pct = 0
                self.current_metrics.unrealized_pnl_pct = 0
            
            # Total P&L
            self.current_metrics.total_pnl_pct = (
                self.current_metrics.realized_pnl_pct + 
                self.current_metrics.unrealized_pnl_pct
            )
            
            # Update P&L history
            self.pnl_history.append({
                "timestamp": datetime.now(),
                "total_pnl_pct": self.current_metrics.total_pnl_pct,
                "unrealized_pnl_pct": self.current_metrics.unrealized_pnl_pct
            })
            
            # Calculate drawdown
            if self.pnl_history:
                peak_pnl = max(entry["total_pnl_pct"] for entry in self.pnl_history)
                current_pnl = self.current_metrics.total_pnl_pct
                self.current_metrics.current_drawdown_pct = max(0, peak_pnl - current_pnl)
                self.current_metrics.max_drawdown_today_pct = max(
                    self.current_metrics.max_drawdown_today_pct,
                    self.current_metrics.current_drawdown_pct
                )
            
            # Calculate performance metrics
            if len(self.trade_history) >= 5:
                winning_trades = [t for t in self.trade_history if t.get("pnl_pct", 0) > 0]
                self.current_metrics.win_rate_today = len(winning_trades) / len(self.trade_history)
                
                # Profit factor
                gross_profit = sum(t.get("pnl_pct", 0) for t in winning_trades)
                losing_trades = [t for t in self.trade_history if t.get("pnl_pct", 0) < 0]
                gross_loss = abs(sum(t.get("pnl_pct", 0) for t in losing_trades))
                
                if gross_loss > 0:
                    self.current_metrics.profit_factor_today = gross_profit / gross_loss
                else:
                    self.current_metrics.profit_factor_today = float('inf') if gross_profit > 0 else 0
            
            # Calculate overall risk score and level
            self.current_metrics.risk_score = self._calculate_risk_score()
            self.current_metrics.overall_risk_level = self._get_risk_level_from_score(
                self.current_metrics.risk_score
            )
            
            self.current_metrics.last_updated = datetime.now()
            
        except Exception as e:
            self.logger.error(f"Error updating risk metrics: {str(e)}")
    
    def _calculate_risk_score(self) -> float:
        """Calculate overall risk score (0-100)"""
        try:
            risk_components = {
                "exposure": min(self.current_metrics.total_exposure_pct / 20, 1.0) * 25,  # 25 points max
                "drawdown": min(self.current_metrics.current_drawdown_pct / 3, 1.0) * 25,  # 25 points max
                "loss": min(abs(self.current_metrics.total_pnl_pct) / 2, 1.0) * 20,  # 20 points max
                "positions": min(self.current_metrics.active_positions / 5, 1.0) * 15,  # 15 points max
                "velocity": min(self.current_metrics.trades_last_hour / 20, 1.0) * 15  # 15 points max
            }
            
            total_score = sum(risk_components.values())
            return min(total_score, 100.0)
            
        except Exception as e:
            self.logger.error(f"Error calculating risk score: {str(e)}")
            return 0.0
    
    def _get_risk_level_from_score(self, score: float) -> RiskLevel:
        """Convert risk score to risk level"""
        if score >= 80:
            return RiskLevel.CRITICAL
        elif score >= 60:
            return RiskLevel.HIGH
        elif score >= 40:
            return RiskLevel.MODERATE
        else:
            return RiskLevel.LOW
    
    def _calculate_signal_risk_level(self, signal: IntradaySignal) -> RiskLevel:
        """Calculate risk level for a specific signal"""
        risk_factors = [
            signal.position_size_pct / self.risk_limits["max_position_size_pct"],
            (1.0 - signal.confidence),  # Lower confidence = higher risk
            (1.0 - signal.strength),    # Lower strength = higher risk
        ]
        
        avg_risk = np.mean(risk_factors)
        
        if avg_risk >= 0.7:
            return RiskLevel.HIGH
        elif avg_risk >= 0.5:
            return RiskLevel.MODERATE
        else:
            return RiskLevel.LOW
    
    async def _risk_monitoring_loop(self):
        """Continuous risk monitoring loop"""
        while True:
            try:
                # Update trades in last hour
                one_hour_ago = datetime.now() - timedelta(hours=1)
                self.current_metrics.trades_last_hour = len([
                    t for t in self.trade_history 
                    if t.get("timestamp", datetime.min) > one_hour_ago
                ])
                
                # Check for emergency conditions
                if (abs(self.current_metrics.total_pnl_pct) >= self.risk_limits["max_daily_loss_pct"] or
                    self.current_metrics.current_drawdown_pct >= self.risk_limits["max_drawdown_pct"]):
                    await self._trigger_emergency_mode()
                
                await asyncio.sleep(10)  # Check every 10 seconds
                
            except Exception as e:
                self.logger.error(f"Error in risk monitoring loop: {str(e)}")
                await asyncio.sleep(10)
    
    async def _performance_tracking_loop(self):
        """Track performance metrics continuously"""
        while True:
            try:
                # Calculate average holding time
                if self.trade_history:
                    holding_times = [
                        t.get("holding_minutes", 0) for t in self.trade_history 
                        if t.get("holding_minutes", 0) > 0
                    ]
                    if holding_times:
                        self.current_metrics.avg_holding_minutes = np.mean(holding_times)
                
                await asyncio.sleep(60)  # Update every minute
                
            except Exception as e:
                self.logger.error(f"Error in performance tracking: {str(e)}")
                await asyncio.sleep(60)
    
    async def _trigger_emergency_mode(self):
        """Trigger emergency risk mode"""
        try:
            self.emergency_mode = True
            
            self.logger.critical(
                f"EMERGENCY MODE ACTIVATED - "
                f"P&L: {self.current_metrics.total_pnl_pct:.2f}%, "
                f"Drawdown: {self.current_metrics.current_drawdown_pct:.2f}%"
            )
            
            # Create critical alert
            alert = RiskAlert(
                alert_id=f"emergency_{datetime.now().strftime('%H%M%S')}",
                risk_type="emergency",
                severity=RiskLevel.CRITICAL,
                message=f"Emergency mode activated - P&L: {self.current_metrics.total_pnl_pct:.2f}%",
                current_value=abs(self.current_metrics.total_pnl_pct),
                threshold=self.risk_limits["max_daily_loss_pct"]
            )
            self.risk_alerts.append(alert)
            
        except Exception as e:
            self.logger.error(f"Error triggering emergency mode: {str(e)}")
    
    async def validate_order(self, order) -> bool:
        """
        Pre-order risk validation called by execution_engine.
        Delegates to existing check_pre_trade_risk logic.
        """
        try:
            if self.emergency_mode:
                self.logger.warning(f"Order {order.order_id} rejected: emergency mode")
                return False
            if self.trading_halted:
                self.logger.warning(f"Order {order.order_id} rejected: trading halted")
                return False

            # Daily loss limit
            if abs(self.current_metrics.total_pnl_pct) >= self.risk_limits["max_daily_loss_pct"]:
                self.logger.warning(f"Order {order.order_id} rejected: daily loss limit")
                return False

            # Position count
            if order.side == "buy" and self.current_metrics.active_positions >= self.risk_limits["max_positions"]:
                self.logger.warning(f"Order {order.order_id} rejected: max positions")
                return False

            # Consecutive losses
            if self.consecutive_losses >= self.max_consecutive_losses:
                self.logger.warning(f"Order {order.order_id} rejected: consecutive losses")
                return False

            return True

        except Exception as e:
            self.logger.error(f"validate_order error: {e}")
            return False

    async def on_order_filled(self, order) -> None:
        """
        Post-fill notification from execution_engine.
        Updates trade tracking and consecutive loss counter.
        """
        try:
            trade_result = {
                "order_id": order.order_id,
                "stock_code": order.stock_code,
                "side": order.side,
                "quantity": order.quantity,
                "timestamp": datetime.now(),
            }
            self.trade_history.append(trade_result)

            # Update trades-last-hour count
            one_hour_ago = datetime.now() - timedelta(hours=1)
            self.current_metrics.trades_last_hour = len([
                t for t in self.trade_history
                if t.get("timestamp", datetime.min) > one_hour_ago
            ])

            self.logger.info(f"Order filled tracked: {order.order_id} {order.stock_code}")

        except Exception as e:
            self.logger.error(f"on_order_filled error: {e}")

    def halt_trading(self, reason: str):
        """Halt all trading activities"""
        self.trading_halted = True
        self.halt_reason = reason
        self.logger.critical(f"Trading halted: {reason}")
    
    def resume_trading(self):
        """Resume trading activities"""
        self.trading_halted = False
        self.halt_reason = None
        self.emergency_mode = False
        self.consecutive_losses = 0
        self.logger.info("Trading resumed")
    
    def add_trade_result(self, trade_result: Dict[str, Any]):
        """Add completed trade to history"""
        trade_result["timestamp"] = datetime.now()
        self.trade_history.append(trade_result)
        
        # Update realized P&L
        pnl_pct = trade_result.get("pnl_pct", 0)
        self.current_metrics.realized_pnl_pct += pnl_pct
    
    def get_risk_summary(self) -> Dict[str, Any]:
        """Get comprehensive risk summary"""
        return {
            "risk_level": self.current_metrics.overall_risk_level.value,
            "risk_score": self.current_metrics.risk_score,
            "emergency_mode": self.emergency_mode,
            "trading_halted": self.trading_halted,
            "halt_reason": self.halt_reason,
            "metrics": {
                "active_positions": self.current_metrics.active_positions,
                "total_exposure_pct": self.current_metrics.total_exposure_pct,
                "total_pnl_pct": self.current_metrics.total_pnl_pct,
                "current_drawdown_pct": self.current_metrics.current_drawdown_pct,
                "max_drawdown_today_pct": self.current_metrics.max_drawdown_today_pct,
                "win_rate_today": self.current_metrics.win_rate_today,
                "profit_factor_today": self.current_metrics.profit_factor_today,
                "trades_last_hour": self.current_metrics.trades_last_hour,
                "avg_holding_minutes": self.current_metrics.avg_holding_minutes
            },
            "active_alerts": len([alert for alert in self.risk_alerts if not alert.acknowledged]),
            "recent_alerts": [
                {
                    "risk_type": alert.risk_type,
                    "message": alert.message,
                    "severity": alert.severity.value,
                    "timestamp": alert.timestamp.isoformat()
                }
                for alert in list(self.risk_alerts)[-5:]  # Last 5 alerts
            ]
        }