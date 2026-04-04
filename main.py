"""
Enhanced Ha Seung-hoon Day Trading System
Main orchestrator for Korean intraday trading
"""

import asyncio
import logging
import signal
import sys
from datetime import datetime, time
from typing import Dict, List, Optional, Any
import json

from src.config.daytrading_settings import daytrading_settings, get_current_session
from src.strategies.ha_seunghoon_intraday import HaSeungHoonIntraday, TradingSession
from src.core.execution_engine import HighSpeedExecutionEngine
from src.risk.intraday_risk import IntradayRiskManager
from src.core.session_manager import SessionManager
from src.monitoring.performance_tracker import PerformanceTracker

class KoreanDayTradingSystem:
    """
    Main orchestrator for Enhanced Ha Seung-hoon Day Trading System
    Coordinates all components for high-frequency Korean stock trading
    """
    
    def __init__(self):
        self.settings = daytrading_settings
        self.logger = self._setup_logging()
        
        # Core components
        self.strategy = HaSeungHoonIntraday()
        self.execution_engine = HighSpeedExecutionEngine()
        self.risk_manager = IntradayRiskManager()
        self.session_manager = SessionManager()
        self.performance_tracker = PerformanceTracker()
        
        # System state
        self.system_running = False
        self.current_session = TradingSession.CLOSED
        self.positions: Dict[str, Any] = {}
        
        # Performance metrics
        self.session_stats = {
            "session_start": None,
            "signals_generated": 0,
            "trades_executed": 0,
            "positions_opened": 0,
            "positions_closed": 0,
            "total_pnl_pct": 0.0,
            "win_rate": 0.0,
            "max_drawdown": 0.0
        }
        
        # Shutdown handling
        self.shutdown_requested = False
        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)
    
    def _setup_logging(self) -> logging.Logger:
        """Setup comprehensive logging for day trading"""
        logging.basicConfig(
            level=getattr(logging, self.settings.LOG_LEVEL),
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler(f'daytrading_{datetime.now().strftime("%Y%m%d")}.log'),
                logging.StreamHandler(sys.stdout)
            ]
        )
        
        logger = logging.getLogger("korean_daytrader")
        logger.info("=" * 80)
        logger.info("🚀 Enhanced Ha Seung-hoon Day Trading System Starting")
        logger.info("=" * 80)
        
        return logger
    
    async def initialize(self) -> bool:
        """Initialize all system components"""
        try:
            self.logger.info("Initializing Korean Day Trading System...")
            
            # Initialize components in order
            components = [
                ("Strategy Engine", self.strategy),
                ("Execution Engine", self.execution_engine),
                ("Risk Manager", self.risk_manager),
                ("Session Manager", self.session_manager),
                ("Performance Tracker", self.performance_tracker)
            ]
            
            for name, component in components:
                self.logger.info(f"Initializing {name}...")
                success = await component.initialize()
                if not success:
                    self.logger.error(f"Failed to initialize {name}")
                    return False
                self.logger.info(f"✅ {name} initialized successfully")
            
            # Validate trading hours and configuration
            self._validate_configuration()
            
            # Get current session
            self.current_session = self._get_current_trading_session()
            
            self.logger.info(
                f"🎯 System initialized successfully - Current session: {self.current_session.value}"
            )
            
            return True
            
        except Exception as e:
            self.logger.error(f"System initialization failed: {str(e)}", exc_info=True)
            return False
    
    async def run(self):
        """Main trading system loop"""
        try:
            self.system_running = True
            self.session_stats["session_start"] = datetime.now()
            
            self.logger.info("🔥 Korean Day Trading System is now LIVE")
            
            # Main trading loop
            while self.system_running and not self.shutdown_requested:
                try:
                    # Update current session
                    self.current_session = self._get_current_trading_session()
                    
                    # Process based on current session
                    if self.current_session == TradingSession.CLOSED:
                        await self._handle_market_closed()
                    elif self.current_session == TradingSession.PRE_MARKET:
                        await self._handle_pre_market()
                    elif self.current_session in [TradingSession.OPENING, TradingSession.MIDDAY, TradingSession.CLOSING]:
                        await self._handle_active_trading()
                    elif self.current_session == TradingSession.POST_MARKET:
                        await self._handle_post_market()
                    
                    # Risk monitoring (continuous)
                    await self._monitor_risk()
                    
                    # Performance tracking
                    await self._update_performance()
                    
                    # Brief pause to prevent excessive CPU usage
                    await asyncio.sleep(1)
                    
                except Exception as e:
                    self.logger.error(f"Error in main trading loop: {str(e)}", exc_info=True)
                    await asyncio.sleep(5)  # Longer pause on error
            
            # Shutdown sequence
            await self._shutdown()
            
        except Exception as e:
            self.logger.critical(f"Critical error in trading system: {str(e)}", exc_info=True)
            await self._emergency_shutdown()
    
    async def _handle_market_closed(self):
        """Handle market closed period"""
        # Close any remaining positions (shouldn't happen)
        if self.positions:
            self.logger.warning(f"Found {len(self.positions)} positions during market close - closing all")
            await self._close_all_positions("Market closed")
        
        # Sleep longer during closed hours
        await asyncio.sleep(60)  # Check every minute during closed hours
    
    async def _handle_pre_market(self):
        """Handle pre-market preparation"""
        self.logger.info("📊 Pre-market session - Preparing for trading day")
        
        # Reset daily metrics
        if self.session_stats["session_start"].date() != datetime.now().date():
            await self._reset_daily_metrics()
        
        # Prepare watchlist and market analysis
        await self.session_manager.prepare_trading_day()
        
        # Sleep until market open
        await asyncio.sleep(30)  # Check every 30 seconds during pre-market
    
    async def _handle_active_trading(self):
        """Handle active trading sessions"""
        try:
            session_name = self.current_session.value.upper()
            self.logger.debug(f"🎯 Active trading - {session_name} session")
            
            # Get trading universe for current session
            watchlist = await self.session_manager.get_session_watchlist(self.current_session)
            
            if not watchlist:
                self.logger.warning(f"No watchlist available for {session_name} session")
                await asyncio.sleep(10)
                return
            
            # Scan for signals
            signals = await self.strategy.scan_for_signals(watchlist)
            self.session_stats["signals_generated"] += len(signals)
            
            if signals:
                self.logger.info(f"📈 Found {len(signals)} signals in {session_name} session")
                
                # Process signals
                for signal in signals[:3]:  # Limit to top 3 signals for focus
                    await self._process_trading_signal(signal)
            
            # Manage existing positions
            await self._manage_existing_positions()
            
            # Check for end-of-day closure requirement
            if self.current_session == TradingSession.CLOSING:
                await self._check_eod_closure()
            
            # Active trading requires faster updates
            await asyncio.sleep(5)  # Check every 5 seconds during active trading
            
        except Exception as e:
            self.logger.error(f"Error in active trading: {str(e)}", exc_info=True)
    
    async def _handle_post_market(self):
        """Handle post-market analysis and reporting"""
        self.logger.info("📊 Post-market session - Analyzing trading day")
        
        # Ensure all positions are closed
        if self.positions:
            self.logger.warning("Positions still open post-market - force closing")
            await self._close_all_positions("Post-market force close")
        
        # Generate daily report
        await self._generate_daily_report()
        
        # Sleep longer during post-market
        await asyncio.sleep(60)
    
    async def _process_trading_signal(self, signal):
        """Process individual trading signal"""
        try:
            self.logger.info(
                f"🎯 Processing signal: {signal.stock_name} ({signal.stock_code}) - "
                f"{signal.signal_type} - Strength: {signal.strength:.2f} - "
                f"Confidence: {signal.confidence:.2f}"
            )
            
            # Pre-trade risk check
            risk_allowed, risk_reason, risk_level = await self.risk_manager.check_pre_trade_risk(signal)
            
            if not risk_allowed:
                self.logger.warning(f"❌ Signal rejected by risk manager: {risk_reason}")
                return
            
            # Execute signal
            order = await self.execution_engine.execute_signal(signal)
            
            if order:
                self.session_stats["trades_executed"] += 1
                self.logger.info(f"✅ Signal executed: {order.order_id}")
                
                # Track position
                self.positions[signal.stock_code] = {
                    "signal": signal,
                    "order": order,
                    "entry_time": datetime.now(),
                    "entry_price": signal.entry_price,
                    "stop_loss": signal.stop_loss,
                    "profit_target": signal.profit_target,
                    "position_size_pct": signal.position_size_pct
                }
                
                self.session_stats["positions_opened"] += 1
            else:
                self.logger.error(f"❌ Failed to execute signal for {signal.stock_code}")
                
        except Exception as e:
            self.logger.error(f"Error processing signal {signal.stock_code}: {str(e)}")
    
    async def _manage_existing_positions(self):
        """Manage existing positions - stops, targets, timeouts"""
        try:
            positions_to_close = []
            
            for stock_code, position in self.positions.items():
                # Check position age
                position_age = (datetime.now() - position["entry_time"]).total_seconds() / 60
                max_holding = position["signal"].max_holding_minutes
                
                # Time-based exit
                if position_age >= max_holding:
                    positions_to_close.append((stock_code, "Time limit reached"))
                    continue
                
                # Get current price from KI API
                try:
                    price_data = await self.execution_engine.ki_client.get_current_price(stock_code)
                    current_price = price_data.get("price", 0)
                except Exception as e:
                    self.logger.warning(f"Failed to get price for {stock_code}: {e}")
                    current_price = 0

                if current_price <= 0:
                    self.logger.warning(f"Cannot get current price for {stock_code}, skipping checks")
                    continue

                # Check stop loss
                if current_price <= position["stop_loss"]:
                    positions_to_close.append((stock_code, "Stop loss hit"))
                    continue

                # Check profit target
                if current_price >= position["profit_target"]:
                    positions_to_close.append((stock_code, "Profit target reached"))
                    continue
            
            # Close positions that meet exit criteria
            for stock_code, reason in positions_to_close:
                await self._close_position(stock_code, reason)
                
        except Exception as e:
            self.logger.error(f"Error managing positions: {str(e)}")
    
    async def _close_position(self, stock_code: str, reason: str):
        """Close individual position"""
        try:
            if stock_code not in self.positions:
                return
            
            position = self.positions[stock_code]
            
            self.logger.info(f"🔄 Closing position: {stock_code} - Reason: {reason}")
            
            # Get real exit price from KI API
            entry_price = position["entry_price"]
            try:
                price_data = await self.execution_engine.ki_client.get_current_price(stock_code)
                current_price = price_data.get("price", 0)
            except Exception as e:
                self.logger.warning(f"Failed to get exit price for {stock_code}: {e}, using entry price")
                current_price = entry_price

            if current_price <= 0:
                current_price = entry_price

            # P&L with trading fees and tax
            # Broker commission: 0.015% each side, Securities transaction tax: 0.23% on sell
            COMMISSION_RATE = 0.00015   # 0.015% per side
            SELL_TAX_RATE = 0.0023      # 0.23% on sell
            buy_cost = entry_price * COMMISSION_RATE
            sell_cost = current_price * (COMMISSION_RATE + SELL_TAX_RATE)
            net_pnl_per_share = (current_price - entry_price) - buy_cost - sell_cost
            pnl_pct = (net_pnl_per_share / entry_price) * 100

            # Update performance tracking
            trade_result = {
                "stock_code": stock_code,
                "entry_time": position["entry_time"],
                "exit_time": datetime.now(),
                "entry_price": entry_price,
                "exit_price": current_price,
                "pnl_pct": pnl_pct,
                "fees_pct": (buy_cost + sell_cost) / entry_price * 100,
                "holding_minutes": (datetime.now() - position["entry_time"]).total_seconds() / 60,
                "exit_reason": reason
            }
            
            self.risk_manager.add_trade_result(trade_result)
            self.session_stats["positions_closed"] += 1
            self.session_stats["total_pnl_pct"] += pnl_pct
            
            # Remove from active positions
            del self.positions[stock_code]
            
            self.logger.info(f"✅ Position closed: {stock_code} - P&L: {pnl_pct:.2f}%")
            
        except Exception as e:
            self.logger.error(f"Error closing position {stock_code}: {str(e)}")
    
    async def _close_all_positions(self, reason: str):
        """Close all active positions"""
        position_codes = list(self.positions.keys())
        for stock_code in position_codes:
            await self._close_position(stock_code, reason)
    
    async def _check_eod_closure(self):
        """Check if positions need to be closed before market close"""
        now = datetime.now().time()
        
        if now >= self.settings.EOD_CLOSURE_DEADLINE:
            if self.positions:
                self.logger.warning(
                    f"⏰ EOD closure deadline reached - Closing {len(self.positions)} positions"
                )
                await self._close_all_positions("EOD mandatory closure")
    
    async def _monitor_risk(self):
        """Continuous risk monitoring"""
        try:
            # Monitor position risk
            alerts = await self.risk_manager.monitor_position_risk(self.positions)
            
            # Handle critical alerts
            for alert in alerts:
                if alert.severity.value == "critical":
                    self.logger.critical(f"🚨 CRITICAL RISK ALERT: {alert.message}")
                    
                    # Take immediate action for critical alerts
                    if alert.risk_type == "emergency":
                        await self._close_all_positions("Emergency risk alert")
                        
        except Exception as e:
            self.logger.error(f"Error in risk monitoring: {str(e)}")
    
    async def _update_performance(self):
        """Update performance metrics"""
        try:
            # Update session statistics
            if self.session_stats["positions_closed"] > 0:
                # Calculate win rate
                winning_trades = len([
                    t for t in self.risk_manager.trade_history 
                    if t.get("pnl_pct", 0) > 0
                ])
                self.session_stats["win_rate"] = winning_trades / self.session_stats["positions_closed"]
            
            # Update performance tracker
            await self.performance_tracker.update_metrics(self.session_stats, self.positions)
            
        except Exception as e:
            self.logger.error(f"Error updating performance: {str(e)}")
    
    async def _reset_daily_metrics(self):
        """Reset metrics for new trading day"""
        self.logger.info("🔄 Resetting daily metrics for new trading day")
        
        self.session_stats = {
            "session_start": datetime.now(),
            "signals_generated": 0,
            "trades_executed": 0,
            "positions_opened": 0,
            "positions_closed": 0,
            "total_pnl_pct": 0.0,
            "win_rate": 0.0,
            "max_drawdown": 0.0
        }
        
        # Reset risk manager daily metrics
        self.risk_manager.current_metrics.realized_pnl_pct = 0.0
        self.risk_manager.current_metrics.max_drawdown_today_pct = 0.0
        self.risk_manager.trade_history.clear()
    
    async def _generate_daily_report(self):
        """Generate comprehensive daily trading report"""
        try:
            report = {
                "date": datetime.now().strftime("%Y-%m-%d"),
                "session_stats": self.session_stats,
                "risk_summary": self.risk_manager.get_risk_summary(),
                "execution_summary": self.execution_engine.get_execution_summary(),
                "strategy_summary": self.strategy.get_session_summary()
            }
            
            # Save report
            report_filename = f"daily_report_{datetime.now().strftime('%Y%m%d')}.json"
            with open(report_filename, 'w') as f:
                json.dump(report, f, indent=2, default=str)
            
            self.logger.info(f"📊 Daily report generated: {report_filename}")
            
            # Log summary
            self.logger.info(
                f"📈 Daily Summary: "
                f"Signals: {self.session_stats['signals_generated']}, "
                f"Trades: {self.session_stats['trades_executed']}, "
                f"P&L: {self.session_stats['total_pnl_pct']:.2f}%, "
                f"Win Rate: {self.session_stats['win_rate']:.1%}"
            )
            
        except Exception as e:
            self.logger.error(f"Error generating daily report: {str(e)}")
    
    def _get_current_trading_session(self) -> TradingSession:
        """Get current trading session based on time"""
        session_str = get_current_session()
        
        session_mapping = {
            "CLOSED": TradingSession.CLOSED,
            "PRE_MARKET": TradingSession.PRE_MARKET,
            "MORNING_SESSION": TradingSession.OPENING,
            "MIDDAY_SESSION": TradingSession.MIDDAY,
            "AFTERNOON_SESSION": TradingSession.CLOSING,
            "EOD_CLOSURE": TradingSession.CLOSING,
            "POST_MARKET": TradingSession.POST_MARKET
        }
        
        return session_mapping.get(session_str, TradingSession.CLOSED)
    
    def _validate_configuration(self):
        """Validate system configuration"""
        try:
            # Validate trading hours
            from src.config.daytrading_settings import validate_trading_hours
            validate_trading_hours()
            
            self.logger.info("✅ Configuration validation passed")
            
        except Exception as e:
            self.logger.error(f"Configuration validation failed: {str(e)}")
            raise
    
    def _signal_handler(self, signum, frame):
        """Handle shutdown signals"""
        self.logger.info(f"Received signal {signum} - Initiating graceful shutdown")
        self.shutdown_requested = True
    
    async def _shutdown(self):
        """Graceful system shutdown"""
        try:
            self.logger.info("🔄 Initiating graceful shutdown...")
            
            # Close all positions
            if self.positions:
                self.logger.info(f"Closing {len(self.positions)} active positions")
                await self._close_all_positions("System shutdown")
            
            # Generate final report
            await self._generate_daily_report()
            
            # Stop system components
            self.system_running = False
            
            self.logger.info("✅ Graceful shutdown completed")
            
        except Exception as e:
            self.logger.error(f"Error during shutdown: {str(e)}")
    
    async def _emergency_shutdown(self):
        """Emergency system shutdown"""
        try:
            self.logger.critical("🚨 EMERGENCY SHUTDOWN INITIATED")
            
            # Force close all positions immediately
            await self._close_all_positions("Emergency shutdown")
            
            # Stop all operations
            self.system_running = False
            
            self.logger.critical("🚨 Emergency shutdown completed")
            
        except Exception as e:
            self.logger.critical(f"Error during emergency shutdown: {str(e)}")

async def main():
    """Main entry point"""
    system = KoreanDayTradingSystem()
    
    try:
        # Initialize system
        if not await system.initialize():
            print("❌ System initialization failed")
            return 1
        
        # Run trading system
        await system.run()
        
        return 0
        
    except KeyboardInterrupt:
        print("\n⏹️  Shutdown requested by user")
        return 0
    except Exception as e:
        print(f"❌ Critical system error: {str(e)}")
        return 1

if __name__ == "__main__":
    # Run the day trading system
    exit_code = asyncio.run(main())
    sys.exit(exit_code)