"""
Historical Data Database Manager
- SQLite database for Korean stock historical data
- Efficient storage and retrieval
- Data integrity and indexing
"""

import sqlite3
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple, Any
from pathlib import Path
import asyncio
from contextlib import asynccontextmanager
import aiosqlite

from ..utils.logger import setup_logger


class HistoricalDataDB:
    """Historical data database manager"""
    
    def __init__(self, db_path: str = "data/historical_data.db"):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.logger = setup_logger("HistoricalDataDB")
        
        # Initialize database
        asyncio.create_task(self._initialize_database())
    
    async def _initialize_database(self):
        """Create database tables if they don't exist"""
        async with aiosqlite.connect(self.db_path) as db:
            # Daily OHLCV data table
            await db.execute("""
                CREATE TABLE IF NOT EXISTS daily_prices (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    symbol TEXT NOT NULL,
                    date DATE NOT NULL,
                    open REAL NOT NULL,
                    high REAL NOT NULL,
                    low REAL NOT NULL,
                    close REAL NOT NULL,
                    volume INTEGER NOT NULL,
                    adj_close REAL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(symbol, date)
                )
            """)
            
            # Technical indicators table
            await db.execute("""
                CREATE TABLE IF NOT EXISTS technical_indicators (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    symbol TEXT NOT NULL,
                    date DATE NOT NULL,
                    ma5 REAL,
                    ma10 REAL,
                    ma20 REAL,
                    ma50 REAL,
                    ma200 REAL,
                    rsi REAL,
                    momentum_5 REAL,
                    momentum_10 REAL,
                    momentum_20 REAL,
                    volume_ma20 REAL,
                    volume_ratio REAL,
                    volatility_20 REAL,
                    rs_rating REAL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(symbol, date)
                )
            """)
            
            # Stock metadata table
            await db.execute("""
                CREATE TABLE IF NOT EXISTS stock_metadata (
                    symbol TEXT PRIMARY KEY,
                    company_name TEXT,
                    sector TEXT,
                    market TEXT,
                    first_date DATE,
                    last_date DATE,
                    total_records INTEGER DEFAULT 0,
                    last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # Data collection log
            await db.execute("""
                CREATE TABLE IF NOT EXISTS collection_log (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    symbol TEXT NOT NULL,
                    collection_date DATE NOT NULL,
                    records_added INTEGER DEFAULT 0,
                    start_date DATE,
                    end_date DATE,
                    status TEXT DEFAULT 'SUCCESS',
                    error_message TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # Create indexes for better performance
            await db.execute("CREATE INDEX IF NOT EXISTS idx_daily_prices_symbol_date ON daily_prices(symbol, date)")
            await db.execute("CREATE INDEX IF NOT EXISTS idx_technical_indicators_symbol_date ON technical_indicators(symbol, date)")
            await db.execute("CREATE INDEX IF NOT EXISTS idx_collection_log_symbol ON collection_log(symbol)")
            
            await db.commit()
            self.logger.info("Database initialized successfully")

    async def insert_daily_data(self, symbol: str, data: List[Dict[str, Any]]) -> int:
        """Insert daily price data for a symbol"""
        if not data:
            return 0
        
        async with aiosqlite.connect(self.db_path) as db:
            # Prepare data for insertion
            records = []
            for item in data:
                records.append((
                    symbol,
                    item['date'],
                    float(item['open']),
                    float(item['high']),
                    float(item['low']),
                    float(item['close']),
                    int(item['volume']),
                    float(item.get('adj_close', item['close']))
                ))
            
            # Insert with conflict resolution (ignore duplicates)
            await db.executemany("""
                INSERT OR IGNORE INTO daily_prices 
                (symbol, date, open, high, low, close, volume, adj_close)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, records)
            
            rows_inserted = db.total_changes
            await db.commit()
            
            self.logger.info(f"Inserted {rows_inserted} records for {symbol}")
            return rows_inserted

    async def insert_technical_indicators(self, symbol: str, indicators: List[Dict[str, Any]]) -> int:
        """Insert technical indicators for a symbol"""
        if not indicators:
            return 0
        
        async with aiosqlite.connect(self.db_path) as db:
            records = []
            for item in indicators:
                records.append((
                    symbol,
                    item['date'],
                    item.get('ma5'), item.get('ma10'), item.get('ma20'),
                    item.get('ma50'), item.get('ma200'),
                    item.get('rsi'),
                    item.get('momentum_5'), item.get('momentum_10'), item.get('momentum_20'),
                    item.get('volume_ma20'), item.get('volume_ratio'),
                    item.get('volatility_20'), item.get('rs_rating')
                ))
            
            await db.executemany("""
                INSERT OR REPLACE INTO technical_indicators 
                (symbol, date, ma5, ma10, ma20, ma50, ma200, rsi,
                 momentum_5, momentum_10, momentum_20, volume_ma20, 
                 volume_ratio, volatility_20, rs_rating)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, records)
            
            rows_inserted = db.total_changes
            await db.commit()
            
            self.logger.info(f"Inserted {rows_inserted} technical indicator records for {symbol}")
            return rows_inserted

    async def update_stock_metadata(self, symbol: str, company_name: str = None, 
                                  sector: str = None, market: str = None):
        """Update stock metadata"""
        async with aiosqlite.connect(self.db_path) as db:
            # Get first and last dates
            cursor = await db.execute("""
                SELECT MIN(date), MAX(date), COUNT(*)
                FROM daily_prices WHERE symbol = ?
            """, (symbol,))
            
            result = await cursor.fetchone()
            first_date, last_date, total_records = result if result else (None, None, 0)
            
            # Insert or update metadata
            await db.execute("""
                INSERT OR REPLACE INTO stock_metadata 
                (symbol, company_name, sector, market, first_date, last_date, total_records)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (symbol, company_name, sector, market, first_date, last_date, total_records))
            
            await db.commit()

    async def get_historical_data(self, symbol: str, start_date: str = None, 
                                end_date: str = None, include_indicators: bool = True) -> pd.DataFrame:
        """Retrieve historical data for a symbol"""
        async with aiosqlite.connect(self.db_path) as db:
            # Base query
            if include_indicators:
                query = """
                    SELECT p.*, t.ma5, t.ma10, t.ma20, t.ma50, t.ma200,
                           t.rsi, t.momentum_5, t.momentum_10, t.momentum_20,
                           t.volume_ma20, t.volume_ratio, t.volatility_20, t.rs_rating
                    FROM daily_prices p
                    LEFT JOIN technical_indicators t ON p.symbol = t.symbol AND p.date = t.date
                    WHERE p.symbol = ?
                """
            else:
                query = "SELECT * FROM daily_prices WHERE symbol = ?"
            
            params = [symbol]
            
            # Add date filters
            if start_date:
                query += " AND p.date >= ?" if include_indicators else " AND date >= ?"
                params.append(start_date)
            
            if end_date:
                query += " AND p.date <= ?" if include_indicators else " AND date <= ?"
                params.append(end_date)
            
            query += " ORDER BY " + ("p.date" if include_indicators else "date")
            
            # Execute query
            cursor = await db.execute(query, params)
            rows = await cursor.fetchall()
            
            if not rows:
                return pd.DataFrame()
            
            # Get column names
            columns = [description[0] for description in cursor.description]
            
            # Create DataFrame
            df = pd.DataFrame(rows, columns=columns)
            df['date'] = pd.to_datetime(df['date'])
            df.set_index('date', inplace=True)
            
            return df

    async def get_available_symbols(self) -> List[str]:
        """Get list of symbols with data in database"""
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute("SELECT DISTINCT symbol FROM daily_prices ORDER BY symbol")
            rows = await cursor.fetchall()
            return [row[0] for row in rows]

    async def get_data_coverage(self, symbol: str = None) -> Dict[str, Any]:
        """Get data coverage information"""
        async with aiosqlite.connect(self.db_path) as db:
            if symbol:
                cursor = await db.execute("""
                    SELECT symbol, MIN(date) as first_date, MAX(date) as last_date, 
                           COUNT(*) as total_records
                    FROM daily_prices 
                    WHERE symbol = ?
                    GROUP BY symbol
                """, (symbol,))
            else:
                cursor = await db.execute("""
                    SELECT symbol, MIN(date) as first_date, MAX(date) as last_date, 
                           COUNT(*) as total_records
                    FROM daily_prices 
                    GROUP BY symbol
                    ORDER BY symbol
                """)
            
            rows = await cursor.fetchall()
            
            if symbol and rows:
                row = rows[0]
                return {
                    'symbol': row[0],
                    'first_date': row[1],
                    'last_date': row[2],
                    'total_records': row[3],
                    'trading_days': row[3]  # Approximate
                }
            elif not symbol:
                coverage = {}
                for row in rows:
                    coverage[row[0]] = {
                        'first_date': row[1],
                        'last_date': row[2],
                        'total_records': row[3]
                    }
                return coverage
            else:
                return {}

    async def log_collection_activity(self, symbol: str, records_added: int, 
                                    start_date: str, end_date: str, 
                                    status: str = "SUCCESS", error_message: str = None):
        """Log data collection activity"""
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute("""
                INSERT INTO collection_log 
                (symbol, collection_date, records_added, start_date, end_date, status, error_message)
                VALUES (?, DATE('now'), ?, ?, ?, ?, ?)
            """, (symbol, records_added, start_date, end_date, status, error_message))
            
            await db.commit()

    async def get_missing_dates(self, symbol: str, start_date: str, end_date: str) -> List[str]:
        """Find missing trading dates for a symbol"""
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute("""
                SELECT date FROM daily_prices 
                WHERE symbol = ? AND date BETWEEN ? AND ?
                ORDER BY date
            """, (symbol, start_date, end_date))
            
            existing_dates = set(row[0] for row in await cursor.fetchall())
            
            # Generate expected business days
            date_range = pd.bdate_range(start=start_date, end=end_date)
            expected_dates = set(date.strftime('%Y-%m-%d') for date in date_range)
            
            missing_dates = sorted(expected_dates - existing_dates)
            return missing_dates

    async def database_stats(self) -> Dict[str, Any]:
        """Get comprehensive database statistics"""
        async with aiosqlite.connect(self.db_path) as db:
            # Total records
            cursor = await db.execute("SELECT COUNT(*) FROM daily_prices")
            total_records = (await cursor.fetchone())[0]
            
            # Unique symbols
            cursor = await db.execute("SELECT COUNT(DISTINCT symbol) FROM daily_prices")
            unique_symbols = (await cursor.fetchone())[0]
            
            # Date range
            cursor = await db.execute("SELECT MIN(date), MAX(date) FROM daily_prices")
            date_range = await cursor.fetchone()
            
            # Database size
            db_size = self.db_path.stat().st_size if self.db_path.exists() else 0
            
            # Recent collection activity
            cursor = await db.execute("""
                SELECT COUNT(*), SUM(records_added) 
                FROM collection_log 
                WHERE collection_date >= DATE('now', '-7 days')
            """)
            recent_activity = await cursor.fetchone()
            
            return {
                'total_records': total_records,
                'unique_symbols': unique_symbols,
                'date_range': {
                    'start': date_range[0] if date_range[0] else None,
                    'end': date_range[1] if date_range[1] else None
                },
                'database_size_mb': round(db_size / (1024 * 1024), 2),
                'recent_collections': recent_activity[0] if recent_activity[0] else 0,
                'recent_records_added': recent_activity[1] if recent_activity[1] else 0
            }

    async def cleanup_old_data(self, days_to_keep: int = 365 * 5):
        """Clean up old data beyond specified days"""
        cutoff_date = (datetime.now() - timedelta(days=days_to_keep)).strftime('%Y-%m-%d')
        
        async with aiosqlite.connect(self.db_path) as db:
            # Delete old price data
            await db.execute("DELETE FROM daily_prices WHERE date < ?", (cutoff_date,))
            
            # Delete old technical indicators
            await db.execute("DELETE FROM technical_indicators WHERE date < ?", (cutoff_date,))
            
            # Delete old collection logs
            log_cutoff = (datetime.now() - timedelta(days=30)).strftime('%Y-%m-%d')
            await db.execute("DELETE FROM collection_log WHERE collection_date < ?", (log_cutoff,))
            
            await db.commit()
            
            # Vacuum to reclaim space
            await db.execute("VACUUM")
            
            self.logger.info(f"Cleaned up data older than {cutoff_date}")

    async def close(self):
        """Close database connection"""
        # Note: aiosqlite doesn't require explicit closing for context managers
        pass