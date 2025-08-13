#!/usr/bin/env python3
"""
Extend Historical Data Collection
Collects 2+ years of historical data for proper backtesting
"""

import asyncio
import sys
from pathlib import Path
from datetime import datetime, timedelta
import json

# Add src to path
sys.path.append(str(Path(__file__).parent.parent / "src"))

class ExtendedDataCollector:
    """Extends historical data collection for comprehensive backtesting"""
    
    def __init__(self):
        self.target_years = 3  # Collect 3 years of data
        self.target_symbols = [
            # High-volume, liquid stocks for reliable backtesting
            '005930',  # Samsung Electronics
            '000660',  # SK Hynix
            '035420',  # NAVER
            '035720',  # Kakao
            '051910',  # LG Chem
            '006400',  # Samsung SDI
            '373220',  # LG Energy Solution
            '207940',  # Samsung Biologics
            '068270',  # Celltrion
            '012330',  # Hyundai Mobis
            '000270',  # Kia
            '005380',  # Hyundai Motor
            '055550',  # Shinhan Financial
            '105560',  # KB Financial
            '017670',  # SK Telecom
        ]
        
    async def extend_data_collection(self):
        """Extend historical data collection"""
        print("📈 Starting Extended Historical Data Collection")
        print("=" * 60)
        
        # Calculate target date range
        end_date = datetime.now()
        start_date = end_date - timedelta(days=self.target_years * 365)
        
        print(f"🎯 Target Period: {start_date.strftime('%Y-%m-%d')} to {end_date.strftime('%Y-%m-%d')}")
        print(f"📊 Target Symbols: {len(self.target_symbols)} high-quality stocks")
        print(f"⏱️ Estimated Time: {len(self.target_symbols) * 2} minutes (with rate limiting)")
        print()
        
        # Initialize data collector
        try:
            from data_collection.ki_data_collector import KIDataCollector
            from data_collection.database_manager import HistoricalDataDB
            
            # Load configuration
            config = self._load_config()
            
            if not config:
                print("❌ Configuration not found. Please set up KI API credentials.")
                return
            
            collector = KIDataCollector(config)
            db = HistoricalDataDB()
            
            # Check current data status
            await self._analyze_current_data(db)
            
            # Collect extended data
            collection_results = await self._collect_extended_data(collector, start_date.strftime('%Y-%m-%d'))
            
            # Analyze results
            await self._analyze_collection_results(db, collection_results)
            
            await collector.close()
            await db.close()
            
        except ImportError as e:
            print(f"❌ Import error: {e}")
            print("Make sure the real data integration was completed successfully.")
        except Exception as e:
            print(f"❌ Collection failed: {e}")
    
    def _load_config(self):
        """Load configuration for KI API"""
        config_paths = [
            Path("config/config.json"),
            Path("../AI_stock_trader_bot3/config/config.json"),
            Path(".env")
        ]
        
        for config_path in config_paths:
            if config_path.exists():
                if config_path.suffix == '.json':
                    try:
                        with open(config_path, 'r') as f:
                            return json.load(f)
                    except Exception as e:
                        print(f"⚠️ Could not load {config_path}: {e}")
                elif config_path.name == '.env':
                    # Parse .env file
                    config = {'api': {'korea_investment': {}}}
                    try:
                        with open(config_path, 'r') as f:
                            for line in f:
                                if '=' in line and not line.startswith('#'):
                                    key, value = line.strip().split('=', 1)
                                    if key.startswith('KI_'):
                                        api_key = key.replace('KI_', '').lower()
                                        config['api']['korea_investment'][api_key] = value.strip('"\'')
                        
                        if config['api']['korea_investment']:
                            return config
                    except Exception as e:
                        print(f"⚠️ Could not parse .env: {e}")
        
        print("❌ No valid configuration found")
        return None
    
    async def _analyze_current_data(self, db):
        """Analyze current data status"""
        print("🔍 Analyzing Current Data Status...")
        
        stats = await db.database_stats()
        coverage = await db.get_data_coverage()
        
        print(f"📊 Current Database Status:")
        print(f"   Total Records: {stats['total_records']:,}")
        print(f"   Unique Symbols: {stats['unique_symbols']}")
        print(f"   Date Range: {stats['date_range']['start']} to {stats['date_range']['end']}")
        print(f"   Database Size: {stats['database_size_mb']} MB")
        print()
        
        # Analyze target symbols
        print("🎯 Target Symbols Analysis:")
        symbols_with_data = 0
        symbols_needing_extension = 0
        
        for symbol in self.target_symbols:
            if symbol in coverage:
                symbol_coverage = coverage[symbol]
                records = symbol_coverage['total_records']
                first_date = symbol_coverage['first_date']
                last_date = symbol_coverage['last_date']
                
                # Calculate if we need more data
                first_dt = datetime.strptime(first_date, '%Y-%m-%d')
                target_start = datetime.now() - timedelta(days=self.target_years * 365)
                
                needs_extension = first_dt > target_start or records < 500
                
                status = "📈" if not needs_extension else "⚠️"
                print(f"   {symbol}: {records} records ({first_date} to {last_date}) {status}")
                
                symbols_with_data += 1
                if needs_extension:
                    symbols_needing_extension += 1
            else:
                print(f"   {symbol}: No data ❌")
                symbols_needing_extension += 1
        
        print(f"\n📋 Summary:")
        print(f"   Symbols with data: {symbols_with_data}/{len(self.target_symbols)}")
        print(f"   Symbols needing extension: {symbols_needing_extension}")
        print()
    
    async def _collect_extended_data(self, collector, start_date):
        """Collect extended historical data"""
        print("🚀 Starting Extended Data Collection...")
        
        # Override the collector's symbol list with our target symbols
        original_symbols = collector.korean_stocks
        collector.korean_stocks = {symbol: f"Stock_{symbol}" for symbol in self.target_symbols}
        
        try:
            # Collect data with extended date range
            results = await collector.collect_all_historical_data(
                start_date=start_date,
                max_days=self.target_years * 365
            )
            
            return results
            
        finally:
            # Restore original symbols
            collector.korean_stocks = original_symbols
    
    async def _analyze_collection_results(self, db, results):
        """Analyze collection results"""
        print("\n📊 Collection Results Analysis")
        print("=" * 40)
        
        print(f"⏱️ Collection Duration: {results.get('duration', 'Unknown')}")
        print(f"📈 Symbols Processed: {results.get('symbols_processed', 0)}")
        print(f"✅ Successful: {results.get('symbols_success', 0)}")
        print(f"❌ Failed: {results.get('symbols_failed', 0)}")
        print(f"📊 Total Records Added: {results.get('total_records', 0):,}")
        
        if results.get('errors'):
            print(f"\n⚠️ Errors Encountered:")
            for error in results['errors'][:5]:  # Show first 5 errors
                print(f"   {error}")
        
        # Get updated database stats
        print("\n📊 Updated Database Status:")
        updated_stats = await db.database_stats()
        print(f"   Total Records: {updated_stats['total_records']:,}")
        print(f"   Database Size: {updated_stats['database_size_mb']} MB")
        
        # Check data quality for backtesting
        await self._assess_backtest_readiness(db)
    
    async def _assess_backtest_readiness(self, db):
        """Assess if data is ready for backtesting"""
        print("\n🎯 Backtest Readiness Assessment")
        print("=" * 40)
        
        ready_symbols = 0
        min_records_needed = 500  # ~2 years of trading data
        
        for symbol in self.target_symbols:
            coverage = await db.get_data_coverage(symbol)
            
            if coverage and coverage['total_records'] >= min_records_needed:
                ready_symbols += 1
                print(f"✅ {symbol}: {coverage['total_records']} records - READY")
            elif coverage:
                print(f"⚠️ {symbol}: {coverage['total_records']} records - INSUFFICIENT")
            else:
                print(f"❌ {symbol}: No data - MISSING")
        
        readiness_percentage = (ready_symbols / len(self.target_symbols)) * 100
        
        print(f"\n📊 Backtest Readiness: {ready_symbols}/{len(self.target_symbols)} symbols ({readiness_percentage:.1f}%)")
        
        if readiness_percentage >= 70:
            print("🚀 READY FOR BACKTESTING!")
            print("\nNext steps:")
            print("1. Run: python real_data_backtest.py")
            print("2. Compare with simulated results")
            print("3. Analyze performance differences")
        elif readiness_percentage >= 40:
            print("⚠️ PARTIALLY READY - Consider proceeding with available data")
            print("Some strategies may work with current data coverage")
        else:
            print("❌ NOT READY - Need more data collection")
            print("Consider:")
            print("1. Check API credentials and rate limits")
            print("2. Try alternative data sources")
            print("3. Focus on symbols with better data coverage")

async def main():
    """Main collection function"""
    collector = ExtendedDataCollector()
    await collector.extend_data_collection()

if __name__ == "__main__":
    asyncio.run(main())