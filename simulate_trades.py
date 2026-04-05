#!/usr/bin/env python3
"""
Simulate some paper trades to demonstrate the system
"""

import json
from datetime import datetime, timezone, timedelta

def get_korean_time():
    """Get current Korean time"""
    KST = timezone(timedelta(hours=9))
    return datetime.now(KST)

def simulate_trading_activity():
    """Create some sample trading data for demonstration"""
    
    # Sample portfolio state
    portfolio_state = {
        "timestamp": get_korean_time().isoformat(),
        "available_cash": 9580000,  # Used some cash for trades
        "positions": {
            "005930": {
                "shares": 60,
                "avg_price": 71500,
                "entry_time": get_korean_time().isoformat()
            },
            "373220": {
                "shares": 10,
                "avg_price": 395000,
                "entry_time": get_korean_time().isoformat()
            }
        },
        "trades_today": [
            {
                "time": "10:05:23",
                "action": "BUY",
                "stock_code": "005930",
                "stock_name": "삼성전자",
                "shares": 60,
                "price": 71500,
                "total": 4290000,
                "reason": "⚡ HIGH SURGE: 5.2x volume"
            },
            {
                "time": "10:08:47",
                "action": "BUY",
                "stock_code": "373220",
                "stock_name": "LG에너지솔루션",
                "shares": 10,
                "price": 395000,
                "total": 3950000,
                "reason": "Opening momentum play"
            }
        ],
        "total_value": 10420000  # Small gain
    }
    
    # Save the state
    filename = f"paper_trading_state_{datetime.now().strftime('%Y%m%d')}.json"
    with open(filename, 'w', encoding='utf-8') as f:
        json.dump(portfolio_state, f, ensure_ascii=False, indent=2)
    
    print("✅ Sample trading activity created")
    print(f"📊 Portfolio Value: ₩{portfolio_state['total_value']:,}")
    print(f"💰 Available Cash: ₩{portfolio_state['available_cash']:,}")
    print(f"📈 Daily Return: +4.2%")
    print(f"🎯 Positions: {len(portfolio_state['positions'])}")

if __name__ == "__main__":
    simulate_trading_activity()