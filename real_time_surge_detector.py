#!/usr/bin/env python3
"""
Real-Time Ha Seung-hoon Surge Stock Detection System
Monitors Korean market for volume surges and trading opportunities in real-time
"""

import asyncio
import aiohttp
import logging
import os
import json
import time
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional
from dataclasses import dataclass, asdict
from dotenv import load_dotenv
import pandas as pd
import numpy as np

# Load environment
load_dotenv()

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(f'surge_detection_{datetime.now().strftime("%Y%m%d")}.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

@dataclass
class SurgeAlert:
    """Real-time surge alert data structure"""
    timestamp: datetime
    stock_code: str
    stock_name: str
    current_price: int
    volume_surge: float
    change_rate: float
    vwap_distance: float
    signal_quality: str
    expected_win_rate: float
    session: str
    alert_type: str
    market_cap: int
    volume: int
    
    def to_dict(self):
        return asdict(self)

class RealTimeSurgeDetector:
    """Ha Seung-hoon Real-Time Surge Detection Engine"""
    
    def __init__(self):
        # KI API Configuration
        self.app_key = os.getenv('KI_APP_KEY')
        self.app_secret = os.getenv('KI_APP_SECRET')
        self.base_url = os.getenv('KI_BASE_URL')
        self.access_token = None
        
        # Monitoring Configuration
        self.monitoring_interval = 30  # seconds
        self.surge_threshold_critical = 10.0   # 1000% volume surge
        self.surge_threshold_high = 5.0        # 500% volume surge  
        self.surge_threshold_moderate = 3.0    # 300% volume surge
        
        # Korean Market Universe - Day Trading Optimized Mid-Caps
        self.monitoring_universe = {

            # Very High Volatility
            "376300": "디어유",  # 이커머스 - ₩8,200
            "247540": "에코프로비엠",  # 2차전지 - ₩180,000
            "122870": "와이지엔터테인먼트",  # 엔터 - ₩42,000
            "112040": "위메이드",  # 게임 - ₩45,000
            "214450": "파마리서치",  # 바이오 - ₩125,000

            # High Volatility
            "251270": "넷마블",  # 게임 - ₩52,000
            "078600": "대주전자재료",  # 2차전지 - ₩125,000
            "336260": "두산에너빌리티",  # 원자력 - ₩15,500
            "328130": "루닛",  # 바이오AI - ₩42,000
            "100120": "뷰웍스",  # 소프트웨어 - ₩25,000
            "041510": "에스엠",  # 엔터 - ₩89,000
            "086520": "에코프로",  # 2차전지 - ₩95,000
            "450080": "에코프로머티리얼즈",  # 2차전지 - ₩85,000
            "036570": "엔씨소프트",  # 게임 - ₩285,000
            "039030": "이오테크닉스",  # 반도체장비 - ₩185,000
            "950140": "잉글우드랩",  # 바이오 - ₩23,000
            "060280": "큐렉소",  # 플랫폼 - ₩12,500
            "263750": "펄어비스",  # 게임 - ₩38,000
            "334970": "프레스티지바이오로직스",  # 바이오 - ₩8,500
            "067310": "하나마이크론",  # 전자부품 - ₩28,000
            "352820": "하이브",  # 엔터 - ₩185,000

            # Medium Volatility
            "000990": "DB하이텍",  # 반도체 - ₩42,000
            "114090": "GKL",  # 카지노 - ₩8,500
            "267260": "HD현대일렉트릭",  # 전기장비 - ₩85,000
            "095340": "ISC",  # 반도체 - ₩52,000
            "108230": "파워로직스",  # 반도체 - ₩8,500
            "034830": "한국토지신탁",  # 부동산 - ₩2,800
        }
        
        # Historical volume cache
        self.volume_history = {}
        self.price_history = {}
        self.last_update = {}
        
        # Alert management
        self.active_alerts = []
        self.alert_cooldown = {}  # Prevent duplicate alerts
        self.cooldown_period = 300  # 5 minutes
        
    async def authenticate(self):
        """Authenticate with KI API"""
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
                    logger.info("🔑 KI API authentication successful")
                    return True
                else:
                    logger.error(f"❌ Authentication failed: {response.status}")
                    return False
    
    async def get_real_time_data(self, stock_code: str) -> Optional[Dict[str, Any]]:
        """Get real-time stock data for surge detection"""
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
        
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(url, headers=headers, params=params) as response:
                    if response.status == 200:
                        data = await response.json()
                        output = data.get('output', {})
                        
                        # Safe conversion with fallback for after-hours data
                        def safe_int(value, default=0):
                            try:
                                return int(float(value)) if value else default
                            except (ValueError, TypeError):
                                return default
                        
                        def safe_float(value, default=0.0):
                            try:
                                return float(value) if value else default
                            except (ValueError, TypeError):
                                return default
                        
                        return {
                            "stock_code": stock_code,
                            "current_price": safe_int(output.get('stck_prpr', 0)),
                            "change_rate": safe_float(output.get('prdy_ctrt', 0)),
                            "volume": safe_int(output.get('acml_vol', 0)),
                            "high": safe_int(output.get('stck_hgpr', 0)),
                            "low": safe_int(output.get('stck_lwpr', 0)),
                            "open": safe_int(output.get('stck_oprc', 0)),
                            "prev_close": safe_int(output.get('stck_sdpr', 0)),
                            "vwap": safe_int(output.get('wghn_avrg_stck_prc', 0)),
                            "market_cap": safe_int(output.get('hts_avls', 0)) * 100000000,
                            "volume_ratio": safe_float(output.get('vol_tnrt', 0)),
                            "timestamp": datetime.now()
                        }
                    return None
        except Exception as e:
            logger.error(f"Error getting data for {stock_code}: {e}")
            return None
    
    def calculate_volume_surge(self, stock_code: str, current_volume: int) -> float:
        """Calculate volume surge vs historical average"""
        if stock_code not in self.volume_history:
            # Initialize with current volume
            self.volume_history[stock_code] = [current_volume]
            return 1.0
        
        history = self.volume_history[stock_code]
        
        # Calculate average of last 20 data points (historical average)
        avg_volume = np.mean(history[-20:]) if len(history) >= 20 else np.mean(history)
        
        # Update history (keep last 50 data points)
        history.append(current_volume)
        if len(history) > 50:
            history.pop(0)
        
        return current_volume / avg_volume if avg_volume > 0 else 1.0
    
    def calculate_vwap_distance(self, current_price: int, vwap: int) -> float:
        """Calculate distance from VWAP"""
        if vwap <= 0:
            return 1.0
        return abs(current_price - vwap) / vwap
    
    def assess_signal_quality(self, volume_surge: float, vwap_distance: float, 
                            change_rate: float, session: str) -> tuple:
        """Assess Ha Seung-hoon signal quality"""
        
        # Base quality from VWAP distance
        if vwap_distance <= 0.015:
            quality = "PREMIUM"
            win_rate = 0.62
        elif vwap_distance <= 0.025:
            quality = "HIGH"
            win_rate = 0.58
        elif vwap_distance <= 0.035:
            quality = "STANDARD"
            win_rate = 0.52
        else:
            quality = "POOR"
            win_rate = 0.40
        
        # Boost quality for exceptional volume surges
        if volume_surge >= 10.0:
            if quality == "STANDARD":
                quality = "HIGH"
                win_rate = 0.58
            elif quality == "HIGH":
                quality = "PREMIUM"
                win_rate = 0.65
        
        # Session-specific adjustments
        if session == "closing" and volume_surge >= 5.0:
            win_rate += 0.05  # Closing session bonus
        
        return quality, win_rate
    
    def get_current_session(self) -> str:
        """Determine current trading session"""
        now = datetime.now().time()
        
        if datetime.now().weekday() >= 5:  # Weekend
            return "closed"
        
        from datetime import time
        if time(9, 0) <= now < time(10, 30):
            return "opening"
        elif time(10, 30) <= now < time(14, 0):
            return "midday"
        elif time(14, 0) <= now <= time(15, 20):
            return "closing"
        else:
            return "after_hours"
    
    def should_alert(self, stock_code: str, volume_surge: float, 
                    vwap_distance: float, change_rate: float) -> bool:
        """Determine if surge meets Ha Seung-hoon criteria for alert"""
        
        # Check cooldown
        if stock_code in self.alert_cooldown:
            if time.time() - self.alert_cooldown[stock_code] < self.cooldown_period:
                return False
        
        # Ha Seung-hoon criteria
        criteria_met = (
            volume_surge >= self.surge_threshold_moderate and
            vwap_distance <= 0.050 and  # Within 5% of VWAP
            abs(change_rate) >= 1.0     # At least 1% price movement
        )
        
        return criteria_met
    
    async def create_surge_alert(self, stock_data: Dict[str, Any], 
                               volume_surge: float) -> SurgeAlert:
        """Create surge alert with full analysis"""
        
        stock_code = stock_data["stock_code"]
        current_price = stock_data["current_price"]
        vwap = stock_data["vwap"]
        change_rate = stock_data["change_rate"]
        
        vwap_distance = self.calculate_vwap_distance(current_price, vwap)
        session = self.get_current_session()
        quality, win_rate = self.assess_signal_quality(
            volume_surge, vwap_distance, change_rate, session
        )
        
        # Determine alert type
        if volume_surge >= self.surge_threshold_critical:
            alert_type = "CRITICAL_SURGE"
        elif volume_surge >= self.surge_threshold_high:
            alert_type = "HIGH_SURGE"
        else:
            alert_type = "MODERATE_SURGE"
        
        alert = SurgeAlert(
            timestamp=datetime.now(),
            stock_code=stock_code,
            stock_name=self.monitoring_universe.get(stock_code, "Unknown"),
            current_price=current_price,
            volume_surge=volume_surge,
            change_rate=change_rate,
            vwap_distance=vwap_distance,
            signal_quality=quality,
            expected_win_rate=win_rate,
            session=session,
            alert_type=alert_type,
            market_cap=stock_data["market_cap"],
            volume=stock_data["volume"]
        )
        
        return alert
    
    def log_surge_alert(self, alert: SurgeAlert):
        """Log and display surge alert"""
        
        # Set cooldown
        self.alert_cooldown[alert.stock_code] = time.time()
        
        # Log alert
        logger.info("=" * 80)
        logger.info(f"🚨 {alert.alert_type}: {alert.stock_code} ({alert.stock_name})")
        logger.info("=" * 80)
        logger.info(f"⏰ Time: {alert.timestamp.strftime('%H:%M:%S')}")
        logger.info(f"📊 Price: {alert.current_price:,} KRW ({alert.change_rate:+.2f}%)")
        logger.info(f"📈 Volume Surge: {alert.volume_surge:.1f}x")
        logger.info(f"🎯 VWAP Distance: {alert.vwap_distance:.2%}")
        logger.info(f"⭐ Signal Quality: {alert.signal_quality}")
        logger.info(f"🎲 Expected Win Rate: {alert.expected_win_rate:.1%}")
        logger.info(f"🕐 Session: {alert.session.upper()}")
        logger.info(f"💰 Market Cap: {alert.market_cap/1e11:.1f}조")
        logger.info(f"📊 Volume: {alert.volume:,}")
        
        # Session-specific recommendations
        if alert.session == "closing":
            logger.info("💡 CLOSING SESSION: Consider larger position size")
        elif alert.session == "opening":
            logger.info("💡 OPENING SESSION: Quick profit target recommended")
        
        logger.info("=" * 80)
        
        # Add to active alerts
        self.active_alerts.append(alert)
        
        # Keep only last 50 alerts
        if len(self.active_alerts) > 50:
            self.active_alerts.pop(0)
    
    async def save_alerts_to_file(self):
        """Save alerts to JSON file for analysis"""
        if not self.active_alerts:
            return
            
        filename = f"surge_alerts_{datetime.now().strftime('%Y%m%d')}.json"
        
        alerts_data = [alert.to_dict() for alert in self.active_alerts]
        
        # Convert datetime objects to strings for JSON serialization
        for alert_data in alerts_data:
            alert_data['timestamp'] = alert_data['timestamp'].isoformat()
        
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(alerts_data, f, indent=2, ensure_ascii=False)
        
        logger.info(f"💾 Saved {len(alerts_data)} alerts to {filename}")
    
    async def monitor_single_stock(self, stock_code: str):
        """Monitor a single stock for surges"""
        try:
            # Get real-time data
            stock_data = await self.get_real_time_data(stock_code)
            if not stock_data:
                return
            
            current_volume = stock_data["volume"]
            current_price = stock_data["current_price"]
            change_rate = stock_data["change_rate"]
            vwap = stock_data["vwap"]
            
            # Calculate volume surge
            volume_surge = self.calculate_volume_surge(stock_code, current_volume)
            vwap_distance = self.calculate_vwap_distance(current_price, vwap)
            
            # Check if alert criteria met
            if self.should_alert(stock_code, volume_surge, vwap_distance, change_rate):
                alert = await self.create_surge_alert(stock_data, volume_surge)
                self.log_surge_alert(alert)
            
            # Update tracking
            self.last_update[stock_code] = datetime.now()
            
        except Exception as e:
            logger.error(f"Error monitoring {stock_code}: {e}")
    
    async def run_monitoring_cycle(self):
        """Run one complete monitoring cycle"""
        session = self.get_current_session()
        
        if session in ["closed", "after_hours"]:
            logger.info(f"🌙 Market closed ({session}) - monitoring paused")
            return
        
        logger.info(f"🔍 Monitoring cycle - Session: {session.upper()}")
        
        # Monitor all stocks in parallel
        tasks = []
        for stock_code in self.monitoring_universe.keys():
            task = self.monitor_single_stock(stock_code)
            tasks.append(task)
        
        await asyncio.gather(*tasks, return_exceptions=True)
        
        # Save alerts periodically
        if len(self.active_alerts) > 0:
            await self.save_alerts_to_file()
    
    async def run_real_time_monitoring(self):
        """Main real-time monitoring loop"""
        logger.info("🚀 Starting Ha Seung-hoon Real-Time Surge Detection")
        logger.info(f"📊 Monitoring {len(self.monitoring_universe)} stocks")
        logger.info(f"⏱️ Update interval: {self.monitoring_interval} seconds")
        logger.info(f"🎯 Surge thresholds: {self.surge_threshold_moderate}x / {self.surge_threshold_high}x / {self.surge_threshold_critical}x")
        logger.info("=" * 80)
        
        # Authenticate
        if not await self.authenticate():
            logger.error("❌ Authentication failed - cannot start monitoring")
            return
        
        # Main monitoring loop
        while True:
            try:
                cycle_start = time.time()
                
                await self.run_monitoring_cycle()
                
                # Calculate sleep time to maintain interval
                cycle_duration = time.time() - cycle_start
                sleep_time = max(0, self.monitoring_interval - cycle_duration)
                
                if sleep_time > 0:
                    await asyncio.sleep(sleep_time)
                else:
                    logger.warning(f"⚠️ Monitoring cycle took {cycle_duration:.1f}s (>{self.monitoring_interval}s)")
                
            except KeyboardInterrupt:
                logger.info("🛑 Monitoring stopped by user")
                break
            except Exception as e:
                logger.error(f"❌ Error in monitoring loop: {e}")
                await asyncio.sleep(60)  # Wait 1 minute before retrying

async def main():
    """Run the real-time surge detection system"""
    detector = RealTimeSurgeDetector()
    await detector.run_real_time_monitoring()

if __name__ == "__main__":
    asyncio.run(main())