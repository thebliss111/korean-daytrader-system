#!/usr/bin/env python3
"""
Complete Live Market Testing System
Run this during Korean market hours for full validation
"""

import asyncio
import subprocess
import logging
import os
from datetime import datetime, time
import signal
import sys

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(f'live_testing_{datetime.now().strftime("%Y%m%d")}.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class LiveTestingOrchestrator:
    """Orchestrate live market testing for Korean day trading system"""
    
    def __init__(self):
        self.processes = []
        self.running = True
        
        # Set up signal handlers for clean shutdown
        signal.signal(signal.SIGINT, self.signal_handler)
        signal.signal(signal.SIGTERM, self.signal_handler)
    
    def signal_handler(self, signum, frame):
        """Handle shutdown signals"""
        logger.info(f"🛑 Received signal {signum}, shutting down gracefully...")
        self.running = False
        self.cleanup_processes()
        sys.exit(0)
    
    def cleanup_processes(self):
        """Clean up all running processes"""
        for process in self.processes:
            if process.poll() is None:  # Process is still running
                logger.info(f"🧹 Terminating process {process.pid}")
                process.terminate()
                try:
                    process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    process.kill()
        self.processes.clear()
    
    def get_current_session(self) -> str:
        """Determine current Korean market session"""
        now = datetime.now().time()
        
        if datetime.now().weekday() >= 5:  # Weekend
            return "closed"
        
        if time(9, 0) <= now < time(10, 30):
            return "opening"
        elif time(10, 30) <= now < time(14, 0):
            return "midday"
        elif time(14, 0) <= now <= time(15, 20):
            return "closing"
        elif time(8, 30) <= now < time(9, 0):
            return "premarket"
        else:
            return "after_hours"
    
    def run_pre_market_screening(self):
        """Run pre-market stock screening"""
        logger.info("🔍 Starting pre-market screening...")
        
        try:
            process = subprocess.Popen([
                'python3', 'ha_seunghoon_screener.py'
            ], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            
            stdout, stderr = process.communicate(timeout=300)  # 5 minute timeout
            
            if process.returncode == 0:
                logger.info("✅ Pre-market screening completed successfully")
                return True
            else:
                logger.error(f"❌ Pre-market screening failed: {stderr.decode()}")
                return False
                
        except subprocess.TimeoutExpired:
            logger.error("⏰ Pre-market screening timed out")
            return False
        except Exception as e:
            logger.error(f"❌ Error in pre-market screening: {e}")
            return False
    
    def start_real_time_monitoring(self):
        """Start real-time surge detection"""
        logger.info("🚨 Starting real-time surge detection...")
        
        try:
            process = subprocess.Popen([
                'python3', 'real_time_surge_detector.py'
            ])
            self.processes.append(process)
            logger.info(f"📊 Real-time monitoring started (PID: {process.pid})")
            return True
        except Exception as e:
            logger.error(f"❌ Failed to start real-time monitoring: {e}")
            return False
    
    def start_paper_trading(self):
        """Start paper trading system"""
        logger.info("📈 Starting paper trading system...")
        
        try:
            process = subprocess.Popen([
                'python3', 'paper_trading_system.py'
            ])
            self.processes.append(process)
            logger.info(f"💰 Paper trading started (PID: {process.pid})")
            return True
        except Exception as e:
            logger.error(f"❌ Failed to start paper trading: {e}")
            return False
    
    async def run_live_testing(self):
        """Main live testing orchestrator"""
        logger.info("🇰🇷 KOREAN DAY TRADING SYSTEM - LIVE TESTING")
        logger.info("=" * 80)
        logger.info(f"🕐 Start Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S KST')}")
        
        while self.running:
            current_session = self.get_current_session()
            logger.info(f"📊 Current Session: {current_session.upper()}")
            
            if current_session == "closed":
                logger.info("🌙 Market is closed - testing will resume on next trading day")
                await asyncio.sleep(3600)  # Check every hour
                continue
                
            elif current_session == "after_hours":
                logger.info("⏰ After market hours - testing completed for today")
                self.cleanup_processes()
                await asyncio.sleep(3600)  # Check every hour
                continue
            
            elif current_session == "premarket":
                logger.info("🌅 Pre-market session - running screening")
                
                # Run pre-market screening
                screening_success = self.run_pre_market_screening()
                
                if screening_success:
                    logger.info("✅ Pre-market preparation complete")
                else:
                    logger.warning("⚠️ Pre-market screening had issues")
                
                # Wait for market open
                logger.info("⏳ Waiting for market open (9:00 KST)...")
                await asyncio.sleep(300)  # Check every 5 minutes
                
            elif current_session in ["opening", "midday", "closing"]:
                logger.info(f"🔥 {current_session.upper()} SESSION - Active Trading")
                
                # Start monitoring systems if not already running
                if not self.processes:
                    surge_success = self.start_real_time_monitoring()
                    paper_success = self.start_paper_trading()
                    
                    if surge_success and paper_success:
                        logger.info("🚀 All systems operational!")
                    else:
                        logger.error("❌ Failed to start some systems")
                
                # Monitor running processes
                for i, process in enumerate(self.processes):
                    if process.poll() is not None:  # Process died
                        logger.error(f"💀 Process {i} died, restarting...")
                        self.processes.remove(process)
                
                # Session-specific messages
                if current_session == "opening":
                    logger.info("💡 Focus: Volume surge detection and momentum breakouts")
                elif current_session == "midday":
                    logger.info("💡 Focus: Support bounces and range trading")
                elif current_session == "closing":
                    logger.info("💡 Focus: Institutional flow and closing momentum (64% of profits!)")
                
                await asyncio.sleep(60)  # Check every minute during trading
            
            else:
                await asyncio.sleep(300)  # Default 5 minute check
        
        # Clean shutdown
        logger.info("🛑 Live testing session ended")
        self.cleanup_processes()
        
        # Generate summary
        logger.info("📊 LIVE TESTING SUMMARY")
        logger.info("=" * 80)
        logger.info(f"🕐 End Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S KST')}")
        logger.info("📁 Check log files for detailed results:")
        logger.info("   - surge_detection_*.log (real-time alerts)")
        logger.info("   - surge_alerts_*.json (alert data)")
        logger.info("   - paper_trading_*.log (trading results)")
        logger.info("🎯 Next Steps: Analyze results and optimize parameters")

def main():
    """Run live market testing"""
    # Check if .env file exists
    if not os.path.exists('.env'):
        logger.error("❌ .env file not found!")
        logger.error("💡 Copy .env.template to .env and add your KI credentials")
        return
    
    # Check if account is funded
    logger.info("💰 IMPORTANT: Ensure your KI account (${KI_ACCOUNT_NO}) is funded for realistic testing")
    logger.info("📋 Recommended: 5-10 million KRW for paper trading validation")
    
    # Start orchestrator
    orchestrator = LiveTestingOrchestrator()
    
    try:
        asyncio.run(orchestrator.run_live_testing())
    except KeyboardInterrupt:
        logger.info("👋 Live testing stopped by user")
    except Exception as e:
        logger.error(f"❌ Unexpected error: {e}")
    finally:
        orchestrator.cleanup_processes()

if __name__ == "__main__":
    main()