#!/usr/bin/env python3
"""
한국투자 모의투자 계좌 상태 확인
Check Korea Investment Paper Trading Account Status
"""

import os
import requests
from datetime import datetime
from dotenv import load_dotenv
import json

# Load environment variables
load_dotenv()

def authenticate():
    """한국투자 API 인증"""
    url = "https://openapi.koreainvestment.com:9443/oauth2/tokenP"
    headers = {"Content-Type": "application/json"}
    body = {
        "grant_type": "client_credentials",
        "appkey": os.getenv('KI_APP_KEY'),
        "appsecret": os.getenv('KI_APP_SECRET')
    }
    
    response = requests.post(url, headers=headers, json=body)
    if response.status_code == 200:
        data = response.json()
        return data.get('access_token')
    else:
        print(f"인증 실패: {response.text}")
        return None

def get_account_balance(access_token):
    """계좌 잔고 조회"""
    url = "https://openapi.koreainvestment.com:9443/uapi/domestic-stock/v1/trading/inquire-psbl-order"
    
    headers = {
        "Content-Type": "application/json",
        "authorization": f"Bearer {access_token}",
        "appkey": os.getenv('KI_APP_KEY'),
        "appsecret": os.getenv('KI_APP_SECRET'),
        "tr_id": "VTTC8908R"  # 모의투자 주문가능금액 조회
    }
    
    params = {
        "CANO": os.getenv('KI_ACCOUNT_NO', '')[:8],
        "ACNT_PRDT_CD": os.getenv('KI_ACCOUNT_NO', '')[-2:] or "01",
        "PDNO": "005930",
        "ORD_UNPR": "0",
        "ORD_DVSN": "01",
        "CMA_EVLU_AMT_ICLD_YN": "N"  # 디버깅에서 확인된 누락 파라미터
    }
    
    response = requests.get(url, headers=headers, params=params)
    if response.status_code == 200:
        data = response.json()
        if data.get('rt_cd') == '0':
            output = data.get('output', {})
            return {
                'available_cash': int(output.get('ord_psbl_cash', 0)),
                'total_amount': int(output.get('nrcvb_buy_amt', 0))
            }
    return None

def get_positions(access_token):
    """보유 종목 조회"""
    url = "https://openapi.koreainvestment.com:9443/uapi/domestic-stock/v1/trading/inquire-balance"
    
    headers = {
        "Content-Type": "application/json",
        "authorization": f"Bearer {access_token}",
        "appkey": os.getenv('KI_APP_KEY'),
        "appsecret": os.getenv('KI_APP_SECRET'),
        "tr_id": "VTTC8434R"  # 모의투자 잔고조회
    }
    
    params = {
        "CANO": os.getenv('KI_ACCOUNT_NO', '')[:8],
        "ACNT_PRDT_CD": os.getenv('KI_ACCOUNT_NO', '')[-2:] or "01",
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
    
    response = requests.get(url, headers=headers, params=params)
    if response.status_code == 200:
        data = response.json()
        if data.get('rt_cd') == '0':
            positions = []
            for item in data.get('output1', []):
                if int(item.get('hldg_qty', '0')) > 0:
                    positions.append({
                        'code': item.get('pdno'),
                        'name': item.get('prdt_name'),
                        'shares': int(item.get('hldg_qty', '0')),
                        'avg_price': float(item.get('pchs_avg_pric', '0')),
                        'current_price': float(item.get('prpr', '0')),
                        'value': float(item.get('evlu_amt', '0')),
                        'profit_loss': float(item.get('evlu_pfls_amt', '0')),
                        'profit_loss_pct': float(item.get('evlu_pfls_rt', '0'))
                    })
            return positions
    return []

def main():
    print("=" * 70)
    print("🏦 한국투자 모의투자 계좌 상태 확인")
    print("=" * 70)
    print(f"⏰ 조회시간: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    acct = os.getenv('KI_ACCOUNT_NO', '********-**')
    print(f"📊 계좌번호: {acct} (모의투자)")
    print("=" * 70)
    
    # 인증
    print("\n🔑 API 인증중...")
    access_token = authenticate()
    if not access_token:
        print("❌ 인증 실패!")
        return
    print("✅ 인증 성공")
    
    # 계좌 잔고 조회
    print("\n💰 계좌 잔고 조회중...")
    balance = get_account_balance(access_token)
    if balance:
        print(f"   주문가능현금: ₩{balance['available_cash']:,}")
        print(f"   총 매입금액: ₩{balance['total_amount']:,}")
    else:
        print("❌ 잔고 조회 실패")
    
    # 보유 종목 조회
    print("\n📊 보유 종목 조회중...")
    positions = get_positions(access_token)
    
    if positions:
        print(f"\n보유종목 {len(positions)}개:")
        print("-" * 70)
        total_value = 0
        total_profit = 0
        
        for pos in positions:
            print(f"\n종목: {pos['name']} ({pos['code']})")
            print(f"   보유수량: {pos['shares']}주")
            print(f"   매입단가: ₩{pos['avg_price']:,.0f}")
            print(f"   현재가: ₩{pos['current_price']:,.0f}")
            print(f"   평가금액: ₩{pos['value']:,.0f}")
            print(f"   손익: ₩{pos['profit_loss']:,.0f} ({pos['profit_loss_pct']:.2f}%)")
            
            total_value += pos['value']
            total_profit += pos['profit_loss']
        
        print("-" * 70)
        print(f"총 평가금액: ₩{total_value:,.0f}")
        print(f"총 손익: ₩{total_profit:,.0f}")
    else:
        print("보유 종목이 없습니다.")
    
    # 상태 저장
    state = {
        'timestamp': datetime.now().isoformat(),
        'account_number': os.getenv('KI_ACCOUNT_NO', ''),
        'mode': 'paper',
        'available_cash': balance['available_cash'] if balance else 0,
        'positions': {pos['code']: {
            'shares': pos['shares'],
            'avg_price': pos['avg_price'],
            'current_price': pos['current_price'],
            'profit_loss': pos['profit_loss'],
            'profit_loss_pct': pos['profit_loss_pct']
        } for pos in positions},
        'total_evaluation': 10000000,  # 초기 자본금
        'daily_pnl': total_profit if positions else 0,
        'active_positions': len(positions)
    }
    
    with open('ki_portfolio_state.json', 'w') as f:
        json.dump(state, f, indent=2, ensure_ascii=False)
    
    print("\n✅ 상태가 ki_portfolio_state.json에 저장되었습니다.")
    print("=" * 70)

if __name__ == "__main__":
    main()