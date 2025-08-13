#!/usr/bin/env python3
"""
FinanceDataReader Deep Historical Data Collector
Collects 10-20 years of Korean stock market data
"""

import FinanceDataReader as fdr
import sqlite3
from datetime import datetime, timedelta
from pathlib import Path
import pandas as pd
import numpy as np
import logging
from typing import List, Dict, Optional
import time
from tqdm import tqdm


class FDRDeepHistoryCollector:
    """Collect deep historical data using FinanceDataReader"""
    
    def __init__(self, db_path: str = "data/korean_stocks_deep.db", years: int = 15):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(exist_ok=True)
        self.years = years
        self.start_date = (datetime.now() - timedelta(days=365 * years)).strftime('%Y-%m-%d')
        self.end_date = datetime.now().strftime('%Y-%m-%d')
        self.logger = self._setup_logger()
        
    def _setup_logger(self) -> logging.Logger:
        logger = logging.getLogger("FDRDeepCollector")
        logger.setLevel(logging.INFO)
        handler = logging.StreamHandler()
        formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
        handler.setFormatter(formatter)
        logger.addHandler(handler)
        return logger
    
    def initialize_database(self):
        """Create comprehensive database schema"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Enhanced stock info table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS stock_info (
                ticker TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                market TEXT NOT NULL,
                sector TEXT,
                industry TEXT,
                market_cap BIGINT,
                listing_date DATE,
                last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # Daily price data
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS daily_prices (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ticker TEXT NOT NULL,
                date DATE NOT NULL,
                open REAL NOT NULL,
                high REAL NOT NULL,
                low REAL NOT NULL,
                close REAL NOT NULL,
                volume BIGINT NOT NULL,
                change REAL,
                change_pct REAL,
                UNIQUE(ticker, date),
                FOREIGN KEY (ticker) REFERENCES stock_info(ticker)
            )
        """)
        
        # Technical indicators for long-term analysis
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS technical_indicators (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ticker TEXT NOT NULL,
                date DATE NOT NULL,
                sma_10 REAL,
                sma_20 REAL,
                sma_50 REAL,
                sma_100 REAL,
                sma_200 REAL,
                ema_12 REAL,
                ema_26 REAL,
                ema_50 REAL,
                rsi_14 REAL,
                macd REAL,
                macd_signal REAL,
                macd_hist REAL,
                bb_upper REAL,
                bb_middle REAL,
                bb_lower REAL,
                atr_14 REAL,
                adx_14 REAL,
                cci_20 REAL,
                mfi_14 REAL,
                obv BIGINT,
                vwap REAL,
                UNIQUE(ticker, date),
                FOREIGN KEY (ticker) REFERENCES stock_info(ticker)
            )
        """)
        
        # Yearly statistics for long-term analysis
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS yearly_statistics (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ticker TEXT NOT NULL,
                year INTEGER NOT NULL,
                yearly_return REAL,
                max_drawdown REAL,
                volatility REAL,
                sharpe_ratio REAL,
                beta REAL,
                alpha REAL,
                trading_days INTEGER,
                avg_volume BIGINT,
                high_52w REAL,
                low_52w REAL,
                UNIQUE(ticker, year),
                FOREIGN KEY (ticker) REFERENCES stock_info(ticker)
            )
        """)
        
        # Market events and corporate actions
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS corporate_actions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ticker TEXT NOT NULL,
                date DATE NOT NULL,
                action_type TEXT,
                description TEXT,
                ratio REAL,
                price REAL,
                FOREIGN KEY (ticker) REFERENCES stock_info(ticker)
            )
        """)
        
        # Create indexes for performance
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_daily_ticker_date ON daily_prices(ticker, date)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_daily_date ON daily_prices(date)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_technical_ticker_date ON technical_indicators(ticker, date)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_yearly_ticker_year ON yearly_statistics(ticker, year)")
        
        conn.commit()
        conn.close()
        self.logger.info("Database initialized with deep history schema")
    
    def get_market_stocks(self) -> Dict[str, pd.DataFrame]:
        """Get all KOSPI and KOSDAQ stocks with metadata"""
        self.logger.info("Fetching market listings...")
        
        kospi_stocks = fdr.StockListing('KOSPI')
        kosdaq_stocks = fdr.StockListing('KOSDAQ')
        
        # Add market column
        kospi_stocks['Market'] = 'KOSPI'
        kosdaq_stocks['Market'] = 'KOSDAQ'
        
        return {
            'KOSPI': kospi_stocks,
            'KOSDAQ': kosdaq_stocks,
            'ALL': pd.concat([kospi_stocks, kosdaq_stocks], ignore_index=True)
        }
    
    def collect_stock_history(self, ticker: str, name: str, market: str, 
                            market_cap: Optional[float] = None) -> bool:
        """Collect deep historical data for a single stock"""
        try:
            # Get historical price data
            df = fdr.DataReader(ticker, self.start_date, self.end_date)
            
            if df.empty:
                self.logger.warning(f"No data for {ticker}")
                return False
            
            # Calculate technical indicators
            df = self._calculate_technical_indicators(df)
            
            # Store in database
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # Insert stock info
            cursor.execute("""
                INSERT OR REPLACE INTO stock_info (ticker, name, market, market_cap)
                VALUES (?, ?, ?, ?)
            """, (ticker, name, market, market_cap))
            
            # Insert daily prices
            for date, row in df.iterrows():
                cursor.execute("""
                    INSERT OR IGNORE INTO daily_prices 
                    (ticker, date, open, high, low, close, volume, change, change_pct)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    ticker, date.strftime('%Y-%m-%d'),
                    row['Open'], row['High'], row['Low'], row['Close'],
                    row['Volume'], row.get('Change', 0), 
                    row.get('Change', 0) * 100 if 'Change' in row else 0
                ))
                
                # Insert technical indicators if available
                if 'SMA_200' in row and pd.notna(row['SMA_200']):
                    cursor.execute("""
                        INSERT OR IGNORE INTO technical_indicators
                        (ticker, date, sma_10, sma_20, sma_50, sma_100, sma_200,
                         ema_12, ema_26, ema_50, rsi_14, macd, macd_signal, macd_hist,
                         bb_upper, bb_middle, bb_lower, atr_14, obv, vwap)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """, (
                        ticker, date.strftime('%Y-%m-%d'),
                        row.get('SMA_10'), row.get('SMA_20'), row.get('SMA_50'),
                        row.get('SMA_100'), row.get('SMA_200'),
                        row.get('EMA_12'), row.get('EMA_26'), row.get('EMA_50'),
                        row.get('RSI'), row.get('MACD'), row.get('MACD_Signal'),
                        row.get('MACD_Hist'), row.get('BB_Upper'), row.get('BB_Middle'),
                        row.get('BB_Lower'), row.get('ATR'), row.get('OBV'), row.get('VWAP')
                    ))
            
            # Calculate and insert yearly statistics
            self._calculate_yearly_statistics(ticker, df, cursor)
            
            conn.commit()
            conn.close()
            
            self.logger.info(f"✓ {ticker} ({name}): {len(df)} days collected")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to collect {ticker}: {e}")
            return False
    
    def _calculate_technical_indicators(self, df: pd.DataFrame) -> pd.DataFrame:
        """Calculate comprehensive technical indicators"""
        # Moving averages
        for period in [10, 20, 50, 100, 200]:
            df[f'SMA_{period}'] = df['Close'].rolling(window=period).mean()
        
        # Exponential moving averages
        for period in [12, 26, 50]:
            df[f'EMA_{period}'] = df['Close'].ewm(span=period, adjust=False).mean()
        
        # MACD
        df['MACD'] = df['EMA_12'] - df['EMA_26']
        df['MACD_Signal'] = df['MACD'].ewm(span=9, adjust=False).mean()
        df['MACD_Hist'] = df['MACD'] - df['MACD_Signal']
        
        # RSI
        delta = df['Close'].diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
        rs = gain / loss
        df['RSI'] = 100 - (100 / (1 + rs))
        
        # Bollinger Bands
        df['BB_Middle'] = df['SMA_20']
        bb_std = df['Close'].rolling(window=20).std()
        df['BB_Upper'] = df['BB_Middle'] + (bb_std * 2)
        df['BB_Lower'] = df['BB_Middle'] - (bb_std * 2)
        
        # ATR (Average True Range)
        high_low = df['High'] - df['Low']
        high_close = np.abs(df['High'] - df['Close'].shift())
        low_close = np.abs(df['Low'] - df['Close'].shift())
        true_range = pd.concat([high_low, high_close, low_close], axis=1).max(axis=1)
        df['ATR'] = true_range.rolling(window=14).mean()
        
        # OBV (On Balance Volume)
        df['OBV'] = (np.sign(df['Close'].diff()) * df['Volume']).fillna(0).cumsum()
        
        # VWAP (Volume Weighted Average Price)
        df['VWAP'] = (df['Volume'] * (df['High'] + df['Low'] + df['Close']) / 3).cumsum() / df['Volume'].cumsum()
        
        return df
    
    def _calculate_yearly_statistics(self, ticker: str, df: pd.DataFrame, cursor):
        """Calculate yearly performance statistics"""
        df['Year'] = df.index.year
        
        for year in df['Year'].unique():
            year_data = df[df['Year'] == year]
            
            if len(year_data) < 50:  # Skip years with insufficient data
                continue
            
            # Calculate metrics
            yearly_return = (year_data['Close'].iloc[-1] / year_data['Close'].iloc[0] - 1) * 100
            
            # Maximum drawdown
            cumulative = (1 + year_data['Close'].pct_change()).cumprod()
            running_max = cumulative.cummax()
            drawdown = (cumulative - running_max) / running_max
            max_drawdown = drawdown.min() * 100
            
            # Volatility (annualized)
            daily_returns = year_data['Close'].pct_change()
            volatility = daily_returns.std() * np.sqrt(252) * 100
            
            # Sharpe ratio (assuming 2% risk-free rate)
            sharpe_ratio = (yearly_return - 2) / volatility if volatility > 0 else 0
            
            # Other metrics
            avg_volume = year_data['Volume'].mean()
            high_52w = year_data['High'].max()
            low_52w = year_data['Low'].min()
            trading_days = len(year_data)
            
            cursor.execute("""
                INSERT OR REPLACE INTO yearly_statistics
                (ticker, year, yearly_return, max_drawdown, volatility, 
                 sharpe_ratio, trading_days, avg_volume, high_52w, low_52w)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                ticker, int(year), yearly_return, max_drawdown, volatility,
                sharpe_ratio, trading_days, int(avg_volume), high_52w, low_52w
            ))
    
    def collect_all_stocks(self, limit: Optional[int] = None):
        """Collect deep history for all stocks"""
        self.initialize_database()
        
        # Get all stocks
        market_data = self.get_market_stocks()
        all_stocks = market_data['ALL']
        
        # Sort by market cap for priority
        all_stocks = all_stocks.sort_values('Marcap', ascending=False)
        
        if limit:
            all_stocks = all_stocks.head(limit)
        
        self.logger.info(f"Starting collection for {len(all_stocks)} stocks")
        self.logger.info(f"Date range: {self.start_date} to {self.end_date} ({self.years} years)")
        
        success_count = 0
        
        for idx, row in tqdm(all_stocks.iterrows(), total=len(all_stocks), desc="Collecting stocks"):
            ticker = row['Code']
            name = row['Name']
            market = row['Market']
            market_cap = row.get('Marcap', None)
            
            if self.collect_stock_history(ticker, name, market, market_cap):
                success_count += 1
            
            # Rate limiting
            if idx % 10 == 0:
                time.sleep(0.5)
        
        self.logger.info(f"Collection complete! Successfully collected {success_count}/{len(all_stocks)} stocks")
        self._print_database_stats()
    
    def _print_database_stats(self):
        """Print database statistics"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        stats = {
            'stocks': cursor.execute("SELECT COUNT(*) FROM stock_info").fetchone()[0],
            'daily_prices': cursor.execute("SELECT COUNT(*) FROM daily_prices").fetchone()[0],
            'indicators': cursor.execute("SELECT COUNT(*) FROM technical_indicators").fetchone()[0],
            'yearly_stats': cursor.execute("SELECT COUNT(*) FROM yearly_statistics").fetchone()[0]
        }
        
        date_range = cursor.execute("""
            SELECT MIN(date), MAX(date) FROM daily_prices
        """).fetchone()
        
        # Get stocks with most history
        top_stocks = cursor.execute("""
            SELECT si.ticker, si.name, COUNT(dp.date) as days,
                   MIN(dp.date) as start_date, MAX(dp.date) as end_date
            FROM stock_info si
            JOIN daily_prices dp ON si.ticker = dp.ticker
            GROUP BY si.ticker
            ORDER BY days DESC
            LIMIT 10
        """).fetchall()
        
        conn.close()
        
        print("\n" + "="*80)
        print("DATABASE STATISTICS")
        print("="*80)
        print(f"Total stocks: {stats['stocks']:,}")
        print(f"Daily price records: {stats['daily_prices']:,}")
        print(f"Technical indicators: {stats['indicators']:,}")
        print(f"Yearly statistics: {stats['yearly_stats']:,}")
        print(f"Date range: {date_range[0]} to {date_range[1]}")
        print(f"Database size: {self.db_path.stat().st_size / (1024*1024):.1f} MB")
        
        print("\nTop 10 stocks by data depth:")
        for ticker, name, days, start, end in top_stocks:
            years = days / 252
            print(f"  {ticker} ({name}): {days:,} days ({years:.1f} years) from {start} to {end}")


def main():
    """Run deep history collection"""
    # Collect 15 years of data for top 200 stocks
    collector = FDRDeepHistoryCollector(years=15)
    collector.collect_all_stocks(limit=200)


if __name__ == "__main__":
    main()