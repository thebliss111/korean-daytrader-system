#!/usr/bin/env python3
"""
PERFORMANCE MONITORING SYSTEM
Real-time monitoring and alerting for Korean day trading system
"""

import asyncio
import logging
import json
import os
from datetime import datetime, date, timedelta
from typing import Dict, List, Any, Optional
import pandas as pd
import numpy as np
from dataclasses import dataclass, asdict

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@dataclass
class PerformanceMetrics:
    """Performance metrics data structure"""
    timestamp: datetime
    total_trades: int
    win_rate: float
    daily_pnl: float
    total_pnl: float
    max_drawdown: float
    profit_factor: float
    sharpe_ratio: float
    
    # Session breakdown
    opening_trades: int
    midday_trades: int
    closing_trades: int
    
    # Risk metrics
    current_positions: int
    daily_risk_used: float
    largest_loss: float
    largest_win: float
    
    # Quality metrics
    premium_signals: int
    high_signals: int
    standard_signals: int
    acceptable_signals: int

class PerformanceMonitor:
    """Real-time performance monitoring system"""
    
    def __init__(self, config_path: str = "monitoring_config.json"):
        self.config = self._load_config(config_path)
        
        # Performance data storage
        self.daily_metrics = []
        self.trade_history = []
        self.alert_thresholds = self.config.get("alert_thresholds", {})
        
        # Alert tracking
        self.alerts_sent = set()
        self.last_alert_time = {}
        
    def _load_config(self, config_path: str) -> Dict[str, Any]:
        """Load monitoring configuration"""
        default_config = {
            "alert_thresholds": {
                "max_daily_loss": -0.03,      # -3%
                "min_win_rate": 0.50,         # 50%
                "max_drawdown": 0.02,         # 2%
                "max_positions": 5,           # Max concurrent positions
                "profit_factor_min": 1.2      # Minimum profit factor
            },
            "monitoring_intervals": {
                "real_time": 60,              # 1 minute
                "summary": 300,               # 5 minutes
                "daily_report": 86400         # 24 hours
            },
            "performance_targets": {
                "annual_return": 0.12,        # 12%
                "win_rate": 0.55,             # 55%
                "monthly_trades": 80,         # 80 trades/month
                "profit_factor": 1.5          # 1.5
            }
        }
        
        try:
            if os.path.exists(config_path):
                with open(config_path, 'r') as f:
                    user_config = json.load(f)
                default_config.update(user_config)
        except Exception as e:
            logger.warning(f"Could not load config from {config_path}: {e}")
        
        return default_config
    
    async def start_monitoring(self):
        """Start performance monitoring system"""
        logger.info("📊 STARTING PERFORMANCE MONITORING SYSTEM")
        logger.info("=" * 60)
        
        # Create monitoring tasks
        tasks = [
            asyncio.create_task(self._real_time_monitoring()),
            asyncio.create_task(self._summary_monitoring()),
            asyncio.create_task(self._daily_reporting())
        ]
        
        try:
            await asyncio.gather(*tasks)
        except KeyboardInterrupt:
            logger.info("🛑 Performance monitoring stopped")
        except Exception as e:
            logger.error(f"❌ Monitoring error: {e}")
    
    async def _real_time_monitoring(self):
        """Real-time performance monitoring (1-minute intervals)"""
        interval = self.config["monitoring_intervals"]["real_time"]
        
        while True:
            try:
                # Calculate current metrics
                metrics = self._calculate_current_metrics()
                
                if metrics:
                    # Check alert conditions
                    await self._check_alerts(metrics)
                    
                    # Log current status
                    self._log_real_time_status(metrics)
                
                await asyncio.sleep(interval)
                
            except Exception as e:
                logger.error(f"❌ Real-time monitoring error: {e}")
                await asyncio.sleep(5)
    
    async def _summary_monitoring(self):
        """Summary monitoring (5-minute intervals)"""
        interval = self.config["monitoring_intervals"]["summary"]
        
        while True:
            try:
                # Generate summary metrics
                metrics = self._calculate_current_metrics()
                
                if metrics:
                    # Save metrics to history
                    self.daily_metrics.append(metrics)
                    
                    # Generate summary report
                    self._generate_summary_report(metrics)
                
                await asyncio.sleep(interval)
                
            except Exception as e:
                logger.error(f"❌ Summary monitoring error: {e}")
                await asyncio.sleep(5)
    
    async def _daily_reporting(self):
        """Daily performance reporting"""
        interval = self.config["monitoring_intervals"]["daily_report"]
        
        while True:
            try:
                # Generate daily report
                await self._generate_daily_report()
                
                # Reset daily metrics
                self._reset_daily_metrics()
                
                await asyncio.sleep(interval)
                
            except Exception as e:
                logger.error(f"❌ Daily reporting error: {e}")
                await asyncio.sleep(3600)  # Retry in 1 hour
    
    def _calculate_current_metrics(self) -> Optional[PerformanceMetrics]:
        """Calculate current performance metrics"""
        if not self.trade_history:
            return None
        
        try:
            # Basic calculations
            total_trades = len(self.trade_history)
            winners = [t for t in self.trade_history if t.get("pnl", 0) > 0]
            win_rate = len(winners) / total_trades if total_trades > 0 else 0
            
            # PnL calculations
            total_pnl = sum(t.get("pnl", 0) for t in self.trade_history)
            daily_trades = [t for t in self.trade_history 
                          if self._is_today(t.get("timestamp", datetime.now()))]
            daily_pnl = sum(t.get("pnl", 0) for t in daily_trades)
            
            # Risk calculations
            gross_profit = sum(t.get("pnl", 0) for t in self.trade_history if t.get("pnl", 0) > 0)
            gross_loss = abs(sum(t.get("pnl", 0) for t in self.trade_history if t.get("pnl", 0) < 0))
            profit_factor = gross_profit / gross_loss if gross_loss > 0 else float('inf')
            
            # Drawdown calculation (simplified)
            max_drawdown = self._calculate_max_drawdown()
            
            # Sharpe ratio (simplified daily calculation)
            sharpe_ratio = self._calculate_sharpe_ratio()
            
            # Session breakdown
            session_counts = self._calculate_session_breakdown()
            
            # Quality breakdown
            quality_counts = self._calculate_quality_breakdown()
            
            # Risk metrics
            current_positions = len([t for t in self.trade_history 
                                   if t.get("status") == "open"])
            daily_risk_used = sum(t.get("position_size", 0) for t in daily_trades)
            
            losses = [t.get("pnl", 0) for t in self.trade_history if t.get("pnl", 0) < 0]
            wins = [t.get("pnl", 0) for t in self.trade_history if t.get("pnl", 0) > 0]
            
            largest_loss = min(losses) if losses else 0
            largest_win = max(wins) if wins else 0
            
            return PerformanceMetrics(
                timestamp=datetime.now(),
                total_trades=total_trades,
                win_rate=win_rate,
                daily_pnl=daily_pnl,
                total_pnl=total_pnl,
                max_drawdown=max_drawdown,
                profit_factor=profit_factor,
                sharpe_ratio=sharpe_ratio,
                opening_trades=session_counts.get("opening", 0),
                midday_trades=session_counts.get("midday", 0),
                closing_trades=session_counts.get("closing", 0),
                current_positions=current_positions,
                daily_risk_used=daily_risk_used,
                largest_loss=largest_loss,
                largest_win=largest_win,
                premium_signals=quality_counts.get("premium", 0),
                high_signals=quality_counts.get("high", 0),
                standard_signals=quality_counts.get("standard", 0),
                acceptable_signals=quality_counts.get("acceptable", 0)
            )
            
        except Exception as e:
            logger.error(f"❌ Error calculating metrics: {e}")
            return None
    
    def _is_today(self, timestamp: datetime) -> bool:
        """Check if timestamp is today"""
        return timestamp.date() == datetime.now().date()
    
    def _calculate_max_drawdown(self) -> float:
        """Calculate maximum drawdown"""
        if not self.trade_history:
            return 0.0
        
        cumulative_pnl = 0
        peak = 0
        max_drawdown = 0
        
        for trade in sorted(self.trade_history, key=lambda x: x.get("timestamp", datetime.min)):
            cumulative_pnl += trade.get("pnl", 0)
            peak = max(peak, cumulative_pnl)
            drawdown = (peak - cumulative_pnl) / abs(peak) if peak != 0 else 0
            max_drawdown = max(max_drawdown, drawdown)
        
        return max_drawdown
    
    def _calculate_sharpe_ratio(self) -> float:
        """Calculate Sharpe ratio (simplified)"""
        if not self.daily_metrics:
            return 0.0
        
        daily_returns = [m.daily_pnl for m in self.daily_metrics[-30:]]  # Last 30 days
        
        if len(daily_returns) < 2:
            return 0.0
        
        mean_return = np.mean(daily_returns)
        std_return = np.std(daily_returns)
        
        return mean_return / std_return if std_return != 0 else 0.0
    
    def _calculate_session_breakdown(self) -> Dict[str, int]:
        """Calculate session trade breakdown"""
        breakdown = {"opening": 0, "midday": 0, "closing": 0}
        
        for trade in self.trade_history:
            session = trade.get("session", "unknown")
            if session in breakdown:
                breakdown[session] += 1
        
        return breakdown
    
    def _calculate_quality_breakdown(self) -> Dict[str, int]:
        """Calculate quality tier breakdown"""
        breakdown = {"premium": 0, "high": 0, "standard": 0, "acceptable": 0}
        
        for trade in self.trade_history:
            quality = trade.get("quality_tier", "unknown")
            if quality in breakdown:
                breakdown[quality] += 1
        
        return breakdown
    
    async def _check_alerts(self, metrics: PerformanceMetrics):
        """Check and send performance alerts"""
        thresholds = self.alert_thresholds
        
        # Daily loss alert
        daily_loss_pct = metrics.daily_pnl / 10_000_000  # Assuming 10M initial capital
        if daily_loss_pct <= thresholds.get("max_daily_loss", -0.03):
            await self._send_alert("DAILY_LOSS", 
                f"🚨 Daily loss limit reached: {daily_loss_pct:.1%}")
        
        # Win rate alert
        if metrics.win_rate < thresholds.get("min_win_rate", 0.50):
            await self._send_alert("WIN_RATE", 
                f"⚠️ Win rate below threshold: {metrics.win_rate:.1%}")
        
        # Drawdown alert
        if metrics.max_drawdown > thresholds.get("max_drawdown", 0.02):
            await self._send_alert("DRAWDOWN", 
                f"🚨 Maximum drawdown exceeded: {metrics.max_drawdown:.1%}")
        
        # Position count alert
        if metrics.current_positions > thresholds.get("max_positions", 5):
            await self._send_alert("POSITIONS", 
                f"⚠️ Too many open positions: {metrics.current_positions}")
        
        # Profit factor alert
        if metrics.profit_factor < thresholds.get("profit_factor_min", 1.2):
            await self._send_alert("PROFIT_FACTOR", 
                f"⚠️ Profit factor below threshold: {metrics.profit_factor:.2f}")
    
    async def _send_alert(self, alert_type: str, message: str):
        """Send performance alert"""
        alert_key = f"{alert_type}_{datetime.now().date()}"
        
        # Prevent duplicate alerts for the same day
        if alert_key in self.alerts_sent:
            return
        
        # Rate limiting (max 1 alert per type per hour)
        last_alert = self.last_alert_time.get(alert_type, datetime.min)
        if (datetime.now() - last_alert).total_seconds() < 3600:
            return
        
        # Log alert
        logger.warning(f"ALERT: {message}")
        
        # Mark alert as sent
        self.alerts_sent.add(alert_key)
        self.last_alert_time[alert_type] = datetime.now()
        
        # Here you could add email, SMS, or webhook notifications
    
    def _log_real_time_status(self, metrics: PerformanceMetrics):
        """Log real-time status"""
        logger.info(f"📈 Trades: {metrics.total_trades} | "
                   f"Win Rate: {metrics.win_rate:.1%} | "
                   f"Daily P&L: {metrics.daily_pnl:,.0f} KRW | "
                   f"Drawdown: {metrics.max_drawdown:.2%}")
    
    def _generate_summary_report(self, metrics: PerformanceMetrics):
        """Generate summary report"""
        logger.info("=" * 50)
        logger.info("📊 PERFORMANCE SUMMARY")
        logger.info("=" * 50)
        logger.info(f"🎯 Total Trades: {metrics.total_trades}")
        logger.info(f"🏆 Win Rate: {metrics.win_rate:.1%}")
        logger.info(f"💰 Daily P&L: {metrics.daily_pnl:,.0f} KRW")
        logger.info(f"📈 Total P&L: {metrics.total_pnl:,.0f} KRW")
        logger.info(f"📉 Max Drawdown: {metrics.max_drawdown:.2%}")
        logger.info(f"⚖️ Profit Factor: {metrics.profit_factor:.2f}")
        
        logger.info("\n📅 Session Breakdown:")
        logger.info(f"  Opening: {metrics.opening_trades}")
        logger.info(f"  Midday: {metrics.midday_trades}")
        logger.info(f"  Closing: {metrics.closing_trades}")
        
        logger.info("\n🎯 Quality Distribution:")
        logger.info(f"  Premium: {metrics.premium_signals}")
        logger.info(f"  High: {metrics.high_signals}")
        logger.info(f"  Standard: {metrics.standard_signals}")
        logger.info(f"  Acceptable: {metrics.acceptable_signals}")
    
    async def _generate_daily_report(self):
        """Generate comprehensive daily report"""
        if not self.daily_metrics:
            return
        
        logger.info("=" * 60)
        logger.info("📊 DAILY PERFORMANCE REPORT")
        logger.info(f"📅 Date: {datetime.now().date()}")
        logger.info("=" * 60)
        
        # Calculate daily statistics
        latest_metrics = self.daily_metrics[-1] if self.daily_metrics else None
        
        if latest_metrics:
            targets = self.config["performance_targets"]
            
            logger.info("🎯 PERFORMANCE VS TARGETS:")
            logger.info(f"  Win Rate: {latest_metrics.win_rate:.1%} "
                       f"(Target: {targets['win_rate']:.1%})")
            logger.info(f"  Profit Factor: {latest_metrics.profit_factor:.2f} "
                       f"(Target: {targets['profit_factor']:.1f})")
            logger.info(f"  Max Drawdown: {latest_metrics.max_drawdown:.2%} "
                       f"(Limit: 2.0%)")
        
        # Save daily report to file
        await self._save_daily_report(latest_metrics)
    
    async def _save_daily_report(self, metrics: Optional[PerformanceMetrics]):
        """Save daily report to file"""
        if not metrics:
            return
        
        try:
            report_data = {
                "date": datetime.now().date().isoformat(),
                "metrics": asdict(metrics),
                "targets": self.config["performance_targets"],
                "alerts_sent": list(self.alerts_sent)
            }
            
            filename = f"daily_report_{datetime.now().strftime('%Y%m%d')}.json"
            
            with open(filename, 'w') as f:
                json.dump(report_data, f, indent=2, default=str)
            
            logger.info(f"💾 Daily report saved: {filename}")
            
        except Exception as e:
            logger.error(f"❌ Error saving daily report: {e}")
    
    def _reset_daily_metrics(self):
        """Reset daily metrics for new trading day"""
        # Keep last 7 days of metrics
        if len(self.daily_metrics) > 7:
            self.daily_metrics = self.daily_metrics[-7:]
        
        # Clear daily alerts
        today = datetime.now().date()
        self.alerts_sent = {k for k in self.alerts_sent if not k.endswith(str(today))}
    
    def add_trade(self, trade_data: Dict[str, Any]):
        """Add trade to monitoring system"""
        self.trade_history.append(trade_data)
        
        # Keep last 1000 trades in memory
        if len(self.trade_history) > 1000:
            self.trade_history = self.trade_history[-1000:]
    
    def update_config(self, new_config: Dict[str, Any]):
        """Update monitoring configuration"""
        self.config.update(new_config)

async def main():
    """Demo performance monitoring"""
    monitor = PerformanceMonitor()
    
    # Add sample trade data
    sample_trades = [
        {"timestamp": datetime.now(), "pnl": 50000, "session": "opening", 
         "quality_tier": "high", "position_size": 0.02, "status": "closed"},
        {"timestamp": datetime.now(), "pnl": -25000, "session": "midday", 
         "quality_tier": "standard", "position_size": 0.015, "status": "closed"},
        {"timestamp": datetime.now(), "pnl": 75000, "session": "closing", 
         "quality_tier": "premium", "position_size": 0.025, "status": "closed"}
    ]
    
    for trade in sample_trades:
        monitor.add_trade(trade)
    
    logger.info("📊 Starting performance monitoring demo...")
    logger.info("Press Ctrl+C to stop")
    
    await monitor.start_monitoring()

if __name__ == "__main__":
    asyncio.run(main())