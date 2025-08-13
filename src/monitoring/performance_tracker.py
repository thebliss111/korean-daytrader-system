"""
Performance Tracker for Day Trading System
Real-time performance monitoring and analysis
"""

from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from collections import deque
import asyncio
import logging
import numpy as np
import json

from ..config.daytrading_settings import daytrading_settings

@dataclass
class PerformanceSnapshot:
    """Point-in-time performance snapshot"""
    timestamp: datetime
    total_pnl_pct: float
    unrealized_pnl_pct: float
    realized_pnl_pct: float
    active_positions: int
    total_exposure_pct: float
    drawdown_pct: float
    
    # Session-specific
    session_trades: int
    session_pnl_pct: float
    session_win_rate: float

@dataclass
class DailyPerformanceMetrics:
    """Daily performance metrics"""
    date: str
    
    # Trading metrics
    total_trades: int = 0
    winning_trades: int = 0
    losing_trades: int = 0
    win_rate_pct: float = 0.0
    
    # P&L metrics
    gross_profit_pct: float = 0.0
    gross_loss_pct: float = 0.0
    net_pnl_pct: float = 0.0
    profit_factor: float = 0.0
    
    # Risk metrics
    max_drawdown_pct: float = 0.0
    max_exposure_pct: float = 0.0
    avg_holding_minutes: float = 0.0
    
    # Efficiency metrics
    sharpe_ratio: float = 0.0
    sortino_ratio: float = 0.0
    calmar_ratio: float = 0.0
    
    # Session breakdown
    opening_session_pnl: float = 0.0
    midday_session_pnl: float = 0.0
    closing_session_pnl: float = 0.0

class PerformanceTracker:
    """
    Real-time performance tracking and analysis for day trading
    Provides comprehensive metrics and alerts
    """
    
    def __init__(self):
        self.settings = daytrading_settings
        self.logger = logging.getLogger("daytrading.performance")
        
        # Performance history
        self.performance_snapshots: deque = deque(maxlen=1000)  # Intraday snapshots
        self.daily_metrics: Dict[str, DailyPerformanceMetrics] = {}
        
        # Real-time tracking
        self.current_session_start = datetime.now()
        self.session_high_pnl = 0.0
        self.session_low_pnl = 0.0
        
        # Performance alerts
        self.performance_alerts: deque = deque(maxlen=50)
        
        # Benchmarking
        self.target_metrics = {
            "daily_return_target": self.settings.DAILY_TARGETS["optimal_profit_target"],
            "win_rate_target": self.settings.DAILY_TARGETS["win_rate_target"],
            "profit_factor_target": self.settings.DAILY_TARGETS["profit_factor_target"],
            "max_drawdown_limit": 3.0,  # 3% max drawdown
            "sharpe_ratio_target": 2.0
        }
        
        # Performance tracking state
        self.last_snapshot_time = datetime.now()
        self.snapshot_interval_seconds = 60  # 1-minute snapshots
        
    async def initialize(self) -> bool:
        """Initialize performance tracker"""
        try:
            self.logger.info("Initializing Performance Tracker...")
            
            # Load historical daily metrics if available
            await self._load_historical_metrics()
            
            # Start performance monitoring
            asyncio.create_task(self._performance_monitoring_loop())
            
            self.logger.info("Performance Tracker initialized successfully")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to initialize performance tracker: {str(e)}", exc_info=True)
            return False
    
    async def update_metrics(self, session_stats: Dict[str, Any], positions: Dict[str, Any]):
        """Update performance metrics with current data"""
        try:
            now = datetime.now()
            
            # Calculate current P&L
            total_pnl_pct = session_stats.get("total_pnl_pct", 0.0)
            unrealized_pnl_pct = sum(
                pos.get("unrealized_pnl_pct", 0) for pos in positions.values()
            )
            realized_pnl_pct = total_pnl_pct - unrealized_pnl_pct
            
            # Calculate exposure
            total_exposure_pct = sum(
                pos.get("position_size_pct", 0) for pos in positions.values()
            )
            
            # Calculate drawdown
            if self.performance_snapshots:
                peak_pnl = max(snapshot.total_pnl_pct for snapshot in self.performance_snapshots)
                drawdown_pct = max(0, peak_pnl - total_pnl_pct)
            else:
                drawdown_pct = max(0, -total_pnl_pct)
            
            # Update session highs/lows
            self.session_high_pnl = max(self.session_high_pnl, total_pnl_pct)
            self.session_low_pnl = min(self.session_low_pnl, total_pnl_pct)
            
            # Create performance snapshot
            snapshot = PerformanceSnapshot(
                timestamp=now,
                total_pnl_pct=total_pnl_pct,
                unrealized_pnl_pct=unrealized_pnl_pct,
                realized_pnl_pct=realized_pnl_pct,
                active_positions=len(positions),
                total_exposure_pct=total_exposure_pct,
                drawdown_pct=drawdown_pct,
                session_trades=session_stats.get("trades_executed", 0),
                session_pnl_pct=total_pnl_pct,
                session_win_rate=session_stats.get("win_rate", 0.0)
            )
            
            # Add to history
            self.performance_snapshots.append(snapshot)
            
            # Check for performance alerts
            await self._check_performance_alerts(snapshot)
            
            # Update daily metrics
            await self._update_daily_metrics(session_stats, snapshot)
            
        except Exception as e:
            self.logger.error(f"Error updating performance metrics: {str(e)}")
    
    async def _update_daily_metrics(self, session_stats: Dict[str, Any], snapshot: PerformanceSnapshot):
        """Update daily performance metrics"""
        try:
            today = datetime.now().strftime("%Y-%m-%d")
            
            if today not in self.daily_metrics:
                self.daily_metrics[today] = DailyPerformanceMetrics(date=today)
            
            daily = self.daily_metrics[today]
            
            # Update basic metrics
            daily.total_trades = session_stats.get("trades_executed", 0)
            daily.net_pnl_pct = snapshot.total_pnl_pct
            daily.max_drawdown_pct = max(daily.max_drawdown_pct, snapshot.drawdown_pct)
            daily.max_exposure_pct = max(daily.max_exposure_pct, snapshot.total_exposure_pct)
            
            # Calculate win rate and profit factor if we have trade data
            if daily.total_trades > 0:
                daily.win_rate_pct = session_stats.get("win_rate", 0.0) * 100
                daily.winning_trades = int(daily.total_trades * daily.win_rate_pct / 100)
                daily.losing_trades = daily.total_trades - daily.winning_trades
                
                # Estimate profit factor (simplified)
                if daily.net_pnl_pct > 0 and daily.losing_trades > 0:
                    avg_win = daily.net_pnl_pct / max(daily.winning_trades, 1) * 1.5  # Estimate
                    avg_loss = abs(daily.net_pnl_pct) / max(daily.losing_trades, 1) * 0.5  # Estimate
                    daily.profit_factor = avg_win / max(avg_loss, 0.01)
                else:
                    daily.profit_factor = 0.0
            
            # Calculate Sharpe ratio (simplified intraday version)
            if len(self.performance_snapshots) >= 10:
                returns = [
                    s.total_pnl_pct - prev_s.total_pnl_pct 
                    for s, prev_s in zip(
                        list(self.performance_snapshots)[-10:],
                        list(self.performance_snapshots)[-11:-1]
                    )
                ]
                
                if returns and np.std(returns) > 0:
                    daily.sharpe_ratio = np.mean(returns) / np.std(returns) * np.sqrt(252)  # Annualized
                else:
                    daily.sharpe_ratio = 0.0
            
        except Exception as e:
            self.logger.error(f"Error updating daily metrics: {str(e)}")
    
    async def _check_performance_alerts(self, snapshot: PerformanceSnapshot):
        """Check for performance-based alerts"""
        try:
            alerts = []
            
            # Drawdown alert
            if snapshot.drawdown_pct >= 2.0:  # 2% drawdown warning
                alerts.append({
                    "type": "drawdown_warning",
                    "message": f"High drawdown: {snapshot.drawdown_pct:.2f}%",
                    "severity": "high" if snapshot.drawdown_pct >= 2.5 else "medium",
                    "value": snapshot.drawdown_pct,
                    "threshold": 2.0
                })
            
            # Loss alert
            if snapshot.total_pnl_pct <= -1.5:  # -1.5% loss warning
                alerts.append({
                    "type": "loss_warning",
                    "message": f"Significant loss: {snapshot.total_pnl_pct:.2f}%",
                    "severity": "high",
                    "value": snapshot.total_pnl_pct,
                    "threshold": -1.5
                })
            
            # Exposure alert
            if snapshot.total_exposure_pct >= 18.0:  # 18% exposure warning (limit is 20%)
                alerts.append({
                    "type": "exposure_warning",
                    "message": f"High exposure: {snapshot.total_exposure_pct:.1f}%",
                    "severity": "medium",
                    "value": snapshot.total_exposure_pct,
                    "threshold": 18.0
                })
            
            # Performance milestone alerts
            if snapshot.total_pnl_pct >= 1.0:  # 1% profit milestone
                alerts.append({
                    "type": "profit_milestone",
                    "message": f"Profit milestone reached: {snapshot.total_pnl_pct:.2f}%",
                    "severity": "info",
                    "value": snapshot.total_pnl_pct,
                    "threshold": 1.0
                })
            
            # Add alerts to history
            for alert in alerts:
                alert["timestamp"] = snapshot.timestamp
                self.performance_alerts.append(alert)
                
                # Log significant alerts
                if alert["severity"] in ["high", "medium"]:
                    self.logger.warning(f"Performance Alert: {alert['message']}")
                else:
                    self.logger.info(f"Performance Update: {alert['message']}")
            
        except Exception as e:
            self.logger.error(f"Error checking performance alerts: {str(e)}")
    
    async def _performance_monitoring_loop(self):
        """Continuous performance monitoring loop"""
        while True:
            try:
                # Check if it's time for a snapshot
                now = datetime.now()
                if (now - self.last_snapshot_time).total_seconds() >= self.snapshot_interval_seconds:
                    await self._log_performance_summary()
                    self.last_snapshot_time = now
                
                await asyncio.sleep(30)  # Check every 30 seconds
                
            except Exception as e:
                self.logger.error(f"Error in performance monitoring loop: {str(e)}")
                await asyncio.sleep(30)
    
    async def _log_performance_summary(self):
        """Log periodic performance summary"""
        try:
            if not self.performance_snapshots:
                return
            
            latest = self.performance_snapshots[-1]
            
            # Calculate session performance
            session_duration = (datetime.now() - self.current_session_start).total_seconds() / 3600
            
            self.logger.info(
                f"📊 Performance Update: "
                f"P&L: {latest.total_pnl_pct:.2f}% "
                f"(Realized: {latest.realized_pnl_pct:.2f}%, "
                f"Unrealized: {latest.unrealized_pnl_pct:.2f}%), "
                f"Positions: {latest.active_positions}, "
                f"Exposure: {latest.total_exposure_pct:.1f}%, "
                f"Drawdown: {latest.drawdown_pct:.2f}%, "
                f"Session: {session_duration:.1f}h"
            )
            
        except Exception as e:
            self.logger.error(f"Error logging performance summary: {str(e)}")
    
    async def _load_historical_metrics(self):
        """Load historical daily metrics from file"""
        try:
            # In production, this would load from database or file
            # For now, just initialize empty
            self.logger.debug("Historical metrics loading skipped (not implemented)")
            
        except Exception as e:
            self.logger.warning(f"Could not load historical metrics: {str(e)}")
    
    def get_current_performance(self) -> Dict[str, Any]:
        """Get current performance snapshot"""
        try:
            if not self.performance_snapshots:
                return {"status": "no_data"}
            
            latest = self.performance_snapshots[-1]
            session_duration = (datetime.now() - self.current_session_start).total_seconds() / 3600
            
            return {
                "timestamp": latest.timestamp.isoformat(),
                "session_duration_hours": session_duration,
                "pnl": {
                    "total_pct": latest.total_pnl_pct,
                    "realized_pct": latest.realized_pnl_pct,
                    "unrealized_pct": latest.unrealized_pnl_pct,
                    "session_high_pct": self.session_high_pnl,
                    "session_low_pct": self.session_low_pnl
                },
                "positions": {
                    "active_count": latest.active_positions,
                    "total_exposure_pct": latest.total_exposure_pct
                },
                "risk": {
                    "current_drawdown_pct": latest.drawdown_pct,
                    "max_drawdown_today_pct": max(s.drawdown_pct for s in self.performance_snapshots)
                },
                "trading": {
                    "session_trades": latest.session_trades,
                    "session_win_rate_pct": latest.session_win_rate * 100
                },
                "alerts": {
                    "active_count": len([a for a in self.performance_alerts if 
                                       (datetime.now() - a["timestamp"]).total_seconds() < 3600]),
                    "recent": list(self.performance_alerts)[-3:] if self.performance_alerts else []
                }
            }
            
        except Exception as e:
            self.logger.error(f"Error getting current performance: {str(e)}")
            return {"status": "error", "message": str(e)}
    
    def get_daily_summary(self, date: Optional[str] = None) -> Dict[str, Any]:
        """Get daily performance summary"""
        try:
            if date is None:
                date = datetime.now().strftime("%Y-%m-%d")
            
            if date not in self.daily_metrics:
                return {"status": "no_data", "date": date}
            
            daily = self.daily_metrics[date]
            
            # Performance vs targets
            target_comparison = {
                "daily_return": {
                    "actual": daily.net_pnl_pct,
                    "target": self.target_metrics["daily_return_target"],
                    "status": "above" if daily.net_pnl_pct >= self.target_metrics["daily_return_target"] else "below"
                },
                "win_rate": {
                    "actual": daily.win_rate_pct,
                    "target": self.target_metrics["win_rate_target"] * 100,
                    "status": "above" if daily.win_rate_pct >= self.target_metrics["win_rate_target"] * 100 else "below"
                },
                "profit_factor": {
                    "actual": daily.profit_factor,
                    "target": self.target_metrics["profit_factor_target"],
                    "status": "above" if daily.profit_factor >= self.target_metrics["profit_factor_target"] else "below"
                },
                "max_drawdown": {
                    "actual": daily.max_drawdown_pct,
                    "limit": self.target_metrics["max_drawdown_limit"],
                    "status": "within" if daily.max_drawdown_pct <= self.target_metrics["max_drawdown_limit"] else "exceeded"
                }
            }
            
            return {
                "date": date,
                "metrics": {
                    "trading": {
                        "total_trades": daily.total_trades,
                        "winning_trades": daily.winning_trades,
                        "losing_trades": daily.losing_trades,
                        "win_rate_pct": daily.win_rate_pct
                    },
                    "pnl": {
                        "net_pnl_pct": daily.net_pnl_pct,
                        "gross_profit_pct": daily.gross_profit_pct,
                        "gross_loss_pct": daily.gross_loss_pct,
                        "profit_factor": daily.profit_factor
                    },
                    "risk": {
                        "max_drawdown_pct": daily.max_drawdown_pct,
                        "max_exposure_pct": daily.max_exposure_pct,
                        "avg_holding_minutes": daily.avg_holding_minutes
                    },
                    "efficiency": {
                        "sharpe_ratio": daily.sharpe_ratio,
                        "sortino_ratio": daily.sortino_ratio,
                        "calmar_ratio": daily.calmar_ratio
                    },
                    "sessions": {
                        "opening_pnl_pct": daily.opening_session_pnl,
                        "midday_pnl_pct": daily.midday_session_pnl,
                        "closing_pnl_pct": daily.closing_session_pnl
                    }
                },
                "target_comparison": target_comparison,
                "overall_grade": self._calculate_daily_grade(daily, target_comparison)
            }
            
        except Exception as e:
            self.logger.error(f"Error getting daily summary: {str(e)}")
            return {"status": "error", "message": str(e)}
    
    def _calculate_daily_grade(self, daily: DailyPerformanceMetrics, targets: Dict[str, Any]) -> str:
        """Calculate overall daily performance grade"""
        try:
            score = 0
            max_score = 4
            
            # Return target (25 points)
            if targets["daily_return"]["status"] == "above":
                score += 1
            
            # Win rate target (25 points)
            if targets["win_rate"]["status"] == "above":
                score += 1
            
            # Profit factor target (25 points)
            if targets["profit_factor"]["status"] == "above":
                score += 1
            
            # Drawdown limit (25 points)
            if targets["max_drawdown"]["status"] == "within":
                score += 1
            
            # Convert to grade
            percentage = (score / max_score) * 100
            
            if percentage >= 90:
                return "A+"
            elif percentage >= 80:
                return "A"
            elif percentage >= 70:
                return "B+"
            elif percentage >= 60:
                return "B"
            elif percentage >= 50:
                return "C"
            else:
                return "D"
                
        except Exception as e:
            self.logger.error(f"Error calculating daily grade: {str(e)}")
            return "N/A"
    
    def reset_session(self):
        """Reset session-specific metrics"""
        self.current_session_start = datetime.now()
        self.session_high_pnl = 0.0
        self.session_low_pnl = 0.0
        self.performance_alerts.clear()
        
        self.logger.info("Performance tracker session reset")