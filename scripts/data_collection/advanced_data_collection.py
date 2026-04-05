#!/usr/bin/env python3
"""
Advanced Historical Data Collection
- Try different API approaches for maximum historical depth
- Implement pagination and chunking strategies
- Test intraday data collection (minutes)
"""

import asyncio
import sys
from pathlib import Path
from datetime import datetime, timedelta
import json

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / "src"))

from src.utils.config_manager import ConfigManager
from src.api.korea_investment.rest_client import KoreaInvestmentClient


class AdvancedDataCollector:
    """Advanced data collection with multiple strategies"""
    
    def __init__(self, client):
        self.client = client
        
    async def try_pagination_approach(self, symbol: str, target_years: int = 15):
        """Try collecting data in chunks using pagination"""
        print(f"🔄 Attempting Pagination Collection (Target: {target_years} years)")
        
        all_candles = []
        current_date = datetime.now()
        start_date = current_date - timedelta(days=target_years * 365)
        
        # Try collecting in 100-day chunks
        chunk_days = 100
        chunks_collected = 0
        
        while start_date < current_date and chunks_collected < 50:  # Safety limit
            chunk_end = min(start_date + timedelta(days=chunk_days), current_date)
            
            print(f"   📊 Chunk {chunks_collected + 1}: {start_date.strftime('%Y-%m-%d')} to {chunk_end.strftime('%Y-%m-%d')}")
            
            try:
                params = {
                    "fid_cond_mrkt_div_code": "J",
                    "fid_input_iscd": symbol,
                    "fid_input_date_1": start_date.strftime('%Y%m%d'),
                    "fid_input_date_2": chunk_end.strftime('%Y%m%d'),
                    "fid_period_div_code": "D",
                    "fid_org_adj_prc": "1"
                }
                
                data = await self.client._make_request(
                    "GET",
                    self.client.endpoints["daily_candles"],
                    self.client.tr_ids["daily_candles"],
                    params=params
                )
                
                # Process response
                if isinstance(data, list):
                    chunk_candles = data
                elif isinstance(data, dict):
                    chunk_candles = data.get("output2", data.get("output", []))
                else:
                    chunk_candles = []
                
                if chunk_candles:
                    all_candles.extend(chunk_candles)
                    print(f"      ✅ Got {len(chunk_candles)} records")
                else:
                    print(f"      ❌ No data for this chunk")
                
                chunks_collected += 1
                start_date = chunk_end + timedelta(days=1)
                
                # Rate limiting
                await asyncio.sleep(7)  # Conservative delay
                
            except Exception as e:
                print(f"      ❌ Chunk failed: {e}")
                break
        
        print(f"   📊 Total collected: {len(all_candles)} records across {chunks_collected} chunks")
        return all_candles
    
    async def try_intraday_data(self, symbol: str):
        """Try collecting intraday (minute) data"""
        print(f"🕐 Attempting Intraday Data Collection")
        
        # KI API might have different endpoints for intraday data
        # Let's try common variations
        
        intraday_endpoints = [
            "/uapi/domestic-stock/v1/quotations/inquire-time-itemchartprice",  # Time chart
            "/uapi/domestic-stock/v1/quotations/inquire-daily-chartprice",     # Chart price
        ]
        
        # Different transaction IDs for intraday
        intraday_tr_ids = [
            "FHKST03010200",  # Time chart
            "FHKST03010100",  # Daily chart
        ]
        
        # Test different minute intervals
        intervals = ["1", "5", "15", "30", "60"]  # 1min, 5min, 15min, 30min, 1hour
        
        for endpoint, tr_id in zip(intraday_endpoints, intraday_tr_ids):
            for interval in intervals:
                try:
                    print(f"   🔍 Testing {interval}-minute data with {tr_id}...")
                    
                    params = {
                        "fid_cond_mrkt_div_code": "J",
                        "fid_input_iscd": symbol,
                        "fid_input_date_1": "",
                        "fid_input_date_2": "",
                        "fid_period_div_code": interval,
                        "fid_org_adj_prc": "1"
                    }
                    
                    data = await self.client._make_request(
                        "GET",
                        endpoint,
                        tr_id,
                        params=params
                    )
                    
                    if data:
                        print(f"      ✅ {interval}-minute endpoint working!")
                        return {'endpoint': endpoint, 'tr_id': tr_id, 'interval': interval, 'data': data}
                    
                    await asyncio.sleep(3)
                    
                except Exception as e:
                    print(f"      ❌ {interval}-minute failed: {e}")
                    continue
        
        print(f"   ❌ No intraday endpoints found")
        return None
    
    async def try_alternative_endpoints(self, symbol: str):
        """Try alternative API endpoints for historical data"""
        print(f"🔍 Testing Alternative Endpoints")
        
        # Alternative endpoints that might provide more data
        alternative_endpoints = [
            ("/uapi/domestic-stock/v1/quotations/inquire-daily-chartprice", "FHKST03010100"),
            ("/uapi/domestic-stock/v1/quotations/inquire-ccnl", "FHKST01010300"),
            ("/uapi/domestic-stock/v1/quotations/inquire-daily-overtimeitemchartprice", "FHKST03030600")
        ]
        
        for endpoint, tr_id in alternative_endpoints:
            try:
                print(f"   🔍 Testing {endpoint}...")
                
                params = {
                    "fid_cond_mrkt_div_code": "J", 
                    "fid_input_iscd": symbol,
                    "fid_input_date_1": "20200101",  # 5 years back
                    "fid_input_date_2": "20241231",
                    "fid_period_div_code": "D",
                    "fid_org_adj_prc": "1"
                }
                
                data = await self.client._make_request(
                    "GET",
                    endpoint,
                    tr_id, 
                    params=params
                )
                
                if data:
                    # Analyze response
                    if isinstance(data, list):
                        count = len(data)
                    elif isinstance(data, dict):
                        output_data = data.get("output2", data.get("output", data.get("output1", [])))
                        count = len(output_data) if isinstance(output_data, list) else 0
                    else:
                        count = 0
                    
                    print(f"      ✅ Alternative endpoint success! Got {count} records")
                    if count > 30:
                        print(f"      🎯 BREAKTHROUGH: More than 30 records!")
                        return {'endpoint': endpoint, 'tr_id': tr_id, 'data': data, 'count': count}
                
                await asyncio.sleep(3)
                
            except Exception as e:
                print(f"      ❌ Alternative endpoint failed: {e}")
                continue
        
        return None


async def comprehensive_data_investigation():
    """Run comprehensive investigation of KI API capabilities"""
    print("🚀 Comprehensive KI API Data Investigation")
    print("=" * 70)
    
    try:
        # Initialize
        config_manager = ConfigManager()
        config = config_manager.load_config()
        api_config = config['api']['korea_investment']
        
        client = KoreaInvestmentClient(
            app_key=api_config['app_key'],
            app_secret=api_config['app_secret'],
            account_no=api_config['account_no'],
            is_paper=api_config['is_paper']
        )
        
        await client.initialize()
        collector = AdvancedDataCollector(client)
        
        test_symbol = "005930"  # Samsung Electronics
        
        print(f"📊 Testing Symbol: {test_symbol} (삼성전자)")
        print("-" * 70)
        
        # Test 1: Pagination approach
        print(f"\n1️⃣ PAGINATION STRATEGY:")
        pagination_result = await collector.try_pagination_approach(test_symbol, target_years=5)
        
        # Test 2: Alternative endpoints  
        print(f"\n2️⃣ ALTERNATIVE ENDPOINTS:")
        alternative_result = await collector.try_alternative_endpoints(test_symbol)
        
        # Test 3: Intraday data
        print(f"\n3️⃣ INTRADAY DATA:")
        intraday_result = await collector.try_intraday_data(test_symbol)
        
        # Results summary
        print(f"\n" + "=" * 70)
        print("📊 INVESTIGATION RESULTS")
        print("=" * 70)
        
        max_records = 0
        best_method = "None"
        
        if pagination_result:
            pagination_count = len(pagination_result)
            print(f"🔄 Pagination: {pagination_count} total records")
            if pagination_count > max_records:
                max_records = pagination_count
                best_method = "Pagination"
        
        if alternative_result:
            alt_count = alternative_result.get('count', 0)
            print(f"🔍 Alternative Endpoint: {alt_count} records")
            if alt_count > max_records:
                max_records = alt_count
                best_method = f"Alternative ({alternative_result['endpoint']})"
        
        if intraday_result:
            print(f"🕐 Intraday: Available ({intraday_result['interval']}-minute)")
            best_method += " + Intraday"
        else:
            print(f"🕐 Intraday: Not available")
        
        print(f"\n🏆 BEST APPROACH: {best_method}")
        print(f"📊 Maximum Records: {max_records}")
        
        # Calculate potential historical depth
        if max_records > 30:
            years_possible = max_records / 250  # ~250 trading days per year
            print(f"📅 Potential Historical Depth: {years_possible:.1f} years")
            
            if years_possible >= 15:
                print(f"✅ 15+ YEAR BACKTESTING POSSIBLE!")
            elif years_possible >= 10:
                print(f"✅ 10+ year backtesting available")
            elif years_possible >= 5:
                print(f"✅ 5+ year backtesting feasible")
        else:
            print(f"⚠️  Limited to ~30 records maximum")
        
        # Recommendations
        print(f"\n💡 FINAL RECOMMENDATIONS:")
        if max_records > 100:
            print(f"   🎯 Implement {best_method} for comprehensive data collection")
            print(f"   📊 Target: Collect 15+ years of historical data")
            print(f"   🔄 Use batch processing with rate limiting")
        else:
            print(f"   ⚠️  KI API Paper Trading may have historical data limits")  
            print(f"   🔍 Consider upgrading to Live API for full historical access")
            print(f"   📊 Current approach limited to recent ~30 trading days")
        
        await client.close()
        
    except Exception as e:
        print(f"❌ Investigation failed: {e}")


if __name__ == "__main__":
    asyncio.run(comprehensive_data_investigation())