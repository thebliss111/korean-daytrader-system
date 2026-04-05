#!/usr/bin/env python3
"""
Comprehensive 15+ Year Historical Data Collection
- Uses pagination strategy to collect maximum historical depth
- Multiple timeframes: Daily, Weekly, Monthly
- All 36+ Korean stocks with full historical coverage
"""

import asyncio
import sys
from pathlib import Path
from datetime import datetime, timedelta
from typing import Dict, List, Any
import json

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / "src"))

from src.utils.config_manager import ConfigManager
from src.utils.logger import setup_logger
from src.data_collection.database_manager import HistoricalDataDB
from src.api.korea_investment.rest_client import KoreaInvestmentClient


class ComprehensiveHistoricalCollector:
    """15+ year comprehensive historical data collector"""
    
    def __init__(self, config):
        self.config = config
        self.logger = setup_logger("ComprehensiveCollector")
        
        # Initialize components
        api_config = config['api']['korea_investment']
        self.ki_client = KoreaInvestmentClient(
            app_key=api_config['app_key'],
            app_secret=api_config['app_secret'],
            account_no=api_config['account_no'],
            is_paper=api_config['is_paper']
        )
        
        self.db = HistoricalDataDB()
        
        # Korean stock universe (expanded)
        self.korean_stocks = {
            # Large Cap Tech
            '005930': '삼성전자', '000660': 'SK하이닉스', '035420': 'NAVER', '035720': '카카오',
            '018260': 'Samsung SDS', '009150': '삼성전기',
            
            # Chemical & Materials  
            '051910': 'LG화학', '006400': '삼성SDI', '373220': 'LG에너지솔루션', 
            '066970': 'POSCO케미칼', '247540': '에코프로비엠', '003670': 'POSCO',
            
            # Bio & Healthcare
            '207940': '삼성바이오로직스', '068270': '셀트리온', '326030': 'SK바이오팜',
            '145020': 'HuonsQnC', '009420': '한올바이오파마',
            
            # Financial
            '055550': '신한지주', '105560': 'KB금융', '086790': '하나금융지주',
            '000810': '삼성화재', '032830': '삼성생명',
            
            # Industrial & Automotive
            '012330': '현대모비스', '000270': '기아', '005380': '현대차',
            '009540': 'HD한국조선해양',
            
            # Telecom & Utilities
            '017670': 'SK텔레콤', '030200': 'KT', '096770': 'SK이노베이션',
            
            # Consumer & Retail
            '000120': 'CJ ENM', '041510': 'SM엔터테인먼트', '323410': '카카오뱅크',
            
            # Construction & Real Estate
            '028260': '삼성물산', '000720': '현대건설',
            
            # Gaming & Entertainment
            '293490': '카카오게임즈', '251270': '넷마블',
            
            # Additional Growth Stocks
            '240810': '원익IPS', '058470': '리노공업', '122870': '와이지엔터테인먼트'
        }
        
        # Collection parameters
        self.target_years = 15
        self.chunk_days = 100  # Days per API request
        self.delay_between_requests = 7  # seconds
        
    async def collect_15_year_data(self) -> Dict[str, Any]:
        """Collect 15+ years of historical data for all stocks"""
        self.logger.info(f"Starting 15+ year historical data collection")
        self.logger.info(f"Target: {len(self.korean_stocks)} symbols, {self.target_years} years each")
        
        # Initialize KI client
        await self.ki_client.initialize()
        
        # Collection summary
        collection_summary = {
            'start_time': datetime.now(),
            'target_years': self.target_years,
            'symbols_total': len(self.korean_stocks),
            'symbols_completed': 0,
            'symbols_failed': 0,
            'timeframes_collected': [],
            'total_records': 0,
            'errors': []
        }
        
        # Collect data for each timeframe
        timeframes = {
            'D': 'Daily',
            'W': 'Weekly', 
            'M': 'Monthly'
        }
        
        for period_code, period_name in timeframes.items():
            self.logger.info(f"Starting {period_name} data collection...")
            
            timeframe_results = await self._collect_timeframe_data(period_code, period_name)
            collection_summary['timeframes_collected'].append({
                'timeframe': period_name,
                'code': period_code,
                'results': timeframe_results
            })
            
            collection_summary['total_records'] += timeframe_results.get('total_records', 0)
        
        collection_summary['end_time'] = datetime.now()
        collection_summary['duration'] = collection_summary['end_time'] - collection_summary['start_time']
        
        # Generate final report
        await self._generate_comprehensive_report(collection_summary)
        
        await self.ki_client.close()
        return collection_summary
    
    async def _collect_timeframe_data(self, period_code: str, period_name: str) -> Dict[str, Any]:
        """Collect data for a specific timeframe"""
        results = {
            'symbols_success': 0,
            'symbols_failed': 0,  
            'total_records': 0,
            'errors': []
        }
        
        for symbol, company_name in self.korean_stocks.items():
            try:
                self.logger.info(f"Collecting {period_name} data for {symbol} ({company_name})...")
                
                # Collect historical data using pagination
                symbol_records = await self._collect_symbol_timeframe_data(
                    symbol, company_name, period_code
                )
                
                if symbol_records > 0:
                    results['symbols_success'] += 1
                    results['total_records'] += symbol_records
                    self.logger.info(f"✅ {symbol}: {symbol_records} {period_name.lower()} records")
                else:
                    results['symbols_failed'] += 1
                    self.logger.warning(f"❌ {symbol}: No {period_name.lower()} data")
                
            except Exception as e:
                results['symbols_failed'] += 1
                results['errors'].append(f"{symbol} ({period_name}): {str(e)}")
                self.logger.error(f"Failed {period_name} collection for {symbol}: {e}")
        
        self.logger.info(f"{period_name} collection complete: {results['symbols_success']}/{len(self.korean_stocks)} successful")
        return results
    
    async def _collect_symbol_timeframe_data(self, symbol: str, company_name: str, period_code: str) -> int:
        """Collect data for a symbol in a specific timeframe using pagination"""
        all_records = []
        
        # Calculate date range for 15+ years
        end_date = datetime.now()
        start_date = end_date - timedelta(days=self.target_years * 365)
        
        current_start = start_date
        chunk_num = 0
        
        while current_start < end_date:
            chunk_num += 1
            current_end = min(current_start + timedelta(days=self.chunk_days), end_date)
            
            try:
                # Request data for this chunk
                params = {
                    "fid_cond_mrkt_div_code": "J",
                    "fid_input_iscd": symbol,
                    "fid_input_date_1": current_start.strftime('%Y%m%d'),
                    "fid_input_date_2": current_end.strftime('%Y%m%d'),
                    "fid_period_div_code": period_code,
                    "fid_org_adj_prc": "1"
                }
                
                data = await self.ki_client._make_request(
                    "GET",
                    self.ki_client.endpoints["daily_candles"],
                    self.ki_client.tr_ids["daily_candles"],
                    params=params
                )
                
                # Process response
                if isinstance(data, list):
                    chunk_records = data
                elif isinstance(data, dict):
                    chunk_records = data.get("output2", data.get("output", []))
                else:
                    chunk_records = []
                
                if chunk_records:
                    # Convert to database format
                    db_records = []
                    for record in chunk_records:
                        try:
                            db_record = {
                                'date': datetime.strptime(record.get('stck_bsop_date', ''), '%Y%m%d').strftime('%Y-%m-%d'),
                                'open': float(record.get('stck_oprc', 0)),
                                'high': float(record.get('stck_hgpr', 0)),
                                'low': float(record.get('stck_lwpr', 0)),
                                'close': float(record.get('stck_clpr', 0)),
                                'volume': int(record.get('acml_vol', 0)),
                                'adj_close': float(record.get('stck_clpr', 0))  # Use close as adj_close
                            }
                            db_records.append(db_record)
                        except (ValueError, KeyError) as e:
                            self.logger.warning(f"Invalid record for {symbol}: {e}")
                            continue
                    
                    all_records.extend(db_records)
                
                # Move to next chunk
                current_start = current_end + timedelta(days=1)
                
                # Rate limiting
                await asyncio.sleep(self.delay_between_requests)
                
            except Exception as e:
                self.logger.error(f"Chunk {chunk_num} failed for {symbol}: {e}")
                current_start = current_end + timedelta(days=1)
                continue
        
        # Insert all records into database if we have data
        if all_records:
            # Sort by date
            all_records.sort(key=lambda x: x['date'])
            
            # Insert into database with timeframe-specific table logic
            if period_code == 'D':
                records_inserted = await self.db.insert_daily_data(symbol, all_records)
            else:
                # For W/M data, we'll store in daily table with period indicators
                records_inserted = await self._insert_timeframe_data(symbol, all_records, period_code)
            
            # Calculate and insert technical indicators for daily data
            if period_code == 'D' and records_inserted > 0:
                indicators = self._calculate_comprehensive_indicators(all_records)
                await self.db.insert_technical_indicators(symbol, indicators)
            
            # Update metadata
            await self.db.update_stock_metadata(
                symbol, company_name,
                sector=self._get_sector(symbol),
                market='KOSPI'
            )
            
            return records_inserted
        
        return 0
    
    async def _insert_timeframe_data(self, symbol: str, records: List[Dict], period_code: str) -> int:
        """Insert weekly/monthly data (for now, use daily table)"""
        # For simplicity, store W/M data in daily table
        # In production, you might want separate tables
        return await self.db.insert_daily_data(symbol, records)
    
    def _calculate_comprehensive_indicators(self, records: List[Dict]) -> List[Dict]:
        """Calculate comprehensive technical indicators"""
        if len(records) < 200:
            return []
        
        import pandas as pd
        df = pd.DataFrame(records)
        df['close'] = pd.to_numeric(df['close'])
        df['high'] = pd.to_numeric(df['high'])
        df['low'] = pd.to_numeric(df['low'])
        df['volume'] = pd.to_numeric(df['volume'])
        
        indicators = []
        
        for i in range(200, len(df)):  # Start after 200 periods for all indicators
            current_data = df.iloc[:i+1].copy()
            
            # Moving averages
            ma5 = current_data['close'].tail(5).mean()
            ma10 = current_data['close'].tail(10).mean()
            ma20 = current_data['close'].tail(20).mean()
            ma50 = current_data['close'].tail(50).mean()
            ma200 = current_data['close'].tail(200).mean()
            
            # RSI
            delta = current_data['close'].diff()
            gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
            loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
            rs = gain / loss
            rsi = 100 - (100 / (1 + rs))
            rsi_value = rsi.iloc[-1] if not pd.isna(rsi.iloc[-1]) else None
            
            # Momentum indicators
            momentum_5 = (current_data['close'].iloc[-1] / current_data['close'].iloc[-6] - 1) if len(current_data) >= 6 else None
            momentum_10 = (current_data['close'].iloc[-1] / current_data['close'].iloc[-11] - 1) if len(current_data) >= 11 else None
            momentum_20 = (current_data['close'].iloc[-1] / current_data['close'].iloc[-21] - 1) if len(current_data) >= 21 else None
            
            # Volume indicators
            volume_ma20 = current_data['volume'].tail(20).mean()
            volume_ratio = current_data['volume'].iloc[-1] / volume_ma20 if volume_ma20 > 0 else None
            
            # Volatility
            returns = current_data['close'].pct_change().tail(20)
            volatility_20 = returns.std() if len(returns) >= 20 else None
            
            # Relative strength rating (simplified)
            recent_perf = current_data['close'].pct_change(50).iloc[-1] if len(current_data) >= 50 else None
            rs_rating = (recent_perf * 100) if recent_perf else None
            
            indicators.append({
                'date': df.iloc[i]['date'],
                'ma5': ma5,
                'ma10': ma10,
                'ma20': ma20,
                'ma50': ma50,
                'ma200': ma200,
                'rsi': rsi_value,
                'momentum_5': momentum_5,
                'momentum_10': momentum_10,
                'momentum_20': momentum_20,
                'volume_ma20': volume_ma20,
                'volume_ratio': volume_ratio,
                'volatility_20': volatility_20,
                'rs_rating': rs_rating
            })
        
        return indicators
    
    def _get_sector(self, symbol: str) -> str:
        """Get sector classification for symbol"""
        tech_stocks = ['005930', '000660', '035420', '035720', '018260', '009150']
        bio_stocks = ['207940', '068270', '326030', '145020', '009420']
        chemical_stocks = ['051910', '006400', '373220', '066970', '247540', '003670']
        financial_stocks = ['055550', '105560', '086790', '000810', '032830']
        auto_stocks = ['012330', '000270', '005380', '009540']
        telecom_stocks = ['017670', '030200', '096770']
        
        if symbol in tech_stocks:
            return 'Technology'
        elif symbol in bio_stocks:
            return 'Biotechnology'
        elif symbol in chemical_stocks:
            return 'Chemical'
        elif symbol in financial_stocks:
            return 'Financial'
        elif symbol in auto_stocks:
            return 'Automotive'
        elif symbol in telecom_stocks:
            return 'Telecommunications'
        else:
            return 'Other'
    
    async def _generate_comprehensive_report(self, summary: Dict[str, Any]):
        """Generate comprehensive collection report"""
        reports_dir = Path("reports/comprehensive_collection")
        reports_dir.mkdir(parents=True, exist_ok=True)
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        report_file = reports_dir / f"15_year_collection_{timestamp}.json"
        
        # Get final database stats
        db_stats = await self.db.database_stats()
        summary['final_database_stats'] = db_stats
        
        # Convert datetime objects for JSON serialization
        summary['start_time'] = summary['start_time'].isoformat()
        summary['end_time'] = summary['end_time'].isoformat()
        summary['duration'] = str(summary['duration'])
        
        with open(report_file, 'w', encoding='utf-8') as f:
            json.dump(summary, f, indent=2, ensure_ascii=False)
        
        self.logger.info(f"Comprehensive collection report saved to {report_file}")


async def main():
    """Run comprehensive 15+ year historical data collection"""
    print("🚀 Starting 15+ Year Comprehensive Historical Data Collection")
    print("=" * 80)
    
    try:
        # Load configuration
        config_manager = ConfigManager()
        config = config_manager.load_config()
        
        print(f"📊 Target: 15+ years of Korean stock data")
        print(f"🏢 Symbols: 36 major Korean stocks")
        print(f"⏰ Timeframes: Daily, Weekly, Monthly")
        print(f"🔄 Method: Pagination with 100-day chunks")
        print(f"⏱️  Estimated Duration: 2-3 hours")
        
        # Initialize collector
        collector = ComprehensiveHistoricalCollector(config)
        
        # Run collection
        print(f"\n🔄 Starting comprehensive data collection...")
        results = await collector.collect_15_year_data()
        
        # Display results
        print(f"\n" + "=" * 80)
        print("🏆 15+ YEAR DATA COLLECTION RESULTS")
        print("=" * 80)
        
        duration = results['duration']
        print(f"⏱️  Total Duration: {duration}")
        print(f"📊 Total Records Collected: {results['total_records']:,}")
        
        # Timeframe breakdown
        for tf_result in results['timeframes_collected']:
            tf_name = tf_result['timeframe']
            tf_data = tf_result['results']
            print(f"\n📈 {tf_name.upper()} DATA:")
            print(f"   ✅ Successful: {tf_data['symbols_success']}/{len(collector.korean_stocks)}")
            print(f"   📊 Records: {tf_data['total_records']:,}")
            
            if tf_data['errors']:
                print(f"   ❌ Errors: {len(tf_data['errors'])}")
        
        # Database final stats
        if 'final_database_stats' in results:
            stats = results['final_database_stats']
            print(f"\n💾 FINAL DATABASE STATUS:")
            print(f"   📊 Total Records: {stats['total_records']:,}")
            print(f"   🏢 Unique Symbols: {stats['unique_symbols']}")
            print(f"   📅 Date Range: {stats['date_range']['start']} to {stats['date_range']['end']}")
            print(f"   💾 Database Size: {stats['database_size_mb']:.1f} MB")
        
        # Calculate historical depth achieved
        if results['total_records'] > 0:
            avg_records_per_symbol = results['total_records'] / len(collector.korean_stocks) / 3  # 3 timeframes
            years_achieved = avg_records_per_symbol / 250  # ~250 trading days per year
            
            print(f"\n🎯 HISTORICAL DEPTH ACHIEVED:")
            print(f"   📅 Average per Symbol: {avg_records_per_symbol:.0f} daily records")
            print(f"   📊 Years Covered: {years_achieved:.1f} years")
            
            if years_achieved >= 15:
                print(f"   🏆 SUCCESS: 15+ year backtesting ready!")
            elif years_achieved >= 10:
                print(f"   🥇 EXCELLENT: 10+ year analysis possible")
            elif years_achieved >= 5:
                print(f"   🥈 GOOD: 5+ year validation available")
            else:
                print(f"   🥉 PARTIAL: Limited historical coverage")
        
        print(f"\n📁 Detailed reports saved to: reports/comprehensive_collection/")
        print("🎉 Comprehensive historical data collection completed!")
        
    except Exception as e:
        print(f"❌ Collection failed: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(main())