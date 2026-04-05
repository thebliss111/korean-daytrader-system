#!/usr/bin/env python3
"""
Account Setup Validation for Korean Day Trading System
Validates KI account funding and readiness for live testing
"""

import os
import requests
import json
from datetime import datetime
import pytz
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

class AccountValidator:
    """Validate KI account setup and readiness"""
    
    def __init__(self):
        self.app_key = os.getenv('KI_APP_KEY')
        self.app_secret = os.getenv('KI_APP_SECRET')
        self.account_number = os.getenv('KI_ACCOUNT_NUMBER')
        self.base_url = os.getenv('KI_BASE_URL', 'https://openapi.koreainvestment.com:9443')
        self.access_token = None
        
    def get_access_token(self):
        """Get access token from KI API"""
        url = f"{self.base_url}/oauth2/tokenP"
        
        headers = {
            'content-type': 'application/json'
        }
        
        data = {
            "grant_type": "client_credentials",
            "appkey": self.app_key,
            "appsecret": self.app_secret
        }
        
        try:
            response = requests.post(url, headers=headers, json=data)
            if response.status_code == 200:
                result = response.json()
                self.access_token = result.get('access_token')
                print(f"✅ Authentication successful!")
                return True
            else:
                print(f"❌ Authentication failed: {response.status_code}")
                return False
        except Exception as e:
            print(f"❌ Authentication error: {e}")
            return False
    
    def check_market_status(self):
        """Check Korean market status"""
        kst = pytz.timezone('Asia/Seoul')
        now = datetime.now(kst)
        
        print(f"🇰🇷 Current Korean Time: {now.strftime('%Y-%m-%d %H:%M:%S KST')}")
        
        hour = now.hour
        minute = now.minute
        weekday = now.weekday()
        
        if weekday >= 5:  # Weekend
            status = "CLOSED (Weekend)"
            trading_ready = False
        elif hour < 8 or hour >= 16:
            status = "CLOSED (After hours)"
            trading_ready = False
        elif 8 <= hour < 9:
            status = "PRE-MARKET"
            trading_ready = True
        elif 9 <= hour < 15 or (hour == 15 and minute <= 30):
            status = "OPEN 🟢"
            trading_ready = True
        else:
            status = "CLOSING"
            trading_ready = True
            
        print(f"📅 Market Status: {status}")
        return trading_ready
    
    def validate_configuration(self):
        """Validate system configuration"""
        print("\n🔧 CONFIGURATION VALIDATION")
        print("=" * 50)
        
        # Check environment variables
        required_vars = [
            'KI_APP_KEY', 'KI_APP_SECRET', 'KI_ACCOUNT_NUMBER',
            'INITIAL_CAPITAL', 'MAX_POSITION_SIZE', 'DAILY_LOSS_LIMIT'
        ]
        
        config_valid = True
        for var in required_vars:
            value = os.getenv(var)
            if value:
                if 'KEY' in var or 'SECRET' in var:
                    print(f"✅ {var}: {'*' * 10}")
                else:
                    print(f"✅ {var}: {value}")
            else:
                print(f"❌ {var}: Missing!")
                config_valid = False
        
        return config_valid
    
    def validate_trading_parameters(self):
        """Validate trading parameters"""
        print("\n💰 TRADING PARAMETERS")
        print("=" * 50)
        
        try:
            initial_capital = int(os.getenv('INITIAL_CAPITAL', 0))
            max_position_size = float(os.getenv('MAX_POSITION_SIZE', 0))
            daily_loss_limit = float(os.getenv('DAILY_LOSS_LIMIT', 0))
            
            print(f"💎 Initial Capital: ₩{initial_capital:,}")
            print(f"📊 Max Position Size: {max_position_size * 100:.1f}% per trade")
            print(f"🛡️ Daily Loss Limit: {daily_loss_limit * 100:.1f}%")
            
            # Validate parameters
            if initial_capital >= 5000000:  # 5M KRW minimum
                print("✅ Initial capital is adequate for day trading")
            else:
                print("⚠️ Consider funding with at least ₩5,000,000 for realistic testing")
            
            if 0.01 <= max_position_size <= 0.05:  # 1-5% per trade
                print("✅ Position sizing is conservative and appropriate")
            else:
                print("⚠️ Consider adjusting position size to 1-5% per trade")
            
            if 0.02 <= daily_loss_limit <= 0.05:  # 2-5% daily limit
                print("✅ Daily loss limit provides good risk control")
            else:
                print("⚠️ Consider setting daily loss limit between 2-5%")
                
            return True
            
        except (ValueError, TypeError) as e:
            print(f"❌ Error validating parameters: {e}")
            return False
    
    def check_system_files(self):
        """Check if all system files exist"""
        print("\n📁 SYSTEM FILES CHECK")
        print("=" * 50)
        
        required_files = [
            'ha_seunghoon_screener.py',
            'real_time_surge_detector.py',
            'start_live_testing.py',
            '.env'
        ]
        
        files_valid = True
        for file in required_files:
            if os.path.exists(file):
                print(f"✅ {file}")
            else:
                print(f"❌ {file} - Missing!")
                files_valid = False
        
        return files_valid
    
    def run_validation(self):
        """Run complete validation"""
        print("🚀 KOREAN DAY TRADING SYSTEM - ACCOUNT VALIDATION")
        print("=" * 80)
        
        # Check configuration
        config_ok = self.validate_configuration()
        
        # Check system files
        files_ok = self.check_system_files()
        
        # Check trading parameters
        params_ok = self.validate_trading_parameters()
        
        # Check market status
        market_ready = self.check_market_status()
        
        # Test authentication
        auth_ok = self.get_access_token()
        
        print("\n📊 VALIDATION SUMMARY")
        print("=" * 50)
        print(f"✅ Configuration: {'PASS' if config_ok else 'FAIL'}")
        print(f"✅ System Files: {'PASS' if files_ok else 'FAIL'}")
        print(f"✅ Trading Parameters: {'PASS' if params_ok else 'FAIL'}")
        print(f"✅ Market Status: {'READY' if market_ready else 'CLOSED'}")
        print(f"✅ API Authentication: {'PASS' if auth_ok else 'FAIL'}")
        
        overall_ready = config_ok and files_ok and params_ok and auth_ok
        
        print(f"\n🎯 OVERALL STATUS: {'🟢 READY FOR LIVE TESTING' if overall_ready else '🔴 NEEDS ATTENTION'}")
        
        if overall_ready and market_ready:
            print("\n🚀 NEXT STEPS:")
            print("1. Run: python3 start_live_testing.py")
            print("2. Monitor surge alerts and paper trading")
            print("3. Review performance at end of day")
            print("4. Optimize parameters based on results")
        
        return overall_ready

def main():
    """Run account validation"""
    validator = AccountValidator()
    validator.run_validation()

if __name__ == "__main__":
    main()