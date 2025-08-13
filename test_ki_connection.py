#!/usr/bin/env python3
"""
Korea Investment API Connection Test
Based on: https://github.com/koreainvestment/open-trading-api
"""

import os
import json
import requests
from datetime import datetime
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

class KIConnectionTest:
    def __init__(self):
        self.app_key = os.getenv('KI_APP_KEY')
        self.app_secret = os.getenv('KI_APP_SECRET')
        self.account_number = os.getenv('KI_ACCOUNT_NUMBER')
        self.base_url = os.getenv('KI_BASE_URL', 'https://openapi.koreainvestment.com:9443')
        self.access_token = None
        
        print("🔧 Korea Investment API Connection Test")
        print("=" * 50)
        print(f"App Key: {self.app_key[:10]}...")
        print(f"Account: {self.account_number}")
        print(f"Base URL: {self.base_url}")
        print("=" * 50)
    
    def test_authentication(self):
        """Test OAuth2 authentication"""
        print("\n1️⃣ Testing Authentication...")
        
        url = f"{self.base_url}/oauth2/tokenP"
        headers = {"content-type": "application/json"}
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
                token_type = data.get('token_type')
                expires_in = data.get('expires_in')
                
                print(f"✅ Authentication successful!")
                print(f"   Token Type: {token_type}")
                print(f"   Token: {self.access_token[:30]}...")
                print(f"   Expires in: {expires_in} seconds")
                return True
            else:
                print(f"❌ Authentication failed: {response.status_code}")
                print(f"   Response: {response.text}")
                return False
                
        except Exception as e:
            print(f"❌ Connection error: {e}")
            return False
    
    def test_account_balance(self):
        """Test account balance inquiry"""
        print("\n2️⃣ Testing Account Balance...")
        
        if not self.access_token:
            print("❌ No access token - run authentication first")
            return False
        
        url = f"{self.base_url}/uapi/domestic-stock/v1/trading/inquire-balance"
        
        headers = {
            "Content-Type": "application/json; charset=utf-8",
            "authorization": f"Bearer {self.access_token}",
            "appkey": self.app_key,
            "appsecret": self.app_secret,
            "tr_id": "VTTC8434R",  # Paper trading balance inquiry (virtual account)
            "custtype": "P"
        }
        
        params = {
            "CANO": self.account_number,
            "ACNT_PRDT_CD": "01",
            "AFHR_FLPR_YN": "N",
            "OFL_YN": "",
            "INQR_DVSN": "02",
            "UNPR_DVSN": "01",
            "FUND_STTL_ICLD_YN": "N",
            "FNCG_AMT_AUTO_RDPT_YN": "N",
            "PRCS_DVSN": "00",
            "CTX_AREA_FK100": "",
            "CTX_AREA_NK100": ""
        }
        
        try:
            response = requests.get(url, headers=headers, params=params)
            
            if response.status_code == 200:
                data = response.json()
                rt_cd = data.get('rt_cd')
                
                if rt_cd == '0':
                    output2 = data.get('output2', [{}])[0]
                    
                    print("✅ Account balance retrieved successfully!")
                    print(f"   Total Assets: {int(output2.get('tot_evlu_amt', 0)):,} KRW")
                    print(f"   Available Cash: {int(output2.get('dnca_tot_amt', 0)):,} KRW")
                    print(f"   Stock Value: {int(output2.get('scts_evlu_amt', 0)):,} KRW")
                    print(f"   P&L: {int(output2.get('evlu_pfls_smtl_amt', 0)):,} KRW")
                    return True
                else:
                    print(f"❌ API Error: {data.get('msg1', 'Unknown error')}")
                    return False
            else:
                print(f"❌ Request failed: {response.status_code}")
                print(f"   Response: {response.text}")
                return False
                
        except Exception as e:
            print(f"❌ Error: {e}")
            return False
    
    def test_market_price(self):
        """Test current market price inquiry"""
        print("\n3️⃣ Testing Market Price (Samsung Electronics)...")
        
        if not self.access_token:
            print("❌ No access token - run authentication first")
            return False
        
        url = f"{self.base_url}/uapi/domestic-stock/v1/quotations/inquire-price"
        
        headers = {
            "Content-Type": "application/json; charset=utf-8",
            "authorization": f"Bearer {self.access_token}",
            "appkey": self.app_key,
            "appsecret": self.app_secret,
            "tr_id": "FHKST01010100"
        }
        
        params = {
            "fid_cond_mrkt_div_code": "J",  # KOSPI
            "fid_input_iscd": "005930"      # Samsung Electronics
        }
        
        try:
            response = requests.get(url, headers=headers, params=params)
            
            if response.status_code == 200:
                data = response.json()
                output = data.get('output', {})
                
                print("✅ Market price retrieved successfully!")
                print(f"   Stock: Samsung Electronics (005930)")
                print(f"   Current Price: {int(output.get('stck_prpr', 0)):,} KRW")
                print(f"   Change: {float(output.get('prdy_ctrt', 0)):.2f}%")
                print(f"   Volume: {int(output.get('acml_vol', 0)):,}")
                print(f"   High: {int(output.get('stck_hgpr', 0)):,} KRW")
                print(f"   Low: {int(output.get('stck_lwpr', 0)):,} KRW")
                return True
            else:
                print(f"❌ Request failed: {response.status_code}")
                print(f"   Response: {response.text}")
                return False
                
        except Exception as e:
            print(f"❌ Error: {e}")
            return False
    
    def test_trading_hours(self):
        """Check if market is open"""
        print("\n4️⃣ Checking Trading Hours...")
        
        now = datetime.now()
        hour = now.hour
        minute = now.minute
        weekday = now.weekday()
        
        # Korean market hours: 9:00 - 15:30 KST, Monday-Friday
        is_trading_day = weekday < 5
        is_pre_market = hour == 8 and minute >= 30
        is_regular_hours = (hour == 9 and minute >= 0) or (10 <= hour < 15) or (hour == 15 and minute <= 30)
        is_market_open = is_trading_day and (is_pre_market or is_regular_hours)
        
        print(f"   Current Time: {now.strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"   Trading Day: {'Yes' if is_trading_day else 'No (Weekend)'}")
        print(f"   Market Status: {'OPEN' if is_market_open else 'CLOSED'}")
        
        if is_pre_market:
            print("   Phase: Pre-market (8:30-9:00)")
        elif is_regular_hours:
            print("   Phase: Regular trading (9:00-15:30)")
        else:
            print("   Phase: After hours")
        
        return True
    
    def run_all_tests(self):
        """Run all connection tests"""
        print("\n🧪 Running Korea Investment API Tests")
        print("=" * 70)
        
        # Test 1: Authentication
        auth_success = self.test_authentication()
        
        if auth_success:
            # Test 2: Account Balance
            balance_success = self.test_account_balance()
            
            # Test 3: Market Price
            price_success = self.test_market_price()
            
            # Test 4: Trading Hours
            hours_success = self.test_trading_hours()
            
            # Summary
            print("\n" + "=" * 70)
            print("📊 TEST SUMMARY")
            print("=" * 70)
            print(f"✅ Authentication: {'PASS' if auth_success else 'FAIL'}")
            print(f"✅ Account Balance: {'PASS' if balance_success else 'FAIL'}")
            print(f"✅ Market Price: {'PASS' if price_success else 'FAIL'}")
            print(f"✅ Trading Hours: {'PASS' if hours_success else 'FAIL'}")
            
            if all([auth_success, balance_success, price_success]):
                print("\n🎉 ALL TESTS PASSED! Ready for paper trading.")
                print("\n📋 Next Steps:")
                print("1. Run paper trading system: python paper_trading_system.py")
                print("2. Monitor performance: python performance_monitor.py")
                print("3. Start with paper trading for 2-4 weeks")
                print("4. Analyze results before going live")
            else:
                print("\n⚠️  Some tests failed. Please check the errors above.")
        else:
            print("\n❌ Authentication failed. Please check your credentials.")
            print("   - Verify APP_KEY and APP_SECRET are correct")
            print("   - Check if API access is approved for your account")
            print("   - Ensure you're using the correct account number")

def main():
    tester = KIConnectionTest()
    tester.run_all_tests()

if __name__ == "__main__":
    main()