#!/usr/bin/env python3
"""
Paper Trading System for Korean Market
Ready for 9:00 AM market open tomorrow!
"""

import asyncio
import sys
from pathlib import Path
from datetime import datetime, time
import json
import logging
import random

class KoreanPaperTrader:
    """Simple paper trading system for Korean market"""
    
    def __init__(self):
        self.capital = 100_000_000  # 100M won
        self.positions = {}
        self.trades = []
        self.logger = self._setup_logging()
        
    def _setup_logging(self):
        """Setup logging"""
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(message)s',
            handlers=[
                logging.FileHandler(f'paper_trading_{datetime.now().strftime("%Y%m%d")}.log'),
                logging.StreamHandler()
            ]
        )
        return logging.getLogger(__name__)
    
    def _is_market_open(self):
        """Check if Korean market is open (9:00-15:30 KST, weekdays)"""
        now = datetime.now()
        if now.weekday() >= 5:  # Weekend
            return False
        current_time = now.time()
        return time(9, 0) <= current_time <= time(15, 30)
    
    async def _wait_for_market_open(self):
        """Wait for market to open"""
        while not self._is_market_open():
            now = datetime.now()
            if now.weekday() >= 5:
                self.logger.info("📅 Weekend - market closed")
                await asyncio.sleep(3600)  # Wait 1 hour
                continue
                
            if now.time() < time(9, 0):
                wait_minutes = (datetime.combine(now.date(), time(9, 0)) - now).total_seconds() / 60
                self.logger.info(f"⏰ Waiting {wait_minutes:.0f} minutes for 9:00 AM market open")
                await asyncio.sleep(300)  # Check every 5 minutes
            else:
                self.logger.info("📴 Market closed for the day")
                await asyncio.sleep(3600)
    
    def _screen_stocks(self):
        """Simulate Ha Seung-hoon screening"""
        # Sample Korean stocks with simulated data
        stocks = [
            {'symbol': '005930', 'name': '삼성전자', 'price': 71200},
            {'symbol': '000660', 'name': 'SK하이닉스', 'price': 89400},
            {'symbol': '035420', 'name': 'NAVER', 'price': 231500},
            {'symbol': '035720', 'name': '카카오', 'price': 45600},
        ]
        
        qualified = []
        for stock in stocks:
            # Simulate Ha scoring (random for demo)
            score = random.randint(40, 95)
            if score >= 60:  # Qualification threshold
                stock['score'] = score
                qualified.append(stock)
        
        return qualified
    
    def _generate_buy_signals(self, qualified_stocks):
        """Generate buy signals"""
        signals = []
        available_slots = 5 - len(self.positions)  # Max 5 positions
        
        for stock in qualified_stocks[:available_slots]:
            if stock['symbol'] not in self.positions:
                signals.append({
                    'symbol': stock['symbol'],
                    'name': stock['name'],
                    'price': stock['price'],
                    'score': stock['score'],
                    'stop_loss': stock['price'] * 0.92,  # 8% stop
                    'take_profit': stock['price'] * 1.15  # 15% target
                })
        
        return signals
    
    def _check_sell_signals(self):
        """Check for sell signals"""
        signals = []
        for symbol, pos in self.positions.items():
            # Simulate current price (±5% movement)
            current_price = pos['entry_price'] * (1 + random.uniform(-0.05, 0.05))
            
            if current_price <= pos['stop_loss']:
                signals.append({
                    'symbol': symbol,
                    'price': current_price,
                    'reason': 'stop_loss'
                })
            elif current_price >= pos['take_profit']:
                signals.append({
                    'symbol': symbol,
                    'price': current_price,
                    'reason': 'take_profit'
                })
        
        return signals
    
    def _execute_buy(self, signal):
        """Execute buy order"""
        position_size = 0.15  # 15% of capital
        investment = self.capital * position_size
        shares = int(investment / signal['price'])
        cost = shares * signal['price']
        
        self.positions[signal['symbol']] = {
            'name': signal['name'],
            'shares': shares,
            'entry_price': signal['price'],
            'stop_loss': signal['stop_loss'],
            'take_profit': signal['take_profit'],
            'cost': cost,
            'entry_time': datetime.now()
        }
        
        self.capital -= cost
        
        self.trades.append({
            'type': 'BUY',
            'symbol': signal['symbol'],
            'name': signal['name'],
            'price': signal['price'],
            'shares': shares,
            'cost': cost,
            'timestamp': datetime.now()
        })
        
        self.logger.info(f"✅ BUY: {signal['name']} - ₩{signal['price']:,} x {shares:,} = ₩{cost:,}")
    
    def _execute_sell(self, signal):
        """Execute sell order"""
        if signal['symbol'] in self.positions:
            pos = self.positions[signal['symbol']]
            proceeds = pos['shares'] * signal['price']
            pnl = proceeds - pos['cost']
            pnl_pct = pnl / pos['cost']
            
            self.capital += proceeds
            
            self.trades.append({
                'type': 'SELL',
                'symbol': signal['symbol'],
                'name': pos['name'],
                'price': signal['price'],
                'shares': pos['shares'],
                'proceeds': proceeds,
                'pnl': pnl,
                'pnl_pct': pnl_pct,
                'reason': signal['reason'],
                'timestamp': datetime.now()
            })
            
            self.logger.info(f"✅ SELL: {pos['name']} - ₩{signal['price']:,} | P&L: ₩{pnl:,} ({pnl_pct:+.1%}) | {signal['reason']}")
            
            del self.positions[signal['symbol']]
    
    def _generate_report(self):
        """Generate performance report"""
        total_value = self.capital + sum(pos['cost'] for pos in self.positions.values())
        total_return = (total_value - 100_000_000) / 100_000_000
        
        self.logger.info("📊 PERFORMANCE REPORT")
        self.logger.info(f"💰 Capital: ₩{self.capital:,}")
        self.logger.info(f"📊 Positions: {len(self.positions)}")
        self.logger.info(f"📈 Total Value: ₩{total_value:,}")
        self.logger.info(f"🎯 Return: {total_return:+.2%}")
        self.logger.info(f"📋 Trades: {len(self.trades)}")
    
    async def start_trading(self):
        """Start paper trading system"""
        self.logger.info("🚀 KOREAN MARKET PAPER TRADING SYSTEM")
        self.logger.info("=" * 50)
        self.logger.info("💰 Starting Capital: ₩100,000,000")
        self.logger.info("🎯 Strategy: Ha Seung-hoon methodology")
        self.logger.info("📊 Max Positions: 5 | Position Size: 15%")
        self.logger.info("🛑 Stop Loss: 8% | 🎯 Take Profit: 15%")
        self.logger.info("=" * 50)
        
        cycle = 0
        
        while True:
            try:
                cycle += 1
                
                # Wait for market open
                if not self._is_market_open():
                    await self._wait_for_market_open()
                    continue
                
                self.logger.info(f"🔄 Trading Cycle {cycle} - {datetime.now().strftime('%H:%M:%S')}")
                
                # Screen market
                qualified = self._screen_stocks()
                self.logger.info(f"🔍 Screening: {len(qualified)} stocks qualified")
                
                # Generate and execute buy signals
                buy_signals = self._generate_buy_signals(qualified)
                for signal in buy_signals:
                    self._execute_buy(signal)
                
                # Check and execute sell signals
                sell_signals = self._check_sell_signals()
                for signal in sell_signals:
                    self._execute_sell(signal)
                
                # Generate report every 12 cycles (1 hour)
                if cycle % 12 == 0:
                    self._generate_report()
                
                # Wait 5 minutes
                await asyncio.sleep(300)
                
            except KeyboardInterrupt:
                self.logger.info("🛑 Trading stopped by user")
                self._generate_report()
                break
            except Exception as e:
                self.logger.error(f"❌ Error in cycle {cycle}: {e}")
                await asyncio.sleep(60)


async def main():
    """Main function"""
    print("🚀 KOREAN MARKET PAPER TRADING")
    print("Ready for tomorrow's 9:00 AM market open!")
    print("Press Ctrl+C to stop")
    print("=" * 40)
    
    trader = KoreanPaperTrader()
    await trader.start_trading()


if __name__ == "__main__":
    asyncio.run(main())