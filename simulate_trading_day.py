#!/usr/bin/env python3
"""
Simulate a trading day with sample surge alerts and trades
For testing the system when market is closed
"""

import json
import time
from datetime import datetime, timedelta
import random

def generate_surge_alert():
    """Generate a sample surge alert"""
    stocks = {
        "112040": "위메이드",
        "214450": "파마리서치", 
        "247540": "에코프로비엠",
        "122870": "와이지엔터테인먼트",
        "376300": "디어유",
        "036570": "엔씨소프트",
        "328130": "루닛"
    }
    
    stock_code = random.choice(list(stocks.keys()))
    stock_name = stocks[stock_code]
    
    alert = {
        "timestamp": datetime.now().isoformat(),
        "stock_code": stock_code,
        "stock_name": stock_name,
        "volume_surge": round(random.uniform(3.0, 8.0), 1),
        "price_change_pct": round(random.uniform(-2.0, 5.0), 2),
        "current_price": random.randint(40000, 200000),
        "session": "SIMULATED"
    }
    
    return alert

def simulate_trading():
    """Simulate trading activity"""
    print("🎮 SIMULATING TRADING DAY")
    print("=" * 50)
    print("This will generate sample surge alerts for testing")
    print("=" * 50)
    
    # Create surge alerts file for today
    today = datetime.now().strftime('%Y%m%d')
    alerts_file = f'surge_alerts_{today}.json'
    
    print(f"\n📝 Creating surge alerts in {alerts_file}")
    
    # Generate 5-10 surge alerts
    num_alerts = random.randint(5, 10)
    
    with open(alerts_file, 'w') as f:
        for i in range(num_alerts):
            alert = generate_surge_alert()
            json.dump(alert, f)
            f.write('\n')
            
            print(f"\n🚨 SURGE ALERT #{i+1}:")
            print(f"   Stock: {alert['stock_name']} ({alert['stock_code']})")
            print(f"   Volume: {alert['volume_surge']}x")
            print(f"   Price Change: {alert['price_change_pct']:+.2f}%")
            
            time.sleep(2)  # Simulate time between alerts
    
    print(f"\n✅ Generated {num_alerts} surge alerts")
    print("\n💡 The integrated trading system should now process these alerts")
    print("   Check the dashboard to see if positions are created")
    
    # Also create a sample position in live_trading_state
    sample_position = {
        "112040": {
            "shares": 20,
            "entry_price": 45000,
            "entry_time": datetime.now().isoformat(),
            "volume_surge": 5.2
        }
    }
    
    # Update live trading state with a sample position
    try:
        with open('live_trading_state.json', 'r') as f:
            state = json.load(f)
        
        state['positions'] = sample_position
        state['available_cash'] = 900000  # Reduced by position
        state['trades_today'] = 1
        state['active_positions'] = 1
        
        with open('live_trading_state.json', 'w') as f:
            json.dump(state, f, indent=2)
        
        print("\n📊 Sample position created:")
        print(f"   위메이드: 20 shares @ ₩45,000")
        print(f"   Position Value: ₩900,000")
        print(f"   Available Cash: ₩900,000")
        
    except Exception as e:
        print(f"\n❌ Error updating state: {e}")

if __name__ == "__main__":
    simulate_trading()