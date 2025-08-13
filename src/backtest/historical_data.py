"""
Historical Data Manager
Provides historical price and volume data for backtesting
"""

from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime, timedelta, date
import pandas as pd
import numpy as np
import asyncio
import logging
from dataclasses import dataclass
import yfinance as yf
from pathlib import Path
import sqlite3
import json

from ..config.daytrading_settings import daytrading_settings

@dataclass
class HistoricalCandle:
    """Historical OHLCV data point"""
    symbol: str
    datetime: datetime
    open: float
    high: float
    low: float
    close: float
    volume: int
    
    @property
    def typical_price(self) -> float:
        """Calculate typical price (HLC/3)"""
        return (self.high + self.low + self.close) / 3
    
    @property
    def price_change_pct(self) -> float:
        """Calculate price change percentage from open"""
        return ((self.close - self.open) / self.open) * 100 if self.open > 0 else 0

@dataclass
class MarketData:
    """Complete market data for a trading day"""
    date: date
    kospi_index: float
    kospi_volume: int
    market_cap_total: float
    advance_decline_ratio: float

class HistoricalDataManager:
    """
    Manages historical data for Korean stocks and market indices
    Supports both minute and daily data for comprehensive backtesting
    """
    
    def __init__(self):
        self.logger = logging.getLogger("daytrading.backtest.data")
        self.settings = daytrading_settings
        
        # Data storage
        self.data_dir = Path("data/historical")
        self.data_dir.mkdir(parents=True, exist_ok=True)
        
        # Database for efficient storage
        self.db_path = self.data_dir / "historical_data.db"
        self.connection: Optional[sqlite3.Connection] = None
        
        # Cache for loaded data
        self.minute_data_cache: Dict[str, pd.DataFrame] = {}
        self.daily_data_cache: Dict[str, pd.DataFrame] = {}
        
        # Korean stock universe
        self.korean_stocks = self._load_korean_stock_universe()
        
    async def initialize(self) -> bool:
        """Initialize historical data manager"""
        try:
            self.logger.info("Initializing Historical Data Manager...")
            
            # Initialize database
            await self._init_database()
            
            # Load or create Korean stock universe
            if not self.korean_stocks:
                self.korean_stocks = await self._create_korean_stock_universe()
            
            self.logger.info(f"Initialized with {len(self.korean_stocks)} Korean stocks")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to initialize historical data manager: {str(e)}", exc_info=True)
            return False
    
    async def _init_database(self):
        """Initialize SQLite database for historical data"""
        def init_db():
            connection = sqlite3.connect(self.db_path, check_same_thread=False)
            cursor = connection.cursor()
            
            # Create minute data table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS minute_data (
                    symbol TEXT NOT NULL,
                    datetime TEXT NOT NULL,
                    open REAL NOT NULL,
                    high REAL NOT NULL,
                    low REAL NOT NULL,
                    close REAL NOT NULL,
                    volume INTEGER NOT NULL,
                    PRIMARY KEY (symbol, datetime)
                )
            """)
            
            # Create daily data table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS daily_data (
                    symbol TEXT NOT NULL,
                    date TEXT NOT NULL,
                    open REAL NOT NULL,
                    high REAL NOT NULL,
                    low REAL NOT NULL,
                    close REAL NOT NULL,
                    volume INTEGER NOT NULL,
                    market_cap REAL,
                    PRIMARY KEY (symbol, date)
                )
            """)
            
            # Create market data table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS market_data (
                    date TEXT PRIMARY KEY,
                    kospi_index REAL NOT NULL,
                    kospi_volume INTEGER NOT NULL,
                    market_cap_total REAL,
                    advance_decline_ratio REAL
                )
            """)
            
            # Create stock metadata table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS stock_metadata (
                    symbol TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    sector TEXT,
                    market_cap_category TEXT,
                    listing_date TEXT
                )
            """)
            
            connection.commit()
            return connection
        
        self.connection = await asyncio.to_thread(init_db)
        self.logger.info("Historical data database initialized")
    
    def _load_korean_stock_universe(self) -> List[str]:
        """Load Korean stock universe from file or database"""
        try:
            universe_file = self.data_dir / "korean_stocks.json"
            if universe_file.exists():
                with open(universe_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
        except Exception as e:
            self.logger.warning(f"Could not load stock universe: {str(e)}")
        
        return []
    
    async def _create_korean_stock_universe(self) -> List[str]:
        """Create Korean stock universe for backtesting"""
        # Core KOSPI 200 stocks for backtesting
        stocks = [
            "005930.KS",  # Samsung Electronics
            "000660.KS",  # SK Hynix
            "035420.KS",  # NAVER
            "005490.KS",  # POSCO Holdings
            "006400.KS",  # Samsung SDI
            "051910.KS",  # LG Chem
            "035720.KS",  # Kakao
            "028260.KS",  # Samsung C&T
            "096770.KS",  # SK Innovation
            "068270.KS",  # Celltrion
            "323410.KS",  # Kakao Bank
            "207940.KS",  # Samsung Biologics
            "066570.KS",  # LG Electronics
            "003670.KS",  # POSCO Future M
            "012330.KS",  # Hyundai Mobis
            "017670.KS",  # SK Telecom
            "030200.KS",  # KT
            "009150.KS",  # Samsung Electro-Mechanics
            "000270.KS",  # Kia
            "005380.KS",  # Hyundai Motor
            "015760.KS",  # Korea Electric Power
            "032830.KS",  # Samsung Life Insurance
            "003550.KS",  # LG
            "018260.KS",  # Samsung SDS
            "086790.KS",  # Hana Financial Group
        ]
        
        # Save to file
        universe_file = self.data_dir / "korean_stocks.json"
        with open(universe_file, 'w', encoding='utf-8') as f:
            json.dump(stocks, f, ensure_ascii=False, indent=2)
        
        return stocks
    
    async def download_historical_data(self, 
                                     symbols: Optional[List[str]] = None, 
                                     start_date: datetime = None,
                                     end_date: datetime = None,
                                     interval: str = "1d") -> bool:
        """Download historical data from Yahoo Finance"""
        try:
            if symbols is None:
                symbols = self.korean_stocks[:10]  # Limit for demo
            
            if start_date is None:
                start_date = datetime.now() - timedelta(days=365)  # 1 year back
            
            if end_date is None:
                end_date = datetime.now()
            
            self.logger.info(f"Downloading data for {len(symbols)} symbols from {start_date.date()} to {end_date.date()}")
            
            # Download in batches to avoid rate limits
            batch_size = 5
            for i in range(0, len(symbols), batch_size):
                batch = symbols[i:i + batch_size]
                await self._download_batch(batch, start_date, end_date, interval)
                await asyncio.sleep(1)  # Rate limiting
            
            self.logger.info("Historical data download completed")
            return True
            
        except Exception as e:
            self.logger.error(f"Error downloading historical data: {str(e)}", exc_info=True)
            return False
    
    async def _download_batch(self, symbols: List[str], start_date: datetime, end_date: datetime, interval: str):
        """Download a batch of symbols"""
        for symbol in symbols:
            try:
                # Download data
                ticker = yf.Ticker(symbol)
                data = await asyncio.to_thread(
                    ticker.history,
                    start=start_date,
                    end=end_date,
                    interval=interval
                )
                
                if data.empty:
                    self.logger.warning(f"No data retrieved for {symbol}")
                    continue
                
                # Store in database
                await self._store_daily_data(symbol, data)
                
                self.logger.debug(f"Downloaded {len(data)} records for {symbol}")
                
            except Exception as e:
                self.logger.error(f"Error downloading {symbol}: {str(e)}")
    
    async def _store_daily_data(self, symbol: str, data: pd.DataFrame):
        """Store daily data in database"""
        def store_data():
            cursor = self.connection.cursor()
            
            for index, row in data.iterrows():
                cursor.execute("""
                    INSERT OR REPLACE INTO daily_data 
                    (symbol, date, open, high, low, close, volume)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                """, (
                    symbol,
                    index.strftime('%Y-%m-%d'),
                    float(row['Open']),
                    float(row['High']),
                    float(row['Low']),
                    float(row['Close']),
                    int(row['Volume'])
                ))
            
            self.connection.commit()
        
        await asyncio.to_thread(store_data)
    
    async def get_daily_data(self, 
                           symbol: str, 
                           start_date: date, 
                           end_date: date) -> pd.DataFrame:
        """Get daily OHLCV data for a symbol"""
        try:
            # Check cache first
            cache_key = f"{symbol}_{start_date}_{end_date}"
            if cache_key in self.daily_data_cache:
                return self.daily_data_cache[cache_key]
            
            def fetch_data():
                cursor = self.connection.cursor()
                cursor.execute("""
                    SELECT date, open, high, low, close, volume
                    FROM daily_data
                    WHERE symbol = ? AND date >= ? AND date <= ?
                    ORDER BY date
                """, (symbol, start_date.strftime('%Y-%m-%d'), end_date.strftime('%Y-%m-%d')))
                
                return cursor.fetchall()
            
            rows = await asyncio.to_thread(fetch_data)
            
            if not rows:
                return pd.DataFrame()
            
            # Convert to DataFrame
            df = pd.DataFrame(rows, columns=['date', 'open', 'high', 'low', 'close', 'volume'])
            df['date'] = pd.to_datetime(df['date'])
            df.set_index('date', inplace=True)
            
            # Cache result
            self.daily_data_cache[cache_key] = df
            
            return df
            
        except Exception as e:
            self.logger.error(f"Error getting daily data for {symbol}: {str(e)}")
            return pd.DataFrame()
    
    async def get_intraday_data(self, 
                              symbol: str, 
                              date: date,
                              interval_minutes: int = 1) -> List[HistoricalCandle]:
        """
        Generate simulated intraday data from daily data
        In production, this would use actual minute data
        """
        try:
            # Get daily data for the date
            daily_data = await self.get_daily_data(symbol, date, date)
            
            if daily_data.empty:
                return []
            
            row = daily_data.iloc[0]
            open_price = row['open']
            high_price = row['high']
            low_price = row['low']
            close_price = row['close']
            volume = row['volume']
            
            # Generate intraday candles
            candles = []
            start_time = datetime.combine(date, self.settings.MARKET_OPEN)
            end_time = datetime.combine(date, self.settings.MARKET_CLOSE)
            
            total_minutes = int((end_time - start_time).total_seconds() / 60)
            minutes_per_candle = interval_minutes
            num_candles = total_minutes // minutes_per_candle
            
            # Simulate price movement throughout the day
            prices = self._simulate_intraday_prices(
                open_price, high_price, low_price, close_price, num_candles
            )
            
            # Distribute volume throughout the day (U-shaped pattern)
            volumes = self._simulate_intraday_volume(volume, num_candles)
            
            current_time = start_time
            for i in range(num_candles):
                if i < len(prices) - 1:
                    candle = HistoricalCandle(
                        symbol=symbol,
                        datetime=current_time,
                        open=prices[i],
                        high=max(prices[i:i+2]) * (1 + np.random.uniform(0, 0.005)),  # Add some noise
                        low=min(prices[i:i+2]) * (1 - np.random.uniform(0, 0.005)),
                        close=prices[i+1],
                        volume=int(volumes[i])
                    )
                    candles.append(candle)
                
                current_time += timedelta(minutes=minutes_per_candle)
            
            return candles
            
        except Exception as e:
            self.logger.error(f"Error generating intraday data for {symbol}: {str(e)}")
            return []
    
    def _simulate_intraday_prices(self, open_price: float, high_price: float, 
                                low_price: float, close_price: float, 
                                num_points: int) -> List[float]:
        """Simulate realistic intraday price movement"""
        # Use geometric Brownian motion with constraints
        prices = [open_price]
        
        total_return = (close_price - open_price) / open_price
        dt = 1.0 / num_points
        
        # Parameters for simulation
        drift = total_return / num_points
        volatility = 0.02  # 2% volatility
        
        for i in range(num_points - 1):
            # Random walk component
            random_shock = np.random.normal(0, volatility * np.sqrt(dt))
            
            # Calculate next price
            next_price = prices[-1] * (1 + drift + random_shock)
            
            # Apply constraints to stay within daily range
            next_price = max(low_price * 0.995, min(high_price * 1.005, next_price))
            
            prices.append(next_price)
        
        # Adjust final price to match close
        prices[-1] = close_price
        
        return prices
    
    def _simulate_intraday_volume(self, total_volume: int, num_points: int) -> List[float]:
        """Simulate realistic intraday volume distribution (U-shaped)"""
        # Create U-shaped volume pattern (high at open/close, low at midday)
        x = np.linspace(0, 1, num_points)
        u_shape = (x - 0.5) ** 2 * 4 + 0.5  # U-shaped curve
        
        # Add some randomness
        noise = np.random.uniform(0.8, 1.2, num_points)
        volume_distribution = u_shape * noise
        
        # Normalize to total volume
        volume_distribution = volume_distribution / volume_distribution.sum() * total_volume
        
        return volume_distribution.tolist()
    
    async def get_market_data(self, date: date) -> Optional[MarketData]:
        """Get market-wide data for a specific date"""
        try:
            def fetch_market_data():
                cursor = self.connection.cursor()
                cursor.execute("""
                    SELECT kospi_index, kospi_volume, market_cap_total, advance_decline_ratio
                    FROM market_data
                    WHERE date = ?
                """, (date.strftime('%Y-%m-%d'),))
                
                return cursor.fetchone()
            
            row = await asyncio.to_thread(fetch_market_data)
            
            if row:
                return MarketData(
                    date=date,
                    kospi_index=row[0],
                    kospi_volume=row[1],
                    market_cap_total=row[2] or 0,
                    advance_decline_ratio=row[3] or 0.5
                )
            
            # Generate simulated market data if not available
            return self._generate_simulated_market_data(date)
            
        except Exception as e:
            self.logger.error(f"Error getting market data for {date}: {str(e)}")
            return None
    
    def _generate_simulated_market_data(self, date: date) -> MarketData:
        """Generate simulated market data for backtesting"""
        # Simulate typical KOSPI values
        base_index = 2500
        index_variation = np.random.uniform(-50, 50)
        
        return MarketData(
            date=date,
            kospi_index=base_index + index_variation,
            kospi_volume=np.random.randint(8_000_000_000_000, 25_000_000_000_000),  # 8-25 trillion
            market_cap_total=2_000_000_000_000_000,  # 2 quadrillion KRW
            advance_decline_ratio=np.random.uniform(0.3, 0.7)
        )
    
    async def get_stock_universe(self, market_cap_min: Optional[float] = None) -> List[str]:
        """Get filtered stock universe for backtesting"""
        if market_cap_min:
            # In production, filter by actual market cap
            # For now, return all stocks
            pass
        
        return self.korean_stocks
    
    async def close(self):
        """Close database connection"""
        if self.connection:
            await asyncio.to_thread(self.connection.close)
            self.logger.info("Historical data manager closed")