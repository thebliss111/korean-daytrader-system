"""
Real-time Market Data Feed
High-speed data processing for Korean day trading
"""

from typing import Dict, List, Optional, Any, Callable
from datetime import datetime, timedelta
import asyncio
import logging
import json
from collections import deque
import pandas as pd
import numpy as np

from ..api.korea_investment.rest_client import KoreaInvestmentClient
from ..api.korea_investment.websocket_client import KoreaInvestmentWebSocket
from ..config.daytrading_settings import daytrading_settings

class RealtimeFeed:
    """
    Real-time market data feed for Korean stocks
    Provides tick-by-tick data with minimal latency
    """
    
    def __init__(self):
        self.logger = logging.getLogger("daytrading.data")
        self.settings = daytrading_settings
        
        # API clients
        self.ki_client = KoreaInvestmentClient(
            app_key=self.settings.KI_APP_KEY,
            app_secret=self.settings.KI_APP_SECRET,
            account_no=self.settings.KI_ACCOUNT_NO,
            is_paper=(self.settings.KI_ACCOUNT_TYPE == "02")
        )
        self.ki_websocket = KoreaInvestmentWebSocket(self.ki_client)
        
        # Data cache with TTL
        self.price_cache: Dict[str, Dict] = {}
        self.orderbook_cache: Dict[str, Dict] = {}
        self.volume_cache: Dict[str, deque] = {}
        self.cache_ttl = timedelta(seconds=1)  # 1 second cache for day trading
        
        # Technical indicators cache
        self.indicator_cache: Dict[str, Dict] = {}
        self.candle_cache: Dict[str, List[Dict]] = {}
        
        # Connection state
        self.connected = False
        self.websocket_connected = False
        self.last_update = datetime.now()
        
        # Subscribed symbols
        self.subscribed_symbols: List[str] = []
        
        # Performance metrics
        self.api_latency: deque = deque(maxlen=100)
        self.cache_hits = 0
        self.cache_misses = 0
        
    async def initialize(self) -> bool:
        """Initialize real-time data feed"""
        try:
            self.logger.info("Initializing Real-time Data Feed...")
            
            # Initialize API client
            if not await self.ki_client.initialize():
                raise Exception("Failed to initialize Korea Investment API client")
            
            # Connect WebSocket for real-time data
            if await self.ki_websocket.connect():
                self.websocket_connected = True
                self.logger.info("WebSocket connected for real-time data")
            else:
                self.logger.warning("WebSocket connection failed, using REST API fallback")
            
            self.connected = True
            self.logger.info("Real-time Data Feed initialized successfully")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to initialize data feed: {str(e)}", exc_info=True)
            return False
    
    async def subscribe_symbols(self, symbols: List[str]):
        """Subscribe to real-time data for symbols"""
        try:
            # Remove duplicates
            new_symbols = list(set(symbols) - set(self.subscribed_symbols))
            
            if not new_symbols:
                return
            
            self.logger.info(f"Subscribing to {len(new_symbols)} new symbols")
            
            # Subscribe via WebSocket if connected
            if self.websocket_connected:
                # Define callbacks
                async def price_callback(data):
                    await self._handle_price_update(data)
                
                async def orderbook_callback(data):
                    await self._handle_orderbook_update(data)
                
                # Subscribe to price and orderbook
                await self.ki_websocket.subscribe_price(new_symbols, price_callback)
                await self.ki_websocket.subscribe_orderbook(new_symbols, orderbook_callback)
            
            # Add to subscribed list
            self.subscribed_symbols.extend(new_symbols)
            
        except Exception as e:
            self.logger.error(f"Error subscribing to symbols: {str(e)}")
    
    async def get_stock_data(self, stock_code: str) -> Optional[Dict[str, Any]]:
        """Get comprehensive real-time stock data"""
        try:
            start_time = datetime.now()
            
            # Check WebSocket buffer first
            if self.websocket_connected:
                ws_data = self.ki_websocket.get_latest_price(stock_code)
                if ws_data:
                    return await self._enrich_stock_data(stock_code, ws_data)
            
            # Check cache
            if stock_code in self.price_cache:
                cached_data = self.price_cache[stock_code]
                if datetime.now() - cached_data.timestamp < self.cache_ttl:
                    self.cache_hits += 1
                    return await self._enrich_stock_data(stock_code, cached_data)
            
            self.cache_misses += 1
            
            # Fetch from API
            market_data = await self.ki_client.get_current_price(stock_code)
            
            # Track latency
            latency = (datetime.now() - start_time).total_seconds() * 1000
            self.api_latency.append(latency)
            
            # Get additional data
            enriched_data = await self._enrich_stock_data(stock_code, market_data)
            
            # Update last update time
            self.last_update = datetime.now()
            
            return enriched_data
            
        except Exception as e:
            self.logger.error(f"Error getting stock data for {stock_code}: {str(e)}")
            return None
    
    async def _enrich_stock_data(self, stock_code: str, base_data: Any) -> Dict[str, Any]:
        """Enrich basic price data with technical indicators and analysis"""
        try:
            # Convert to dict if needed
            if hasattr(base_data, '__dict__'):
                data = vars(base_data)
            else:
                data = base_data
            
            # Calculate technical indicators
            indicators = await self._calculate_indicators(stock_code)
            
            # Get volume analysis
            volume_analysis = await self._analyze_volume(stock_code)
            
            # Get support/resistance levels
            levels = await self._calculate_support_resistance(stock_code)
            
            # Combine all data
            enriched = {
                # Basic price data
                "stock_code": stock_code,
                "current_price": data.get("price", 0),
                "change_pct": data.get("change_rate", 0),
                "volume": data.get("volume", 0),
                "bid": data.get("bid", 0),
                "ask": data.get("ask", 0),
                
                # Technical indicators
                "rsi_5min": indicators.get("rsi_5min", 50),
                "rsi_15min": indicators.get("rsi_15min", 50),
                "macd_signal": indicators.get("macd_signal", "neutral"),
                "bb_position": indicators.get("bb_position", 0.5),
                
                # Volume analysis
                "volume_1min": volume_analysis.get("volume_1min", 0),
                "volume_5min_avg": volume_analysis.get("volume_5min_avg", 0),
                "volume_surge_pct": volume_analysis.get("volume_surge_pct", 0),
                "volume_trend": volume_analysis.get("trend", "stable"),
                
                # Support/Resistance
                "support_1h": levels.get("support_1h", 0),
                "resistance_1h": levels.get("resistance_1h", 0),
                "pivot_point": levels.get("pivot", 0),
                
                # Price changes
                "price_change_1h_pct": indicators.get("price_change_1h", 0),
                "price_change_today_pct": data.get("change_rate", 0),
                
                # Market microstructure
                "spread": data.get("ask", 0) - data.get("bid", 0),
                "spread_pct": ((data.get("ask", 0) - data.get("bid", 0)) / data.get("price", 1)) * 100,
                
                # Metadata
                "timestamp": data.get("timestamp", datetime.now()),
                "data_source": "websocket" if self.websocket_connected else "api"
            }
            
            return enriched
            
        except Exception as e:
            self.logger.error(f"Error enriching stock data: {str(e)}")
            return data
    
    async def _calculate_indicators(self, stock_code: str) -> Dict[str, Any]:
        """Calculate technical indicators"""
        try:
            # Check cache first
            cache_key = f"{stock_code}_indicators"
            if cache_key in self.indicator_cache:
                cached = self.indicator_cache[cache_key]
                if datetime.now() - cached["timestamp"] < timedelta(seconds=10):
                    return cached["data"]
            
            # Get minute candles
            candles = await self._get_minute_candles(stock_code)
            if not candles or len(candles) < 20:
                return {}
            
            # Convert to DataFrame
            df = pd.DataFrame(candles)
            df['close'] = df['close'].astype(float)
            
            # Calculate RSI
            def calculate_rsi(data, period=14):
                delta = data.diff()
                gain = (delta.where(delta > 0, 0)).rolling(window=period).mean()
                loss = (-delta.where(delta < 0, 0)).rolling(window=period).mean()
                rs = gain / loss
                rsi = 100 - (100 / (1 + rs))
                return rsi.iloc[-1] if len(rsi) > 0 else 50
            
            indicators = {
                "rsi_5min": calculate_rsi(df['close'].tail(5)),
                "rsi_15min": calculate_rsi(df['close'].tail(15)),
                "price_change_1h": ((df['close'].iloc[-1] - df['close'].iloc[0]) / df['close'].iloc[0]) * 100 if len(df) > 0 else 0,
                "macd_signal": "neutral",  # Simplified for now
                "bb_position": 0.5,  # Simplified for now
                "timestamp": datetime.now()
            }
            
            # Cache results
            self.indicator_cache[cache_key] = {
                "data": indicators,
                "timestamp": datetime.now()
            }
            
            return indicators
            
        except Exception as e:
            self.logger.error(f"Error calculating indicators: {str(e)}")
            return {}
    
    async def _analyze_volume(self, stock_code: str) -> Dict[str, Any]:
        """Analyze volume patterns"""
        try:
            # Get recent trades from WebSocket if available
            if self.websocket_connected:
                recent_trades = self.ki_websocket.get_recent_trades(stock_code, 100)
                if recent_trades:
                    # Calculate 1-minute volume
                    one_min_ago = datetime.now() - timedelta(minutes=1)
                    volume_1min = sum(t["volume"] for t in recent_trades 
                                    if t["timestamp"] > one_min_ago)
                    
                    # Calculate 5-minute average
                    five_min_ago = datetime.now() - timedelta(minutes=5)
                    volume_5min = sum(t["volume"] for t in recent_trades 
                                    if t["timestamp"] > five_min_ago)
                    volume_5min_avg = volume_5min / 5 if volume_5min > 0 else 1
                    
                    # Calculate surge
                    volume_surge_pct = (volume_1min / volume_5min_avg) * 100 if volume_5min_avg > 0 else 0
                    
                    # Determine trend
                    if volume_surge_pct > 300:
                        trend = "surging"
                    elif volume_surge_pct > 150:
                        trend = "increasing"
                    elif volume_surge_pct < 50:
                        trend = "declining"
                    else:
                        trend = "stable"
                    
                    return {
                        "volume_1min": volume_1min,
                        "volume_5min_avg": volume_5min_avg,
                        "volume_surge_pct": volume_surge_pct,
                        "trend": trend
                    }
            
            # Fallback to estimated values
            return {
                "volume_1min": 0,
                "volume_5min_avg": 0,
                "volume_surge_pct": 0,
                "trend": "unknown"
            }
            
        except Exception as e:
            self.logger.error(f"Error analyzing volume: {str(e)}")
            return {}
    
    async def _calculate_support_resistance(self, stock_code: str) -> Dict[str, float]:
        """Calculate support and resistance levels"""
        try:
            # Get minute candles
            candles = await self._get_minute_candles(stock_code)
            if not candles or len(candles) < 10:
                return {}
            
            # Convert to arrays
            highs = [float(c["high"]) for c in candles]
            lows = [float(c["low"]) for c in candles]
            closes = [float(c["close"]) for c in candles]
            
            # Simple pivot point calculation
            last_high = highs[-1]
            last_low = lows[-1]
            last_close = closes[-1]
            
            pivot = (last_high + last_low + last_close) / 3
            support_1 = (2 * pivot) - last_high
            resistance_1 = (2 * pivot) - last_low
            
            return {
                "support_1h": support_1,
                "resistance_1h": resistance_1,
                "pivot": pivot,
                "support_2": pivot - (last_high - last_low),
                "resistance_2": pivot + (last_high - last_low)
            }
            
        except Exception as e:
            self.logger.error(f"Error calculating support/resistance: {str(e)}")
            return {}
    
    async def _get_minute_candles(self, stock_code: str) -> List[Dict[str, Any]]:
        """Get minute candle data"""
        try:
            # Check cache
            cache_key = f"{stock_code}_candles"
            if cache_key in self.candle_cache:
                cached = self.candle_cache[cache_key]
                if datetime.now() - cached["timestamp"] < timedelta(seconds=30):
                    return cached["data"]
            
            # Fetch from API
            candles = await self.ki_client.get_minute_data(stock_code, interval=1)
            
            # Cache results
            self.candle_cache[cache_key] = {
                "data": candles,
                "timestamp": datetime.now()
            }
            
            return candles
            
        except Exception as e:
            self.logger.error(f"Error getting minute candles: {str(e)}")
            return []
    
    async def _handle_price_update(self, data: Dict[str, Any]):
        """Handle WebSocket price update"""
        try:
            stock_code = data.get("symbol", "")
            
            # Update cache
            self.price_cache[stock_code] = MarketData(
                symbol=stock_code,
                price=data.get("price", 0),
                volume=data.get("volume", 0),
                change_rate=data.get("change_rate", 0),
                bid=data.get("bid", 0),
                ask=data.get("ask", 0),
                timestamp=data.get("timestamp", datetime.now())
            )
            
            self.last_update = datetime.now()
            
        except Exception as e:
            self.logger.error(f"Error handling price update: {str(e)}")
    
    async def _handle_orderbook_update(self, data: Dict[str, Any]):
        """Handle WebSocket orderbook update"""
        try:
            stock_code = data.get("symbol", "")
            self.orderbook_cache[stock_code] = data
            
        except Exception as e:
            self.logger.error(f"Error handling orderbook update: {str(e)}")
    
    async def get_orderbook(self, stock_code: str) -> Optional[Dict[str, Any]]:
        """Get real-time orderbook data"""
        try:
            # Check WebSocket buffer first
            if self.websocket_connected:
                ws_data = self.ki_websocket.get_latest_orderbook(stock_code)
                if ws_data:
                    return ws_data
            
            # Fetch from API
            return await self.ki_client.get_orderbook(stock_code)
            
        except Exception as e:
            self.logger.error(f"Error getting orderbook: {str(e)}")
            return None
    
    async def close(self):
        """Close data feed connections"""
        try:
            if self.websocket_connected:
                await self.ki_websocket.disconnect()
            
            await self.ki_client.close()
            
            self.connected = False
            self.logger.info("Real-time data feed closed")
            
        except Exception as e:
            self.logger.error(f"Error closing data feed: {str(e)}")
    
    def is_connected(self) -> bool:
        """Check if data feed is connected"""
        return self.connected
    
    def get_connection_status(self) -> Dict[str, Any]:
        """Get detailed connection status"""
        avg_latency = sum(self.api_latency) / len(self.api_latency) if self.api_latency else 0
        cache_hit_rate = (self.cache_hits / (self.cache_hits + self.cache_misses)) * 100 if (self.cache_hits + self.cache_misses) > 0 else 0
        
        return {
            "connected": self.connected,
            "websocket_connected": self.websocket_connected,
            "last_update": self.last_update.isoformat(),
            "cached_stocks": len(self.price_cache),
            "subscribed_symbols": len(self.subscribed_symbols),
            "data_age_seconds": (datetime.now() - self.last_update).total_seconds(),
            "avg_api_latency_ms": avg_latency,
            "cache_hit_rate": cache_hit_rate,
            "websocket_stats": self.ki_websocket.get_connection_stats() if self.websocket_connected else None
        }