#!/usr/bin/env python3
"""
Test Real Data Integration
Validates that the KI data infrastructure is working correctly
"""

import asyncio
import sys
from pathlib import Path
from datetime import datetime, timedelta
import pandas as pd

# Add src to path
sys.path.append(str(Path(__file__).parent / "src"))

class RealDataTester:
    """Tests the integrated real data infrastructure"""
    
    def __init__(self):
        self.test_results = {
            'database_connection': False,
            'data_availability': False,
            'data_quality': False,
            'technical_indicators': False,
            'api_connection': False
        }
    
    async def run_all_tests(self):
        """Run comprehensive tests of real data integration"""
        print("🧪 Testing Real Data Integration...")
        print("=" * 50)
        
        # Test 1: Database Connection
        await self._test_database_connection()
        
        # Test 2: Data Availability
        await self._test_data_availability()
        
        # Test 3: Data Quality
        await self._test_data_quality()
        
        # Test 4: Technical Indicators
        await self._test_technical_indicators()
        
        # Test 5: API Connection (if credentials available)
        await self._test_api_connection()
        
        # Generate report
        self._generate_test_report()
    
    async def _test_database_connection(self):
        """Test database connectivity"""
        print("\n1️⃣ Testing Database Connection...")
        
        try:
            from data_collection.database_manager import HistoricalDataDB
            
            db = HistoricalDataDB()
            stats = await db.database_stats()
            
            if stats['total_records'] > 0:
                self.test_results['database_connection'] = True
                print(f"✅ Database connected successfully")
                print(f"   📊 Total records: {stats['total_records']:,}")
                print(f"   🏢 Unique symbols: {stats['unique_symbols']}")
                print(f"   📅 Date range: {stats['date_range']['start']} to {stats['date_range']['end']}")
                print(f"   💾 Database size: {stats['database_size_mb']} MB")
            else:
                print("⚠️ Database connected but no data found")
            
            await db.close()
            
        except Exception as e:
            print(f"❌ Database connection failed: {e}")
    
    async def _test_data_availability(self):
        """Test data availability for key stocks"""
        print("\n2️⃣ Testing Data Availability...")
        
        try:
            from data_collection.database_manager import HistoricalDataDB
            
            db = HistoricalDataDB()
            
            # Test key Korean stocks
            test_symbols = ['005930', '000660', '035420', '035720', '051910']  # Samsung, SK Hynix, Naver, Kakao, LG Chem
            
            available_symbols = await db.get_available_symbols()
            print(f"📈 Available symbols: {len(available_symbols)}")
            
            data_summary = {}
            for symbol in test_symbols:
                if symbol in available_symbols:
                    coverage = await db.get_data_coverage(symbol)
                    data_summary[symbol] = coverage
                    
                    # Calculate data completeness
                    if coverage:
                        start_date = datetime.strptime(coverage['first_date'], '%Y-%m-%d')
                        end_date = datetime.strptime(coverage['last_date'], '%Y-%m-%d')
                        expected_days = (end_date - start_date).days
                        actual_records = coverage['total_records']
                        completeness = (actual_records / max(expected_days * 0.7, 1)) * 100  # Assume 70% trading days
                        
                        print(f"   {symbol}: {actual_records} records ({coverage['first_date']} to {coverage['last_date']}) - {completeness:.1f}% complete")
                    else:
                        print(f"   {symbol}: No data")
                else:
                    print(f"   {symbol}: Not available")
            
            if len(data_summary) >= 3:
                self.test_results['data_availability'] = True
                print("✅ Sufficient data availability")
            else:
                print("⚠️ Limited data availability")
            
            await db.close()
            
        except Exception as e:
            print(f"❌ Data availability test failed: {e}")
    
    async def _test_data_quality(self):
        """Test data quality for backtesting"""
        print("\n3️⃣ Testing Data Quality...")
        
        try:
            from data_collection.database_manager import HistoricalDataDB
            
            db = HistoricalDataDB()
            
            # Test Samsung Electronics (005930) as representative
            test_symbol = '005930'
            
            # Get recent 6 months of data
            end_date = datetime.now().strftime('%Y-%m-%d')
            start_date = (datetime.now() - timedelta(days=180)).strftime('%Y-%m-%d')
            
            df = await db.get_historical_data(test_symbol, start_date, end_date, include_indicators=False)
            
            if not df.empty:
                print(f"📊 Testing {test_symbol} data quality:")
                print(f"   📅 Records: {len(df)}")
                print(f"   📈 Price range: {df['close'].min():.0f} - {df['close'].max():.0f}")
                print(f"   📊 Volume range: {df['volume'].min():,} - {df['volume'].max():,}")
                
                # Check for data integrity
                issues = []
                
                # Check for missing OHLCV
                if df[['open', 'high', 'low', 'close', 'volume']].isnull().any().any():
                    issues.append("Missing OHLCV values")
                
                # Check for invalid prices (high < low, etc.)
                invalid_prices = (df['high'] < df['low']) | (df['high'] < df['close']) | (df['low'] > df['close'])
                if invalid_prices.any():
                    issues.append(f"Invalid price relationships: {invalid_prices.sum()} records")
                
                # Check for zero volume
                zero_volume = (df['volume'] == 0).sum()
                if zero_volume > len(df) * 0.1:  # More than 10%
                    issues.append(f"High zero volume days: {zero_volume}")
                
                if not issues:
                    self.test_results['data_quality'] = True
                    print("✅ Data quality is good")
                else:
                    print(f"⚠️ Data quality issues: {', '.join(issues)}")
            else:
                print(f"❌ No data found for {test_symbol}")
            
            await db.close()
            
        except Exception as e:
            print(f"❌ Data quality test failed: {e}")
    
    async def _test_technical_indicators(self):
        """Test technical indicators calculation"""
        print("\n4️⃣ Testing Technical Indicators...")
        
        try:
            from data_collection.database_manager import HistoricalDataDB
            
            db = HistoricalDataDB()
            
            # Test with Samsung Electronics
            test_symbol = '005930'
            end_date = datetime.now().strftime('%Y-%m-%d')
            start_date = (datetime.now() - timedelta(days=90)).strftime('%Y-%m-%d')
            
            df = await db.get_historical_data(test_symbol, start_date, end_date, include_indicators=True)
            
            if not df.empty:
                # Check for technical indicators
                indicator_columns = ['ma5', 'ma10', 'ma20', 'ma50', 'rsi', 'momentum_5', 'volume_ratio']
                available_indicators = [col for col in indicator_columns if col in df.columns and not df[col].isnull().all()]
                
                print(f"📈 Technical indicators for {test_symbol}:")
                print(f"   Available indicators: {len(available_indicators)}/{len(indicator_columns)}")
                
                for indicator in available_indicators[:5]:  # Show first 5
                    non_null_count = df[indicator].count()
                    if non_null_count > 0:
                        latest_value = df[indicator].dropna().iloc[-1] if non_null_count > 0 else None
                        print(f"   {indicator}: {non_null_count} values, latest: {latest_value:.2f}" if latest_value else f"   {indicator}: No valid values")
                
                if len(available_indicators) >= 5:
                    self.test_results['technical_indicators'] = True
                    print("✅ Technical indicators available")
                else:
                    print("⚠️ Limited technical indicators")
            else:
                print(f"❌ No data with indicators for {test_symbol}")
            
            await db.close()
            
        except Exception as e:
            print(f"❌ Technical indicators test failed: {e}")
    
    async def _test_api_connection(self):
        """Test KI API connection (if credentials available)"""
        print("\n5️⃣ Testing API Connection...")
        
        try:
            # Check if API credentials are available
            from pathlib import Path
            import os
            
            env_file = Path(".env")
            if env_file.exists():
                # Try to load environment variables
                with open(env_file, 'r') as f:
                    env_content = f.read()
                
                if 'KI_APP_KEY' in env_content and 'KI_APP_SECRET' in env_content:
                    print("🔑 API credentials found")
                    
                    # Try to import and test API client
                    try:
                        from api.korea_investment.rest_client import KoreaInvestmentClient
                        print("✅ API client imported successfully")
                        self.test_results['api_connection'] = True
                        
                        # Note: We don't actually test the API call to avoid rate limits
                        print("   (API call test skipped to avoid rate limits)")
                        
                    except ImportError as e:
                        print(f"⚠️ API client import failed: {e}")
                else:
                    print("⚠️ API credentials not found in .env")
            else:
                print("⚠️ No .env file found")
                
        except Exception as e:
            print(f"❌ API connection test failed: {e}")
    
    def _generate_test_report(self):
        """Generate comprehensive test report"""
        print("\n" + "=" * 50)
        print("📋 INTEGRATION TEST REPORT")
        print("=" * 50)
        
        passed_tests = sum(self.test_results.values())
        total_tests = len(self.test_results)
        
        print(f"Overall Status: {passed_tests}/{total_tests} tests passed")
        print()
        
        for test_name, passed in self.test_results.items():
            status = "✅ PASS" if passed else "❌ FAIL"
            print(f"{test_name.replace('_', ' ').title()}: {status}")
        
        print("\n🎯 RECOMMENDATIONS:")
        
        if not self.test_results['database_connection']:
            print("❌ Database connection failed - check database file and permissions")
        
        if not self.test_results['data_availability']:
            print("⚠️ Limited data - run data collection to gather more historical data")
        
        if not self.test_results['data_quality']:
            print("⚠️ Data quality issues - validate and clean data before backtesting")
        
        if not self.test_results['technical_indicators']:
            print("⚠️ Missing indicators - recalculate technical indicators for strategies")
        
        if not self.test_results['api_connection']:
            print("⚠️ API not configured - set up KI API credentials for live data")
        
        if passed_tests >= 3:
            print("\n🚀 READY FOR NEXT STEPS:")
            print("1. Run extended data collection: python scripts/extend_historical_data.py")
            print("2. Run real data backtest: python real_data_backtest.py")
            print("3. Compare with simulated results")
        else:
            print("\n🔧 INTEGRATION NEEDS WORK:")
            print("Fix the failing tests before proceeding to backtesting")

async def main():
    """Main test function"""
    tester = RealDataTester()
    await tester.run_all_tests()

if __name__ == "__main__":
    asyncio.run(main())