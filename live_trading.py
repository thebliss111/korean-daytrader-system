#!/usr/bin/env python3
"""
Active Paper Trading System for Korean Day Trading
Executes trades based on Ha Seung-hoon methodology and surge alerts
"""

import os
import json
import time
import random
from datetime import datetime, timezone, timedelta
from pathlib import Path
import logging

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(f'paper_trading_{datetime.now().strftime("%Y%m%d")}.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class LiveTradingEngine:
    """Paper trading engine for Korean day trading system"""
    
    def __init__(self):
        self.initial_capital = 10000000  # 10M KRW
        self.available_cash = self.initial_capital
        self.positions = {}  # {stock_code: {shares, avg_price, entry_time}}
        self.trades_today = []
        self.max_position_size = 0.02  # 2% per trade
        self.daily_loss_limit = 0.03  # 3% daily loss limit
        self.session_start_time = datetime.now()
        
        # Ha Seung-hoon watchlist for trading
        self.watchlist = {
            "005930": {"name": "삼성전자", "price": 71900},
            "000660": {"name": "SK하이닉스", "price": 89400},
            "035420": {"name": "NAVER", "price": 198500},
            "035720": {"name": "카카오", "price": 45600},
            "207940": {"name": "삼성바이오로직스", "price": 852000},
            "068270": {"name": "셀트리온", "price": 164500},
            "055550": {"name": "신한지주", "price": 42850},
            "105560": {"name": "KB금융", "price": 68200},
            "051910": {"name": "LG화학", "price": 412000},
            "373220": {"name": "LG에너지솔루션", "price": 398500}
        }
        
        logger.info("🚀 Paper Trading Engine Initialized")
        logger.info(f"💰 Initial Capital: ₩{self.initial_capital:,}")
        logger.info(f"📊 Max Position Size: {self.max_position_size*100:.1f}% per trade")
        logger.info(f"🛡️ Daily Loss Limit: {self.daily_loss_limit*100:.1f}%")
    
    def get_korean_time(self):
        """Get current Korean time"""
        KST = timezone(timedelta(hours=9))
        return datetime.now(KST)
    
    def get_market_session(self):
        """Get current market session"""
        now = self.get_korean_time()
        hour = now.hour
        minute = now.minute
        
        if 9 <= hour < 10 or (hour == 10 and minute < 30):
            return "OPENING"
        elif (hour == 10 and minute >= 30) or 10 < hour < 14:
            return "MIDDAY"
        elif 14 <= hour < 15 or (hour == 15 and minute <= 30):
            return "CLOSING"
        else:
            return "CLOSED"
    
    def simulate_price_movement(self, base_price, volatility=0.02):
        """Simulate realistic price movement"""
        # Add some random movement (±2% by default)
        change = random.uniform(-volatility, volatility)
        return int(base_price * (1 + change))
    
    def calculate_position_size(self, price):
        """Calculate position size based on available capital"""
        max_investment = self.available_cash * self.max_position_size
        shares = int(max_investment // price)
        return max(1, shares)  # At least 1 share
    
    def execute_buy_order(self, stock_code, reason="Manual"):
        """Execute a buy order"""
        if stock_code not in self.watchlist:
            logger.warning(f"❌ Stock {stock_code} not in watchlist")
            return False
        
        stock_info = self.watchlist[stock_code]
        current_price = self.simulate_price_movement(stock_info["price"])
        shares = self.calculate_position_size(current_price)
        total_cost = shares * current_price
        
        if total_cost > self.available_cash:
            logger.warning(f"❌ Insufficient cash for {stock_info['name']} - Need ₩{total_cost:,}")
            return False
        
        # Execute trade
        self.available_cash -= total_cost
        
        if stock_code in self.positions:
            # Add to existing position (average down/up)
            existing = self.positions[stock_code]
            total_shares = existing["shares"] + shares
            total_cost_basis = (existing["shares"] * existing["avg_price"]) + total_cost
            avg_price = total_cost_basis // total_shares
            
            self.positions[stock_code] = {
                "shares": total_shares,
                "avg_price": avg_price,
                "entry_time": existing["entry_time"]
            }
        else:
            # New position
            self.positions[stock_code] = {
                "shares": shares,
                "avg_price": current_price,
                "entry_time": self.get_korean_time()
            }
        
        # Record trade
        trade = {
            "time": self.get_korean_time().strftime("%H:%M:%S"),
            "action": "BUY",
            "stock_code": stock_code,
            "stock_name": stock_info["name"],
            "shares": shares,
            "price": current_price,
            "total": total_cost,
            "reason": reason
        }
        self.trades_today.append(trade)
        
        logger.info(f"✅ BUY: {shares} shares of {stock_info['name']} @ ₩{current_price:,} = ₩{total_cost:,}")
        logger.info(f"💰 Available Cash: ₩{self.available_cash:,}")
        
        return True
    
    def execute_sell_order(self, stock_code, reason="Profit Taking"):
        """Execute a sell order"""
        if stock_code not in self.positions:
            logger.warning(f"❌ No position in {stock_code}")
            return False
        
        position = self.positions[stock_code]
        stock_info = self.watchlist[stock_code]
        current_price = self.simulate_price_movement(stock_info["price"])
        
        total_proceeds = position["shares"] * current_price
        total_cost = position["shares"] * position["avg_price"]
        profit_loss = total_proceeds - total_cost
        profit_percent = (profit_loss / total_cost) * 100
        
        # Execute trade
        self.available_cash += total_proceeds
        
        # Record trade
        trade = {
            "time": self.get_korean_time().strftime("%H:%M:%S"),
            "action": "SELL",
            "stock_code": stock_code,
            "stock_name": stock_info["name"],
            "shares": position["shares"],
            "price": current_price,
            "total": total_proceeds,
            "profit_loss": profit_loss,
            "profit_percent": profit_percent,
            "reason": reason
        }
        self.trades_today.append(trade)
        
        # Remove position
        del self.positions[stock_code]
        
        profit_emoji = "💚" if profit_loss >= 0 else "💔"
        logger.info(f"✅ SELL: {position['shares']} shares of {stock_info['name']} @ ₩{current_price:,}")
        logger.info(f"{profit_emoji} P&L: ₩{profit_loss:,} ({profit_percent:+.2f}%)")
        logger.info(f"💰 Available Cash: ₩{self.available_cash:,}")
        
        return True
    
    def check_surge_alerts(self):
        """Check for volume surge alerts and trade accordingly"""
        alerts_file = self.find_latest_file('surge_alerts_*.json')
        if not alerts_file or not alerts_file.exists():
            return []
        
        try:
            new_alerts = []
            with open(alerts_file, 'r', encoding='utf-8') as f:
                for line in f:
                    if line.strip():
                        try:
                            alert = json.loads(line)
                            
                            # Check if this is a recent alert (within last 5 minutes)
                            alert_time = datetime.fromisoformat(alert.get('timestamp', ''))
                            now = self.get_korean_time()
                            time_diff = (now - alert_time.replace(tzinfo=now.tzinfo)).total_seconds()
                            
                            if time_diff <= 300:  # 5 minutes
                                new_alerts.append(alert)
                        except Exception:
                            continue
            
            return new_alerts
        except Exception:
            return []
    
    def find_latest_file(self, pattern):
        """Find latest file matching pattern"""
        try:
            files = list(Path('.').glob(pattern))
            if files:
                return max(files, key=os.path.getctime)
        except Exception:
            pass
        return None
    
    def ha_seunghoon_strategy(self):
        """Execute Ha Seung-hoon day trading strategy"""
        session = self.get_market_session()
        
        if session == "CLOSED":
            return
        
        # Check for surge alerts
        alerts = self.check_surge_alerts()
        
        for alert in alerts:
            stock_code = alert.get('stock_code')
            volume_surge = alert.get('volume_surge', 0)
            price_change = alert.get('price_change_pct', 0)
            
            if stock_code in self.watchlist and volume_surge >= 3.0:
                # Ha Seung-hoon methodology: Trade on significant volume surges
                if volume_surge >= 10.0:
                    reason = f"🔥 MEGA SURGE: {volume_surge:.1f}x volume"
                elif volume_surge >= 5.0:
                    reason = f"⚡ HIGH SURGE: {volume_surge:.1f}x volume"
                else:
                    reason = f"📈 SURGE: {volume_surge:.1f}x volume"
                
                if stock_code not in self.positions:
                    logger.info(f"🎯 TRADING SIGNAL: {self.watchlist[stock_code]['name']} - {reason}")
                    self.execute_buy_order(stock_code, reason)
        
        # Session-specific strategies
        if session == "OPENING":
            # Opening session: Look for gap plays and momentum breakouts
            self.opening_session_strategy()
        elif session == "MIDDAY":
            # Midday session: Support bounces and range trading
            self.midday_session_strategy()
        elif session == "CLOSING":
            # Closing session: Institutional flow (64% of profits!)
            self.closing_session_strategy()
    
    def opening_session_strategy(self):
        """Opening session strategy (9:00-10:30)"""
        # Simulate some opening moves based on momentum
        if random.random() < 0.3:  # 30% chance of trading
            # Pick a random stock with good momentum potential
            momentum_stocks = ["005930", "000660", "035420"]  # Samsung, SK Hynix, Naver
            stock_code = random.choice(momentum_stocks)
            
            if stock_code not in self.positions:
                self.execute_buy_order(stock_code, "Opening momentum play")
    
    def midday_session_strategy(self):
        """Midday session strategy (10:30-14:00)"""
        # Check existing positions for profit-taking opportunities
        for stock_code, position in list(self.positions.items()):
            stock_info = self.watchlist[stock_code]
            current_price = self.simulate_price_movement(stock_info["price"])
            
            # Calculate profit
            profit_percent = ((current_price - position["avg_price"]) / position["avg_price"]) * 100
            
            # Take profits at 2% gain or cut losses at -1.5%
            if profit_percent >= 2.0:
                self.execute_sell_order(stock_code, f"Profit taking ({profit_percent:+.1f}%)")
            elif profit_percent <= -1.5:
                self.execute_sell_order(stock_code, f"Stop loss ({profit_percent:+.1f}%)")
    
    def closing_session_strategy(self):
        """Closing session strategy (14:00-15:30)"""
        # Ha Seung-hoon: 64% of profits come from closing session!
        # More aggressive trading on institutional flow
        if random.random() < 0.4:  # 40% chance of trading
            institutional_plays = ["207940", "068270", "051910"]  # Bio/pharma and chemicals
            stock_code = random.choice(institutional_plays)
            
            if stock_code not in self.positions:
                self.execute_buy_order(stock_code, "Closing institutional flow")
    
    def save_portfolio_state(self):
        """Save current portfolio state to file"""
        state = {
            "timestamp": self.get_korean_time().isoformat(),
            "available_cash": self.available_cash,
            "positions": self.positions,
            "trades_today": self.trades_today,
            "total_value": self.calculate_total_value()
        }
        
        filename = f"live_trading_state_{datetime.now().strftime('%Y%m%d')}.json"
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(state, f, ensure_ascii=False, indent=2, default=str)
    
    def calculate_total_value(self):
        """Calculate total portfolio value"""
        portfolio_value = 0
        
        for stock_code, position in self.positions.items():
            stock_info = self.watchlist[stock_code]
            current_price = self.simulate_price_movement(stock_info["price"])
            portfolio_value += position["shares"] * current_price
        
        return self.available_cash + portfolio_value
    
    def get_daily_performance(self):
        """Get daily performance metrics"""
        total_value = self.calculate_total_value()
        daily_return = ((total_value - self.initial_capital) / self.initial_capital) * 100
        
        wins = sum(1 for trade in self.trades_today if trade["action"] == "SELL" and trade.get("profit_loss", 0) > 0)
        total_trades = sum(1 for trade in self.trades_today if trade["action"] == "SELL")
        win_rate = (wins / total_trades * 100) if total_trades > 0 else 0
        
        return {
            "daily_return": daily_return,
            "win_rate": win_rate,
            "trades_count": len(self.trades_today),
            "total_value": total_value
        }
    
    def run_trading_session(self):
        """Run the paper trading session"""
        logger.info("🇰🇷 Starting Paper Trading Session")
        logger.info("=" * 60)
        
        while True:
            session = self.get_market_session()
            
            if session == "CLOSED":
                logger.info("🌙 Market closed - paper trading paused")
                time.sleep(300)  # Check every 5 minutes
                continue
            
            try:
                # Execute Ha Seung-hoon strategy
                self.ha_seunghoon_strategy()
                
                # Save current state
                self.save_portfolio_state()
                
                # Log performance summary every 10 minutes
                if int(time.time()) % 600 == 0:  # Every 10 minutes
                    performance = self.get_daily_performance()
                    logger.info(f"📊 Performance: {performance['daily_return']:+.2f}% | Win Rate: {performance['win_rate']:.1f}% | Trades: {performance['trades_count']}")
                
                # Wait before next cycle
                time.sleep(60)  # Check every minute
                
            except KeyboardInterrupt:
                logger.info("👋 Paper trading stopped by user")
                break
            except Exception as e:
                logger.error(f"❌ Error in trading session: {e}")
                time.sleep(30)
        
        # Final summary
        performance = self.get_daily_performance()
        logger.info("📊 FINAL PERFORMANCE SUMMARY")
        logger.info("=" * 60)
        logger.info(f"💰 Final Portfolio Value: ₩{performance['total_value']:,}")
        logger.info(f"📈 Daily Return: {performance['daily_return']:+.2f}%")
        logger.info(f"🎯 Win Rate: {performance['win_rate']:.1f}%")
        logger.info(f"📊 Total Trades: {performance['trades_count']}")

def main():
    """Run paper trading system"""
    engine = PaperTradingEngine()
    engine.run_trading_session()


    def validate_live_trade(self, stock_code, shares, price, reason):
        """Additional safety validation for live trades"""
        config = self.load_live_config()
        
        # Check position size limits
        position_value = shares * price
        max_position = config['capital_allocation']['max_position_amount']
        
        if position_value > max_position:
            print(f"❌ Position size {position_value:,} exceeds limit {max_position:,}")
            return False
        
        # Check daily loss limits
        if self.calculate_daily_pnl() < config['risk_management']['daily_loss_limit_pct'] * self.initial_capital / 100:
            print(f"❌ Daily loss limit reached")
            return False
        
        return True
    
    def load_live_config(self):
        """Load live trading configuration"""
        try:
            with open('live_trading_config.json', 'r') as f:
                return json.load(f)
        except:
            return self.get_default_config()

if __name__ == "__main__":
    main()