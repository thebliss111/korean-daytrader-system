#!/usr/bin/env python3
"""
Test Korea Investment Securities API connection
"""

import asyncio
import os
from dotenv import load_dotenv
import aiohttp
import json

load_dotenv()

class KISConnectionTest:
    def __init__(self):
        self.app_key = os.getenv('KIS_APP_KEY', '')
        self.app_secret = os.getenv('KIS_APP_SECRET', '')
        self.base_url = "https://openapi.koreainvestment.com:9443"
        
    async def test_authentication(self):
        """Test API authentication"""
        print("🔐 Testing Korea Investment API authentication...")
        
        if not self.app_key or not self.app_secret:
            print("❌ API credentials not found in .env file")
            print("   Please check your .env file contains:")
            print("   KIS_APP_KEY=your_app_key")
            print("   KIS_APP_SECRET=your_app_secret")
            return False
        
        try:
            auth_data = {
                "grant_type": "client_credentials",
                "appkey": self.app_key,
                "appsecret": self.app_secret
            }
            
            async with aiohttp.ClientSession() as session:
                async with session.post(
                    f"{self.base_url}/oauth2/tokenP",
                    json=auth_data,
                    headers={"Content-Type": "application/json"}
                ) as response:
                    
                    if response.status == 200:
                        result = await response.json()
                        access_token = result.get("access_token")
                        print(f"✅ Authentication successful!")
                        print(f"   Token: {access_token[:20]}...")
                        return True
                    else:
                        error_text = await response.text()
                        print(f"❌ Authentication failed: {response.status}")
                        print(f"   Error: {error_text}")
                        return False
                        
        except Exception as e:
            print(f"❌ Connection error: {e}")
            return False
    
    async def run_tests(self):
        """Run all connection tests"""
        print("🧪 Korea Investment API Connection Tests")
        print("=" * 50)
        
        # Test authentication
        auth_success = await self.test_authentication()
        
        if auth_success:
            print("\n🎉 All tests passed! API connection is working.")
            print("📋 Next steps:")
            print("   1. Test market data retrieval")
            print("   2. Test account balance queries")
            print("   3. Start paper trading")
        else:
            print("\n❌ API connection failed. Please check:")
            print("   1. Your API credentials are correct")
            print("   2. Your KIS account has API access approved")
            print("   3. Your internet connection is stable")

async def main():
    tester = KISConnectionTest()
    await tester.run_tests()

if __name__ == "__main__":
    asyncio.run(main())
