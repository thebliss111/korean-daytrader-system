#!/usr/bin/env python3
"""
Integrated Live Trading System with Korea Investment API
Connects surge detector, paper trading signals to real API execution
"""

import os
import json
import time
import logging
import requests
from datetime import datetime, timezone, timedelta
from typing import Dict, List, Optional
from dotenv import load_dotenv
from pathlib import Path
import threading

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(f'integrated_live_trading_{datetime.now().strftime("%Y%m%d")}.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class IntegratedLiveTradingSystem:
    """Integrated system connecting surge detector to live trading"""
    
    def __init__(self):
        # API Configuration from .env
        self.app_key = os.getenv('KI_APP_KEY')
        self.app_secret = os.getenv('KI_APP_SECRET')
        self.account_number = os.getenv('KI_ACCOUNT_NUMBER')
        self.base_url = os.getenv('KI_BASE_URL')
        self.trading_mode = os.getenv('TRADING_MODE', 'paper')
        
        # Trading parameters
        self.initial_capital = float(os.getenv('INITIAL_CAPITAL', 10000000))
        self.capital_allocation = 0.10  # 10% for live trading
        self.max_position_size = float(os.getenv('MAX_POSITION_SIZE', 0.02))
        self.daily_loss_limit = float(os.getenv('DAILY_LOSS_LIMIT', 0.03))
        
        # Authentication
        self.access_token = None
        self.token_expires = None
        
        # Trading state
        self.current_positions = {}
        self.available_cash = self.initial_capital * self.capital_allocation
        self.daily_pnl = 0
        self.trades_today = []
        
        # File monitoring
        self.surge_alerts_file = None
        self.last_alert_time = None
        self.processed_alerts = set()
        
        # Day Trading Universe - same as other components
        self.trading_universe = {
            "000990": "DB하이텍",
            "034830": "한국토지신탁",
            "036570": "엔씨소프트",
            "039030": "이오테크닉스",
            "041510": "에스엠",
            "060280": "큐렉소",
            "067310": "하나마이크론",
            "078600": "대주전자재료",
            "086520": "에코프로",
            "095340": "ISC",
            "100120": "뷰웍스",
            "108230": "파워로직스",
            "112040": "위메이드",
            "114090": "GKL",
            "122870": "와이지엔터테인먼트",
            "214450": "파마리서치",
            "247540": "에코프로비엠",
            "251270": "넷마블",
            "263750": "펄어비스",
            "267260": "HD현대일렉트릭",
            "328130": "루닛",
            "334970": "프레스티지바이오로직스",
            "336260": "두산에너빌리티",
            "352820": "하이브",
            "376300": "디어유",
            "450080": "에코프로머티리얼즈",
            "950140": "잉글우드랩",
        }
        
        self.running = False
        
    def authenticate(self):
        """Get OAuth access token"""
        if self.access_token and self.token_expires and datetime.now() < self.token_expires:
            return True
            
        headers = {"content-type": "application/json"}
        body = {
            "grant_type": "client_credentials",
            "appkey": self.app_key,
            "appsecret": self.app_secret
        }
        
        url = f"{self.base_url}/oauth2/tokenP"
        response = requests.post(url, headers=headers, json=body)
        
        if response.status_code == 200:
            data = response.json()
            self.access_token = data["access_token"]
            self.token_expires = datetime.now() + timedelta(hours=23)
            logger.info("✅ API authentication successful")
            return True
        else:
            logger.error(f"❌ Authentication failed: {response.text}")
            return False
    
    def get_current_price(self, stock_code: str) -> Optional[Dict]:
        """Get current stock price"""
        if not self.authenticate():
            return None
            
        headers = {
            "authorization": f"Bearer {self.access_token}",
            "appkey": self.app_key,
            "appsecret": self.app_secret,
            "tr_id": "FHKST01010100"
        }
        
        params = {
            "FID_COND_MRKT_DIV_CODE": "J",
            "FID_INPUT_ISCD": stock_code
        }
        
        url = f"{self.base_url}/uapi/domestic-stock/v1/quotations/inquire-price"
        response = requests.get(url, headers=headers, params=params)
        
        if response.status_code == 200:
            data = response.json()["output"]
            return {
                "current_price": int(data["stck_prpr"]),
                "change_rate": float(data["prdy_ctrt"]),
                "volume": int(data["acml_vol"])
            }
        else:
            logger.error(f"Failed to get price for {stock_code}")
            return None
    
    def place_order(self, stock_code: str, order_type: str, quantity: int, price: int) -> bool:
        """Place buy or sell order"""
        if not self.authenticate():
            return False
            
        # Log the order (paper trading mode)
        if self.trading_mode == "paper":
            logger.info(f"📋 PAPER ORDER: {order_type} {quantity} shares of {stock_code} @ ₩{price:,}")
            return True
            
        # For live trading (when ready)
        headers = {
            "authorization": f"Bearer {self.access_token}",
            "appkey": self.app_key,
            "appsecret": self.app_secret,
            "tr_id": "TTTC0802U" if order_type == "BUY" else "TTTC0801U"
        }
        
        data = {
            "CANO": self.account_number,
            "ACNT_PRDT_CD": "01",
            "PDNO": stock_code,
            "ORD_DVSN": "01",  # Limit order
            "ORD_QTY": str(quantity),
            "ORD_UNPR": str(price)
        }
        
        url = f"{self.base_url}/uapi/domestic-stock/v1/trading/order-cash"
        response = requests.post(url, headers=headers, json=data)
        
        if response.status_code == 200:
            result = response.json()
            if result["rt_cd"] == "0":
                logger.info(f"✅ Order placed: {order_type} {quantity} shares of {stock_code}")
                return True
        
        logger.error(f"❌ Order failed for {stock_code}")
        return False
    
    def find_latest_surge_file(self) -> Optional[Path]:
        """Find the latest surge alerts file"""
        try:
            pattern = f"surge_alerts_{datetime.now().strftime('%Y%m%d')}.json"
            files = list(Path('.').glob(pattern))
            if files:
                return files[0]
        except Exception as e:
            logger.error(f"Error finding surge file: {e}")
        return None
    
    def process_surge_alert(self, alert: Dict):
        """Process a surge alert from the detector"""
        try:
            stock_code = alert.get('stock_code')
            stock_name = alert.get('stock_name', 'Unknown')
            volume_surge = alert.get('volume_surge', 0)
            price_change = alert.get('price_change_pct', 0)
            timestamp = alert.get('timestamp')
            
            # Check if we should trade this alert
            alert_id = f"{stock_code}_{timestamp}"
            if alert_id in self.processed_alerts:
                return
                
            # Time-based restrictions - no new trades after 14:30
            kst = timezone(timedelta(hours=9))
            current_time = datetime.now(kst)
            if current_time.hour >= 14 and current_time.minute >= 30:
                logger.warning(f"⏰ Too late for new trades (after 14:30) - skipping {stock_code}")
                return
                
            # Verify stock is in our universe
            if stock_code not in self.trading_universe:
                logger.warning(f"⚠️ {stock_code} not in trading universe")
                return
                
            # Check if we already have a position
            if stock_code in self.current_positions:
                logger.info(f"📊 Already have position in {stock_code}")
                return
                
            # Check surge threshold
            if volume_surge < 3.0:  # 3x volume minimum
                return
                
            logger.info(f"🚨 SURGE ALERT: {stock_name} ({stock_code}) - Volume: {volume_surge:.1f}x, Price: {price_change:+.1f}%")
            
            # Get current price
            price_data = self.get_current_price(stock_code)
            if not price_data:
                return
                
            current_price = price_data['current_price']
            
            # Calculate position size
            position_value = self.available_cash * self.max_position_size
            shares = int(position_value / current_price)
            
            if shares < 1:
                logger.warning(f"Position size too small for {stock_code}")
                return
                
            # Place buy order
            if self.place_order(stock_code, "BUY", shares, current_price):
                self.current_positions[stock_code] = {
                    'shares': shares,
                    'entry_price': current_price,
                    'entry_time': datetime.now(),
                    'volume_surge': volume_surge
                }
                
                self.available_cash -= (shares * current_price)
                self.processed_alerts.add(alert_id)
                
                self.trades_today.append({
                    'time': datetime.now(),
                    'stock_code': stock_code,
                    'action': 'BUY',
                    'shares': shares,
                    'price': current_price
                })
                
        except Exception as e:
            logger.error(f"Error processing surge alert: {e}")
    
    def manage_positions(self):
        """Check and manage existing positions"""
        positions_to_close = []
        
        for stock_code, position in self.current_positions.items():
            price_data = self.get_current_price(stock_code)
            if not price_data:
                continue
                
            current_price = price_data['current_price']
            entry_price = position['entry_price']
            pnl_pct = ((current_price - entry_price) / entry_price) * 100
            
            # Ha Seung-hoon exit rules
            should_close = False
            reason = ""
            
            # Stop loss at -1.5%
            if pnl_pct <= -1.5:
                should_close = True
                reason = "STOP LOSS"
                
            # Profit target at +2%
            elif pnl_pct >= 2.0:
                should_close = True
                reason = "PROFIT TARGET"
                
            # Time-based exit (2 hours)
            elif (datetime.now() - position['entry_time']).total_seconds() > 7200:
                should_close = True
                reason = "TIME LIMIT"
                
            if should_close:
                positions_to_close.append((stock_code, current_price, reason))
        
        # Close positions
        for stock_code, exit_price, reason in positions_to_close:
            position = self.current_positions[stock_code]
            shares = position['shares']
            
            if self.place_order(stock_code, "SELL", shares, exit_price):
                pnl = (exit_price - position['entry_price']) * shares
                pnl_pct = ((exit_price - position['entry_price']) / position['entry_price']) * 100
                
                self.available_cash += (shares * exit_price)
                self.daily_pnl += pnl
                
                emoji = "💚" if pnl > 0 else "💔"
                logger.info(f"{emoji} CLOSED: {self.trading_universe.get(stock_code, stock_code)} - {reason} - P&L: ₩{pnl:,.0f} ({pnl_pct:+.2f}%)")
                
                self.trades_today.append({
                    'time': datetime.now(),
                    'stock_code': stock_code,
                    'action': 'SELL',
                    'shares': shares,
                    'price': exit_price,
                    'pnl': pnl
                })
                
                del self.current_positions[stock_code]
    
    def monitor_surge_alerts(self):
        """Monitor surge alerts file for new signals"""
        surge_file = self.find_latest_surge_file()
        if not surge_file or not surge_file.exists():
            return
            
        try:
            # Read new alerts
            with open(surge_file, 'r') as f:
                for line in f:
                    if line.strip():
                        alert = json.loads(line)
                        self.process_surge_alert(alert)
                        
        except Exception as e:
            logger.error(f"Error reading surge alerts: {e}")
    
    def update_trading_state(self):
        """Update trading state file for dashboard"""
        try:
            state = {
                'timestamp': datetime.now().isoformat(),
                'account_number': self.account_number,
                'mode': self.trading_mode,
                'capital_allocation': self.capital_allocation,
                'available_cash': self.available_cash,
                'positions': self.current_positions,
                'daily_pnl': self.daily_pnl,
                'trades_today': len(self.trades_today),
                'active_positions': len(self.current_positions)
            }
            
            with open('live_trading_state.json', 'w') as f:
                json.dump(state, f, indent=2, default=str)
                
        except Exception as e:
            logger.error(f"Error updating state: {e}")
    
    def run_trading_loop(self):
        """Main trading loop"""
        logger.info("=" * 80)
        logger.info("🚀 INTEGRATED LIVE TRADING SYSTEM STARTED")
        logger.info(f"💰 Capital Allocation: {self.capital_allocation*100}% = ₩{int(self.initial_capital * self.capital_allocation):,}")
        logger.info(f"📊 Mode: {self.trading_mode.upper()}")
        logger.info(f"🎯 Monitoring: {len(self.trading_universe)} mid-cap stocks")
        logger.info("=" * 80)
        
        self.running = True
        
        while self.running:
            try:
                # Check market hours
                now = datetime.now(timezone(timedelta(hours=9)))
                if now.hour < 9 or now.hour >= 16:
                    time.sleep(60)
                    continue
                
                # Monitor surge alerts
                self.monitor_surge_alerts()
                
                # Manage existing positions  
                self.manage_positions()
                
                # Update state
                self.update_trading_state()
                
                # Check daily loss limit
                if self.daily_pnl < -(self.initial_capital * self.capital_allocation * self.daily_loss_limit):
                    logger.warning("🛑 Daily loss limit reached - trading suspended")
                    self.running = False
                    break
                
                # Status update every minute
                if datetime.now().second < 5:
                    active = len(self.current_positions)
                    logger.info(f"📊 Status: Positions {active} | Cash ₩{self.available_cash:,.0f} | P&L ₩{self.daily_pnl:+,.0f}")
                
                time.sleep(5)
                
            except KeyboardInterrupt:
                logger.info("🛑 Trading stopped by user")
                break
            except Exception as e:
                logger.error(f"❌ Error in trading loop: {e}")
                time.sleep(30)
        
        # Final summary
        logger.info("=" * 80)
        logger.info(f"📊 TRADING SUMMARY")
        logger.info(f"Total Trades: {len(self.trades_today)}")
        logger.info(f"Daily P&L: ₩{self.daily_pnl:+,.0f}")
        logger.info(f"Open Positions: {len(self.current_positions)}")
        logger.info("=" * 80)

def main():
    """Main entry point"""
    # Create and run trading system
    trading_system = IntegratedLiveTradingSystem()
    
    # Check if API credentials are configured
    if not trading_system.app_key or trading_system.app_key == "YOUR_APP_KEY":
        logger.error("❌ Please configure KI API credentials in .env file")
        return
    
    # Authenticate first
    if not trading_system.authenticate():
        logger.error("❌ Failed to authenticate with KI API")
        return
    
    # Run trading loop
    trading_system.run_trading_loop()

if __name__ == "__main__":
    main()