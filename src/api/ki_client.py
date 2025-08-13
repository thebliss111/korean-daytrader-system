"""
Korea Investment Securities API Client
High-performance implementation for day trading
"""

import aiohttp
import asyncio
import hashlib
import json
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass
from enum import Enum
import logging

from ..config.daytrading_settings import daytrading_settings

class OrderType(Enum):
    """주문 유형"""
    MARKET = "01"      # 시장가
    LIMIT = "00"       # 지정가
    CONDITIONAL = "05" # 조건부지정가
    BEST_LIMIT = "06"  # 최유리지정가
    PRIORITY = "07"    # 최우선지정가

class OrderSide(Enum):
    """매매 구분"""
    BUY = "buy"
    SELL = "sell"

@dataclass
class MarketData:
    """실시간 시장 데이터"""
    symbol: str
    price: float
    volume: int
    change_rate: float
    bid: float
    ask: float
    timestamp: datetime

@dataclass
class OrderResult:
    """주문 실행 결과"""
    order_id: str
    symbol: str
    side: OrderSide
    price: float
    quantity: int
    status: str
    executed_quantity: int = 0
    executed_price: float = 0.0
    timestamp: datetime = None

class KoreaInvestmentClient:
    """Korea Investment API Client for Day Trading"""
    
    BASE_URL = "https://openapi.koreainvestment.com:9443"
    PAPER_URL = "https://openapivts.koreainvestment.com:29443"
    
    def __init__(self):
        self.settings = daytrading_settings
        self.logger = logging.getLogger("daytrading.ki_client")
        
        # API credentials
        self.app_key = self.settings.KI_APP_KEY
        self.app_secret = self.settings.KI_APP_SECRET
        self.account_no = self.settings.KI_ACCOUNT_NO
        self.account_prefix = self.account_no[:8] if self.account_no else ""
        self.account_suffix = self.account_no[8:] if self.account_no else ""
        
        # API configuration
        self.is_paper = self.settings.KI_ACCOUNT_TYPE == "02"
        self.base_url = self.PAPER_URL if self.is_paper else self.BASE_URL
        
        # Session management
        self.session: Optional[aiohttp.ClientSession] = None
        self.access_token: Optional[str] = None
        self.token_expires: Optional[datetime] = None
        
        # Rate limiting
        self.last_request_time = datetime.now()
        self.request_interval = timedelta(milliseconds=100)  # 10 requests/second
        
        # Data cache for performance
        self.price_cache: Dict[str, MarketData] = {}
        self.cache_ttl = timedelta(milliseconds=500)  # 500ms cache for day trading
        
    async def initialize(self) -> bool:
        """Initialize the API client"""
        try:
            self.logger.info("Initializing Korea Investment API client...")
            
            # Create session
            timeout = aiohttp.ClientTimeout(total=10, connect=2)
            self.session = aiohttp.ClientSession(timeout=timeout)
            
            # Get access token
            await self._ensure_token()
            
            self.logger.info(f"KI API client initialized (Paper: {self.is_paper})")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to initialize KI API client: {str(e)}", exc_info=True)
            return False
    
    async def close(self):
        """Close the API client"""
        if self.session and not self.session.closed:
            await self.session.close()
    
    async def _ensure_token(self):
        """Ensure valid access token"""
        if not self.access_token or datetime.now() >= self.token_expires:
            await self._get_access_token()
    
    async def _get_access_token(self):
        """Get new access token"""
        url = f"{self.base_url}/oauth2/tokenP"
        
        data = {
            "grant_type": "client_credentials",
            "appkey": self.app_key,
            "appsecret": self.app_secret
        }
        
        async with self.session.post(url, json=data) as response:
            if response.status == 200:
                result = await response.json()
                self.access_token = result["access_token"]
                # Token expires in 24 hours, refresh 1 hour before
                expires_in = int(result.get("expires_in", 86400)) - 3600
                self.token_expires = datetime.now() + timedelta(seconds=expires_in)
                self.logger.info("Access token obtained successfully")
            else:
                raise Exception(f"Failed to get access token: {await response.text()}")
    
    async def _rate_limit(self):
        """Enforce rate limiting"""
        elapsed = datetime.now() - self.last_request_time
        if elapsed < self.request_interval:
            wait_time = (self.request_interval - elapsed).total_seconds()
            await asyncio.sleep(wait_time)
        self.last_request_time = datetime.now()
    
    def _get_headers(self, tr_id: str, custtype: str = "P") -> Dict[str, str]:
        """Get API request headers"""
        return {
            "content-type": "application/json; charset=utf-8",
            "authorization": f"Bearer {self.access_token}",
            "appkey": self.app_key,
            "appsecret": self.app_secret,
            "tr_id": tr_id,
            "custtype": custtype,
        }
    
    def _get_hashkey(self, data: Dict[str, Any]) -> str:
        """Generate hashkey for order requests"""
        data_str = json.dumps(data, ensure_ascii=False).replace(' ', '')
        return hashlib.sha256(data_str.encode('utf-8')).hexdigest()
    
    async def _request(self, method: str, endpoint: str, 
                      headers: Dict[str, str], 
                      params: Optional[Dict] = None,
                      json_data: Optional[Dict] = None) -> Dict[str, Any]:
        """Execute API request with retry logic"""
        await self._rate_limit()
        await self._ensure_token()
        
        url = f"{self.base_url}{endpoint}"
        
        for attempt in range(3):
            try:
                async with self.session.request(
                    method=method,
                    url=url,
                    headers=headers,
                    params=params,
                    json=json_data
                ) as response:
                    data = await response.json()
                    
                    if response.status == 200:
                        if data.get("rt_cd") == "0":
                            return data
                        else:
                            error_msg = f"API Error: {data.get('msg1', 'Unknown error')}"
                            self.logger.error(error_msg)
                            raise Exception(error_msg)
                    else:
                        raise Exception(f"HTTP {response.status}: {await response.text()}")
                        
            except Exception as e:
                self.logger.error(f"Request failed (attempt {attempt + 1}): {e}")
                if attempt == 2:
                    raise
                await asyncio.sleep(0.5 * (attempt + 1))
    
    # ========== Market Data APIs ==========
    
    async def get_current_price(self, symbol: str, use_cache: bool = True) -> MarketData:
        """Get current price with caching for performance"""
        # Check cache first
        if use_cache and symbol in self.price_cache:
            cached_data = self.price_cache[symbol]
            if datetime.now() - cached_data.timestamp < self.cache_ttl:
                return cached_data
        
        endpoint = "/uapi/domestic-stock/v1/quotations/inquire-price"
        tr_id = "FHKST01010100"
        
        headers = self._get_headers(tr_id)
        params = {
            "fid_cond_mrkt_div_code": "J",
            "fid_input_iscd": symbol
        }
        
        data = await self._request("GET", endpoint, headers, params)
        output = data["output"]
        
        market_data = MarketData(
            symbol=symbol,
            price=float(output["stck_prpr"]),
            volume=int(output["acml_vol"]),
            change_rate=float(output["prdy_ctrt"]),
            bid=float(output.get("stck_bid1", 0)),
            ask=float(output.get("stck_ask1", 0)),
            timestamp=datetime.now()
        )
        
        # Cache the data
        self.price_cache[symbol] = market_data
        
        return market_data
    
    async def get_orderbook(self, symbol: str) -> Dict[str, Any]:
        """Get real-time orderbook data"""
        endpoint = "/uapi/domestic-stock/v1/quotations/inquire-asking-price-exp-ccn"
        tr_id = "FHKST01010200"
        
        headers = self._get_headers(tr_id)
        params = {
            "fid_cond_mrkt_div_code": "J",
            "fid_input_iscd": symbol
        }
        
        data = await self._request("GET", endpoint, headers, params)
        output = data["output1"]
        
        # Parse orderbook
        asks = []
        bids = []
        
        for i in range(1, 6):  # Top 5 levels for day trading
            ask_price = float(output.get(f"askp{i}", 0))
            ask_volume = int(output.get(f"askp_rsqn{i}", 0))
            bid_price = float(output.get(f"bidp{i}", 0))
            bid_volume = int(output.get(f"bidp_rsqn{i}", 0))
            
            if ask_price > 0:
                asks.append({"price": ask_price, "volume": ask_volume})
            if bid_price > 0:
                bids.append({"price": bid_price, "volume": bid_volume})
        
        return {
            "symbol": symbol,
            "asks": asks,
            "bids": bids,
            "spread": asks[0]["price"] - bids[0]["price"] if asks and bids else 0,
            "mid_price": (asks[0]["price"] + bids[0]["price"]) / 2 if asks and bids else 0,
            "timestamp": datetime.now()
        }
    
    async def get_minute_data(self, symbol: str, interval: int = 1) -> List[Dict[str, Any]]:
        """Get minute candle data for technical analysis"""
        endpoint = "/uapi/domestic-stock/v1/quotations/inquire-time-itemchartprice"
        tr_id = "FHKST03010200"
        
        # Interval mapping
        interval_map = {1: "0", 3: "1", 5: "2", 10: "3", 15: "4", 30: "5", 60: "6"}
        
        headers = self._get_headers(tr_id)
        params = {
            "fid_etc_cls_code": "",
            "fid_cond_mrkt_div_code": "J",
            "fid_input_iscd": symbol,
            "fid_input_hour_1": datetime.now().strftime("%H%M%S"),
            "fid_pw_data_incu_yn": "Y",
            "fid_subdv_type_cls_code": interval_map.get(interval, "0")
        }
        
        data = await self._request("GET", endpoint, headers, params)
        
        candles = []
        for item in data.get("output2", [])[:30]:  # Last 30 candles
            candles.append({
                "datetime": f"{item['stck_bsop_date']} {item['stck_cntg_hour']}",
                "open": float(item["stck_oprc"]),
                "high": float(item["stck_hgpr"]),
                "low": float(item["stck_lwpr"]),
                "close": float(item["stck_prpr"]),
                "volume": int(item["cntg_vol"])
            })
        
        return candles
    
    # ========== Trading APIs ==========
    
    async def place_order(self, symbol: str, side: OrderSide, 
                         quantity: int, price: Optional[float] = None,
                         order_type: OrderType = OrderType.LIMIT) -> OrderResult:
        """Place a buy/sell order with low latency"""
        endpoint = "/uapi/domestic-stock/v1/trading/order-cash"
        
        # Transaction ID based on order side and account type
        if side == OrderSide.BUY:
            tr_id = "VTTC0802U" if self.is_paper else "TTTC0802U"
        else:
            tr_id = "VTTC0801U" if self.is_paper else "TTTC0801U"
        
        # Order data
        order_data = {
            "CANO": self.account_prefix,
            "ACNT_PRDT_CD": self.account_suffix,
            "PDNO": symbol,
            "ORD_DVSN": order_type.value,
            "ORD_QTY": str(quantity),
            "ORD_UNPR": str(int(price)) if price else "0",
            "CTAC_TLNO": "",
            "SLL_TYPE": "01",  # Regular sale
            "ALGO_NO": ""
        }
        
        headers = self._get_headers(tr_id)
        
        # Add hashkey for order requests
        hashkey = self._get_hashkey(order_data)
        headers["hashkey"] = hashkey
        
        result = await self._request("POST", endpoint, headers, json_data=order_data)
        
        if result.get("rt_cd") == "0":
            output = result.get("output", {})
            return OrderResult(
                order_id=output.get("ORD_NO", ""),
                symbol=symbol,
                side=side,
                price=price if price else 0,
                quantity=quantity,
                status="SUBMITTED",
                timestamp=datetime.now()
            )
        else:
            raise Exception(f"Order failed: {result.get('msg1', 'Unknown error')}")
    
    async def cancel_order(self, order_id: str, symbol: str, quantity: int) -> bool:
        """Cancel an existing order"""
        endpoint = "/uapi/domestic-stock/v1/trading/order-cancel"
        tr_id = "VTTC0803U" if self.is_paper else "TTTC0803U"
        
        cancel_data = {
            "CANO": self.account_prefix,
            "ACNT_PRDT_CD": self.account_suffix,
            "KRX_FWDG_ORD_ORGNO": "",
            "ORGN_ODNO": order_id,
            "ORD_DVSN": "00",  # Cancel all
            "RVSE_CNCL_DVSN_CD": "02",  # Cancel
            "ORD_QTY": str(quantity),
            "ORD_UNPR": "0",
            "QTY_ALL_ORD_YN": "Y"
        }
        
        headers = self._get_headers(tr_id)
        headers["hashkey"] = self._get_hashkey(cancel_data)
        
        result = await self._request("POST", endpoint, headers, json_data=cancel_data)
        
        return result.get("rt_cd") == "0"
    
    async def get_account_balance(self) -> Dict[str, Any]:
        """Get account balance information"""
        endpoint = "/uapi/domestic-stock/v1/trading/inquire-psbl-order"
        tr_id = "VTTC8908R" if self.is_paper else "TTTC8908R"
        
        headers = self._get_headers(tr_id)
        params = {
            "CANO": self.account_prefix,
            "ACNT_PRDT_CD": self.account_suffix,
            "PDNO": "005930",  # Samsung Electronics as reference
            "ORD_UNPR": "1",
            "ORD_DVSN": "00",
            "CMA_EVLU_AMT_ICLD_YN": "Y",
            "OVRS_ICLD_YN": "N"
        }
        
        data = await self._request("GET", endpoint, headers, params)
        output = data.get("output", {})
        
        return {
            "available_cash": int(output.get("ord_psbl_cash", 0)),
            "total_balance": int(output.get("tot_evlu_amt", 0)),
            "buying_power": int(output.get("ord_psbl_cash", 0)),
            "timestamp": datetime.now()
        }
    
    async def get_positions(self) -> List[Dict[str, Any]]:
        """Get current positions"""
        endpoint = "/uapi/domestic-stock/v1/trading/inquire-balance"
        tr_id = "VTTC8434R" if self.is_paper else "CTRP6548R"
        
        headers = self._get_headers(tr_id)
        params = {
            "CANO": self.account_prefix,
            "ACNT_PRDT_CD": self.account_suffix,
            "AFHR_FLPR_YN": "N",
            "OFL_YN": "N",
            "INQR_DVSN": "02",
            "UNPR_DVSN": "01",
            "FUND_STTL_ICLD_YN": "Y",
            "FNCG_AMT_AUTO_RDPT_YN": "N",
            "PRCS_DVSN": "00",
            "CTX_AREA_FK100": "",
            "CTX_AREA_NK100": ""
        }
        
        data = await self._request("GET", endpoint, headers, params)
        
        positions = []
        for item in data.get("output1", []):
            if int(item.get("hldg_qty", 0)) > 0:
                positions.append({
                    "symbol": item["pdno"],
                    "name": item.get("prdt_name", ""),
                    "quantity": int(item["hldg_qty"]),
                    "avg_price": float(item["pchs_avg_pric"]),
                    "current_price": float(item["prpr"]),
                    "pnl": float(item["evlu_pfls_amt"]),
                    "pnl_pct": float(item["evlu_pfls_rt"]),
                    "value": float(item["evlu_amt"])
                })
        
        return positions
    
    async def get_market_status(self) -> Dict[str, Any]:
        """Get market status and trading availability"""
        now = datetime.now()
        current_time = now.time()
        
        # Korean market hours
        is_weekday = now.weekday() < 5
        is_trading_hours = (
            current_time >= self.settings.MARKET_OPEN and 
            current_time < self.settings.MARKET_CLOSE
        )
        
        # Session determination
        if current_time < self.settings.MARKET_OPEN:
            session = "pre_market"
        elif current_time < self.settings.OPENING_SESSION_END:
            session = "opening"
        elif current_time < self.settings.CLOSING_SESSION_START:
            session = "midday"
        elif current_time < self.settings.POSITION_CLOSURE_TIME:
            session = "closing"
        else:
            session = "post_market"
        
        return {
            "is_open": is_weekday and is_trading_hours,
            "session": session,
            "current_time": now.isoformat(),
            "next_open": self._get_next_market_open() if not is_trading_hours else None,
            "next_close": self.settings.MARKET_CLOSE if is_trading_hours else None
        }
    
    def _get_next_market_open(self) -> datetime:
        """Get next market open time"""
        now = datetime.now()
        next_open = now.replace(
            hour=self.settings.MARKET_OPEN.hour,
            minute=self.settings.MARKET_OPEN.minute,
            second=0,
            microsecond=0
        )
        
        # If past today's open, move to next business day
        if now.time() > self.settings.MARKET_OPEN:
            next_open += timedelta(days=1)
        
        # Skip weekends
        while next_open.weekday() >= 5:
            next_open += timedelta(days=1)
        
        return next_open