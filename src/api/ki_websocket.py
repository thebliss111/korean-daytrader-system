"""
Korea Investment WebSocket Client
Real-time market data streaming for day trading
"""

import asyncio
import websockets
import json
import logging
from typing import Dict, List, Callable, Optional, Any
from datetime import datetime
from collections import defaultdict

from .ki_client import KoreaInvestmentClient
from ..config.daytrading_settings import daytrading_settings

class KoreaInvestmentWebSocket:
    """WebSocket client for real-time market data"""
    
    WEBSOCKET_URL = "wss://openapi.koreainvestment.com:9443/ws"
    PAPER_WEBSOCKET_URL = "wss://openapivts.koreainvestment.com:29443/ws"
    
    def __init__(self, ki_client: KoreaInvestmentClient):
        self.ki_client = ki_client
        self.logger = logging.getLogger("daytrading.ki_websocket")
        
        # Configuration
        self.ws_url = self.PAPER_WEBSOCKET_URL if ki_client.is_paper else self.WEBSOCKET_URL
        
        # Connection state
        self.websocket = None
        self.connected = False
        self.reconnect_attempts = 0
        self.max_reconnect_attempts = 10
        
        # Subscriptions
        self.subscribed_symbols: Dict[str, List[str]] = defaultdict(list)
        self.callbacks: Dict[str, List[Callable]] = defaultdict(list)
        
        # Data buffers for performance
        self.price_buffer: Dict[str, Any] = {}
        self.orderbook_buffer: Dict[str, Any] = {}
        self.trade_buffer: Dict[str, List[Any]] = defaultdict(list)
        
        # Performance tracking
        self.last_heartbeat = datetime.now()
        self.message_count = 0
        self.latency_tracker = []
        
    async def connect(self) -> bool:
        """Establish WebSocket connection"""
        try:
            self.logger.info("Connecting to Korea Investment WebSocket...")
            
            # Ensure we have valid token
            await self.ki_client._ensure_token()
            
            # Connect with authentication
            headers = {
                "authorization": f"Bearer {self.ki_client.access_token}",
                "appkey": self.ki_client.app_key,
                "appsecret": self.ki_client.app_secret,
                "custtype": "P"
            }
            
            self.websocket = await websockets.connect(
                self.ws_url,
                extra_headers=headers,
                ping_interval=30,
                ping_timeout=10
            )
            
            self.connected = True
            self.reconnect_attempts = 0
            self.logger.info("WebSocket connected successfully")
            
            # Start message handler
            asyncio.create_task(self._message_handler())
            
            # Start heartbeat monitor
            asyncio.create_task(self._heartbeat_monitor())
            
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to connect WebSocket: {str(e)}", exc_info=True)
            return False
    
    async def disconnect(self):
        """Close WebSocket connection"""
        if self.websocket and not self.websocket.closed:
            await self.websocket.close()
            self.connected = False
            self.logger.info("WebSocket disconnected")
    
    async def subscribe_price(self, symbols: List[str], callback: Callable):
        """Subscribe to real-time price updates"""
        if not self.connected:
            await self.connect()
        
        for symbol in symbols:
            # Register callback
            self.callbacks[f"price_{symbol}"].append(callback)
            
            # Send subscription message
            sub_message = {
                "header": {
                    "approval_key": self.ki_client.access_token,
                    "custtype": "P",
                    "tr_type": "1",  # Subscribe
                    "content-type": "utf-8"
                },
                "body": {
                    "input": {
                        "tr_id": "H0STCNT0",  # Real-time price
                        "tr_key": symbol
                    }
                }
            }
            
            await self.websocket.send(json.dumps(sub_message))
            self.subscribed_symbols["price"].append(symbol)
            self.logger.info(f"Subscribed to price updates for {symbol}")
    
    async def subscribe_orderbook(self, symbols: List[str], callback: Callable):
        """Subscribe to real-time orderbook updates"""
        if not self.connected:
            await self.connect()
        
        for symbol in symbols:
            # Register callback
            self.callbacks[f"orderbook_{symbol}"].append(callback)
            
            # Send subscription message
            sub_message = {
                "header": {
                    "approval_key": self.ki_client.access_token,
                    "custtype": "P",
                    "tr_type": "1",  # Subscribe
                    "content-type": "utf-8"
                },
                "body": {
                    "input": {
                        "tr_id": "H0STASP0",  # Real-time orderbook
                        "tr_key": symbol
                    }
                }
            }
            
            await self.websocket.send(json.dumps(sub_message))
            self.subscribed_symbols["orderbook"].append(symbol)
            self.logger.info(f"Subscribed to orderbook updates for {symbol}")
    
    async def subscribe_trades(self, symbols: List[str], callback: Callable):
        """Subscribe to real-time trade executions"""
        if not self.connected:
            await self.connect()
        
        for symbol in symbols:
            # Register callback
            self.callbacks[f"trade_{symbol}"].append(callback)
            
            # Send subscription message
            sub_message = {
                "header": {
                    "approval_key": self.ki_client.access_token,
                    "custtype": "P",
                    "tr_type": "1",  # Subscribe
                    "content-type": "utf-8"
                },
                "body": {
                    "input": {
                        "tr_id": "H0STCNI0",  # Real-time trades
                        "tr_key": symbol
                    }
                }
            }
            
            await self.websocket.send(json.dumps(sub_message))
            self.subscribed_symbols["trade"].append(symbol)
            self.logger.info(f"Subscribed to trade updates for {symbol}")
    
    async def _message_handler(self):
        """Handle incoming WebSocket messages"""
        try:
            while self.connected and self.websocket:
                message = await self.websocket.recv()
                self.message_count += 1
                
                # Parse message
                data = json.loads(message)
                
                # Track latency
                if "timestamp" in data:
                    latency = (datetime.now() - datetime.fromisoformat(data["timestamp"])).total_seconds() * 1000
                    self.latency_tracker.append(latency)
                    if len(self.latency_tracker) > 100:
                        self.latency_tracker.pop(0)
                
                # Route message based on type
                if "header" in data and "tr_id" in data["header"]:
                    tr_id = data["header"]["tr_id"]
                    
                    if tr_id == "H0STCNT0":  # Price update
                        await self._handle_price_update(data)
                    elif tr_id == "H0STASP0":  # Orderbook update
                        await self._handle_orderbook_update(data)
                    elif tr_id == "H0STCNI0":  # Trade update
                        await self._handle_trade_update(data)
                    else:
                        self.logger.debug(f"Unknown message type: {tr_id}")
                
        except websockets.exceptions.ConnectionClosed:
            self.logger.warning("WebSocket connection closed")
            self.connected = False
            await self._reconnect()
        except Exception as e:
            self.logger.error(f"Error in message handler: {str(e)}", exc_info=True)
            await self._reconnect()
    
    async def _handle_price_update(self, data: Dict[str, Any]):
        """Process real-time price update"""
        try:
            body = data.get("body", {})
            symbol = body.get("tr_key", "")
            
            price_data = {
                "symbol": symbol,
                "price": float(body.get("stck_prpr", 0)),
                "change": float(body.get("prdy_vrss", 0)),
                "change_rate": float(body.get("prdy_ctrt", 0)),
                "volume": int(body.get("acml_vol", 0)),
                "bid": float(body.get("stck_bidp1", 0)),
                "ask": float(body.get("stck_askp1", 0)),
                "timestamp": datetime.now()
            }
            
            # Update buffer
            self.price_buffer[symbol] = price_data
            
            # Notify callbacks
            for callback in self.callbacks.get(f"price_{symbol}", []):
                await callback(price_data)
                
        except Exception as e:
            self.logger.error(f"Error handling price update: {str(e)}")
    
    async def _handle_orderbook_update(self, data: Dict[str, Any]):
        """Process real-time orderbook update"""
        try:
            body = data.get("body", {})
            symbol = body.get("tr_key", "")
            
            # Parse top 5 orderbook levels
            asks = []
            bids = []
            
            for i in range(1, 6):
                ask_price = float(body.get(f"askp{i}", 0))
                ask_volume = int(body.get(f"askp_rsqn{i}", 0))
                bid_price = float(body.get(f"bidp{i}", 0))
                bid_volume = int(body.get(f"bidp_rsqn{i}", 0))
                
                if ask_price > 0:
                    asks.append({"price": ask_price, "volume": ask_volume})
                if bid_price > 0:
                    bids.append({"price": bid_price, "volume": bid_volume})
            
            orderbook_data = {
                "symbol": symbol,
                "asks": asks,
                "bids": bids,
                "spread": asks[0]["price"] - bids[0]["price"] if asks and bids else 0,
                "timestamp": datetime.now()
            }
            
            # Update buffer
            self.orderbook_buffer[symbol] = orderbook_data
            
            # Notify callbacks
            for callback in self.callbacks.get(f"orderbook_{symbol}", []):
                await callback(orderbook_data)
                
        except Exception as e:
            self.logger.error(f"Error handling orderbook update: {str(e)}")
    
    async def _handle_trade_update(self, data: Dict[str, Any]):
        """Process real-time trade execution"""
        try:
            body = data.get("body", {})
            symbol = body.get("tr_key", "")
            
            trade_data = {
                "symbol": symbol,
                "price": float(body.get("stck_prpr", 0)),
                "volume": int(body.get("cntg_vol", 0)),
                "time": body.get("stck_cntg_hour", ""),
                "side": "buy" if body.get("ccld_dvsn") == "1" else "sell",
                "timestamp": datetime.now()
            }
            
            # Update buffer (keep last 100 trades)
            self.trade_buffer[symbol].append(trade_data)
            if len(self.trade_buffer[symbol]) > 100:
                self.trade_buffer[symbol].pop(0)
            
            # Notify callbacks
            for callback in self.callbacks.get(f"trade_{symbol}", []):
                await callback(trade_data)
                
        except Exception as e:
            self.logger.error(f"Error handling trade update: {str(e)}")
    
    async def _heartbeat_monitor(self):
        """Monitor connection health"""
        while self.connected:
            try:
                # Send ping
                if self.websocket and not self.websocket.closed:
                    pong = await self.websocket.ping()
                    await pong
                
                # Check message flow
                if (datetime.now() - self.last_heartbeat).seconds > 60:
                    self.logger.warning("No messages received for 60 seconds")
                    await self._reconnect()
                
                # Log performance metrics
                if self.latency_tracker:
                    avg_latency = sum(self.latency_tracker) / len(self.latency_tracker)
                    self.logger.debug(
                        f"WebSocket stats - Messages: {self.message_count}, "
                        f"Avg latency: {avg_latency:.1f}ms"
                    )
                
                await asyncio.sleep(30)
                
            except Exception as e:
                self.logger.error(f"Heartbeat error: {str(e)}")
                await self._reconnect()
    
    async def _reconnect(self):
        """Reconnect WebSocket with exponential backoff"""
        if self.reconnect_attempts >= self.max_reconnect_attempts:
            self.logger.error("Max reconnection attempts reached")
            return
        
        self.reconnect_attempts += 1
        wait_time = min(2 ** self.reconnect_attempts, 60)
        
        self.logger.info(f"Reconnecting in {wait_time} seconds (attempt {self.reconnect_attempts})")
        await asyncio.sleep(wait_time)
        
        # Reconnect
        if await self.connect():
            # Resubscribe to all symbols
            for data_type, symbols in self.subscribed_symbols.items():
                for symbol in symbols:
                    if data_type == "price":
                        await self.subscribe_price([symbol], lambda x: None)
                    elif data_type == "orderbook":
                        await self.subscribe_orderbook([symbol], lambda x: None)
                    elif data_type == "trade":
                        await self.subscribe_trades([symbol], lambda x: None)
    
    def get_latest_price(self, symbol: str) -> Optional[Dict[str, Any]]:
        """Get latest price from buffer"""
        return self.price_buffer.get(symbol)
    
    def get_latest_orderbook(self, symbol: str) -> Optional[Dict[str, Any]]:
        """Get latest orderbook from buffer"""
        return self.orderbook_buffer.get(symbol)
    
    def get_recent_trades(self, symbol: str, limit: int = 10) -> List[Dict[str, Any]]:
        """Get recent trades from buffer"""
        trades = self.trade_buffer.get(symbol, [])
        return trades[-limit:] if trades else []
    
    def get_connection_stats(self) -> Dict[str, Any]:
        """Get WebSocket connection statistics"""
        return {
            "connected": self.connected,
            "subscribed_symbols": len(self.subscribed_symbols.get("price", [])),
            "message_count": self.message_count,
            "avg_latency_ms": sum(self.latency_tracker) / len(self.latency_tracker) if self.latency_tracker else 0,
            "reconnect_attempts": self.reconnect_attempts
        }