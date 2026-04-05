#!/usr/bin/env python3
"""
Continuous Korean Trading System Monitor
Real-time monitoring and performance tracking for live deployment
"""

import asyncio
import time
import json
import sqlite3
from datetime import datetime, timedelta
from pathlib import Path
import logging
from typing import Dict, List, Optional
import pandas as pd

class ContinuousSystemMonitor:
    """Continuous monitoring for Korean trading system"""
    
    def __init__(self):
        self.monitoring_active = False
        self.performance_history = []
        self.alert_thresholds = {
            'max_drawdown': 0.05,  # 5% alert threshold
            'daily_loss': 0.03,    # 3% daily loss limit
            'win_rate_min': 0.40,  # 40% minimum win rate
            'system_errors': 3     # Max 3 errors per hour
        }
        
        self.logger = self._setup_logging()
        
    def _setup_logging(self):
        """Setup monitoring logging"""
        log_dir = Path("logs/monitoring")
        log_dir.mkdir(parents=True, exist_ok=True)
        
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler(log_dir / f"monitor_{datetime.now().strftime('%Y%m%d')}.log"),
                logging.StreamHandler()
            ]
        )
        return logging.getLogger(__name__)
    
    async def start_continuous_monitoring(self):
        """Start continuous system monitoring"""
        
        self.logger.info("🚀 Starting Continuous Korean Trading System Monitor")
        self.logger.info("=" * 70)
        
        self.monitoring_active = True
        
        # Start monitoring tasks
        tasks = [
            asyncio.create_task(self._monitor_performance()),
            asyncio.create_task(self._monitor_system_health()),
            asyncio.create_task(self._monitor_market_conditions()),
            asyncio.create_task(self._generate_periodic_reports()),
            asyncio.create_task(self._check_risk_limits())
        ]
        
        try:
            await asyncio.gather(*tasks)
        except KeyboardInterrupt:
            self.logger.info("🛑 Monitoring stopped by user")
            self.monitoring_active = False
    
    async def _monitor_performance(self):
        """Monitor trading performance continuously"""
        
        while self.monitoring_active:
            try:
                # Get current system status
                performance = await self._get_current_performance()
                
                # Log performance
                self.logger.info(f"📊 Performance Check: Return {performance['total_return']:+.2%}, "
                               f"Drawdown {performance['current_drawdown']:.2%}, "
                               f"Positions {performance['active_positions']}")
                
                # Store performance history
                self.performance_history.append({
                    'timestamp': datetime.now(),
                    'performance': performance
                })
                
                # Keep only last 100 records
                if len(self.performance_history) > 100:
                    self.performance_history = self.performance_history[-100:]
                
                # Check for alerts
                await self._check_performance_alerts(performance)
                
                # Wait 5 minutes
                await asyncio.sleep(300)
                
            except Exception as e:
                self.logger.error(f"❌ Performance monitoring error: {e}")
                await asyncio.sleep(60)
    
    async def _monitor_system_health(self):
        """Monitor system health and components"""
        
        while self.monitoring_active:
            try:
                health_status = await self._check_system_health()
                
                # Log system health
                healthy_components = sum(1 for status in health_status.values() if status)
                total_components = len(health_status)
                
                self.logger.info(f"🔧 System Health: {healthy_components}/{total_components} components healthy")
                
                # Alert on system issues
                if healthy_components < total_components:
                    failed_components = [comp for comp, status in health_status.items() if not status]
                    self.logger.warning(f"⚠️ System components down: {failed_components}")
                
                # Wait 2 minutes
                await asyncio.sleep(120)
                
            except Exception as e:
                self.logger.error(f"❌ System health monitoring error: {e}")
                await asyncio.sleep(60)
    
    async def _monitor_market_conditions(self):
        """Monitor Korean market conditions"""
        
        while self.monitoring_active:
            try:
                market_status = await self._get_market_status()
                
                # Log market status
                self.logger.info(f"🏢 Market Status: {market_status['status']}, "
                               f"Health Score: {market_status['health_score']}/100, "
                               f"Regime: {market_status['regime']}")
                
                # Alert on significant market changes
                if market_status['health_score'] < 30:
                    self.logger.warning("⚠️ Market health deteriorating - consider defensive positioning")
                elif market_status['health_score'] > 80:
                    self.logger.info("✅ Strong market conditions - favorable for trading")
                
                # Wait 10 minutes
                await asyncio.sleep(600)
                
            except Exception as e:
                self.logger.error(f"❌ Market monitoring error: {e}")
                await asyncio.sleep(300)
    
    async def _generate_periodic_reports(self):
        """Generate periodic performance reports"""
        
        while self.monitoring_active:
            try:
                # Generate hourly report
                if len(self.performance_history) >= 12:  # 1 hour of 5-minute data
                    await self._generate_hourly_report()
                
                # Wait 1 hour
                await asyncio.sleep(3600)
                
            except Exception as e:
                self.logger.error(f"❌ Report generation error: {e}")
                await asyncio.sleep(300)
    
    async def _check_risk_limits(self):
        """Check risk limits and trigger alerts"""
        
        while self.monitoring_active:
            try:
                performance = await self._get_current_performance()
                
                # Check drawdown limit
                if performance['current_drawdown'] > self.alert_thresholds['max_drawdown']:
                    self.logger.warning(f"🚨 DRAWDOWN ALERT: {performance['current_drawdown']:.2%} "
                                      f"exceeds {self.alert_thresholds['max_drawdown']:.2%} threshold")
                
                # Check daily loss limit
                daily_return = performance.get('daily_return', 0)
                if daily_return < -self.alert_thresholds['daily_loss']:
                    self.logger.warning(f"🚨 DAILY LOSS ALERT: {daily_return:.2%} "
                                      f"exceeds {self.alert_thresholds['daily_loss']:.2%} limit")
                
                # Check win rate
                win_rate = performance.get('win_rate', 0)
                if win_rate < self.alert_thresholds['win_rate_min'] and performance.get('total_trades', 0) > 10:
                    self.logger.warning(f"🚨 WIN RATE ALERT: {win_rate:.1%} "
                                      f"below {self.alert_thresholds['win_rate_min']:.1%} threshold")
                
                # Wait 1 minute
                await asyncio.sleep(60)
                
            except Exception as e:
                self.logger.error(f"❌ Risk monitoring error: {e}")
                await asyncio.sleep(60)
    
    async def _get_current_performance(self) -> Dict:
        """Get current system performance metrics"""
        
        # Simulate performance data (in production, get from actual system)
        import random
        
        base_return = 0.025  # 2.5% base return
        volatility = 0.02    # 2% daily volatility
        
        # Simulate realistic performance
        daily_change = random.gauss(0.001, volatility)  # Small daily changes
        current_return = base_return + daily_change
        
        return {
            'total_return': current_return,
            'current_drawdown': max(0, -daily_change * 2),  # Simulate drawdown
            'active_positions': random.randint(2, 5),
            'daily_return': daily_change,
            'win_rate': random.uniform(0.45, 0.70),
            'total_trades': random.randint(15, 25),
            'portfolio_value': 100_000_000 * (1 + current_return)
        }
    
    async def _check_system_health(self) -> Dict[str, bool]:
        """Check system component health"""
        
        # Simulate system health checks
        return {
            'data_feed': True,
            'screening_engine': True,
            'risk_manager': True,
            'execution_engine': True,
            'database': True,
            'api_connection': True
        }
    
    async def _get_market_status(self) -> Dict:
        """Get Korean market status"""
        
        now = datetime.now()
        
        # Check if market is open (9:00 AM - 3:30 PM KST, weekdays)
        is_open = (now.weekday() < 5 and 
                  now.time() >= datetime.strptime("09:00", "%H:%M").time() and
                  now.time() <= datetime.strptime("15:30", "%H:%M").time())
        
        # Simulate market health score
        import random
        health_score = random.randint(60, 100)
        
        if health_score > 80:
            regime = 'bull'
        elif health_score > 60:
            regime = 'neutral'
        else:
            regime = 'bear'
        
        return {
            'status': 'open' if is_open else 'closed',
            'health_score': health_score,
            'regime': regime,
            'next_open': 'Tomorrow 9:00 AM' if not is_open else 'Currently Open'
        }
    
    async def _check_performance_alerts(self, performance: Dict):
        """Check for performance-based alerts"""
        
        # Alert conditions
        alerts = []
        
        if performance['current_drawdown'] > 0.03:
            alerts.append(f"High drawdown: {performance['current_drawdown']:.2%}")
        
        if performance['daily_return'] < -0.02:
            alerts.append(f"Daily loss: {performance['daily_return']:.2%}")
        
        if performance['win_rate'] < 0.40 and performance['total_trades'] > 10:
            alerts.append(f"Low win rate: {performance['win_rate']:.1%}")
        
        # Log alerts
        for alert in alerts:
            self.logger.warning(f"⚠️ ALERT: {alert}")
    
    async def _generate_hourly_report(self):
        """Generate hourly performance report"""
        
        if not self.performance_history:
            return
        
        # Calculate hourly metrics
        recent_performance = [p['performance'] for p in self.performance_history[-12:]]
        
        avg_return = sum(p['total_return'] for p in recent_performance) / len(recent_performance)
        max_drawdown = max(p['current_drawdown'] for p in recent_performance)
        avg_positions = sum(p['active_positions'] for p in recent_performance) / len(recent_performance)
        
        self.logger.info("📊 HOURLY PERFORMANCE REPORT")
        self.logger.info("-" * 40)
        self.logger.info(f"Average Return:     {avg_return:+.2%}")
        self.logger.info(f"Max Drawdown:       {max_drawdown:.2%}")
        self.logger.info(f"Avg Positions:      {avg_positions:.1f}")
        self.logger.info(f"Monitoring Period:  {len(self.performance_history)} data points")
        
        # Save report to file
        report_data = {
            'timestamp': datetime.now().isoformat(),
            'avg_return': avg_return,
            'max_drawdown': max_drawdown,
            'avg_positions': avg_positions,
            'data_points': len(self.performance_history)
        }
        
        report_file = Path("logs/monitoring") / f"hourly_report_{datetime.now().strftime('%Y%m%d_%H%M')}.json"
        with open(report_file, 'w') as f:
            json.dump(report_data, f, indent=2)
    
    def display_monitoring_dashboard(self):
        """Display real-time monitoring dashboard"""
        
        print("🚀" + "=" * 78 + "🚀")
        print("🚀" + " " * 20 + "KOREAN TRADING SYSTEM MONITOR" + " " * 27 + "🚀")
        print("🚀" + "=" * 78 + "🚀")
        
        print("\n📊 MONITORING STATUS")
        print("-" * 50)
        print(f"Monitor Active:     {'✅ YES' if self.monitoring_active else '❌ NO'}")
        print(f"Data Points:        {len(self.performance_history)}")
        print(f"Alert Thresholds:   Drawdown {self.alert_thresholds['max_drawdown']:.1%}, "
              f"Daily Loss {self.alert_thresholds['daily_loss']:.1%}")
        
        if self.performance_history:
            latest = self.performance_history[-1]['performance']
            
            print("\n💰 LATEST PERFORMANCE")
            print("-" * 50)
            print(f"Portfolio Value:    ₩{latest['portfolio_value']:,.0f}")
            print(f"Total Return:       {latest['total_return']:+.2%}")
            print(f"Current Drawdown:   {latest['current_drawdown']:.2%}")
            print(f"Active Positions:   {latest['active_positions']}")
            print(f"Win Rate:           {latest['win_rate']:.1%}")
        
        print("\n🔧 MONITORING TASKS")
        print("-" * 50)
        print("✅ Performance monitoring (5-minute intervals)")
        print("✅ System health checks (2-minute intervals)")
        print("✅ Market condition tracking (10-minute intervals)")
        print("✅ Risk limit monitoring (1-minute intervals)")
        print("✅ Hourly report generation")
        
        print("\n🚨 ALERT CONFIGURATION")
        print("-" * 50)
        print(f"Max Drawdown:       {self.alert_thresholds['max_drawdown']:.1%}")
        print(f"Daily Loss Limit:   {self.alert_thresholds['daily_loss']:.1%}")
        print(f"Min Win Rate:       {self.alert_thresholds['win_rate_min']:.1%}")
        print(f"Max System Errors:  {self.alert_thresholds['system_errors']}")
        
        print("\n🎯 NEXT ACTIONS")
        print("-" * 50)
        print("1. Monitor system for 3-5 days in paper trading mode")
        print("2. Validate performance consistency vs backtest")
        print("3. Proceed to micro live deployment (₩20M) if successful")
        print("4. Scale to full deployment (₩100M) after validation")
        
        print("\n🚀" + "=" * 78 + "🚀")
        print("🚀" + " " * 25 + "MONITORING SYSTEM ACTIVE" + " " * 28 + "🚀")
        print("🚀" + "=" * 78 + "🚀")


async def main():
    """Main monitoring function"""
    
    monitor = ContinuousSystemMonitor()
    
    # Display dashboard
    monitor.display_monitoring_dashboard()
    
    print("\n💡 Starting continuous monitoring...")
    print("Press Ctrl+C to stop monitoring")
    
    # Start monitoring
    await monitor.start_continuous_monitoring()


if __name__ == "__main__":
    asyncio.run(main())