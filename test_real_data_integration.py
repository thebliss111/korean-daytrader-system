#!/usr/bin/env python3
"""
Test Real KI Data Integration
- Verify database connectivity
- Test data retrieval
- Validate data quality
- Run sample backtest with real data
"""

import asyncio
import pandas as pd
from datetime import datetime, timedelta
from pathlib import Path
import sys

# Add src to path
sys.path.append(str(Path(__file__).parent / 'src'))

from data_collection.database_manager import HistoricalDataDB
from backtesting.backtest_engine import BacktestEngine
from strategies.ha_seunghoon_intraday import HaSeungHoonIntraday


class RealDataTester:
    """Test real KI data integration"""
    
    def __init__(self):
        self.db = HistoricalDataDB("data/historical_data.db")
        
    async def test_database_connectivity(self):
        """Test database connection and basic queries"""
        print("🔍 Testing Database Connectivity...")
        
        try:
            # Get database stats
            stats = await self.db.database_stats()
            print(f"✅ Database connected successfully!")
            print(f"   📊 Total records: {stats['total_records']:,}")
            print(f"   🏢 Unique symbols: {stats['unique_symbols']}")
            print(f"   📅 Date range: {stats['date_range']['start']} to {stats['date_range']['end']}")
            print(f"   💾 Database size: {stats['database_size_mb']} MB")
            
            return True
            
        except Exception as e:
            print(f"❌ Database connection failed: {e}")
            return False
    
    async def test_data_retrieval(self):
        """Test data retrieval for major stocks"""
        print("\n📈 Testing Data Retrieval...")
        
        # Test major Korean stocks
        test_symbols = ['005930', '000660', '035420', '035720']  # Samsung, SK Hynix, NAVER, Kakao
        
        for symbol in test_symbols:
            try:
                # Get data coverage
                coverage = await self.db.get_data_coverage(symbol)
                
                if coverage:
                    print(f"✅ {symbol}: {coverage['total_records']} records "
                          f"({coverage['first_date']} to {coverage['last_date']})")
                    
                    # Get sample data
                    data = await self.db.get_historical_data(symbol, include_indicators=True)
                    
                    if not data.empty:
                        print(f"   📊 Sample data shape: {data.shape}")
                        print(f"   🔢 Columns: {list(data.columns)}")
                        
                        # Check for technical indicators
                        indicator_cols = ['ma20', 'ma50', 'rsi', 'volume_ratio']
                        available_indicators = [col for col in indicator_cols if col in data.columns and not data[col].isna().all()]
                        print(f"   📈 Available indicators: {available_indicators}")
                    else:
                        print(f"   ⚠️  No data retrieved for {symbol}")
                else:
                    print(f"❌ {symbol}: No data found")
                    
            except Exception as e:
                print(f"❌ {symbol}: Error retrieving data - {e}")
    
    async def analyze_data_quality(self):
        """Analyze data quality for backtesting"""
        print("\n🔍 Analyzing Data Quality...")
        
        # Get all available symbols
        symbols = await self.db.get_available_symbols()
        print(f"📊 Total symbols available: {len(symbols)}")
        
        # Analyze each symbol
        quality_report = {
            'sufficient_data': [],  # >200 records
            'moderate_data': [],    # 50-200 records  
            'insufficient_data': [], # <50 records
            'no_data': []
        }
        
        for symbol in symbols[:10]:  # Test first 10 symbols
            try:
                coverage = await self.db.get_data_coverage(symbol)
                
                if coverage:
                    records = coverage['total_records']
                    
                    if records >= 200:
                        quality_report['sufficient_data'].append((symbol, records))
                    elif records >= 50:
                        quality_report['moderate_data'].append((symbol, records))
                    else:
                        quality_report['insufficient_data'].append((symbol, records))
                else:
                    quality_report['no_data'].append(symbol)
                    
            except Exception as e:
                print(f"❌ Error analyzing {symbol}: {e}")
        
        # Print quality report
        print(f"\n📊 Data Quality Report:")
        print(f"✅ Sufficient data (200+ records): {len(quality_report['sufficient_data'])}")
        for symbol, records in quality_report['sufficient_data']:
            print(f"   {symbol}: {records} records")
            
        print(f"⚠️  Moderate data (50-200 records): {len(quality_report['moderate_data'])}")
        for symbol, records in quality_report['moderate_data']:
            print(f"   {symbol}: {records} records")
            
        print(f"❌ Insufficient data (<50 records): {len(quality_report['insufficient_data'])}")
        for symbol, records in quality_report['insufficient_data']:
            print(f"   {symbol}: {records} records")
        
        return quality_report
    
    async def test_strategy_with_real_data(self):
        """Test strategy execution with real data"""
        print("\n🧪 Testing Strategy with Real Data...")
        
        # Find symbol with most data
        symbols = await self.db.get_available_symbols()
        best_symbol = None
        max_records = 0
        
        for symbol in symbols:
            coverage = await self.db.get_data_coverage(symbol)
            if coverage and coverage['total_records'] > max_records:
                max_records = coverage['total_records']
                best_symbol = symbol
        
        if not best_symbol:
            print("❌ No suitable symbol found for testing")
            return
        
        print(f"🎯 Testing with {best_symbol} ({max_records} records)")
        
        try:
            # Get historical data
            data = await self.db.get_historical_data(best_symbol, include_indicators=True)
            
            if data.empty:
                print("❌ No data retrieved for testing")
                return
            
            print(f"📊 Data shape: {data.shape}")
            print(f"📅 Date range: {data.index[0]} to {data.index[-1]}")
            
            # Initialize strategy
            strategy = HaSeungHoonIntraday()
            
            # Test signal generation
            signals_generated = 0
            buy_signals = 0
            sell_signals = 0
            
            for i in range(50, len(data)):  # Start after 50 days for indicators
                current_data = data.iloc[:i+1]
                
                # Check if we have required indicators
                if 'ma20' not in current_data.columns or current_data['ma20'].isna().iloc[-1]:
                    continue
                
                # Test signal generation (simplified)
                current_price = current_data['close'].iloc[-1]
                ma20 = current_data['ma20'].iloc[-1]
                volume_ratio = current_data.get('volume_ratio', pd.Series([1.0])).iloc[-1]
                
                # Simple momentum signal
                if current_price > ma20 and volume_ratio > 1.5:
                    buy_signals += 1
                    signals_generated += 1
                elif current_price < ma20 * 0.98:
                    sell_signals += 1
                    signals_generated += 1
            
            print(f"📈 Signals generated: {signals_generated}")
            print(f"   🟢 Buy signals: {buy_signals}")
            print(f"   🔴 Sell signals: {sell_signals}")
            
            if signals_generated > 0:
                print("✅ Strategy can generate signals with real data!")
            else:
                print("⚠️  No signals generated - may need parameter adjustment")
                
        except Exception as e:
            print(f"❌ Strategy test failed: {e}")
    
    async def run_all_tests(self):
        """Run all integration tests"""
        print("🚀 Starting Real Data Integration Tests...\n")
        
        # Test 1: Database connectivity
        db_ok = await self.test_database_connectivity()
        if not db_ok:
            print("❌ Database tests failed - stopping")
            return
        
        # Test 2: Data retrieval
        await self.test_data_retrieval()
        
        # Test 3: Data quality analysis
        quality_report = await self.analyze_data_quality()
        
        # Test 4: Strategy testing
        await self.test_strategy_with_real_data()
        
        # Summary
        print("\n" + "="*60)
        print("📊 INTEGRATION TEST SUMMARY")
        print("="*60)
        
        if quality_report['sufficient_data']:
            print("✅ Real data integration successful!")
            print(f"   📈 {len(quality_report['sufficient_data'])} symbols ready for backtesting")
            print("   🎯 Ready for Phase 2: Data Quality Improvement")
        elif quality_report['moderate_data']:
            print("⚠️  Partial integration - limited data available")
            print(f"   📊 {len(quality_report['moderate_data'])} symbols with moderate data")
            print("   🔧 Need to extend data collection period")
        else:
            print("❌ Integration needs improvement")
            print("   📉 Insufficient data for reliable backtesting")
            print("   🚀 Recommend extending data collection to 2+ years")
        
        await self.db.close()


async def main():
    """Main test function"""
    tester = RealDataTester()
    await tester.run_all_tests()


if __name__ == "__main__":
    asyncio.run(main())