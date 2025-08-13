#!/usr/bin/env python3
"""
Debug version of Ha Seung-hoon screening to understand why stocks aren't passing
"""

import asyncio
import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from ha_seunghoon_screener import HaSeungHoonScreener

async def debug_screening():
    """Test screening on just a few major stocks with detailed analysis"""
    screener = HaSeungHoonScreener()
    
    # Test stocks (most liquid Korean stocks)
    test_stocks = ["005930", "000660", "035420", "207940", "006400"]
    stock_names = {
        "005930": "Samsung Electronics",
        "000660": "SK Hynix", 
        "035420": "NAVER",
        "207940": "Samsung Bio",
        "006400": "Samsung SDI"
    }
    
    print("🔍 Ha Seung-hoon Screening Debug Test")
    print("=" * 60)
    
    # Authenticate
    if not await screener.authenticate():
        print("❌ Authentication failed")
        return
    
    print("✅ Authenticated successfully\n")
    
    # Test each stock with detailed analysis
    for stock_code in test_stocks:
        print(f"\n📊 ANALYZING: {stock_code} ({stock_names[stock_code]})")
        print("-" * 50)
        
        try:
            # Get stock data
            stock_data = await screener.get_stock_data(stock_code)
            if not stock_data:
                print(f"❌ No data for {stock_code}")
                continue
            
            # Apply filters
            passed, analysis = screener.apply_ha_seunghoon_filters(stock_data)
            
            # Calculate volume surge for display
            current_volume = stock_data.get("volume", 0)
            avg_historical_volume = stock_data.get("avg_historical_volume", 1)
            volume_surge = current_volume / avg_historical_volume if avg_historical_volume > 0 else 0
            
            # Show detailed results
            print(f"Current Price: {stock_data.get('current_price', 0):,} KRW")
            print(f"Current Volume: {current_volume:,}")
            print(f"Avg Historical Volume: {avg_historical_volume:,.0f}")
            print(f"Volume Surge: {volume_surge:.1f}x")
            print(f"Change Rate: {stock_data.get('change_rate', 0):.2f}%")
            print(f"Market Cap: {stock_data.get('market_cap', 0)/1e11:.1f}조")
            
            print(f"\nSCORE: {analysis['score']}/15 ({analysis['grade']})")
            print(f"PASSED: {'✅ YES' if passed else '❌ NO'}")
            
            print("\nScoring breakdown:")
            for reason in analysis['reasons']:
                print(f"  ✓ {reason}")
            
            # Show technical indicators if available
            if 'ma20' in stock_data:
                print(f"\nTechnical Indicators:")
                print(f"  MA20: {stock_data.get('ma20', 0):,.0f}")
                print(f"  Above MA20: {stock_data.get('above_ma20', False)}")
                print(f"  Golden Cross 5/20: {stock_data.get('golden_cross_5_20', False)}")
                print(f"  MACD Bullish: {stock_data.get('macd_bullish', False)}")
                print(f"  RSI: {stock_data.get('rsi', 0):.1f}")
            
        except Exception as e:
            print(f"❌ Error analyzing {stock_code}: {e}")
        
        await asyncio.sleep(1)  # Rate limiting
    
    print("\n" + "=" * 60)
    print("📋 SCREENING COMPLETE")
    print("💡 This shows why stocks may not meet Ha Seung-hoon's strict criteria")
    print("🎯 Volume surge >3x and other technical indicators are key")

if __name__ == "__main__":
    asyncio.run(debug_screening())