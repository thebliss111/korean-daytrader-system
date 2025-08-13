#!/usr/bin/env python3
"""
Backtest Runner for Ha Seung-hoon Day Trading Strategies
Command-line interface for comprehensive backtesting with historical data
"""

import asyncio
import argparse
import logging
import sys
import json
from datetime import datetime, date, timedelta
from pathlib import Path

# Add src to path for imports
sys.path.append(str(Path(__file__).parent / "src"))

from src.backtest.backtest_engine import BacktestEngine
from src.backtest.historical_data import HistoricalDataManager

from src.config.daytrading_settings import daytrading_settings

def setup_logging(log_level: str = "INFO"):
    """Setup logging for backtest runner"""
    logging.basicConfig(
        level=getattr(logging, log_level.upper()),
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.StreamHandler(),
            logging.FileHandler('logs/backtest.log')
        ]
    )

def parse_date(date_str: str) -> date:
    """Parse date string in YYYY-MM-DD format"""
    try:
        return datetime.strptime(date_str, '%Y-%m-%d').date()
    except ValueError:
        raise argparse.ArgumentTypeError(f"Invalid date format: {date_str}. Use YYYY-MM-DD")

async def download_data_if_needed(data_manager: HistoricalDataManager, 
                                start_date: date, 
                                end_date: date, 
                                symbols: list = None) -> bool:
    """Download historical data if not available"""
    try:
        logger = logging.getLogger("backtest.runner")
        logger.info("Checking for available historical data...")
        
        # Check if we have any data
        universe = await data_manager.get_stock_universe()
        if not universe:
            logger.info("No stock universe found, creating default universe...")
            await data_manager._create_korean_stock_universe()
            universe = await data_manager.get_stock_universe()
        
        # Use provided symbols or default to first 10 stocks
        test_symbols = symbols or universe[:10]
        
        # Check if we need to download data
        needs_download = False
        for symbol in test_symbols[:3]:  # Check first 3 symbols
            data = await data_manager.get_daily_data(symbol, start_date, end_date)
            if data.empty:
                needs_download = True
                break
        
        if needs_download:
            logger.info(f"Downloading historical data for {len(test_symbols)} symbols...")
            success = await data_manager.download_historical_data(
                symbols=test_symbols,
                start_date=datetime.combine(start_date, datetime.min.time()),
                end_date=datetime.combine(end_date, datetime.min.time())
            )
            
            if success:
                logger.info("Historical data download completed successfully")
                return True
            else:
                logger.error("Failed to download historical data")
                return False
        else:
            logger.info("Historical data already available")
            return True
            
    except Exception as e:
        logger.error(f"Error downloading data: {str(e)}")
        return False

def print_backtest_summary(results: dict):
    """Print formatted backtest results summary"""
    if "error" in results:
        print(f"❌ Backtest failed: {results['error']}")
        return
    
    summary = results.get("summary", {})
    metrics = results.get("metrics", {})
    session_analysis = results.get("session_analysis", {})
    
    print("\n" + "="*80)
    print("🚀 HA SEUNG-HOON BACKTEST RESULTS")
    print("="*80)
    
    # Overall Performance
    print(f"\n📊 OVERALL PERFORMANCE")
    print(f"Initial Capital:     {summary.get('initial_capital', 0):>15,} KRW")
    print(f"Final Capital:       {summary.get('final_capital', 0):>15,} KRW")
    print(f"Total Return:        {summary.get('total_return', 0):>15.2f}%")
    print(f"Total P&L:           {metrics.get('total_pnl', 0):>15,.0f} KRW")
    
    # Trading Statistics
    print(f"\n📈 TRADING STATISTICS")
    print(f"Total Trades:        {summary.get('total_trades', 0):>15}")
    print(f"Win Rate:            {summary.get('win_rate', 0):>15.1f}%")
    print(f"Profit Factor:       {summary.get('profit_factor', 0):>15.2f}")
    print(f"Sharpe Ratio:        {summary.get('sharpe_ratio', 0):>15.2f}")
    print(f"Max Drawdown:        {summary.get('max_drawdown', 0):>15.2f}%")
    
    # Trade Analysis
    print(f"\n💰 TRADE ANALYSIS")
    print(f"Average Win:         {metrics.get('avg_win', 0):>15,.0f} KRW")
    print(f"Average Loss:        {metrics.get('avg_loss', 0):>15,.0f} KRW")
    print(f"Largest Win:         {metrics.get('largest_win', 0):>15,.0f} KRW")
    print(f"Largest Loss:        {metrics.get('largest_loss', 0):>15,.0f} KRW")
    print(f"Avg Holding Time:    {metrics.get('avg_holding_time_hours', 0):>15.1f} hours")
    
    # Risk Metrics
    print(f"\n⚠️  RISK METRICS")
    print(f"Avg MAE:             {metrics.get('avg_mae', 0):>15.2f}%")
    print(f"Avg MFE:             {metrics.get('avg_mfe', 0):>15.2f}%")
    
    # Session Performance
    print(f"\n🕐 SESSION ANALYSIS")
    morning = session_analysis.get("morning", {})
    midday = session_analysis.get("midday", {})
    closing = session_analysis.get("closing", {})
    
    print(f"Morning (9:00-10:00):")
    print(f"  Trades:            {morning.get('trades', 0):>15}")
    print(f"  P&L:               {morning.get('pnl', 0):>15,.0f} KRW")
    print(f"  Avg P&L/Trade:     {morning.get('avg_pnl', 0):>15,.0f} KRW")
    
    print(f"Midday (10:00-14:00):")
    print(f"  Trades:            {midday.get('trades', 0):>15}")
    print(f"  P&L:               {midday.get('pnl', 0):>15,.0f} KRW")
    print(f"  Avg P&L/Trade:     {midday.get('avg_pnl', 0):>15,.0f} KRW")
    
    print(f"Closing (14:00-15:20):")
    print(f"  Trades:            {closing.get('trades', 0):>15}")
    print(f"  P&L:               {closing.get('pnl', 0):>15,.0f} KRW")
    print(f"  Avg P&L/Trade:     {closing.get('avg_pnl', 0):>15,.0f} KRW")
    
    print("\n" + "="*80)
    
    # Performance Assessment
    win_rate = summary.get('win_rate', 0)
    profit_factor = summary.get('profit_factor', 0)
    total_return = summary.get('total_return', 0)
    
    if win_rate >= 65 and profit_factor >= 2.0 and total_return > 0:
        print("✅ EXCELLENT: Strategy performance exceeds Ha Seung-hoon targets!")
    elif win_rate >= 55 and profit_factor >= 1.5:
        print("👍 GOOD: Strategy shows positive performance with room for improvement")
    elif total_return > 0:
        print("⚖️  MIXED: Strategy is profitable but below optimal parameters")
    else:
        print("❌ POOR: Strategy needs optimization or different market conditions")
    
    print("="*80)

async def save_detailed_results(results: dict, output_file: str):
    """Save detailed backtest results to JSON file"""
    try:
        # Create output directory if it doesn't exist
        output_path = Path(output_file)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Add timestamp to results
        results["backtest_timestamp"] = datetime.now().isoformat()
        results["backtest_version"] = "1.0"
        
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(results, f, indent=2, ensure_ascii=False, default=str)
        
        print(f"\n💾 Detailed results saved to: {output_file}")
        
    except Exception as e:
        print(f"❌ Failed to save results: {str(e)}")

def get_sample_symbols() -> list:
    """Get sample Korean stock symbols for backtesting"""
    return [
        "005930.KS",  # Samsung Electronics
        "000660.KS",  # SK Hynix
        "035420.KS",  # NAVER
        "051910.KS",  # LG Chem
        "035720.KS",  # Kakao
        "096770.KS",  # SK Innovation
        "068270.KS",  # Celltrion
        "066570.KS",  # LG Electronics
        "000270.KS",  # Kia
        "005380.KS",  # Hyundai Motor
    ]

async def main():
    """Main backtest runner"""
    parser = argparse.ArgumentParser(
        description="Run comprehensive backtests of Ha Seung-hoon day trading strategies",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Quick 1-month backtest
  python run_backtest.py -s 2024-01-01 -e 2024-01-31
  
  # Full year backtest with custom symbols
  python run_backtest.py -s 2023-01-01 -e 2023-12-31 --symbols 005930.KS,000660.KS
  
  # Backtest with data download and detailed output
  python run_backtest.py -s 2024-01-01 -e 2024-03-31 --download --output results.json
        """
    )
    
    # Date range
    parser.add_argument('-s', '--start-date', type=parse_date, required=True,
                       help='Backtest start date (YYYY-MM-DD)')
    parser.add_argument('-e', '--end-date', type=parse_date, required=True,
                       help='Backtest end date (YYYY-MM-DD)')
    
    # Symbols
    parser.add_argument('--symbols', type=str,
                       help='Comma-separated list of stock symbols (e.g., 005930.KS,000660.KS)')
    parser.add_argument('--sample', action='store_true',
                       help='Use sample of top Korean stocks (default if no symbols specified)')
    
    # Capital
    parser.add_argument('-c', '--capital', type=float, default=10_000_000,
                       help='Initial capital in KRW (default: 10,000,000)')
    
    # Data management
    parser.add_argument('--download', action='store_true',
                       help='Download historical data if not available')
    parser.add_argument('--force-download', action='store_true',
                       help='Force re-download of historical data')
    
    # Output
    parser.add_argument('-o', '--output', type=str,
                       help='Save detailed results to JSON file')
    parser.add_argument('--log-level', choices=['DEBUG', 'INFO', 'WARNING', 'ERROR'],
                       default='INFO', help='Logging level')
    
    # Performance
    parser.add_argument('--quick', action='store_true',
                       help='Quick backtest with limited symbols (5 stocks max)')
    
    args = parser.parse_args()
    
    # Validate dates
    if args.start_date >= args.end_date:
        print("❌ Error: Start date must be before end date")
        return 1
    
    if args.end_date > date.today():
        print("❌ Error: End date cannot be in the future")
        return 1
    
    # Setup logging
    setup_logging(args.log_level)
    logger = logging.getLogger("backtest.runner")
    
    # Create logs directory
    Path("logs").mkdir(exist_ok=True)
    
    print("🚀 Ha Seung-hoon Day Trading Strategy Backtest")
    print(f"📅 Period: {args.start_date} to {args.end_date}")
    print(f"💰 Initial Capital: {args.capital:,.0f} KRW")
    
    try:
        # Prepare symbols
        if args.symbols:
            symbols = [s.strip() for s in args.symbols.split(',')]
        else:
            symbols = get_sample_symbols()
        
        if args.quick and len(symbols) > 5:
            symbols = symbols[:5]
            print(f"🏃 Quick mode: Using first 5 symbols")
        
        print(f"📈 Symbols: {', '.join(symbols)}")
        
        # Initialize engines
        print("\n⚙️  Initializing backtest engines...")
        data_manager = HistoricalDataManager()
        backtest_engine = BacktestEngine()
        
        # Initialize components
        if not await data_manager.initialize():
            print("❌ Failed to initialize data manager")
            return 1
        
        if not await backtest_engine.initialize():
            print("❌ Failed to initialize backtest engine")
            return 1
        
        # Download data if needed
        if args.download or args.force_download:
            print("\n📥 Downloading historical data...")
            success = await download_data_if_needed(
                data_manager, args.start_date, args.end_date, symbols
            )
            if not success:
                print("❌ Failed to download historical data")
                return 1
        
        # Run backtest
        print(f"\n🔄 Running backtest...")
        logger.info(f"Starting backtest for {len(symbols)} symbols from {args.start_date} to {args.end_date}")
        
        results = await backtest_engine.run_backtest(
            start_date=args.start_date,
            end_date=args.end_date,
            symbols=symbols,
            initial_capital=args.capital
        )
        
        if "error" in results:
            print(f"❌ Backtest failed: {results['error']}")
            return 1
        
        # Display results
        print_backtest_summary(results)
        
        # Save detailed results if requested
        if args.output:
            await save_detailed_results(results, args.output)
        
        # Close components
        await data_manager.close()
        await backtest_engine.close()
        
        print("\n✅ Backtest completed successfully!")
        return 0
        
    except KeyboardInterrupt:
        print("\n⏹️  Backtest interrupted by user")
        return 1
    except Exception as e:
        logger.error(f"Backtest error: {str(e)}", exc_info=True)
        print(f"\n❌ Backtest failed: {str(e)}")
        return 1

if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)