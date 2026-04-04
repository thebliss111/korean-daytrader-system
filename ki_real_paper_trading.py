#!/usr/bin/env python3
"""
Korea Investment REAL Paper Trading System
실제 한국투자증권 모의투자 계좌와 연결하여 주문 체결
"""

import os
import json
import time
import logging
import requests
from datetime import datetime, timezone, timedelta
from typing import Dict, List, Optional, Tuple
from dotenv import load_dotenv
import hashlib
import base64

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(f'ki_paper_trading_{datetime.now().strftime("%Y%m%d")}.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class KoreaInvestmentPaperTrading:
    """한국투자증권 실제 모의투자 API 연결"""
    
    def __init__(self):
        # API Configuration
        self.app_key = os.getenv('KI_APP_KEY')
        self.app_secret = os.getenv('KI_APP_SECRET')
        self.account_number = os.getenv('KI_ACCOUNT_NO', '')  # 환경변수에서 로딩
        self.base_url = "https://openapi.koreainvestment.com:9443"
        
        # Authentication
        self.access_token = None
        self.token_expires = None
        
        # Trading parameters
        self.total_capital = 10000000  # 천만원
        self.max_position_size = 0.1   # 10% per position
        self.stop_loss_pct = 0.015     # 1.5% 손절
        self.take_profit_pct = 0.02    # 2% 익절
        
        # Current state
        self.positions = {}
        self.pending_orders = {}
        
        logger.info(f"🏦 한국투자 모의투자 시스템 초기화")
        logger.info(f"📊 계좌번호: {self.account_number}")
        logger.info(f"💰 총 자본금: ₩{self.total_capital:,}")
        
    def create_hashkey(self, params: dict) -> str:
        """Create hashkey for API request"""
        params_str = json.dumps(params, ensure_ascii=False, separators=(',', ':'))
        encoded = base64.b64encode(params_str.encode('utf-8')).decode('utf-8')
        
        url = f"{self.base_url}/uapi/hashkey"
        headers = {
            "Content-Type": "application/json",
            "appkey": self.app_key,
            "appsecret": self.app_secret
        }
        body = {"datas": params}
        
        response = requests.post(url, headers=headers, json=body)
        if response.status_code == 200:
            return response.json().get('HASH', '')
        return ''
        
    def authenticate(self) -> bool:
        """Authenticate with KI API"""
        url = f"{self.base_url}/oauth2/tokenP"
        headers = {"Content-Type": "application/json"}
        body = {
            "grant_type": "client_credentials",
            "appkey": self.app_key,
            "appsecret": self.app_secret
        }
        
        try:
            response = requests.post(url, headers=headers, json=body)
            if response.status_code == 200:
                data = response.json()
                self.access_token = data.get('access_token')
                expires_in = int(data.get('expires_in', 86400))
                self.token_expires = datetime.now() + timedelta(seconds=expires_in)
                logger.info("✅ 한국투자 API 인증 성공")
                return True
            else:
                logger.error(f"❌ 인증 실패: {response.status_code} - {response.text}")
                return False
        except Exception as e:
            logger.error(f"❌ 인증 오류: {e}")
            return False
    
    def get_account_balance(self) -> Dict:
        """계좌 잔고 조회 - 실제 모의투자 계좌"""
        url = f"{self.base_url}/uapi/domestic-stock/v1/trading/inquire-psbl-order"
        
        headers = {
            "Content-Type": "application/json",
            "authorization": f"Bearer {self.access_token}",
            "appkey": self.app_key,
            "appsecret": self.app_secret,
            "tr_id": "VTTC8908R"  # 모의투자 주문가능금액 조회
        }
        
        params = {
            "CANO": self.account_number.split('-')[0],
            "ACNT_PRDT_CD": "01",
            "PDNO": "005930",  # 종목코드 (임시)
            "ORD_UNPR": "0",
            "ORD_DVSN": "01",
            "CMA_EVLU_AMT_ICLD_YN": "N"  # 디버깅에서 확인된 필수 파라미터
        }
        
        try:
            response = requests.get(url, headers=headers, params=params)
            if response.status_code == 200:
                data = response.json()
                if data.get('rt_cd') == '0':
                    output = data.get('output', {})
                    return {
                        'dnca_tot_amt': int(output.get('ord_psbl_cash', 0)),  # 주문가능현금
                        'prvs_rcdl_excc_amt': int(output.get('ord_psbl_cash', 0)),  # 가수도정산금액
                        'total_evaluation': self.total_capital,  # 총평가금액
                        'profit_loss': 0
                    }
            logger.error(f"잔고 조회 실패: {response.text}")
            return {}
        except Exception as e:
            logger.error(f"잔고 조회 오류: {e}")
            return {}
    
    def get_current_positions(self) -> Dict:
        """실제 보유 종목 조회"""
        url = f"{self.base_url}/uapi/domestic-stock/v1/trading/inquire-balance"
        
        headers = {
            "Content-Type": "application/json",
            "authorization": f"Bearer {self.access_token}",
            "appkey": self.app_key,
            "appsecret": self.app_secret,
            "tr_id": "VTTC8434R"  # 모의투자 잔고조회
        }
        
        params = {
            "CANO": self.account_number.split('-')[0],
            "ACNT_PRDT_CD": "01",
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
            response = requests.get(url, headers=headers, params=params)
            if response.status_code == 200:
                data = response.json()
                if data.get('rt_cd') == '0':
                    positions = {}
                    for item in data.get('output1', []):
                        if int(item.get('hldg_qty', '0')) > 0:
                            code = item.get('pdno')
                            positions[code] = {
                                'shares': int(item.get('hldg_qty', '0')),
                                'avg_price': float(item.get('pchs_avg_pric', '0')),
                                'current_price': float(item.get('prpr', '0')),
                                'profit_loss': float(item.get('evlu_pfls_amt', '0')),
                                'profit_loss_pct': float(item.get('evlu_pfls_rt', '0')) / 100
                            }
                    return positions
            logger.error(f"보유종목 조회 실패: {response.text}")
            return {}
        except Exception as e:
            logger.error(f"보유종목 조회 오류: {e}")
            return {}
    
    def place_order(self, stock_code: str, order_type: str, quantity: int, price: int = 0) -> bool:
        """실제 모의투자 주문"""
        url = f"{self.base_url}/uapi/domestic-stock/v1/trading/order-cash"
        
        # 매매구분 코드
        if order_type == "BUY":
            tr_id = "VTTC0802U"  # 모의투자 매수
            ord_dvsn = "01" if price > 0 else "01"  # 지정가
        else:
            tr_id = "VTTC0801U"  # 모의투자 매도
            ord_dvsn = "01" if price > 0 else "01"  # 지정가
        
        headers = {
            "Content-Type": "application/json",
            "authorization": f"Bearer {self.access_token}",
            "appkey": self.app_key,
            "appsecret": self.app_secret,
            "tr_id": tr_id
        }
        
        body = {
            "CANO": self.account_number.split('-')[0],
            "ACNT_PRDT_CD": "01",
            "PDNO": stock_code,
            "ORD_DVSN": ord_dvsn,
            "ORD_QTY": str(quantity),
            "ORD_UNPR": str(price) if price > 0 else "0",
            "CTAC_TLNO": "",
            "SLL_TYPE": "01",
            "ALGO_NO": ""
        }
        
        # Create hashkey
        hashkey = self.create_hashkey(body)
        headers["hashkey"] = hashkey
        
        try:
            response = requests.post(url, headers=headers, json=body)
            if response.status_code == 200:
                data = response.json()
                if data.get('rt_cd') == '0':
                    order_no = data.get('output', {}).get('ODNO')
                    logger.info(f"✅ 주문 성공: {order_type} {stock_code} {quantity}주 @ ₩{price:,}")
                    logger.info(f"   주문번호: {order_no}")
                    return True
                else:
                    logger.error(f"❌ 주문 실패: {data.get('msg1', 'Unknown error')}")
                    return False
            else:
                logger.error(f"❌ 주문 요청 실패: {response.status_code} - {response.text}")
                return False
        except Exception as e:
            logger.error(f"❌ 주문 오류: {e}")
            return False
    
    def get_current_price(self, stock_code: str) -> Optional[int]:
        """현재가 조회"""
        url = f"{self.base_url}/uapi/domestic-stock/v1/quotations/inquire-price"
        
        headers = {
            "Content-Type": "application/json",
            "authorization": f"Bearer {self.access_token}",
            "appkey": self.app_key,
            "appsecret": self.app_secret,
            "tr_id": "FHKST01010100"
        }
        
        params = {
            "fid_cond_mrkt_div_code": "J",
            "fid_input_iscd": stock_code
        }
        
        try:
            response = requests.get(url, headers=headers, params=params)
            if response.status_code == 200:
                data = response.json()
                if data.get('rt_cd') == '0':
                    return int(data.get('output', {}).get('stck_prpr', '0'))
            return None
        except Exception as e:
            logger.error(f"현재가 조회 오류: {e}")
            return None
    
    def check_sell_conditions(self, stock_code: str, position: Dict) -> Tuple[bool, str]:
        """매도 조건 확인"""
        current_price = self.get_current_price(stock_code)
        if not current_price:
            return False, ""
        
        entry_price = position['avg_price']
        profit_pct = (current_price - entry_price) / entry_price
        
        # 익절 조건
        if profit_pct >= self.take_profit_pct:
            return True, f"익절 (+{profit_pct:.1%})"
        
        # 손절 조건
        if profit_pct <= -self.stop_loss_pct:
            return True, f"손절 ({profit_pct:.1%})"
        
        # 시간 기반 청산 (14:30 이후)
        kst = timezone(timedelta(hours=9))
        current_time = datetime.now(kst)
        if current_time.hour >= 14 and current_time.minute >= 30:
            return True, "장 마감 청산"
        
        return False, ""
    
    def manage_positions(self):
        """포지션 관리 - 매도 체크"""
        positions = self.get_current_positions()
        
        for stock_code, position in positions.items():
            should_sell, reason = self.check_sell_conditions(stock_code, position)
            
            if should_sell:
                current_price = self.get_current_price(stock_code)
                if current_price:
                    self.place_order(
                        stock_code=stock_code,
                        order_type="SELL",
                        quantity=position['shares'],
                        price=current_price
                    )
                    logger.info(f"📤 매도 주문: {stock_code} - {reason}")
    
    def process_surge_alert(self, alert: Dict):
        """서지 알림 처리 및 매수"""
        stock_code = alert.get('stock_code')
        stock_name = alert.get('stock_name')
        volume_surge = alert.get('volume_surge', 0)
        
        # 이미 보유중인지 확인
        positions = self.get_current_positions()
        if stock_code in positions:
            logger.info(f"이미 보유중: {stock_code}")
            return
        
        # 현재가 조회
        current_price = self.get_current_price(stock_code)
        if not current_price:
            logger.error(f"현재가 조회 실패: {stock_code}")
            return
        
        # 계좌 잔고 확인
        balance = self.get_account_balance()
        available_cash = balance.get('dnca_tot_amt', 0)
        
        # 포지션 크기 계산 (10%)
        position_size = min(available_cash * self.max_position_size, 1000000)  # 최대 100만원
        shares = int(position_size / current_price)
        
        if shares < 1:
            logger.warning(f"주문 수량 부족: {stock_code}")
            return
        
        # 매수 주문
        if self.place_order(stock_code, "BUY", shares, current_price):
            logger.info(f"🎯 매수 주문 완료: {stock_name} {shares}주 @ ₩{current_price:,}")
    
    def update_portfolio_state(self):
        """포트폴리오 상태 업데이트"""
        balance = self.get_account_balance()
        positions = self.get_current_positions()
        
        state = {
            'timestamp': datetime.now().isoformat(),
            'account_number': self.account_number,
            'mode': 'paper',
            'available_cash': balance.get('dnca_tot_amt', 0),
            'positions': positions,
            'total_evaluation': balance.get('total_evaluation', 0),
            'daily_pnl': balance.get('profit_loss', 0),
            'active_positions': len(positions)
        }
        
        with open('ki_portfolio_state.json', 'w') as f:
            json.dump(state, f, indent=2, ensure_ascii=False)
        
        logger.info(f"💼 포트폴리오 업데이트: 보유종목 {len(positions)}개")
    
    def run_trading_loop(self):
        """메인 트레이딩 루프"""
        logger.info("🚀 한국투자 실제 모의투자 시스템 시작")
        
        # 인증
        if not self.authenticate():
            logger.error("인증 실패")
            return
        
        # 초기 상태 확인
        self.update_portfolio_state()
        
        # 서지 알림 파일 모니터링
        today = datetime.now().strftime('%Y%m%d')
        surge_file = f'surge_alerts_{today}.json'
        processed_alerts = set()
        
        while True:
            try:
                # 포지션 관리 (매도 체크)
                self.manage_positions()
                
                # 서지 알림 확인
                if os.path.exists(surge_file):
                    with open(surge_file, 'r') as f:
                        alerts = f.readlines()
                    
                    for line in alerts:
                        if line.strip():
                            alert = json.loads(line)
                            alert_id = f"{alert.get('stock_code')}_{alert.get('timestamp')}"
                            
                            if alert_id not in processed_alerts:
                                self.process_surge_alert(alert)
                                processed_alerts.add(alert_id)
                
                # 포트폴리오 상태 업데이트
                self.update_portfolio_state()
                
                # 30초 대기
                time.sleep(30)
                
            except KeyboardInterrupt:
                logger.info("시스템 종료")
                break
            except Exception as e:
                logger.error(f"오류 발생: {e}")
                time.sleep(10)

if __name__ == "__main__":
    trader = KoreaInvestmentPaperTrading()
    trader.run_trading_loop()