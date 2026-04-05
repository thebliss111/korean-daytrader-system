#!/usr/bin/env python3
"""
Historical Data Collection Runner
- Executes KI API data collection
- Populates local SQLite database
- Generates collection reports
"""

import asyncio
import sys
from pathlib import Path
from datetime import datetime, timedelta

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / "src"))

from src.utils.config_manager import ConfigManager
from src.utils.logger import setup_logger
from src.data_collection.ki_data_collector import KIDataCollector
from src.data_collection.database_manager import HistoricalDataDB


async def main():
    """Run historical data collection"""
    print("🚀 Starting Historical Data Collection")
    print("=" * 70)
    
    logger = setup_logger("DataCollectionRunner")
    
    try:
        # Load configuration
        config_manager = ConfigManager()
        config = config_manager.load_config()
        
        # Check API credentials
        api_config = config['api']['korea_investment']
        if not api_config.get('app_key') or not api_config.get('app_secret'):
            print("❌ Missing Korea Investment API credentials")
            print("   Please check your .env file for KI_APP_KEY and KI_APP_SECRET")
            return
        
        print(f"🔑 API Mode: {'Paper Trading' if api_config['is_paper'] else 'Live Trading'}")
        print(f"📊 Target Symbols: 37 Korean stocks")
        print(f"📅 Collection Period: Up to 1000 days")
        print(f"🗄️  Database: SQLite (data/historical_data.db)")
        
        # Initialize collector
        print("\n🔧 Initializing data collector...")
        collector = KIDataCollector(config)
        
        # Initialize KI API client
        await collector.ki_client.initialize()
        
        # Check database status before collection
        print("\n📊 Checking current database status...")
        db_status = await collector.get_database_status()
        
        print(f"   📈 Current symbols in DB: {db_status['symbols_available']}")
        if db_status['stats']['total_records'] > 0:
            print(f"   📊 Total records: {db_status['stats']['total_records']:,}")
            print(f"   📅 Date range: {db_status['stats']['date_range']['start']} to {db_status['stats']['date_range']['end']}")
        else:
            print("   📊 Database is empty - starting fresh collection")
        
        # Execute collection (auto-start with full collection for testing)
        print("\n🔄 Starting full historical data collection...")
        print("   (This may take 10-15 minutes due to API rate limits)")
        summary = await collector.collect_all_historical_data()
        
        # Display collection results
        print("\n" + "=" * 70)
        print("📊 COLLECTION RESULTS")
        print("=" * 70)
        
        duration = summary['duration']
        print(f"⏱️  Duration: {duration}")
        print(f"📊 Symbols Processed: {summary['symbols_processed']}")
        print(f"✅ Successful: {summary['symbols_success']}")
        print(f"❌ Failed: {summary['symbols_failed']}")
        print(f"📈 Total Records Added: {summary['total_records']:,}")
        
        if summary['errors']:
            print(f"\n⚠️  Errors encountered:")
            for error in summary['errors'][:5]:  # Show first 5 errors
                print(f"   • {error}")
            if len(summary['errors']) > 5:
                print(f"   ... and {len(summary['errors']) - 5} more errors")
        
        # Database statistics after collection
        final_stats = summary.get('database_stats', {})
        if final_stats:
            print(f"\n📊 Final Database Statistics:")
            print(f"   📈 Total Records: {final_stats['total_records']:,}")
            print(f"   🏢 Unique Symbols: {final_stats['unique_symbols']}")
            print(f"   📅 Date Range: {final_stats['date_range']['start']} to {final_stats['date_range']['end']}")
            print(f"   💾 Database Size: {final_stats['database_size_mb']:.1f} MB")
        
        # Success assessment
        success_rate = summary['symbols_success'] / summary['symbols_processed'] if summary['symbols_processed'] > 0 else 0
        
        if success_rate >= 0.9:
            grade = "🏆 Excellent - Ready for backtesting"
        elif success_rate >= 0.75:
            grade = "🥇 Very Good - Minor data gaps acceptable"
        elif success_rate >= 0.5:
            grade = "🥈 Good - Some symbols missing"
        else:
            grade = "🥉 Partial - Consider re-running collection"
        
        print(f"\n🏅 Collection Grade: {grade}")
        print(f"📊 Success Rate: {success_rate:.1%}")
        
        if summary['total_records'] > 10000:
            print("\n🎉 Sufficient data collected for comprehensive backtesting!")
        elif summary['total_records'] > 1000:
            print("\n✅ Basic data collected - suitable for limited backtesting")
        else:
            print("\n⚠️  Limited data collected - consider checking API connectivity")
        
        print(f"\n📁 Detailed collection report saved to: reports/data_collection/")
        print("🎯 Next step: Run backtesting with real historical data")
        
    except Exception as e:
        logger.error(f"Data collection failed: {e}")
        print(f"\n❌ Collection failed: {e}")
        print("\nPossible issues:")
        print("   • Check internet connectivity")
        print("   • Verify KI API credentials in .env file")
        print("   • Ensure API service is operational")
        print("   • Check database write permissions")
        
        import traceback
        traceback.print_exc()
        
    finally:
        # Clean up resources
        if 'collector' in locals():
            await collector.close()


if __name__ == "__main__":
    asyncio.run(main())