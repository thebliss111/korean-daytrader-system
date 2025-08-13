"""
Korea Investment Securities WebSocket Client
Real API implementation
"""

import asyncio
import websockets
import json
from typing import Dict, List, Callable, Optional, Set, Any
from datetime import datetime
from collections import defaultdict

from ...utils.logger import setup_logger
from .auth_manager import AuthManager


class KoreaInvestmentWebSocket:
    """Korea Investment Securities WebSocket Client"""
    
    def __init__(self, app_key: str, app_secret: str, is_paper: bool = True):
        self.app_key = app_key
        self.app_secret = app_secret
        self.is_paper = is_paper
        self.logger = setup_logger("KoreaInvestmentWebSocket")
        
        # WebSocket URL
        if is_paper:
            self.ws_url = "ws://ops.koreainvestment.com:31000"
            self.base_url = "https://openapivts.koreainvestment.com:29443"
        else:
            self.ws_url = "ws://ops.koreainvestment.com:21000"
            self.base_url = "https://openapi.koreainvestment.com:9443"
            
        # Components
        self.auth_manager = AuthManager(app_key, app_secret, self.base_url)
        
        # WebSocket connection
        self.websocket: Optional[websockets.WebSocketClientProtocol] = None
        self.is_connected = False
        self.is_running = False
        
        # Subscriptions and callbacks
        self.subscriptions: Set[str] = set()
        self.callbacks: Dict[str, List[Callable]] = defaultdict(list)
        
        # Message handling
        self.message_handlers = {
            "H0STCNT0": self._handle_stock_execution,    # 실시간 체결
            "H0STASP0": self._handle_stock_orderbook,    # 실시간 호가
            "H0STCNI0": self._handle_account_execution   # 실시간 계좌체결
        }
        
        # Connection management
        self.reconnect_attempts = 0
        self.max_reconnect_attempts = 5
        self.reconnect_delay = 5
        
    async def initialize(self):
        """Initialize WebSocket client"""
        await self.auth_manager.initialize()
        
    async def close(self):
        """Close WebSocket client"""
        await self.disconnect()
        await self.auth_manager.close()
        
    async def connect(self):
        """Connect to Korea Investment WebSocket"""
        try:
            # Get WebSocket approval key
            approval_key = await self.auth_manager.get_websocket_approval_key()
            
            # Connect to WebSocket
            self.websocket = await websockets.connect(
                self.ws_url,
                ping_interval=None,
                ping_timeout=None,
                close_timeout=10
            )
            
            self.is_connected = True
            self.is_running = True
            self.reconnect_attempts = 0
            
            self.logger.info(f"WebSocket connected to {self.ws_url}")
            
            # Start message handling task
            asyncio.create_task(self._message_handler())
            
        except Exception as e:
            self.logger.error(f"Failed to connect to WebSocket: {e}")
            self.is_connected = False
            raise
            
    async def disconnect(self):
        """Disconnect from WebSocket"""
        self.is_running = False
        
        if self.websocket and not self.websocket.closed:
            await self.websocket.close()
            
        self.is_connected = False
        self.subscriptions.clear()
        
        self.logger.info("WebSocket disconnected")
        
    async def subscribe(self, symbols: List[str], tr_type: str = "H0STCNT0") -> Dict[str, bool]:
        """Subscribe to real-time data for symbols"""
        if not self.is_connected:
            raise Exception("WebSocket not connected")
            
        results = {}
        approval_key = await self.auth_manager.get_websocket_approval_key()
        
        for symbol in symbols:
            try:
                # Build subscription message
                subscribe_msg = {
                    "header": {
                        "approval_key": approval_key,
                        "custtype": "P",  # P=개인, B=법인
                        "tr_type": "1",   # 1=등록, 2=해제
                        "content-type": "utf-8"
                    },
                    "body": {
                        "input": {
                            "tr_id": tr_type,
                            "tr_key": symbol
                        }
                    }
                }
                
                # Send subscription message
                await self.websocket.send(json.dumps(subscribe_msg))
                
                self.subscriptions.add(f"{tr_type}:{symbol}")
                results[symbol] = True
                
                self.logger.info(f"Subscribed to {tr_type} for {symbol}")
                
                # Small delay between subscriptions
                await asyncio.sleep(0.1)
                
            except Exception as e:
                self.logger.error(f"Failed to subscribe to {symbol}: {e}")
                results[symbol] = False
                
        return results
        
    async def unsubscribe(self, symbols: List[str], tr_type: str = "H0STCNT0") -> Dict[str, bool]:
        """Unsubscribe from real-time data for symbols"""
        if not self.is_connected:
            raise Exception("WebSocket not connected")
            
        results = {}
        approval_key = await self.auth_manager.get_websocket_approval_key()
        
        for symbol in symbols:
            try:
                # Build unsubscription message
                unsubscribe_msg = {
                    "header": {
                        "approval_key": approval_key,
                        "custtype": "P",
                        "tr_type": "2",   # 2=해제
                        "content-type": "utf-8"
                    },
                    "body": {
                        "input": {
                            "tr_id": tr_type,
                            "tr_key": symbol
                        }
                    }
                }
                
                # Send unsubscription message
                await self.websocket.send(json.dumps(unsubscribe_msg))
                
                self.subscriptions.discard(f"{tr_type}:{symbol}")
                results[symbol] = True
                
                self.logger.info(f"Unsubscribed from {tr_type} for {symbol}")
                
                await asyncio.sleep(0.1)
                
            except Exception as e:
                self.logger.error(f"Failed to unsubscribe from {symbol}: {e}")
                results[symbol] = False
                
        return results
        
    def register_callback(self, data_type: str, callback: Callable):
        """Register callback for specific data type"""
        self.callbacks[data_type].append(callback)
        self.logger.debug(f"Registered callback for {data_type}")
        
    async def _message_handler(self):
        """Handle incoming WebSocket messages"""
        try:
            async for message in self.websocket:
                if not self.is_running:
                    break
                    
                try:
                    # Parse message
                    if isinstance(message, str):
                        data = json.loads(message)
                    else:
                        # Handle binary data if needed
                        continue
                        
                    # Extract message type
                    header = data.get("header", {})
                    body = data.get("body", {})
                    tr_id = header.get("tr_id", "")
                    
                    # Route to appropriate handler
                    if tr_id in self.message_handlers:
                        await self.message_handlers[tr_id](data)
                    else:
                        self.logger.debug(f"Unhandled message type: {tr_id}")
                        
                except json.JSONDecodeError:
                    self.logger.warning("Received invalid JSON message")
                except Exception as e:
                    self.logger.error(f"Error handling message: {e}")
                    
        except websockets.exceptions.ConnectionClosed:
            self.logger.warning("WebSocket connection closed")
            self.is_connected = False
            
            # Attempt reconnection if still running
            if self.is_running and self.reconnect_attempts < self.max_reconnect_attempts:
                await self._reconnect()
                
        except Exception as e:
            self.logger.error(f"Message handler error: {e}")
            self.is_connected = False
            
    async def _reconnect(self):
        """Attempt to reconnect to WebSocket"""
        self.reconnect_attempts += 1
        
        self.logger.info(f"Attempting WebSocket reconnection ({self.reconnect_attempts}/{self.max_reconnect_attempts})")
        
        try:
            await asyncio.sleep(self.reconnect_delay)
            await self.connect()
            
            # Re-subscribe to previous subscriptions
            symbols_to_resubscribe = {}
            for sub in list(self.subscriptions):
                tr_type, symbol = sub.split(":", 1)
                if tr_type not in symbols_to_resubscribe:
                    symbols_to_resubscribe[tr_type] = []
                symbols_to_resubscribe[tr_type].append(symbol)
                
            for tr_type, symbols in symbols_to_resubscribe.items():
                await self.subscribe(symbols, tr_type)
                
            self.logger.info("WebSocket reconnection successful")
            
        except Exception as e:
            self.logger.error(f"Reconnection failed: {e}")
            
            if self.reconnect_attempts < self.max_reconnect_attempts:
                # Exponential backoff
                self.reconnect_delay = min(self.reconnect_delay * 2, 60)
                await self._reconnect()
            else:
                self.logger.error("Max reconnection attempts reached, giving up")
                self.is_running = False
                
    async def _handle_stock_execution(self, data: Dict[str, Any]):
        """Handle real-time stock execution data"""
        try:
            body = data.get("body", {})
            
            # Parse execution data
            execution_data = {
                "symbol": body.get("MKSC_SHRN_ISCD", ""),  # 종목코드
                "price": float(body.get("STCK_CNTG_HOUR", 0)) if body.get("STCK_CNTG_HOUR") else 0,  # 체결가격
                "volume": int(body.get("CNTG_VOL", 0)),  # 체결수량
                "timestamp": datetime.now(),
                "data_type": "execution"
            }
            
            # Call registered callbacks
            for callback in self.callbacks.get("execution", []):
                try:
                    await callback(execution_data)
                except Exception as e:
                    self.logger.error(f"Callback error for execution data: {e}")
                    
        except Exception as e:
            self.logger.error(f"Error handling stock execution data: {e}")
            
    async def _handle_stock_orderbook(self, data: Dict[str, Any]):
        """Handle real-time stock orderbook data"""
        try:
            body = data.get("body", {})
            
            # Parse orderbook data
            orderbook_data = {
                "symbol": body.get("MKSC_SHRN_ISCD", ""),
                "bid_prices": [float(body.get(f"BIDP{i}", 0)) for i in range(1, 11)],
                "ask_prices": [float(body.get(f"ASKP{i}", 0)) for i in range(1, 11)],
                "bid_volumes": [int(body.get(f"BIDP_RSQN{i}", 0)) for i in range(1, 11)],
                "ask_volumes": [int(body.get(f"ASKP_RSQN{i}", 0)) for i in range(1, 11)],
                "timestamp": datetime.now(),
                "data_type": "orderbook"
            }
            
            # Call registered callbacks
            for callback in self.callbacks.get("orderbook", []):
                try:
                    await callback(orderbook_data)
                except Exception as e:
                    self.logger.error(f"Callback error for orderbook data: {e}")
                    
        except Exception as e:
            self.logger.error(f"Error handling stock orderbook data: {e}")
            
    async def _handle_account_execution(self, data: Dict[str, Any]):
        """Handle real-time account execution notifications"""
        try:
            body = data.get("body", {})
            
            # Parse account execution data
            account_data = {
                "symbol": body.get("MKSC_SHRN_ISCD", ""),
                "order_id": body.get("ODNO", ""),
                "execution_price": float(body.get("CNTG_UNPR", 0)) if body.get("CNTG_UNPR") else 0,
                "execution_quantity": int(body.get("CNTG_QTY", 0)),
                "order_side": body.get("SELN_BYOV_CLS", ""),  # 매도매수구분
                "execution_time": body.get("CNTG_YMD", "") + body.get("CNTG_HOUR", ""),
                "timestamp": datetime.now(),
                "data_type": "account_execution"
            }
            
            # Call registered callbacks
            for callback in self.callbacks.get("account_execution", []):
                try:
                    await callback(account_data)
                except Exception as e:
                    self.logger.error(f"Callback error for account execution data: {e}")
                    
        except Exception as e:
            self.logger.error(f"Error handling account execution data: {e}")
            
    def get_stats(self) -> Dict[str, Any]:
        """Get WebSocket connection statistics"""
        return {
            "connected": self.is_connected,
            "running": self.is_running,
            "subscriptions": len(self.subscriptions),
            "subscription_list": list(self.subscriptions),
            "callbacks": {
                data_type: len(callbacks) 
                for data_type, callbacks in self.callbacks.items()
            },
            "reconnect_attempts": self.reconnect_attempts,
            "ws_url": self.ws_url
        }
        
    async def subscribe_executions(self, symbols: List[str]) -> Dict[str, bool]:
        """Subscribe to real-time execution data"""
        return await self.subscribe(symbols, "H0STCNT0")
        
    async def subscribe_orderbook(self, symbols: List[str]) -> Dict[str, bool]:
        """Subscribe to real-time orderbook data"""
        return await self.subscribe(symbols, "H0STASP0")
        
    async def subscribe_account_executions(self) -> bool:
        """Subscribe to account execution notifications"""
        try:
            # Account notifications don't need specific symbols
            result = await self.subscribe([""], "H0STCNI0")
            return True
        except Exception as e:
            self.logger.error(f"Failed to subscribe to account executions: {e}")
            return False