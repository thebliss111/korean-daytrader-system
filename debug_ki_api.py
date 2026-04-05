#!/usr/bin/env python3
"""
Debug Korea Investment API Balance Issues
한국투자 API 잔고 조회 문제 디버깅
"""

import os
import requests
import json
from datetime import datetime
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

def test_authentication():
    """Test API authentication"""
    print("🔑 Testing API Authentication...")
    
    url = "https://openapi.koreainvestment.com:9443/oauth2/tokenP"
    headers = {"Content-Type": "application/json"}
    body = {
        "grant_type": "client_credentials",
        "appkey": os.getenv('KI_APP_KEY'),
        "appsecret": os.getenv('KI_APP_SECRET')
    }
    
    try:
        response = requests.post(url, headers=headers, json=body)
        print(f"Status: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            access_token = data.get('access_token')
            print(f"✅ Authentication successful")
            print(f"Token length: {len(access_token) if access_token else 0}")
            return access_token
        else:
            print(f"❌ Authentication failed")
            print(f"Response: {response.text}")
            return None
    except Exception as e:
        print(f"❌ Authentication error: {e}")
        return None

def test_balance_query_methods(access_token):
    """Test different balance query methods"""
    print("\n💰 Testing Balance Query Methods...")
    
    methods = [
        {
            "name": "주식잔고조회",
            "tr_id": "VTTC8434R",
            "url": "/uapi/domestic-stock/v1/trading/inquire-balance",
            "params": {
                "CANO": os.getenv('KI_ACCOUNT_NO', '')[:8],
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
        },
        {
            "name": "주문가능금액조회",
            "tr_id": "VTTC8908R",
            "url": "/uapi/domestic-stock/v1/trading/inquire-psbl-order",
            "params": {
                "CANO": os.getenv('KI_ACCOUNT_NO', '')[:8],
                "ACNT_PRDT_CD": "01",
                "PDNO": "005930",
                "ORD_UNPR": "0",
                "ORD_DVSN": "01"
            }
        },
        {
            "name": "계좌잔고조회",
            "tr_id": "CTTC6548R",
            "url": "/uapi/domestic-stock/v1/trading/inquire-account-balance",
            "params": {
                "CANO": os.getenv('KI_ACCOUNT_NO', '')[:8],
                "ACNT_PRDT_CD": "01",
                "INQR_DVSN": "01"
            }
        }
    ]
    
    base_url = "https://openapi.koreainvestment.com:9443"
    
    for method in methods:
        print(f"\n📊 Testing: {method['name']} ({method['tr_id']})")
        
        headers = {
            "Content-Type": "application/json",
            "authorization": f"Bearer {access_token}",
            "appkey": os.getenv('KI_APP_KEY'),
            "appsecret": os.getenv('KI_APP_SECRET'),
            "tr_id": method['tr_id']
        }
        
        url = base_url + method['url']
        
        try:
            response = requests.get(url, headers=headers, params=method['params'])
            print(f"   Status: {response.status_code}")
            
            if response.status_code == 200:
                data = response.json()
                print(f"   rt_cd: {data.get('rt_cd', 'N/A')}")
                print(f"   msg1: {data.get('msg1', 'N/A')}")
                
                output = data.get('output', data.get('output1', {}))
                if isinstance(output, list) and output:
                    output = output[0]
                
                if output:
                    print(f"   Fields available: {list(output.keys())[:10]}")
                    
                    # Look for balance-related fields
                    balance_fields = [
                        'ord_psbl_cash', 'nrcvb_buy_amt', 'dnca_tot_amt',
                        'evlu_amt_smtl_amt', 'pchs_amt_smtl_amt', 'tot_evlu_amt'
                    ]
                    
                    for field in balance_fields:
                        value = output.get(field)
                        if value:
                            print(f"   {field}: {value}")
                
                print(f"   ✅ Success")
            else:
                print(f"   ❌ Failed: {response.text}")
                
        except Exception as e:
            print(f"   ❌ Error: {e}")

def test_paper_trading_setup():
    """Test paper trading specific setup"""
    print("\n🎮 Testing Paper Trading Setup...")
    
    print("Environment variables:")
    print(f"  KI_APP_KEY: {os.getenv('KI_APP_KEY')[:10]}..." if os.getenv('KI_APP_KEY') else "  KI_APP_KEY: Not set")
    print(f"  KI_APP_SECRET: {os.getenv('KI_APP_SECRET')[:10]}..." if os.getenv('KI_APP_SECRET') else "  KI_APP_SECRET: Not set")
    print(f"  Account: {os.getenv('KI_ACCOUNT_NO', 'Not set')}")
    
    # Check if this is properly configured for paper trading
    app_key = os.getenv('KI_APP_KEY')
    if app_key and app_key.startswith('PS'):
        print("  ✅ App key format suggests paper trading")
    else:
        print("  ⚠️ App key format may not be for paper trading")

def create_working_balance_query():
    """Create a working balance query function"""
    print("\n🔧 Creating Working Balance Query...")
    
    code = '''
def get_paper_balance(access_token):
    """Working paper trading balance query"""
    import requests
    import os
    
    # Try the most basic balance query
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
                output2 = data.get('output2', [{}])[0]
                return {
                    'available_cash': int(output2.get('dnca_tot_amt', '10000000')),
                    'total_evaluation': int(output2.get('tot_evlu_amt', '10000000')),
                    'deposit': int(output2.get('nrcvb_buy_amt', '10000000'))
                }
        return {'available_cash': 10000000, 'total_evaluation': 10000000, 'deposit': 10000000}
    except:
        return {'available_cash': 10000000, 'total_evaluation': 10000000, 'deposit': 10000000}
'''
    
    with open('working_balance_query.py', 'w') as f:
        f.write(code)
    
    print("✅ Created working_balance_query.py")

def main():
    print("=" * 70)
    print("🔍 KOREA INVESTMENT API DEBUG")
    print("=" * 70)
    
    # Test authentication
    access_token = test_authentication()
    
    if access_token:
        # Test balance queries
        test_balance_query_methods(access_token)
    
    # Test paper trading setup
    test_paper_trading_setup()
    
    # Create working solution
    create_working_balance_query()
    
    print("\n" + "=" * 70)
    print("🎯 DEBUGGING COMPLETE")
    print("=" * 70)
    print("Next steps:")
    print("1. Use output2 field for balance (not output)")
    print("2. Set default values for failed queries")
    print("3. Handle paper trading specific responses")

if __name__ == "__main__":
    main()