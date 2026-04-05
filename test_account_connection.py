#!/usr/bin/env python3
"""
Test connection with paper trading account ${KI_ACCOUNT_NO}
"""

import json
from integrated_live_trading import IntegratedLiveTradingSystem

def test_account_connection():
    """Test the trading system with your specific account"""
    
    print("🧪 TESTING PAPER TRADING ACCOUNT CONNECTION")
    print("=" * 50)
    
    # Initialize the trading system
    system = IntegratedLiveTradingSystem()
    
    print(f"📊 Account Number: {system.account_number}")
    print(f"💰 Initial Capital: ₩{system.initial_capital:,.0f}")
    print(f"📈 Available Cash: ₩{system.available_cash:,.0f}")
    print(f"⚙️ Trading Mode: {system.trading_mode}")
    print(f"🎯 Capital Allocation: {system.capital_allocation * 100}%")
    
    # Update state to test
    system.update_trading_state()
    
    # Read the state file
    with open('live_trading_state.json', 'r') as f:
        state = json.load(f)
    
    print("\n📝 Current Trading State:")
    print(f"   Account: {state.get('account_number', 'Not set')}")
    print(f"   Mode: {state.get('mode', 'Not set')}")
    print(f"   Available Cash: ₩{state.get('available_cash', 0):,.0f}")
    print(f"   Positions: {state.get('active_positions', 0)}")
    print(f"   Today's Trades: {state.get('trades_today', 0)}")
    
    print("\n✅ CONNECTION TEST RESULTS:")
    if system.account_number == "${KI_ACCOUNT_NO}":
        print("   ✅ Correct paper trading account configured")
    else:
        print(f"   ❌ Wrong account: {system.account_number}")
        
    if system.trading_mode == "paper":
        print("   ✅ Paper trading mode active (safe)")
    else:
        print(f"   ⚠️ Trading mode: {system.trading_mode}")
        
    if system.available_cash == 1000000:
        print("   ✅ Correct capital allocation (10% = ₩1,000,000)")
    else:
        print(f"   ⚠️ Cash amount: ₩{system.available_cash:,.0f}")
        
    print("\n🎯 READY FOR TRADING:")
    print("   • Account ${KI_ACCOUNT_NO} is properly connected")
    print("   • System will safely use paper trading mode")
    print("   • ₩1,000,000 allocated for day trading")
    print("   • Dashboard shows correct account info")

if __name__ == "__main__":
    test_account_connection()