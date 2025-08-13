#!/usr/bin/env python3
"""
Ha Seung-hoon Stock Screening System
Based on his proven surge stock detection methodology

Core Principles:
1. 급등주 포착 (Surge Stock Detection)
2. Moving Average Golden Cross
3. Volume Breakout Algorithm
4. Technical Indicator Combinations
5. Day Trading Volume Criteria
"""

import asyncio
import aiohttp
import logging
import os
import json
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional, Tuple
from dotenv import load_dotenv

# Load environment
load_dotenv()

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class HaSeungHoonScreener:
    """Ha Seung-hoon's proven stock screening methodology"""
    
    def __init__(self):
        # KI API Configuration
        self.app_key = os.getenv('KI_APP_KEY')
        self.app_secret = os.getenv('KI_APP_SECRET')
        self.base_url = os.getenv('KI_BASE_URL')
        self.access_token = None
        
        # Screening Universe (expandable)
        self.kospi_top_50 = [
            "005930", "000660", "035420", "207940", "006400",  # Samsung group + tech
            "051910", "028260", "068270", "035720", "003670",  # Large caps
            "096770", "034020", "015760", "018260", "032830",  # Mid caps
            "066570", "009150", "017670", "030200", "010950",  # Industrial
            "011170", "086790", "180640", "047810", "361610",  # Financial
            "003490", "012330", "024110", "009830", "000270",  # Consumer
            "316140", "004170", "001570", "323410", "010140",  # Materials
            "036570", "011780", "000100", "267250", "021240",  # Utilities
            "029780", "069960", "042700", "034730", "003550",  # Energy
            "138040", "000880", "105560", "097950", "071050"   # Others
        ]
        
        # Ha Seung-hoon Screening Criteria (Adjusted for testing)
        self.screening_criteria = {
            # Volume Surge Detection (핵심!)
            "volume_surge_threshold": 3.0,      # 300% volume surge (more realistic)
            "min_daily_volume": 500_000,        # Reduced to 500K shares/day
            
            # Moving Average Criteria (Relaxed for testing)
            "above_ma20": False,                 # Not required (market may be down)
            "above_ma20_weekly": False,          # Not required 
            "golden_cross_5_20": False,          # Not required
            "golden_cross_20_60": False,         # Not required
            
            # Price Movement Criteria
            "min_price": 1000,                  # Minimum 1,000 KRW (avoid penny stocks)
            "max_price": 1_000_000,             # Maximum 1M KRW
            "daily_volatility_min": 0.01,       # Reduced to 1% daily movement
            "daily_volatility_max": 0.20,       # Increased to 20% daily movement
            
            # Technical Indicators (Relaxed)
            "macd_bullish": False,               # Not required
            "macd_golden_cross": False,          # Not required
            "stochastic_golden_cross": False,   # Not required
            "rsi_range": (20, 90),              # Wider RSI range
            
            # Market Cap & Liquidity
            "min_market_cap": 50_000_000_000,   # Reduced to 50B KRW minimum
            "top_volume_count": 40,              # Top 40 by volume (Ha's criteria)
            
            # Session-Specific Filters
            "premarket_gap_up": 0.005,           # 0.5% gap up minimum
            "intraday_momentum": False,          # Not required for testing
        }
    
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
                    logger.info("✅ KI API authenticated for screening")
                    return True
                else:
                    logger.error(f"❌ Authentication failed: {response.status}")
                    return False
    
    async def get_stock_data(self, stock_code: str) -> Optional[Dict[str, Any]]:
        """Get comprehensive stock data for screening"""
        
        # Current price data
        price_data = await self._get_current_price(stock_code)
        if not price_data:
            return None
        
        # Historical data for moving averages
        historical_data = await self._get_historical_data(stock_code, 60)  # 60 days
        if not historical_data:
            logger.warning(f"No historical data for {stock_code}")
            # Return basic data without technical indicators
            return {
                **price_data,
                "avg_historical_volume": price_data.get("volume", 1),  # Use current volume as fallback
                "stock_code": stock_code
            }
        
        # Calculate technical indicators
        technical_data = self._calculate_technical_indicators(historical_data)
        
        return {
            **price_data,
            **technical_data,
            "stock_code": stock_code
        }
    
    async def _get_current_price(self, stock_code: str) -> Optional[Dict[str, Any]]:
        """Get current stock price and volume"""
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
                        "prev_close": int(output.get('stck_sdpr', 0)),
                        "market_cap": int(output.get('hts_avls', 0)) * 100000000,  # 억 단위 변환
                        "volume_ratio": float(output.get('vol_tnrt', 0))
                    }
                return None
    
    async def _get_historical_data(self, stock_code: str, days: int) -> Optional[List[Dict[str, Any]]]:
        """Get historical price data for technical analysis"""
        url = f"{self.base_url}/uapi/domestic-stock/v1/quotations/inquire-daily-price"
        
        headers = {
            "Content-Type": "application/json; charset=utf-8",
            "authorization": f"Bearer {self.access_token}",
            "appkey": self.app_key,
            "appsecret": self.app_secret,
            "tr_id": "FHKST01010400"
        }
        
        params = {
            "fid_cond_mrkt_div_code": "J",
            "fid_input_iscd": stock_code,
            "fid_org_adj_prc": "1",  # Adjusted price
            "fid_period_div_code": "D"  # Daily
        }
        
        async with aiohttp.ClientSession() as session:
            async with session.get(url, headers=headers, params=params) as response:
                if response.status == 200:
                    data = await response.json()
                    output = data.get('output', [])
                    
                    logger.info(f"Historical data for {stock_code}: {len(output)} records")
                    
                    historical_data = []
                    for item in output[:days]:  # Last N days
                        historical_data.append({
                            "date": item.get('stck_bsop_date'),
                            "close": int(item.get('stck_clpr', 0)),
                            "open": int(item.get('stck_oprc', 0)),
                            "high": int(item.get('stck_hgpr', 0)),
                            "low": int(item.get('stck_lwpr', 0)),
                            "volume": int(item.get('acml_vol', 0))
                        })
                    
                    return historical_data
                else:
                    logger.error(f"Historical data failed for {stock_code}: {response.status}")
                    return None
    
    def _calculate_technical_indicators(self, historical_data: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Calculate Ha Seung-hoon's key technical indicators"""
        
        if len(historical_data) < 20:  # Need at least 20 days for MA20
            return {}
        
        # Convert to pandas for easier calculation
        df = pd.DataFrame(historical_data)
        df = df.sort_values('date')  # Ensure chronological order
        
        # Moving Averages (핵심 지표)
        df['ma5'] = df['close'].rolling(window=5).mean()
        df['ma20'] = df['close'].rolling(window=20).mean()
        # Use available data for MA60 (might be less than 60 days)
        ma60_window = min(60, len(historical_data))
        df['ma60'] = df['close'].rolling(window=ma60_window).mean()
        
        # Volume Analysis (급등주 핵심) - Fix calculation
        volume_ma20 = df['volume'].rolling(window=20).mean()
        avg_historical_volume = volume_ma20.iloc[-1] if len(volume_ma20) > 0 and volume_ma20.iloc[-1] > 0 else 1
        
        # Volume surge calculation will be done with current volume in main function
        # This is just the historical average for reference
        
        # Golden Cross Detection
        current_ma5 = df['ma5'].iloc[-1]
        current_ma20 = df['ma20'].iloc[-1]
        current_ma60 = df['ma60'].iloc[-1]
        prev_ma5 = df['ma5'].iloc[-2]
        prev_ma20 = df['ma20'].iloc[-2]
        
        golden_cross_5_20 = (current_ma5 > current_ma20) and (prev_ma5 <= prev_ma20)
        golden_cross_20_60 = (current_ma20 > current_ma60)
        
        # MACD Calculation
        ema12 = df['close'].ewm(span=12).mean()
        ema26 = df['close'].ewm(span=26).mean()
        macd_line = ema12 - ema26
        signal_line = macd_line.ewm(span=9).mean()
        macd_histogram = macd_line - signal_line
        
        macd_bullish = macd_line.iloc[-1] > 0
        macd_golden_cross = (macd_line.iloc[-1] > signal_line.iloc[-1]) and (macd_line.iloc[-2] <= signal_line.iloc[-2])
        
        # RSI Calculation
        delta = df['close'].diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
        rs = gain / loss
        rsi = 100 - (100 / (1 + rs))
        current_rsi = rsi.iloc[-1]
        
        # Stochastic Oscillator
        lowest_low = df['low'].rolling(window=14).min()
        highest_high = df['high'].rolling(window=14).max()
        k_percent = 100 * ((df['close'] - lowest_low) / (highest_high - lowest_low))
        d_percent = k_percent.rolling(window=3).mean()
        
        stochastic_golden_cross = k_percent.iloc[-1] > d_percent.iloc[-1]
        
        # Price Position Analysis
        current_price = df['close'].iloc[-1]
        above_ma20 = current_price > current_ma20
        above_ma20_weekly = current_price > df['close'].rolling(window=100).mean().iloc[-1]  # Approximate weekly MA
        
        return {
            "ma5": current_ma5,
            "ma20": current_ma20,
            "ma60": current_ma60,
            "avg_historical_volume": avg_historical_volume,  # For volume surge calculation
            "golden_cross_5_20": golden_cross_5_20,
            "golden_cross_20_60": golden_cross_20_60,
            "above_ma20": above_ma20,
            "above_ma20_weekly": above_ma20_weekly,
            "macd_line": macd_line.iloc[-1],
            "signal_line": signal_line.iloc[-1],
            "macd_bullish": macd_bullish,
            "macd_golden_cross": macd_golden_cross,
            "rsi": current_rsi,
            "stochastic_k": k_percent.iloc[-1],
            "stochastic_d": d_percent.iloc[-1],
            "stochastic_golden_cross": stochastic_golden_cross
        }
    
    def apply_ha_seunghoon_filters(self, stock_data: Dict[str, Any]) -> Tuple[bool, Dict[str, Any]]:
        """Apply Ha Seung-hoon's proven screening filters"""
        
        criteria = self.screening_criteria
        stock_code = stock_data["stock_code"]
        score = 0
        max_score = 15  # Total possible points
        reasons = []
        
        # 1. Volume Surge Filter (가장 중요! - 4점)
        # Calculate actual volume surge using current volume vs historical average
        current_volume = stock_data.get("volume", 0)
        avg_historical_volume = stock_data.get("avg_historical_volume", 1)
        volume_surge = current_volume / avg_historical_volume if avg_historical_volume > 0 else 0
        
        if volume_surge >= criteria["volume_surge_threshold"]:
            score += 4
            reasons.append(f"🔥 Volume surge: {volume_surge:.1f}x")
        elif volume_surge >= 3.0:
            score += 2
            reasons.append(f"📈 Volume increase: {volume_surge:.1f}x")
        
        # 2. Moving Average Position (2점)
        if stock_data.get("above_ma20", False):
            score += 1
            reasons.append("✅ Above MA20")
        if stock_data.get("above_ma20_weekly", False):
            score += 1
            reasons.append("✅ Above weekly MA")
        
        # 3. Golden Cross Signals (3점)
        if stock_data.get("golden_cross_5_20", False):
            score += 2
            reasons.append("🌟 5/20 Golden Cross")
        if stock_data.get("golden_cross_20_60", False):
            score += 1
            reasons.append("✨ 20/60 Golden Cross")
        
        # 4. Technical Momentum (3점)
        if stock_data.get("macd_bullish", False):
            score += 1
            reasons.append("📊 MACD bullish")
        if stock_data.get("macd_golden_cross", False):
            score += 1
            reasons.append("🎯 MACD cross")
        if stock_data.get("stochastic_golden_cross", False):
            score += 1
            reasons.append("⚡ Stoch cross")
        
        # 5. Price & Volume Basics (3점)
        current_price = stock_data.get("current_price", 0)
        volume = stock_data.get("volume", 0)
        market_cap = stock_data.get("market_cap", 0)
        
        if criteria["min_price"] <= current_price <= criteria["max_price"]:
            score += 1
            reasons.append(f"💰 Good price: {current_price:,}")
        
        if volume >= criteria["min_daily_volume"]:
            score += 1
            reasons.append(f"📊 Good volume: {volume:,}")
        
        if market_cap >= criteria["min_market_cap"]:
            score += 1
            reasons.append(f"🏢 Large cap: {market_cap/1e11:.1f}조")
        
        # Scoring thresholds (Ha Seung-hoon's proven approach)
        if score >= 12:
            grade = "PREMIUM"  # 최고급 - 즉시 매수 고려
        elif score >= 9:
            grade = "HIGH"     # 고급 - 적극 고려
        elif score >= 6:
            grade = "STANDARD" # 표준 - 조건부 고려
        elif score >= 3:
            grade = "WATCH"    # 관심 - 지켜볼 종목
        else:
            grade = "REJECT"   # 거부 - 매수 금지
        
        passed = score >= 6  # Minimum threshold for consideration
        
        return passed, {
            "stock_code": stock_code,
            "score": score,
            "max_score": max_score,
            "grade": grade,
            "percentage": (score / max_score) * 100,
            "reasons": reasons,
            "volume_surge": volume_surge,
            "current_price": current_price,
            "market_cap": market_cap,
            "passed": passed
        }
    
    async def run_daily_screening(self) -> List[Dict[str, Any]]:
        """Run Ha Seung-hoon's daily stock screening"""
        
        logger.info("🔍 Starting Ha Seung-hoon Daily Stock Screening")
        logger.info("=" * 60)
        
        # Authenticate
        if not await self.authenticate():
            return []
        
        # Screen all stocks
        screened_stocks = []
        total_stocks = len(self.kospi_top_50)
        
        for i, stock_code in enumerate(self.kospi_top_50):
            try:
                logger.info(f"📊 Screening {stock_code} ({i+1}/{total_stocks})")
                
                # Get stock data
                stock_data = await self.get_stock_data(stock_code)
                if not stock_data:
                    continue
                
                # Apply Ha Seung-hoon filters
                passed, analysis = self.apply_ha_seunghoon_filters(stock_data)
                
                if passed:
                    screened_stocks.append(analysis)
                    logger.info(f"✅ {stock_code}: {analysis['grade']} "
                               f"({analysis['score']}/{analysis['max_score']}) - "
                               f"{analysis['volume_surge']:.1f}x volume")
                else:
                    # Debug why it failed
                    if analysis['score'] >= 3:  # Show promising stocks that didn't quite make it
                        logger.info(f"⚠️  {stock_code}: {analysis['grade']} "
                                   f"({analysis['score']}/{analysis['max_score']}) - "
                                   f"Volume: {analysis['volume_surge']:.1f}x, "
                                   f"Price: {analysis['current_price']:,}")
                    elif i < 3:  # Show first 3 for debugging  
                        logger.info(f"❌ {stock_code}: Score {analysis['score']}/15 - "
                                   f"Volume: {analysis['volume_surge']:.1f}x")
                        self.debug_screening_criteria(stock_data, analysis)
                
                # Rate limiting
                await asyncio.sleep(0.2)
                
            except Exception as e:
                logger.error(f"❌ Error screening {stock_code}: {e}")
                continue
        
        # Sort by score (best first)
        screened_stocks.sort(key=lambda x: x['score'], reverse=True)
        
        # Display results
        self._display_screening_results(screened_stocks)
        
        return screened_stocks
    
    def _display_screening_results(self, screened_stocks: List[Dict[str, Any]]):
        """Display Ha Seung-hoon screening results"""
        
        logger.info("=" * 80)
        logger.info("🎯 HA SEUNG-HOON DAILY SCREENING RESULTS")
        logger.info("=" * 80)
        
        if not screened_stocks:
            logger.info("❌ No stocks passed Ha Seung-hoon's criteria today")
            logger.info("💡 Consider lowering thresholds or expanding universe")
            return
        
        # Summary by grade
        grade_counts = {}
        for stock in screened_stocks:
            grade = stock['grade']
            grade_counts[grade] = grade_counts.get(grade, 0) + 1
        
        logger.info("📊 GRADE DISTRIBUTION:")
        for grade, count in sorted(grade_counts.items()):
            logger.info(f"   {grade}: {count} stocks")
        
        # Top picks
        logger.info("\n🌟 TOP PICKS (Ha Seung-hoon Method):")
        for i, stock in enumerate(screened_stocks[:5]):
            logger.info(f"\n{i+1}. {stock['stock_code']} - {stock['grade']}")
            logger.info(f"   Score: {stock['score']}/{stock['max_score']} ({stock['percentage']:.1f}%)")
            logger.info(f"   Price: {stock['current_price']:,} KRW")
            logger.info(f"   Volume Surge: {stock['volume_surge']:.1f}x")
            logger.info(f"   Reasons: {', '.join(stock['reasons'][:3])}")
        
        # Trading recommendations
        logger.info("\n💡 TRADING RECOMMENDATIONS:")
        premium_stocks = [s for s in screened_stocks if s['grade'] == 'PREMIUM']
        high_stocks = [s for s in screened_stocks if s['grade'] == 'HIGH']
        
        if premium_stocks:
            logger.info(f"🔥 IMMEDIATE BUY: {len(premium_stocks)} premium stocks")
            for stock in premium_stocks:
                logger.info(f"   → {stock['stock_code']} (Volume: {stock['volume_surge']:.1f}x)")
        
        if high_stocks:
            logger.info(f"📈 STRONG BUY: {len(high_stocks)} high-grade stocks")
            for stock in high_stocks:
                logger.info(f"   → {stock['stock_code']} (Score: {stock['score']}/15)")
    
    def debug_screening_criteria(self, stock_data: Dict[str, Any], analysis: Dict[str, Any]):
        """Debug why a stock passed or failed screening"""
        stock_code = stock_data["stock_code"]
        
        # Calculate volume surge for debugging
        current_volume = stock_data.get("volume", 0)
        avg_historical_volume = stock_data.get("avg_historical_volume", 1)
        volume_surge = current_volume / avg_historical_volume if avg_historical_volume > 0 else 0
        
        logger.info(f"\n🔍 DEBUG: {stock_code} Screening Analysis")
        logger.info(f"   Current Price: {stock_data.get('current_price', 0):,} KRW")
        logger.info(f"   Current Volume: {current_volume:,}")
        logger.info(f"   Avg Historical Volume: {avg_historical_volume:,.0f}")
        logger.info(f"   Volume Surge: {volume_surge:.1f}x")
        logger.info(f"   Market Cap: {stock_data.get('market_cap', 0)/1e11:.1f}조")
        logger.info(f"   Score: {analysis['score']}/15 ({analysis['grade']})")
        logger.info(f"   Reasons: {', '.join(analysis['reasons'])}")
        
        # Show what's missing for higher score
        missing = []
        if volume_surge < 3.0:
            missing.append(f"Volume surge only {volume_surge:.1f}x (need 3.0x)")
        if stock_data.get('current_price', 0) < 1000:
            missing.append(f"Price too low: {stock_data.get('current_price', 0):,}")
        if current_volume < 500000:
            missing.append(f"Volume too low: {current_volume:,}")
        
        if missing:
            logger.info(f"   Missing: {', '.join(missing[:2])}")  # Show top 2
    
    async def get_intraday_surge_alerts(self) -> List[Dict[str, Any]]:
        """Real-time surge detection during trading hours"""
        
        surge_alerts = []
        
        for stock_code in self.kospi_top_50:
            try:
                stock_data = await self.get_stock_data(stock_code)
                if not stock_data:
                    continue
                
                volume_surge = stock_data.get("volume_surge", 0)
                change_rate = abs(stock_data.get("change_rate", 0))
                
                # Ha Seung-hoon surge criteria
                if volume_surge >= 5.0 and change_rate >= 2.0:
                    surge_alerts.append({
                        "stock_code": stock_code,
                        "volume_surge": volume_surge,
                        "change_rate": change_rate,
                        "current_price": stock_data.get("current_price", 0),
                        "alert_time": datetime.now(),
                        "alert_type": "VOLUME_SURGE"
                    })
                
            except Exception as e:
                continue
        
        return surge_alerts

async def main():
    """Run Ha Seung-hoon screening demo"""
    screener = HaSeungHoonScreener()
    
    logger.info("🇰🇷 Ha Seung-hoon Stock Screening System")
    logger.info("Based on proven surge stock detection methodology")
    
    # Run daily screening
    results = await screener.run_daily_screening()
    
    # Save results
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"ha_seunghoon_screening_{timestamp}.json"
    
    with open(filename, 'w', encoding='utf-8') as f:
        json.dump(results, f, indent=2, ensure_ascii=False, default=str)
    
    logger.info(f"\n💾 Screening results saved: {filename}")

if __name__ == "__main__":
    asyncio.run(main())