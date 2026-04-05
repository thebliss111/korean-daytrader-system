#!/usr/bin/env python3
"""
Batch collection of KRX data
Collects data in smaller batches to avoid timeouts
"""

import sys
from pathlib import Path
sys.path.append(str(Path(__file__).parent))

from src.data_collection.pykrx_collector import PyKRXDataCollector
from pykrx import stock
from datetime import datetime
import logging
import sqlite3

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def get_uncollected_tickers(db_path: str, top_n: int = 100):
    """Get tickers that haven't been collected yet"""
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    # Get tickers with no price data
    uncollected = cursor.execute("""
        SELECT si.ticker, si.name
        FROM stock_info si
        LEFT JOIN (
            SELECT ticker, COUNT(*) as count
            FROM daily_prices
            GROUP BY ticker
        ) dp ON si.ticker = dp.ticker
        WHERE dp.count IS NULL OR dp.count = 0
        ORDER BY si.ticker
        LIMIT ?
    """, (top_n,)).fetchall()
    
    conn.close()
    return uncollected


def collect_batch(batch_size: int = 10):
    """Collect data in batches"""
    db_path = "data/korean_stocks_full.db"
    
    # Get uncollected tickers
    uncollected = get_uncollected_tickers(db_path, batch_size)
    
    if not uncollected:
        logger.info("All stocks have been collected!")
        return False
    
    logger.info(f"Found {len(uncollected)} uncollected stocks")
    logger.info(f"Collecting batch of {len(uncollected)} stocks...")
    
    collector = PyKRXDataCollector()
    collector.initialize_database()  # Initialize connection
    
    try:
        for i, (ticker, name) in enumerate(uncollected):
            logger.info(f"[{i+1}/{len(uncollected)}] Collecting {ticker} - {name}...")
            collector.collect_historical_data(ticker, years=5)
        
        # Show progress
        stats = collector.get_database_stats()
        
    finally:
        collector.close()
    
    return True


def continue_collection():
    """Continue collection until all stocks are done"""
    batch_num = 1
    
    while True:
        logger.info(f"\n{'='*60}")
        logger.info(f"Starting batch #{batch_num}")
        logger.info(f"{'='*60}")
        
        has_more = collect_batch(batch_size=10)
        
        if not has_more:
            break
        
        batch_num += 1
        
        # Show overall progress
        check_overall_progress()


def check_overall_progress():
    """Check overall collection progress"""
    db_path = Path("data/korean_stocks_full.db")
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    total_stocks = cursor.execute("SELECT COUNT(*) FROM stock_info").fetchone()[0]
    collected_stocks = cursor.execute("""
        SELECT COUNT(DISTINCT ticker) 
        FROM daily_prices
    """).fetchone()[0]
    
    progress = (collected_stocks / total_stocks) * 100 if total_stocks > 0 else 0
    
    logger.info(f"\n📊 Overall Progress: {collected_stocks}/{total_stocks} stocks ({progress:.1f}%)")
    
    conn.close()


if __name__ == "__main__":
    # Check current status first
    check_overall_progress()
    
    # Continue collection
    continue_collection()
    
    logger.info("\n✅ Collection completed!")