"""
Korea Investment Securities REST API Client
Real API implementation
"""

import aiohttp
import asyncio
import json
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
from enum import Enum

from ...utils.logger import setup_logger
from .auth_manager import AuthManager
from .rate_limiter import RateLimiter


class OrderType(Enum):
    """Korea Investment order types"""
    LIMIT = "00"      # 지정가
    MARKET = "01"     # 시장가
    CONDITIONAL = "02" # 조건부지정가


class OrderSide(Enum):
    """Order sides"""
    BUY = "buy"
    SELL = "sell"


class KoreaInvestmentClient:
    """Korea Investment Securities REST API Client"""

    def __init__(self, app_key: Optional[str] = None, app_secret: Optional[str] = None,
                 account_no: Optional[str] = None, is_paper: bool = True):
        # Auto-load from environment / settings if not provided
        import os
        self.app_key = app_key or os.environ.get("KI_APP_KEY", "")
        self.app_secret = app_secret or os.environ.get("KI_APP_SECRET", "")
        self.account_no = account_no or os.environ.get("KI_ACCOUNT_NO", "")
        self.is_paper = is_paper
        self.logger = setup_logger("KoreaInvestmentClient")
        
        # Base URL
        if is_paper:
            self.base_url = "https://openapivts.koreainvestment.com:29443"
        else:
            self.base_url = "https://openapi.koreainvestment.com:9443"
            
        # Components
        self.auth_manager = AuthManager(app_key, app_secret, self.base_url)
        self.rate_limiter = RateLimiter()
        self.session: Optional[aiohttp.ClientSession] = None
        
        # API endpoints
        self.endpoints = {
            "current_price": "/uapi/domestic-stock/v1/quotations/inquire-price",
            "daily_candles": "/uapi/domestic-stock/v1/quotations/inquire-daily-price",
            "account_balance": "/uapi/domestic-stock/v1/trading/inquire-balance",
            "order_buy": "/uapi/domestic-stock/v1/trading/order-cash",
            "order_sell": "/uapi/domestic-stock/v1/trading/order-cash",
            "order_cancel": "/uapi/domestic-stock/v1/trading/order-rvsecncl",
            "order_modify": "/uapi/domestic-stock/v1/trading/order-rvsecncl"
        }
        
        # Transaction IDs (different for paper vs live trading)
        if is_paper:
            self.tr_ids = {
                "current_price": "FHKST01010100",
                "daily_candles": "FHKST01010400", 
                "account_balance": "VTTC8434R",    # Virtual trading account balance
                "order_buy": "VTTC0802U",          # Virtual trading buy order
                "order_sell": "VTTC0801U",         # Virtual trading sell order
                "order_cancel": "VTTC0803U",       # Virtual trading cancel order
                "order_modify": "VTTC0803U"        # Virtual trading modify order
            }
        else:
            self.tr_ids = {
                "current_price": "FHKST01010100",
                "daily_candles": "FHKST01010400",
                "account_balance": "TTTC8434R",     # Live trading account balance
                "order_buy": "TTTC0802U",           # Live trading buy order
                "order_sell": "TTTC0801U",          # Live trading sell order
                "order_cancel": "TTTC0803U",        # Live trading cancel order
                "order_modify": "TTTC0803U"         # Live trading modify order
            }
        
    async def initialize(self):
        """Initialize client"""
        timeout = aiohttp.ClientTimeout(total=30)
        self.session = aiohttp.ClientSession(timeout=timeout)
        await self.auth_manager.initialize()
        
        # Get initial access token
        await self.auth_manager.get_access_token()
        
        self.logger.info(f"KI API Client initialized ({'PAPER' if self.is_paper else 'LIVE'})")
        
    async def close(self):
        """Close client and cleanup resources"""
        try:
            if self.session and not self.session.closed:
                await self.session.close()
                # Wait a bit for underlying connections to close
                await asyncio.sleep(0.1)
        except Exception as e:
            self.logger.warning(f"Error closing client session: {e}")
        
        try:
            await self.auth_manager.close()
        except Exception as e:
            self.logger.warning(f"Error closing auth manager: {e}")
            
        self.session = None
            
    async def _make_request(self, method: str, endpoint: str, tr_id: str, 
                          params: Optional[Dict] = None, 
                          body: Optional[Dict] = None) -> Dict[str, Any]:
        """Make authenticated API request with rate limiting"""
        # Check if session is still valid
        if not self.session or self.session.closed:
            raise RuntimeError("Client session is closed or not initialized")
            
        # Rate limiting
        await self.rate_limiter.acquire(endpoint)
        
        # Ensure we have valid token
        if not self.auth_manager.is_token_valid():
            await self.auth_manager.get_access_token()
            
        # Build headers
        headers = self.auth_manager.get_auth_headers(tr_id)
        
        # Build URL
        url = f"{self.base_url}{endpoint}"
        
        try:
            if method.upper() == "GET":
                async with self.session.get(url, headers=headers, params=params) as response:
                    return await self._handle_response(response)
            elif method.upper() == "POST":
                async with self.session.post(url, headers=headers, data=json.dumps(body) if body else None) as response:
                    return await self._handle_response(response)
            else:
                raise ValueError(f"Unsupported HTTP method: {method}")
                
        except Exception as e:
            self.logger.error(f"API request failed: {e}")
            raise
            
    async def _handle_response(self, response: aiohttp.ClientResponse) -> Dict[str, Any]:
        """Handle API response and error codes"""
        if response.status != 200:
            error_text = await response.text()
            raise Exception(f"HTTP {response.status}: {error_text}")
            
        data = await response.json()
        
        # Check API return code
        rt_cd = data.get("rt_cd", "1")
        if rt_cd != "0":
            msg_cd = data.get("msg_cd", "")
            msg1 = data.get("msg1", "Unknown error")
            
            # Handle token expiration
            if msg_cd == "EGW00123":
                self.logger.warning("Token expired, re-authenticating...")
                await self.auth_manager.get_access_token()
                raise Exception("TOKEN_EXPIRED")
            else:
                raise Exception(f"API Error {msg_cd}: {msg1}")
                
        return data.get("output", data)
            
    async def get_current_price(self, symbol: str) -> Dict[str, Any]:
        """Get current stock price"""
        params = {
            "fid_cond_mrkt_div_code": "J",  # J=KOSPI/KOSDAQ
            "fid_input_iscd": symbol
        }
        
        try:
            data = await self._make_request(
                "GET", 
                self.endpoints["current_price"], 
                self.tr_ids["current_price"],
                params=params
            )
            
            # Parse response
            return {
                "symbol": symbol,
                "price": float(data.get("stck_prpr", 0)),  # 현재가
                "change": float(data.get("prdy_vrss", 0)),  # 전일대비
                "change_rate": float(data.get("prdy_ctrt", 0)),  # 전일대비율
                "volume": int(data.get("acml_vol", 0)),  # 누적거래량
                "high": float(data.get("stck_hgpr", 0)),  # 고가
                "low": float(data.get("stck_lwpr", 0)),   # 저가
                "open": float(data.get("stck_oprc", 0)),  # 시가
                "timestamp": datetime.now()
            }
            
        except Exception as e:
            self.logger.error(f"Failed to get current price for {symbol}: {e}")
            raise
        
    async def get_account_balance(self) -> Dict[str, Any]:
        """Get account balance and positions"""
        params = {
            "CANO": self.account_no[:8],  # 계좌번호 앞 8자리
            "ACNT_PRDT_CD": self.account_no[8:],  # 계좌번호 뒤 2자리
            "AFHR_FLPR_YN": "N",
            "OFL_YN": "",
            "INQR_DVSN": "02",
            "UNPR_DVSN": "01",
            "FUND_STTL_ICLD_YN": "N",
            "FNCG_AMT_AUTO_RDPT_YN": "N",
            "PRCS_DVSN": "01",
            "CTX_AREA_FK100": "",
            "CTX_AREA_NK100": ""
        }
        
        try:
            data = await self._make_request(
                "GET",
                self.endpoints["account_balance"],
                self.tr_ids["account_balance"],
                params=params
            )
            
            # Parse account summary
            output1 = data.get("output1", [])
            output2 = data.get("output2", [{}])[0]
            
            positions = []
            for pos in output1:
                if int(pos.get("hldg_qty", 0)) > 0:  # 보유수량이 있는 것만
                    positions.append({
                        "symbol": pos.get("pdno", ""),  # 상품번호
                        "name": pos.get("prdt_name", ""),  # 상품명
                        "quantity": int(pos.get("hldg_qty", 0)),  # 보유수량
                        "avg_price": float(pos.get("pchs_avg_pric", 0)),  # 매입평균가격
                        "current_price": float(pos.get("prpr", 0)),  # 현재가
                        "eval_amount": int(pos.get("evlu_amt", 0)),  # 평가금액
                        "profit_loss": int(pos.get("evlu_pfls_amt", 0)),  # 평가손익금액
                        "profit_loss_rate": float(pos.get("evlu_pfls_rt", 0))  # 평가손익율
                    })
            
            return {
                "total_assets": int(output2.get("tot_evlu_amt", 0)),  # 총평가금액
                "deposit": int(output2.get("dnca_tot_amt", 0)),      # 예수금총액
                "total_buy_amount": int(output2.get("pchs_amt_smtl_amt", 0)),  # 매입금액합계
                "total_eval_amount": int(output2.get("evlu_amt_smtl_amt", 0)), # 평가금액합계
                "total_profit_loss": int(output2.get("evlu_pfls_smtl_amt", 0)), # 평가손익합계
                "positions": positions
            }
            
        except Exception as e:
            self.logger.error(f"Failed to get account balance: {e}")
            raise
        
    async def create_order(self, symbol: str, side: OrderSide, quantity: int,
                          order_type: OrderType = OrderType.MARKET,
                          price: Optional[float] = None) -> Dict[str, Any]:
        """Create buy or sell order"""
        # Determine transaction ID and endpoint
        if side == OrderSide.BUY:
            tr_id = self.tr_ids["order_buy"]
        else:
            tr_id = self.tr_ids["order_sell"]
            
        # Build order body
        body = {
            "CANO": self.account_no[:8],
            "ACNT_PRDT_CD": self.account_no[8:],
            "PDNO": symbol,
            "ORD_DVSN": order_type.value,
            "ORD_QTY": str(quantity),
            "ORD_UNPR": str(int(price)) if price and order_type == OrderType.LIMIT else "0"
        }
        
        try:
            data = await self._make_request(
                "POST",
                self.endpoints[f"order_{side.value}"],
                tr_id,
                body=body
            )
            
            self.logger.info(f"Order placed: {side.value} {quantity} {symbol} @ {price or 'MARKET'}")
            
            return {
                "order_id": data.get("ODNO", ""),  # 주문번호
                "order_time": data.get("ORD_TMD", ""),  # 주문시각
                "status": "SUBMITTED",
                "message": data.get("rt_cd", ""),
                "timestamp": datetime.now()
            }
            
        except Exception as e:
            self.logger.error(f"Failed to create order: {e}")
            raise
        
    async def cancel_order(self, order_id: str, symbol: str, quantity: int) -> Dict[str, Any]:
        """Cancel existing order"""
        body = {
            "CANO": self.account_no[:8],
            "ACNT_PRDT_CD": self.account_no[8:],
            "KRX_FWDG_ORD_ORGNO": "06010",  # 한국투자증권 주문조직번호
            "ORGN_ODNO": order_id,
            "ORD_DVSN": "00",
            "RVSE_CNCL_DVSN_CD": "02",  # 02=취소
            "ORD_QTY": "0",
            "ORD_UNPR": "0",
            "QTY_ALL_ORD_YN": "Y"
        }
        
        try:
            data = await self._make_request(
                "POST",
                self.endpoints["order_cancel"],
                self.tr_ids["order_cancel"],
                body=body
            )
            
            return {
                "order_id": order_id,
                "status": "CANCELLED",
                "message": data.get("msg1", ""),
                "timestamp": datetime.now()
            }
            
        except Exception as e:
            self.logger.error(f"Failed to cancel order {order_id}: {e}")
            raise
        
    async def modify_order(self, order_id: str, symbol: str, quantity: int, price: float) -> Dict[str, Any]:
        """Modify existing order"""
        body = {
            "CANO": self.account_no[:8],
            "ACNT_PRDT_CD": self.account_no[8:],
            "KRX_FWDG_ORD_ORGNO": "06010",
            "ORGN_ODNO": order_id,
            "ORD_DVSN": "00",  # 지정가
            "RVSE_CNCL_DVSN_CD": "01",  # 01=정정
            "ORD_QTY": str(quantity),
            "ORD_UNPR": str(int(price)),
            "QTY_ALL_ORD_YN": "N"
        }
        
        try:
            data = await self._make_request(
                "POST",
                self.endpoints["order_modify"],
                self.tr_ids["order_modify"],
                body=body
            )
            
            return {
                "order_id": order_id,
                "status": "MODIFIED",
                "message": data.get("msg1", ""),
                "timestamp": datetime.now()
            }
            
        except Exception as e:
            self.logger.error(f"Failed to modify order {order_id}: {e}")
            raise
        
    async def get_daily_candles(self, symbol: str, count: int = 100) -> List[Dict[str, Any]]:
        """Get daily candlestick data"""
        params = {
            "fid_cond_mrkt_div_code": "J",
            "fid_input_iscd": symbol,
            "fid_input_date_1": "",  # 시작일자 (공백시 최근일자부터)
            "fid_input_date_2": "",  # 종료일자 (공백시 현재일자까지)
            "fid_period_div_code": "D",  # D=일봉, W=주봉, M=월봉
            "fid_org_adj_prc": "1"   # 1=수정주가, 0=원주가
        }
        
        try:
            data = await self._make_request(
                "GET",
                self.endpoints["daily_candles"],
                self.tr_ids["daily_candles"],
                params=params
            )
            
            candles = []
            
            # Handle different response formats
            if isinstance(data, list):
                # Direct list format
                output_data = data[:count]
            elif isinstance(data, dict):
                # Dictionary format with output2 field
                output_data = data.get("output2", data.get("output", []))[:count]
            else:
                self.logger.warning(f"Unexpected response format for {symbol}: {type(data)}")
                return []
            
            # Take only the requested number of candles
            for item in output_data:
                candles.append({
                    "date": item.get("stck_bsop_date", ""),  # 주식영업일자
                    "open": float(item.get("stck_oprc", 0)),  # 시가
                    "high": float(item.get("stck_hgpr", 0)),  # 고가
                    "low": float(item.get("stck_lwpr", 0)),   # 저가
                    "close": float(item.get("stck_clpr", 0)), # 종가
                    "volume": int(item.get("acml_vol", 0)),   # 누적거래량
                    "amount": int(item.get("acml_tr_pbmn", 0)) # 누적거래대금
                })
                
            # Sort by date (most recent first)
            candles.sort(key=lambda x: x["date"], reverse=True)
            
            return candles
            
        except Exception as e:
            self.logger.error(f"Failed to get daily candles for {symbol}: {e}")
            raise