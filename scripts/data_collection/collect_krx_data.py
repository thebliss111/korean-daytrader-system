#!/usr/bin/env python3
"""
Collect comprehensive Korean stock market data using PyKRX
Start with top stocks by market cap for testing
"""

import sys
from pathlib import Path
sys.path.append(str(Path(__file__).parent))

from src.data_collection.pykrx_collector import PyKRXDataCollector
from pykrx import stock
from datetime import datetime
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def collect_top_stocks_by_market_cap(num_stocks: int = 100):
    """Collect data for top N stocks by market cap"""
    logger.info(f"Starting collection of top {num_stocks} Korean stocks by market cap...")
    
    # Get market cap rankings
    today = datetime.now().strftime("%Y%m%d")
    market_cap = stock.get_market_cap_by_ticker(today)
    
    # Get top N by market cap
    top_stocks = market_cap.nlargest(num_stocks, '시가총액')
    top_tickers = top_stocks.index.tolist()
    
    logger.info(f"Top 10 companies to collect:")
    for i, (ticker, row) in enumerate(top_stocks.head(10).iterrows()):
        name = stock.get_market_ticker_name(ticker)
        cap_trillion = row['시가총액'] / 1_000_000_000_000
        logger.info(f"  {i+1}. {ticker} - {name}: {cap_trillion:.1f}조원")
    
    # Initialize collector
    collector = PyKRXDataCollector()
    
    try:
        collector.initialize_database()
        
        # Collect stock info first
        logger.info("Collecting stock information...")
        for ticker in top_tickers:
            try:
                name = stock.get_market_ticker_name(ticker)
                market = "KOSPI" if ticker in stock.get_market_ticker_list(today, market="KOSPI") else "KOSDAQ"
                
                collector.cursor.execute("""
                    INSERT OR REPLACE INTO stock_info (ticker, name, market)
                    VALUES (?, ?, ?)
                """, (ticker, name, market))
                
            except Exception as e:
                logger.warning(f"Failed to get info for {ticker}: {e}")
        
        collector.conn.commit()
        
        # Collect historical data
        logger.info("Collecting 5 years of historical data...")
        for i, ticker in enumerate(top_tickers):
            logger.info(f"[{i+1}/{len(top_tickers)}] Collecting data for {ticker}...")
            collector.collect_historical_data(ticker, years=5)
            
            # Progress update every 10 stocks
            if (i + 1) % 10 == 0:
                stats = collector.get_database_stats()
                logger.info(f"Progress: {i+1}/{len(top_tickers)} stocks completed")
        
        # Final statistics
        logger.info("\n" + "="*60)
        logger.info("COLLECTION COMPLETE!")
        logger.info("="*60)
        stats = collector.get_database_stats()
        
        # Show sample data
        sample_prices = collector.cursor.execute("""
            SELECT ticker, COUNT(*) as days, MIN(date) as start_date, MAX(date) as end_date
            FROM daily_prices
            GROUP BY ticker
            LIMIT 5
        """).fetchall()
        
        logger.info("\nSample data collected:")
        for ticker, days, start, end in sample_prices:
            name = stock.get_market_ticker_name(ticker)
            logger.info(f"  {ticker} ({name}): {days} days from {start} to {end}")
        
    finally:
        collector.close()


if __name__ == "__main__":
    # Collect top 100 stocks first
    collect_top_stocks_by_market_cap(100)