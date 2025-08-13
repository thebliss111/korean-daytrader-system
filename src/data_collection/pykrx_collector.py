#!/usr/bin/env python3
"""
PyKRX Data Collector - Comprehensive Korean Stock Market Data
Collects data for all KOSPI and KOSDAQ stocks with 5+ years of history
"""

import asyncio
import sqlite3
from datetime import datetime, timedelta
from pathlib import Path
from typing import List, Dict, Optional, Tuple
import pandas as pd
from pykrx import stock
import time
import logging
from tqdm import tqdm
import numpy as np


class PyKRXDataCollector:
    """Collect comprehensive Korean stock market data using pykrx"""
    
    def __init__(self, db_path: str = "data/korean_stocks_full.db"):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(exist_ok=True)
        self.logger = self._setup_logger()
        self.conn = None
        self.cursor = None
        
    def _setup_logger(self) -> logging.Logger:
        """Setup logger"""
        logger = logging.getLogger("PyKRXCollector")
        logger.setLevel(logging.INFO)
        
        handler = logging.StreamHandler()
        formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
        handler.setFormatter(formatter)
        logger.addHandler(handler)
        
        return logger
    
    def initialize_database(self):
        """Create database tables for comprehensive stock data"""
        self.conn = sqlite3.connect(self.db_path)
        self.cursor = self.conn.cursor()
        
        # Stock info table
        self.cursor.execute("""
            CREATE TABLE IF NOT EXISTS stock_info (
                ticker TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                market TEXT NOT NULL,
                sector TEXT,
                listing_date DATE,
                last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # Daily price data
        self.cursor.execute("""
            CREATE TABLE IF NOT EXISTS daily_prices (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ticker TEXT NOT NULL,
                date DATE NOT NULL,
                open REAL NOT NULL,
                high REAL NOT NULL,
                low REAL NOT NULL,
                close REAL NOT NULL,
                volume INTEGER NOT NULL,
                change_rate REAL,
                UNIQUE(ticker, date),
                FOREIGN KEY (ticker) REFERENCES stock_info(ticker)
            )
        """)
        
        # Fundamental data
        self.cursor.execute("""
            CREATE TABLE IF NOT EXISTS fundamentals (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ticker TEXT NOT NULL,
                date DATE NOT NULL,
                per REAL,
                pbr REAL,
                eps REAL,
                bps REAL,
                div_yield REAL,
                market_cap BIGINT,
                UNIQUE(ticker, date),
                FOREIGN KEY (ticker) REFERENCES stock_info(ticker)
            )
        """)
        
        # Investor trading data
        self.cursor.execute("""
            CREATE TABLE IF NOT EXISTS investor_trading (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ticker TEXT NOT NULL,
                date DATE NOT NULL,
                individual BIGINT,
                foreign_total BIGINT,
                institution BIGINT,
                other_corp BIGINT,
                total BIGINT,
                UNIQUE(ticker, date),
                FOREIGN KEY (ticker) REFERENCES stock_info(ticker)
            )
        """)
        
        # Technical indicators
        self.cursor.execute("""
            CREATE TABLE IF NOT EXISTS technical_indicators (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ticker TEXT NOT NULL,
                date DATE NOT NULL,
                sma_20 REAL,
                sma_50 REAL,
                sma_200 REAL,
                ema_12 REAL,
                ema_26 REAL,
                rsi_14 REAL,
                macd REAL,
                macd_signal REAL,
                bb_upper REAL,
                bb_middle REAL,
                bb_lower REAL,
                atr_14 REAL,
                volume_ratio REAL,
                UNIQUE(ticker, date),
                FOREIGN KEY (ticker) REFERENCES stock_info(ticker)
            )
        """)
        
        # Create indexes
        self.cursor.execute("CREATE INDEX IF NOT EXISTS idx_daily_ticker_date ON daily_prices(ticker, date)")
        self.cursor.execute("CREATE INDEX IF NOT EXISTS idx_fundamentals_ticker_date ON fundamentals(ticker, date)")
        self.cursor.execute("CREATE INDEX IF NOT EXISTS idx_investor_ticker_date ON investor_trading(ticker, date)")
        self.cursor.execute("CREATE INDEX IF NOT EXISTS idx_technical_ticker_date ON technical_indicators(ticker, date)")
        
        self.conn.commit()
        self.logger.info("Database initialized successfully")
    
    def get_all_tickers(self) -> Tuple[List[str], List[str]]:
        """Get all KOSPI and KOSDAQ tickers"""
        today = datetime.now().strftime("%Y%m%d")
        
        kospi_tickers = stock.get_market_ticker_list(today, market="KOSPI")
        kosdaq_tickers = stock.get_market_ticker_list(today, market="KOSDAQ")
        
        self.logger.info(f"Found {len(kospi_tickers)} KOSPI and {len(kosdaq_tickers)} KOSDAQ stocks")
        
        return kospi_tickers, kosdaq_tickers
    
    def collect_stock_info(self, tickers: List[str], market: str):
        """Collect basic stock information"""
        self.logger.info(f"Collecting stock info for {len(tickers)} {market} stocks...")
        
        for ticker in tqdm(tickers, desc=f"{market} stock info"):
            try:
                name = stock.get_market_ticker_name(ticker)
                
                self.cursor.execute("""
                    INSERT OR REPLACE INTO stock_info (ticker, name, market)
                    VALUES (?, ?, ?)
                """, (ticker, name, market))
                
            except Exception as e:
                self.logger.warning(f"Failed to get info for {ticker}: {e}")
                continue
        
        self.conn.commit()
    
    def collect_historical_data(self, ticker: str, years: int = 5):
        """Collect historical data for a single stock"""
        try:
            end_date = datetime.now()
            start_date = end_date - timedelta(days=365 * years)
            
            # Format dates for pykrx
            start_str = start_date.strftime("%Y%m%d")
            end_str = end_date.strftime("%Y%m%d")
            
            # Get OHLCV data
            ohlcv = stock.get_market_ohlcv_by_date(start_str, end_str, ticker)
            
            if ohlcv.empty:
                return
            
            # Store daily prices
            for date, row in ohlcv.iterrows():
                self.cursor.execute("""
                    INSERT OR IGNORE INTO daily_prices 
                    (ticker, date, open, high, low, close, volume, change_rate)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    ticker, date.strftime("%Y-%m-%d"),
                    row['시가'], row['고가'], row['저가'], row['종가'],
                    row['거래량'], row.get('등락률', 0)
                ))
            
            # Get fundamental data (monthly)
            fundamental = stock.get_market_fundamental_by_date(start_str, end_str, ticker, freq='m')
            
            for date, row in fundamental.iterrows():
                self.cursor.execute("""
                    INSERT OR IGNORE INTO fundamentals
                    (ticker, date, per, pbr, eps, bps, div_yield)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                """, (
                    ticker, date.strftime("%Y-%m-%d"),
                    row.get('PER', None), row.get('PBR', None),
                    row.get('EPS', None), row.get('BPS', None),
                    row.get('DIV', None)
                ))
            
            # Get investor trading data
            investor = stock.get_market_trading_value_by_date(start_str, end_str, ticker)
            
            for date, row in investor.iterrows():
                self.cursor.execute("""
                    INSERT OR IGNORE INTO investor_trading
                    (ticker, date, individual, foreign_total, institution, other_corp, total)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                """, (
                    ticker, date.strftime("%Y-%m-%d"),
                    row.get('개인', 0), row.get('외국인합계', 0),
                    row.get('기관합계', 0), row.get('기타법인', 0),
                    row.get('전체', 0)
                ))
            
            # Calculate technical indicators
            self._calculate_technical_indicators(ticker, ohlcv)
            
            self.conn.commit()
            
        except Exception as e:
            self.logger.error(f"Failed to collect data for {ticker}: {e}")
            self.conn.rollback()
    
    def _calculate_technical_indicators(self, ticker: str, df: pd.DataFrame):
        """Calculate and store technical indicators"""
        if len(df) < 200:  # Need enough data for indicators
            return
        
        # Calculate indicators
        df['SMA_20'] = df['종가'].rolling(window=20).mean()
        df['SMA_50'] = df['종가'].rolling(window=50).mean()
        df['SMA_200'] = df['종가'].rolling(window=200).mean()
        
        # EMA
        df['EMA_12'] = df['종가'].ewm(span=12, adjust=False).mean()
        df['EMA_26'] = df['종가'].ewm(span=26, adjust=False).mean()
        
        # MACD
        df['MACD'] = df['EMA_12'] - df['EMA_26']
        df['MACD_Signal'] = df['MACD'].ewm(span=9, adjust=False).mean()
        
        # RSI
        delta = df['종가'].diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
        rs = gain / loss
        df['RSI'] = 100 - (100 / (1 + rs))
        
        # Bollinger Bands
        df['BB_Middle'] = df['SMA_20']
        std = df['종가'].rolling(window=20).std()
        df['BB_Upper'] = df['BB_Middle'] + (std * 2)
        df['BB_Lower'] = df['BB_Middle'] - (std * 2)
        
        # ATR
        high_low = df['고가'] - df['저가']
        high_close = np.abs(df['고가'] - df['종가'].shift())
        low_close = np.abs(df['저가'] - df['종가'].shift())
        true_range = pd.concat([high_low, high_close, low_close], axis=1).max(axis=1)
        df['ATR'] = true_range.rolling(window=14).mean()
        
        # Volume Ratio
        df['Volume_Ratio'] = df['거래량'] / df['거래량'].rolling(window=20).mean()
        
        # Store indicators
        for date, row in df.iterrows():
            if pd.notna(row['SMA_200']):  # Only store when all indicators are available
                self.cursor.execute("""
                    INSERT OR IGNORE INTO technical_indicators
                    (ticker, date, sma_20, sma_50, sma_200, ema_12, ema_26,
                     rsi_14, macd, macd_signal, bb_upper, bb_middle, bb_lower,
                     atr_14, volume_ratio)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    ticker, date.strftime("%Y-%m-%d"),
                    row['SMA_20'], row['SMA_50'], row['SMA_200'],
                    row['EMA_12'], row['EMA_26'], row['RSI'],
                    row['MACD'], row['MACD_Signal'],
                    row['BB_Upper'], row['BB_Middle'], row['BB_Lower'],
                    row['ATR'], row['Volume_Ratio']
                ))
    
    def collect_all_stocks(self, sample_size: Optional[int] = None):
        """Collect data for all Korean stocks"""
        self.initialize_database()
        
        # Get all tickers
        kospi_tickers, kosdaq_tickers = self.get_all_tickers()
        
        # Collect stock info
        self.collect_stock_info(kospi_tickers, "KOSPI")
        self.collect_stock_info(kosdaq_tickers, "KOSDAQ")
        
        # Combine all tickers
        all_tickers = kospi_tickers + kosdaq_tickers
        
        # Sample if requested
        if sample_size:
            import random
            all_tickers = random.sample(all_tickers, min(sample_size, len(all_tickers)))
            self.logger.info(f"Sampling {len(all_tickers)} stocks for collection")
        
        # Collect historical data
        self.logger.info(f"Collecting 5 years of historical data for {len(all_tickers)} stocks...")
        
        for i, ticker in enumerate(tqdm(all_tickers, desc="Collecting historical data")):
            self.collect_historical_data(ticker)
            
            # Rate limiting - pykrx doesn't have strict limits but be respectful
            if i % 10 == 0:
                time.sleep(1)
        
        self.logger.info("Data collection completed!")
        self.get_database_stats()
    
    def get_database_stats(self):
        """Print database statistics"""
        stats = {
            "stock_info": self.cursor.execute("SELECT COUNT(*) FROM stock_info").fetchone()[0],
            "daily_prices": self.cursor.execute("SELECT COUNT(*) FROM daily_prices").fetchone()[0],
            "fundamentals": self.cursor.execute("SELECT COUNT(*) FROM fundamentals").fetchone()[0],
            "investor_trading": self.cursor.execute("SELECT COUNT(*) FROM investor_trading").fetchone()[0],
            "technical_indicators": self.cursor.execute("SELECT COUNT(*) FROM technical_indicators").fetchone()[0]
        }
        
        # Get date range
        date_range = self.cursor.execute("""
            SELECT MIN(date), MAX(date) FROM daily_prices
        """).fetchone()
        
        self.logger.info("Database Statistics:")
        self.logger.info(f"  Stocks: {stats['stock_info']}")
        self.logger.info(f"  Daily prices: {stats['daily_prices']}")
        self.logger.info(f"  Fundamentals: {stats['fundamentals']}")
        self.logger.info(f"  Investor trading: {stats['investor_trading']}")
        self.logger.info(f"  Technical indicators: {stats['technical_indicators']}")
        self.logger.info(f"  Date range: {date_range[0]} to {date_range[1]}")
        
        return stats
    
    def close(self):
        """Close database connection"""
        if self.conn:
            self.conn.close()


def main():
    """Run the data collector"""
    collector = PyKRXDataCollector()
    
    try:
        # Collect data for top 100 stocks first (as a test)
        # Change to None to collect all stocks
        collector.collect_all_stocks(sample_size=100)
        
    finally:
        collector.close()


if __name__ == "__main__":
    main()