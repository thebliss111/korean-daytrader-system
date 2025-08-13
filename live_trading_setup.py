#!/usr/bin/env python3
"""
KOREA INVESTMENT SECURITIES API SETUP
Live trading system setup and configuration guide
"""

import asyncio
import logging
import os
import json
from datetime import datetime
from typing import Dict, Any, Optional

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class KoreanTradingSetup:
    """Setup guide for Korea Investment Securities API"""
    
    def __init__(self):
        self.setup_progress = {
            "api_registration": False,
            "credentials_obtained": False,
            "api_tested": False,
            "paper_trading_ready": False,
            "live_trading_ready": False
        }
    
    def display_setup_guide(self):
        """Display comprehensive setup guide"""
        logger.info("🇰🇷 KOREA INVESTMENT SECURITIES API SETUP GUIDE")
        logger.info("=" * 60)
        
        logger.info("📋 STEP 1: ACCOUNT REGISTRATION")
        logger.info("  1. Visit Korea Investment Securities (한국투자증권)")
        logger.info("     URL: https://securities.koreainvestment.com")
        logger.info("  2. Create a securities account")
        logger.info("  3. Complete KYC (Know Your Customer) verification")
        logger.info("  4. Fund your account with initial capital")
        
        logger.info("\n📋 STEP 2: API ACCESS APPLICATION")
        logger.info("  1. Login to your KIS account")
        logger.info("  2. Navigate to API Services section")
        logger.info("  3. Apply for OpenAPI access")
        logger.info("  4. Submit required documents:")
        logger.info("     - API usage purpose")
        logger.info("     - Trading strategy description")
        logger.info("     - Risk management plan")
        logger.info("  5. Wait for approval (typically 1-3 business days)")
        
        logger.info("\n📋 STEP 3: CREDENTIALS SETUP")
        logger.info("  1. Once approved, obtain your credentials:")
        logger.info("     - APP_KEY (Application Key)")
        logger.info("     - APP_SECRET (Application Secret)")
        logger.info("     - ACCOUNT_NUMBER")
        logger.info("  2. Create environment file:")
        logger.info("     - Create .env file in project directory")
        logger.info("     - Add your credentials (see template below)")
        logger.info("  3. NEVER commit credentials to version control!")
        
        logger.info("\n📋 STEP 4: DEVELOPMENT ENVIRONMENT")
        logger.info("  1. Install required Python packages:")
        logger.info("     pip install aiohttp websockets pandas numpy")
        logger.info("  2. Set up development workspace")
        logger.info("  3. Configure logging and monitoring")
        
        logger.info("\n📋 STEP 5: TESTING PHASE")
        logger.info("  1. Start with API connection testing")
        logger.info("  2. Test market data retrieval")
        logger.info("  3. Validate account balance queries")
        logger.info("  4. Test paper trading functionality")
        
        logger.info("=" * 60)
    
    def create_env_template(self):
        """Create environment file template"""
        env_template = """# Korea Investment Securities API Configuration
# DO NOT COMMIT THIS FILE TO VERSION CONTROL!

# API Credentials (obtained from KIS after approval)
KIS_APP_KEY=your_app_key_here
KIS_APP_SECRET=your_app_secret_here
KIS_ACCOUNT_NUMBER=your_account_number_here

# Trading Configuration
INITIAL_CAPITAL=10000000
MAX_POSITION_SIZE=0.02
DAILY_LOSS_LIMIT=0.03
POSITION_SCALING_FACTOR=0.25

# Environment Settings
TRADING_MODE=paper  # paper, live
LOG_LEVEL=INFO
"""
        
        with open('.env.template', 'w') as f:
            f.write(env_template)
        
        logger.info("📄 Created .env.template file")
        logger.info("   Copy to .env and fill in your credentials")
    
    def create_requirements_file(self):
        """Create requirements.txt for the project"""
        requirements = """# Korean Day Trading System Requirements
aiohttp>=3.8.0
websockets>=10.0
pandas>=1.5.0
numpy>=1.24.0
python-dotenv>=0.19.0
asyncio-mqtt>=0.10.0
ccxt>=2.0.0

# Development and Testing
pytest>=7.0.0
pytest-asyncio>=0.20.0
black>=22.0.0
flake8>=4.0.0

# Monitoring and Logging
structlog>=22.0.0
prometheus-client>=0.14.0
"""
        
        with open('requirements.txt', 'w') as f:
            f.write(requirements)
        
        logger.info("📄 Created requirements.txt file")
    
    def generate_project_structure(self):
        """Generate recommended project structure"""
        structure = """
korean_daytrader_system/
├── .env.template              # Environment template
├── .env                      # Your credentials (DO NOT COMMIT)
├── .gitignore               # Git ignore file
├── requirements.txt         # Python dependencies
├── README.md               # Project documentation
├── 
├── src/
│   ├── __init__.py
│   ├── api/
│   │   ├── __init__.py
│   │   ├── kis_client.py       # Korea Investment API client
│   │   └── market_data.py      # Market data handlers
│   ├── trading/
│   │   ├── __init__.py
│   │   ├── strategy.py         # Ha Seung-hoon strategy
│   │   ├── signals.py          # Signal generation
│   │   ├── risk_manager.py     # Risk management
│   │   └── position_sizer.py   # Position sizing
│   ├── monitoring/
│   │   ├── __init__.py
│   │   ├── performance.py      # Performance tracking
│   │   ├── alerts.py          # Alert system
│   │   └── dashboard.py       # Monitoring dashboard
│   └── utils/
│       ├── __init__.py
│       ├── config.py          # Configuration management
│       ├── logger.py          # Logging setup
│       └── helpers.py         # Utility functions
├── 
├── tests/
│   ├── __init__.py
│   ├── test_api.py
│   ├── test_strategy.py
│   └── test_risk_manager.py
├── 
├── scripts/
│   ├── setup_environment.py
│   ├── test_api_connection.py
│   └── backtest_strategy.py
├── 
└── docs/
    ├── API_GUIDE.md
    ├── STRATEGY_GUIDE.md
    └── DEPLOYMENT.md
"""
        
        logger.info("📁 RECOMMENDED PROJECT STRUCTURE:")
        logger.info(structure)
    
    def create_gitignore(self):
        """Create .gitignore file"""
        gitignore_content = """# Environment and Credentials
.env
.env.local
*.env

# API Keys and Secrets
*key*
*secret*
*token*

# Trading Data
*.csv
*.json
logs/
data/
backtest_results/

# Python
__pycache__/
*.py[cod]
*$py.class
*.so
.Python
build/
develop-eggs/
dist/
downloads/
eggs/
.eggs/
lib/
lib64/
parts/
sdist/
var/
wheels/
*.egg-info/
.installed.cfg
*.egg

# Virtual Environment
venv/
env/
ENV/

# IDE
.vscode/
.idea/
*.swp
*.swo
*~

# OS
.DS_Store
Thumbs.db

# Jupyter Notebooks
.ipynb_checkpoints

# pytest
.pytest_cache/
.coverage
htmlcov/

# mypy
.mypy_cache/
.dmypy.json
dmypy.json
"""
        
        with open('.gitignore', 'w') as f:
            f.write(gitignore_content)
        
        logger.info("📄 Created .gitignore file")
    
    def create_test_connection_script(self):
        """Create API connection test script"""
        test_script = '''#!/usr/bin/env python3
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
            print("\\n🎉 All tests passed! API connection is working.")
            print("📋 Next steps:")
            print("   1. Test market data retrieval")
            print("   2. Test account balance queries")
            print("   3. Start paper trading")
        else:
            print("\\n❌ API connection failed. Please check:")
            print("   1. Your API credentials are correct")
            print("   2. Your KIS account has API access approved")
            print("   3. Your internet connection is stable")

async def main():
    tester = KISConnectionTest()
    await tester.run_tests()

if __name__ == "__main__":
    asyncio.run(main())
'''
        
        with open('test_api_connection.py', 'w') as f:
            f.write(test_script)
        
        logger.info("📄 Created test_api_connection.py script")
    
    def display_next_steps(self):
        """Display next steps for setup"""
        logger.info("\n🚀 NEXT STEPS:")
        logger.info("=" * 30)
        logger.info("1. Complete KIS account registration and API approval")
        logger.info("2. Copy .env.template to .env and add your credentials")
        logger.info("3. Install dependencies: pip install -r requirements.txt")
        logger.info("4. Test API connection: python test_api_connection.py")
        logger.info("5. Start paper trading to validate strategy")
        logger.info("6. Monitor performance for 1-2 weeks")
        logger.info("7. Gradually transition to live trading")
        
        logger.info("\n⚠️  IMPORTANT SECURITY NOTES:")
        logger.info("• Never commit .env file to version control")
        logger.info("• Use secure storage for API credentials")
        logger.info("• Enable 2FA on your KIS account")
        logger.info("• Start with small position sizes")
        logger.info("• Monitor all trades closely")
        
        logger.info("\n📞 SUPPORT:")
        logger.info("• KIS API Documentation: openapi.koreainvestment.com")
        logger.info("• KIS Customer Support: 1588-0990")
        logger.info("• API Technical Support: Available through KIS portal")

def main():
    """Main setup function"""
    setup = KoreanTradingSetup()
    
    # Display comprehensive setup guide
    setup.display_setup_guide()
    
    # Create necessary files
    setup.create_env_template()
    setup.create_requirements_file()
    setup.create_gitignore()
    setup.create_test_connection_script()
    
    # Show project structure
    setup.generate_project_structure()
    
    # Display next steps
    setup.display_next_steps()
    
    logger.info("\n✅ Setup files created successfully!")
    logger.info("📁 Check your project directory for new files")

if __name__ == "__main__":
    main()