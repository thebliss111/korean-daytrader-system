#!/usr/bin/env python3
"""
Korea Investment Live Trading System
Using official KI Open Trading API
"""

import asyncio
import aiohttp
import logging
import os
import json
from datetime import datetime, time
from typing import Dict, List, Any, Optional
from dotenv import load_dotenv
import pandas as pd
import numpy as np

# Load environment
load_dotenv()

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class KITradingSystem:
    """Korea Investment Live Trading System"""
    
    def __init__(self):
        # API Configuration
        self.app_key = os.getenv('KI_APP_KEY')
        self.app_secret = os.getenv('KI_APP_SECRET')
        self.account_number = os.getenv('KI_ACCOUNT_NUMBER')
        self.base_url = os.getenv('KI_BASE_URL')
        self.access_token = None
        
        # Trading Configuration
        self.initial_capital = int(os.getenv('INITIAL_CAPITAL', 10000000))
        self.max_position_size = float(os.getenv('MAX_POSITION_SIZE', 0.02))
        self.position_scaling = float(os.getenv('POSITION_SCALING_FACTOR', 0.25))
        
        # Target stocks
        self.target_stocks = {
            "005930": {"name": "삼성전자", "enabled": True},
            "000660": {"name": "SK하이닉스", "enabled": True},
            "035420": {"name": "NAVER", "enabled": True}
        }
        
        # VWAP tracking
        self.vwap_data = {}
        self.price_history = {}
        
        # Performance tracking
        self.trades = []
        self.open_positions = {}
        
    async def authenticate(self):
        """Get OAuth2 access token"""
        url = f"{self.base_url}/oauth2/tokenP"
        headers = {"content-type": "application/json"}
        body = {
            "grant_type": "client_credentials",
            "appkey": self.app_key,
            "appsecret": self.app_secret
        }
        
        async with aiohttp.ClientSession() as session:
            async with session.post(url, headers=headers, json=body) as response:
                if response.status == 200:
                    data = await response.json()
                    self.access_token = data.get('access_token')
                    logger.info("✅ KI API authentication successful")
                    return True
                else:
                    logger.error(f"❌ Authentication failed: {response.status}")
                    return False
    
    async def get_current_price(self, stock_code: str) -> Optional[Dict[str, Any]]:
        """Get real-time stock price"""
        url = f"{self.base_url}/uapi/domestic-stock/v1/quotations/inquire-price"
        
        headers = {
            "Content-Type": "application/json; charset=utf-8",
            "authorization": f"Bearer {self.access_token}",
            "appkey": self.app_key,
            "appsecret": self.app_secret,
            "tr_id": "FHKST01010100"
        }
        
        params = {
            "fid_cond_mrkt_div_code": "J",
            "fid_input_iscd": stock_code
        }
        
        async with aiohttp.ClientSession() as session:
            async with session.get(url, headers=headers, params=params) as response:
                if response.status == 200:
                    data = await response.json()
                    output = data.get('output', {})
                    
                    return {
                        "current_price": int(output.get('stck_prpr', 0)),
                        "change_rate": float(output.get('prdy_ctrt', 0)),
                        "volume": int(output.get('acml_vol', 0)),
                        "high": int(output.get('stck_hgpr', 0)),
                        "low": int(output.get('stck_lwpr', 0)),
                        "open": int(output.get('stck_oprc', 0)),
                        "vwap": int(output.get('wghn_avrg_stck_prc', 0))  # Weighted average
                    }
                return None
    
    async def place_order(self, stock_code: str, quantity: int, price: int, order_type: str = "buy"):
        """Place buy/sell order (PAPER TRADING)"""
        
        # Paper trading transaction ID
        tr_id = "VTTC0802U" if order_type == "buy" else "VTTC0801U"
        
        url = f"{self.base_url}/uapi/domestic-stock/v1/trading/order-cash"
        
        headers = {
            "Content-Type": "application/json; charset=utf-8",
            "authorization": f"Bearer {self.access_token}",
            "appkey": self.app_key,
            "appsecret": self.app_secret,
            "tr_id": tr_id,
            "custtype": "P"
        }
        
        body = {
            "CANO": self.account_number,
            "ACNT_PRDT_CD": "01",
            "PDNO": stock_code,
            "ORD_DVSN": "01",  # Market order
            "ORD_QTY": str(quantity),
            "ORD_UNPR": str(price),
            "CTAC_TLNO": "",
            "SLL_TYPE": "01",
            "ALGO_NO": ""
        }
        
        async with aiohttp.ClientSession() as session:
            async with session.post(url, headers=headers, json=body) as response:
                if response.status == 200:
                    data = await response.json()
                    if data.get('rt_cd') == '0':
                        logger.info(f"✅ Order placed: {order_type} {quantity} shares of {stock_code}")
                        return True
                    else:
                        logger.error(f"❌ Order failed: {data.get('msg1')}")
                        return False
                return False
    
    def get_current_session(self) -> str:
        """Determine current trading session"""
        now = datetime.now().time()
        
        if time(9, 0) <= now < time(10, 30):
            return "opening"
        elif time(10, 30) <= now < time(14, 0):
            return "midday"
        elif time(14, 0) <= now <= time(15, 20):
            return "closing"
        else:
            return "after_hours"
    
    async def generate_signal(self, stock_code: str, market_data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Generate trading signal based on real market data"""
        
        session = self.get_current_session()
        if session == "after_hours":
            return None
        
        current_price = market_data["current_price"]
        change_rate = abs(market_data["change_rate"])
        volume = market_data["volume"]
        vwap = market_data["vwap"]
        
        # Calculate VWAP distance
        vwap_distance = abs(current_price - vwap) / vwap if vwap > 0 else 1.0
        
        # VWAP quality check
        if vwap_distance > 0.035:  # More than 3.5% from VWAP
            return None
        
        # Session-specific signal generation
        signal_generated = False
        
        if session == "opening" and change_rate > 1.0 and volume > 500000:
            signal_generated = True
        elif session == "midday" and 0.5 < change_rate < 2.0:
            signal_generated = True
        elif session == "closing" and volume > 1000000:  # High volume in closing
            signal_generated = True
        
        if not signal_generated:
            return None
        
        # Determine signal quality
        if vwap_distance <= 0.015:
            quality_tier = "premium"
            expected_win_rate = 0.62
        elif vwap_distance <= 0.025:
            quality_tier = "high"
            expected_win_rate = 0.58
        elif vwap_distance <= 0.035:
            quality_tier = "standard"
            expected_win_rate = 0.52
        else:
            return None
        
        # Calculate position size
        base_sizes = {
            "opening": 0.030 * self.position_scaling,
            "midday": 0.025 * self.position_scaling,
            "closing": 0.045 * self.position_scaling  # Largest for closing
        }
        
        position_size = base_sizes.get(session, 0.025)
        
        return {
            "stock_code": stock_code,
            "session": session,
            "current_price": current_price,
            "vwap": vwap,
            "vwap_distance": vwap_distance,
            "quality_tier": quality_tier,
            "expected_win_rate": expected_win_rate,
            "position_size": position_size,
            "signal_strength": change_rate,
            "volume": volume
        }
    
    async def execute_trade(self, signal: Dict[str, Any]):
        """Execute trade based on signal"""
        
        # Calculate position details
        position_value = self.initial_capital * signal["position_size"]
        quantity = int(position_value / signal["current_price"])
        
        if quantity <= 0:
            return
        
        # Place order
        success = await self.place_order(
            stock_code=signal["stock_code"],
            quantity=quantity,
            price=signal["current_price"],
            order_type="buy"
        )
        
        if success:
            # Track position
            self.open_positions[signal["stock_code"]] = {
                "entry_price": signal["current_price"],
                "quantity": quantity,
                "entry_time": datetime.now(),
                "session": signal["session"],
                "stop_loss": signal["current_price"] * 0.985,  # 1.5% stop
                "profit_target": signal["current_price"] * 1.02  # 2% target
            }
            
            logger.info(f"📈 Trade executed: {signal['stock_code']} "
                       f"{signal['quality_tier']} {signal['position_size']:.1%} position")
    
    async def monitor_positions(self):
        """Monitor open positions for exit signals"""
        
        for stock_code, position in list(self.open_positions.items()):
            market_data = await self.get_current_price(stock_code)
            
            if not market_data:
                continue
            
            current_price = market_data["current_price"]
            
            # Check exit conditions
            should_exit = False
            
            if current_price <= position["stop_loss"]:
                should_exit = True
                logger.info(f"🛑 Stop loss triggered for {stock_code}")
            elif current_price >= position["profit_target"]:
                should_exit = True
                logger.info(f"🎯 Profit target reached for {stock_code}")
            
            if should_exit:
                # Place sell order
                await self.place_order(
                    stock_code=stock_code,
                    quantity=position["quantity"],
                    price=current_price,
                    order_type="sell"
                )
                
                # Remove from positions
                del self.open_positions[stock_code]
    
    async def run_trading_system(self):
        """Main trading loop"""
        
        logger.info("🚀 Starting Korea Investment Live Trading System")
        logger.info(f"📊 Initial Capital: {self.initial_capital:,} KRW")
        logger.info(f"📈 Target Stocks: {list(self.target_stocks.keys())}")
        
        # Authenticate
        if not await self.authenticate():
            logger.error("Authentication failed - exiting")
            return
        
        # Main trading loop
        while True:
            try:
                session = self.get_current_session()
                
                if session != "after_hours":
                    # Generate signals for each stock
                    for stock_code, stock_info in self.target_stocks.items():
                        if not stock_info["enabled"]:
                            continue
                        
                        # Get market data
                        market_data = await self.get_current_price(stock_code)
                        if not market_data:
                            continue
                        
                        # Generate signal
                        signal = await self.generate_signal(stock_code, market_data)
                        
                        if signal and stock_code not in self.open_positions:
                            await self.execute_trade(signal)
                    
                    # Monitor existing positions
                    await self.monitor_positions()
                    
                    # Log status
                    logger.info(f"💼 Open positions: {len(self.open_positions)}")
                
                # Wait 30 seconds before next cycle
                await asyncio.sleep(30)
                
            except KeyboardInterrupt:
                logger.info("🛑 Trading stopped by user")
                break
            except Exception as e:
                logger.error(f"❌ Error in trading loop: {e}")
                await asyncio.sleep(60)

async def main():
    system = KITradingSystem()
    await system.run_trading_system()

if __name__ == "__main__":
    asyncio.run(main())