#!/usr/bin/env python3
"""
Korean Day Trading Universe - Optimized Stock Selection
Focus on mid-caps with volatility, volume, and momentum potential
Avoiding mega-caps that have limited day trading upside
"""

# Day Trading Optimized Universe
DAY_TRADING_STOCKS = {
    # Mid-cap Technology & Growth (High volatility, good volume)
    "036570": {"name": "엔씨소프트", "category": "게임", "avg_price": 285000, "volatility": "high"},
    "251270": {"name": "넷마블", "category": "게임", "avg_price": 52000, "volatility": "high"},  
    "112040": {"name": "위메이드", "category": "게임", "avg_price": 45000, "volatility": "very_high"},
    "263750": {"name": "펄어비스", "category": "게임", "avg_price": 38000, "volatility": "high"},
    
    # Biotech & Pharma (High volatility, news-driven)
    "214450": {"name": "파마리서치", "category": "바이오", "avg_price": 125000, "volatility": "very_high"},
    "328130": {"name": "루닛", "category": "바이오AI", "avg_price": 42000, "volatility": "high"},
    "950140": {"name": "잉글우드랩", "category": "바이오", "avg_price": 23000, "volatility": "high"},
    "334970": {"name": "프레스티지바이오로직스", "category": "바이오", "avg_price": 8500, "volatility": "high"},
    
    # Secondary Battery & EV (Theme stocks, high momentum)
    "247540": {"name": "에코프로비엠", "category": "2차전지", "avg_price": 180000, "volatility": "very_high"},
    "450080": {"name": "에코프로머티리얼즈", "category": "2차전지", "avg_price": 85000, "volatility": "high"},
    "086520": {"name": "에코프로", "category": "2차전지", "avg_price": 95000, "volatility": "high"},
    "078600": {"name": "대주전자재료", "category": "2차전지", "avg_price": 125000, "volatility": "high"},
    
    # Semiconductors (Mid-tier, more volatile than large caps)
    "000990": {"name": "DB하이텍", "category": "반도체", "avg_price": 42000, "volatility": "medium"},
    "039030": {"name": "이오테크닉스", "category": "반도체장비", "avg_price": 185000, "volatility": "high"},
    "108230": {"name": "파워로직스", "category": "반도체", "avg_price": 8500, "volatility": "medium"},
    "095340": {"name": "ISC", "category": "반도체", "avg_price": 52000, "volatility": "medium"},
    
    # Entertainment & Contents (High volatility)
    "122870": {"name": "와이지엔터테인먼트", "category": "엔터", "avg_price": 42000, "volatility": "very_high"},
    "041510": {"name": "에스엠", "category": "엔터", "avg_price": 89000, "volatility": "high"},
    "352820": {"name": "하이브", "category": "엔터", "avg_price": 185000, "volatility": "high"},
    
    # E-commerce & Platform (Growth stocks)
    "376300": {"name": "디어유", "category": "이커머스", "avg_price": 8200, "volatility": "very_high"},
    "060280": {"name": "큐렉소", "category": "플랫폼", "avg_price": 12500, "volatility": "high"},
    "100120": {"name": "뷰웍스", "category": "소프트웨어", "avg_price": 25000, "volatility": "high"},
    
    # Construction & Materials (Cyclical, good momentum)
    "267260": {"name": "HD현대일렉트릭", "category": "전기장비", "avg_price": 85000, "volatility": "medium"},
    "067310": {"name": "하나마이크론", "category": "전자부품", "avg_price": 28000, "volatility": "high"},
    
    # Alternative Energy & Green Tech
    "114090": {"name": "GKL", "category": "카지노", "avg_price": 8500, "volatility": "medium"},  # Remove this
    "336260": {"name": "두산에너빌리티", "category": "원자력", "avg_price": 15500, "volatility": "high"},
    "034830": {"name": "한국토지신탁", "category": "부동산", "avg_price": 2800, "volatility": "medium"},
}

# Categories for filtering
VOLATILITY_CATEGORIES = {
    "very_high": ["112040", "214450", "247540", "122870", "376300"],  # >5% daily moves
    "high": ["036570", "251270", "263750", "328130", "450080", "039030", "041510", "352820", "060280", "067310", "336260"],  # 3-5% daily moves  
    "medium": ["000990", "108230", "095340", "267260", "034830"]  # 2-3% daily moves
}

SECTOR_CATEGORIES = {
    "tech_growth": ["036570", "251270", "112040", "263750"],  # Gaming & tech
    "biotech": ["214450", "328130", "950140", "334970"],  # Biotech high risk/reward
    "battery_ev": ["247540", "450080", "086520", "078600"],  # EV theme plays
    "semiconductors": ["000990", "039030", "108230", "095340"],  # Semi mid-caps
    "entertainment": ["122870", "041510", "352820"],  # K-pop & content
    "ecommerce": ["376300", "060280", "100120"]  # Digital platforms
}

def get_day_trading_universe(volatility_filter=None, sector_filter=None, max_stocks=20):
    """Get optimized day trading stock universe"""
    
    filtered_stocks = {}
    
    # Apply volatility filter
    if volatility_filter:
        if volatility_filter in VOLATILITY_CATEGORIES:
            target_codes = VOLATILITY_CATEGORIES[volatility_filter]
            filtered_stocks = {code: DAY_TRADING_STOCKS[code] for code in target_codes if code in DAY_TRADING_STOCKS}
        else:
            print(f"Invalid volatility filter. Options: {list(VOLATILITY_CATEGORIES.keys())}")
            return {}
    
    # Apply sector filter  
    elif sector_filter:
        if sector_filter in SECTOR_CATEGORIES:
            target_codes = SECTOR_CATEGORIES[sector_filter]
            filtered_stocks = {code: DAY_TRADING_STOCKS[code] for code in target_codes if code in DAY_TRADING_STOCKS}
        else:
            print(f"Invalid sector filter. Options: {list(SECTOR_CATEGORIES.keys())}")
            return {}
    
    # No filter - return all
    else:
        filtered_stocks = DAY_TRADING_STOCKS
    
    # Limit to max_stocks
    if len(filtered_stocks) > max_stocks:
        # Prioritize higher volatility stocks
        sorted_stocks = sorted(
            filtered_stocks.items(), 
            key=lambda x: {"very_high": 3, "high": 2, "medium": 1}[x[1]["volatility"]], 
            reverse=True
        )
        filtered_stocks = dict(sorted_stocks[:max_stocks])
    
    return filtered_stocks

def get_large_cap_exclusions():
    """Stocks to avoid for day trading (too big, low volatility)"""
    return [
        "005930", "000660", "035420", "035720",  # Mega caps
        "207940", "068270", "051910", "373220",  # Bio & chem large caps  
        "055550", "105560", "086790", "316140",  # Financial large caps
        "006400", "003670", "034020", "015760"   # Conglomerate large caps
    ]

if __name__ == "__main__":
    print("🎯 Korean Day Trading Universe")
    print("=" * 50)
    
    # Show all stocks
    all_stocks = get_day_trading_universe()
    print(f"Total universe: {len(all_stocks)} stocks")
    
    # Show by volatility
    print("\n📊 By Volatility:")
    for vol_type in ["very_high", "high", "medium"]:
        stocks = get_day_trading_universe(volatility_filter=vol_type)
        print(f"  {vol_type}: {len(stocks)} stocks")
        for code, info in list(stocks.items())[:3]:  # Show first 3
            print(f"    {code}: {info['name']} ({info['category']})")
    
    # Show recommended day trading picks
    print("\n🔥 TOP DAY TRADING PICKS (High Volatility):")
    high_vol_stocks = get_day_trading_universe(volatility_filter="very_high", max_stocks=10)
    for i, (code, info) in enumerate(high_vol_stocks.items(), 1):
        print(f"  {i}. {code}: {info['name']} - {info['category']} - ₩{info['avg_price']:,}")
    
    print(f"\n❌ Avoid these large caps: {len(get_large_cap_exclusions())} stocks")
    print("   (Too big, limited day trading potential)")