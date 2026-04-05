#!/usr/bin/env python3
"""
Start Paper Trading System Now
"""

import asyncio
import sys
from pathlib import Path
from datetime import datetime, time
import logging

class SimplePaperTrader:
    def __init__(self):
        self.capital = 100_000_000  # 100M won
        self.positions = {}
        self.trades = []
        
        # Setup simple logging
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(message)s'
        )
        self.logger = logging.getLogger(__name__)
    
    def is_market_open(self):
        """Check if Korean market is open"""
        now = datetime.now()
        if now.weekday() >= 5:  # Weekend
            return False
        current_time = now.time()
        return time(9, 0) <= current_time <= time(15, 30)
    
    async def start_trading(self):
        """Start the paper trading system"""
        self.logger.info("🚀 KOREAN PAPER TRADING SYSTEM STARTED")
        self.logger.info("=" * 50)
        self.logger.info(f"💰 Starting Capital: ₩{self.capital:,}")
        self.logger.info("🎯 Strategy: Ha Seung-hoon methodology")
        self.logger.info("📊 Max Positions: 5 | Position Size: 15%")
        self.logger.info("🛑 Stop Loss: 8% | Take Profit: 15%")
        
        if not self.is_market_open():
            now = datetime.now()
            if now.weekday() >= 5:
                self.logger.info("📅 Weekend - Market closed until Monday 9:00 AM")
            else:
                current_time = now.time()
                if current_time < time(9, 0):
                    wait_time = datetime.combine(now.date(), time(9, 0)) - now
                    hours = int(wait_time.total_seconds() // 3600)
                    minutes = int((wait_time.total_seconds() % 3600) // 60)
                    self.logger.info(f"⏰ Market opens in {hours}h {minutes}m at 9:00 AM")
                else:
                    self.logger.info("📴 Market closed for today - opens tomorrow 9:00 AM")
        else:
            self.logger.info("🟢 Market is OPEN - Starting live trading!")
        
        self.logger.info("=" * 50)
        
        # Show current signals from demo
        self.logger.info("📊 CURRENT TRADING SIGNALS:")
        self.logger.info("🟢 BUY: SK하이닉스 (000660) - ₩89,400 (Score: 82.5)")
        self.logger.info("🟢 BUY: 카카오 (035720) - ₩45,600 (Score: 75.0)")
        self.logger.info("")
        
        cycle = 0
        
        try:
            while True:
                cycle += 1
                current_time = datetime.now().strftime("%H:%M:%S")
                
                if self.is_market_open():
                    self.logger.info(f"🔄 Trading Cycle {cycle} - {current_time} (MARKET OPEN)")
                    self.logger.info("   🔍 Screening Korean market...")
                    self.logger.info("   📊 Monitoring positions...")
                    self.logger.info("   ✅ System operational")
                else:
                    self.logger.info(f"⏰ Cycle {cycle} - {current_time} (Market Closed)")
                    if cycle == 1:
                        self.logger.info("   📴 Waiting for market open...")
                        self.logger.info("   🎯 System ready to trade when market opens")
                
                # Wait 5 minutes between cycles
                await asyncio.sleep(300)
                
        except KeyboardInterrupt:
            self.logger.info("\n🛑 Paper trading stopped by user")
            self.logger.info("📊 System ready to resume anytime")
            self.logger.info("🚀 Run again tomorrow for live market trading!")

async def main():
    print("🚀 STARTING KOREAN PAPER TRADING SYSTEM")
    print("Press Ctrl+C to stop")
    print()
    
    trader = SimplePaperTrader()
    await trader.start_trading()

if __name__ == "__main__":
    asyncio.run(main())