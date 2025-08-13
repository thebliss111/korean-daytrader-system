#!/usr/bin/env python3
"""
Stock Screening Example with Realistic Korean Market Data
Shows how our screening system identifies day trading opportunities
"""

import asyncio
from datetime import datetime
from dataclasses import dataclass
from typing import List

@dataclass
class MockStockData:
    """Mock Korean stock data for demonstration"""
    symbol: str
    name: str
    price: float
    change_percent: float
    volume: int
    volume_ratio: float
    momentum_1d: float
    momentum_5d: float
    rsi: float
    ma5_position: float
    ma20_position: float
    market_cap: float
    bid_ask_spread: float

def create_realistic_korean_stocks() -> List[MockStockData]:
    """Create realistic Korean stock data for screening demo"""
    return [
        # Strong momentum candidate - Samsung Electronics
        MockStockData(
            symbol="005930", name="삼성전자", price=71200, change_percent=2.3,
            volume=15847291, volume_ratio=2.1, momentum_1d=2.3, momentum_5d=8.7,
            rsi=58, ma5_position=1.2, ma20_position=3.4, 
            market_cap=4250000000000, bid_ask_spread=0.002
        ),
        
        # Volume surge candidate - SK Hynix
        MockStockData(
            symbol="000660", name="SK하이닉스", price=89400, change_percent=4.1,
            volume=8234567, volume_ratio=3.2, momentum_1d=4.1, momentum_5d=12.3,
            rsi=62, ma5_position=2.8, ma20_position=5.1,
            market_cap=6500000000000, bid_ask_spread=0.003
        ),
        
        # Technical setup candidate - NAVER
        MockStockData(
            symbol="035420", name="NAVER", price=198500, change_percent=1.8,
            volume=2456789, volume_ratio=1.8, momentum_1d=1.8, momentum_5d=6.2,
            rsi=55, ma5_position=0.8, ma20_position=2.1,
            market_cap=3200000000000, bid_ask_spread=0.002
        ),
        
        # Bounce play candidate - Kakao (slight negative momentum)
        MockStockData(
            symbol="035720", name="카카오", price=45600, change_percent=-1.2,
            volume=5678901, volume_ratio=2.4, momentum_1d=-1.2, momentum_5d=3.4,
            rsi=42, ma5_position=-0.5, ma20_position=1.8,
            market_cap=2100000000000, bid_ask_spread=0.003
        ),
        
        # High-quality candidate - Samsung Biologics
        MockStockData(
            symbol="207940", name="삼성바이오로직스", price=785000, change_percent=3.2,
            volume=234567, volume_ratio=2.8, momentum_1d=3.2, momentum_5d=9.8,
            rsi=61, ma5_position=2.1, ma20_position=4.5,
            market_cap=5800000000000, bid_ask_spread=0.004
        ),
        
        # Moderate candidate - LG Chem
        MockStockData(
            symbol="051910", name="LG화학", price=412000, change_percent=0.8,
            volume=456789, volume_ratio=1.4, momentum_1d=0.8, momentum_5d=4.2,
            rsi=52, ma5_position=0.3, ma20_position=1.9,
            market_cap=2900000000000, bid_ask_spread=0.003
        ),
        
        # Low-score candidate - filtered out
        MockStockData(
            symbol="012330", name="현대모비스", price=234000, change_percent=-0.5,
            volume=123456, volume_ratio=0.9, momentum_1d=-0.5, momentum_5d=1.2,
            rsi=48, ma5_position=-0.8, ma20_position=0.5,
            market_cap=1800000000000, bid_ask_spread=0.006
        ),
    ]

def calculate_screening_scores(stock: MockStockData) -> dict:
    """Calculate screening scores for a stock"""
    
    # Momentum Score (0-30 points)
    momentum_score = 0
    if stock.momentum_1d > 5:
        momentum_score += 15
    elif stock.momentum_1d > 2:
        momentum_score += 10
    elif stock.momentum_1d > 0:
        momentum_score += 5
    elif stock.momentum_1d > -2:
        momentum_score += 2
    
    if stock.momentum_5d > 10:
        momentum_score += 10
    elif stock.momentum_5d > 5:
        momentum_score += 7
    elif stock.momentum_5d > 0:
        momentum_score += 4
    
    if stock.momentum_1d > 0 and stock.momentum_5d > 0:
        momentum_score += 5
    elif stock.momentum_1d > 0 or stock.momentum_5d > 0:
        momentum_score += 2
    
    momentum_score = min(momentum_score, 30)
    
    # Volume Score (0-25 points)
    volume_score = 0
    if stock.volume_ratio > 3:
        volume_score += 20
    elif stock.volume_ratio > 2:
        volume_score += 15
    elif stock.volume_ratio > 1.5:
        volume_score += 10
    elif stock.volume_ratio > 1.2:
        volume_score += 5
    
    if stock.volume > 300000:
        volume_score += 5
    elif stock.volume > 200000:
        volume_score += 3
    elif stock.volume > 100000:
        volume_score += 1
    
    volume_score = min(volume_score, 25)
    
    # Technical Score (0-25 points)
    technical_score = 0
    if 45 <= stock.rsi <= 65:
        technical_score += 10
    elif 40 <= stock.rsi <= 70:
        technical_score += 7
    elif 35 <= stock.rsi <= 75:
        technical_score += 4
    
    if stock.ma5_position > 0 and stock.ma20_position > 0:
        technical_score += 10
    elif stock.ma5_position > 0:
        technical_score += 6
    elif stock.ma5_position > -2:
        technical_score += 3
    
    if abs(stock.change_percent) <= 8:
        technical_score += 5
    elif abs(stock.change_percent) <= 12:
        technical_score += 2
    
    technical_score = min(technical_score, 25)
    
    # Pattern Score (0-20 points)
    pattern_score = 0
    if stock.volume_ratio > 2.5 and stock.momentum_1d > 1:
        pattern_score += 8
    elif stock.volume_ratio > 2:
        pattern_score += 5
    elif stock.volume_ratio > 1.5:
        pattern_score += 3
    
    if stock.momentum_1d > 3 and stock.rsi < 70:
        pattern_score += 7
    elif stock.momentum_1d > 1:
        pattern_score += 4
    elif stock.momentum_1d > -1:
        pattern_score += 2
    
    if stock.bid_ask_spread <= 0.002:
        pattern_score += 5
    elif stock.bid_ask_spread <= 0.003:
        pattern_score += 3
    elif stock.bid_ask_spread <= 0.005:
        pattern_score += 1
    
    pattern_score = min(pattern_score, 20)
    
    # Combined score
    combined_score = momentum_score + volume_score + technical_score + pattern_score
    
    return {
        'momentum_score': momentum_score,
        'volume_score': volume_score,
        'technical_score': technical_score,
        'pattern_score': pattern_score,
        'combined_score': combined_score
    }

def assess_risk_and_suitability(stock: MockStockData, combined_score: float) -> dict:
    """Assess risk level and suitability flags"""
    
    # Risk assessment
    risk_factors = 0
    if stock.bid_ask_spread > 0.004:
        risk_factors += 1
    if abs(stock.momentum_1d) > 6:
        risk_factors += 1
    if combined_score < 60:
        risk_factors += 1
    
    if risk_factors >= 3:
        risk_level = "HIGH"
        position_size = 0.10
    elif risk_factors >= 1:
        risk_level = "MEDIUM"
        position_size = 0.15
    else:
        risk_level = "LOW"
        position_size = 0.18
    
    # Adjust for liquidity
    if stock.volume > 300000:
        position_size *= 1.1
    elif stock.volume < 150000:
        position_size *= 0.8
    
    position_size = min(position_size, 0.25)
    
    # Suitability flags
    day_trading_suitable = combined_score >= 60
    high_liquidity = stock.volume >= 200000 and stock.bid_ask_spread <= 0.003
    strong_momentum = stock.momentum_1d >= 2 and stock.volume_ratio >= 2
    
    return {
        'risk_level': risk_level,
        'position_size': position_size,
        'day_trading_suitable': day_trading_suitable,
        'high_liquidity': high_liquidity,
        'strong_momentum': strong_momentum
    }

def generate_screening_reasons(stock: MockStockData, scores: dict) -> List[str]:
    """Generate screening reasons"""
    reasons = []
    
    if scores['momentum_score'] >= 20:
        reasons.append(f"강한 모멘텀 ({stock.momentum_1d:+.1f}% 일간)")
    elif scores['momentum_score'] >= 10:
        reasons.append(f"양호한 모멘텀 ({stock.momentum_1d:+.1f}% 일간)")
    
    if scores['volume_score'] >= 15:
        reasons.append(f"거래량 급증 ({stock.volume_ratio:.1f}배)")
    elif scores['volume_score'] >= 10:
        reasons.append(f"거래량 증가 ({stock.volume_ratio:.1f}배)")
    
    if scores['technical_score'] >= 15:
        reasons.append("기술적 강세 패턴")
    elif scores['technical_score'] >= 10:
        reasons.append("기술적 양호")
    
    if scores['pattern_score'] >= 12:
        reasons.append("데이트레이딩 패턴 확인")
    elif scores['pattern_score'] >= 8:
        reasons.append("단기 패턴 감지")
    
    if stock.volume > 300000:
        reasons.append("고유동성")
    
    return reasons

async def demo_realistic_screening():
    """Demonstrate realistic Korean stock screening"""
    print("🔍 REALISTIC KOREAN STOCK SCREENING DEMO")
    print("=" * 60)
    
    # Get realistic Korean stock data
    stocks = create_realistic_korean_stocks()
    
    print(f"📊 Analyzing {len(stocks)} Korean stocks...")
    print("🎯 Applying day trading filters and scoring...")
    print()
    
    # Screen and score each stock
    candidates = []
    
    for stock in stocks:
        # Calculate scores
        scores = calculate_screening_scores(stock)
        
        # Apply minimum score filter
        if scores['combined_score'] >= 50:
            # Assess risk and suitability
            assessment = assess_risk_and_suitability(stock, scores['combined_score'])
            
            # Generate reasons
            reasons = generate_screening_reasons(stock, scores)
            
            candidates.append({
                'stock': stock,
                'scores': scores,
                'assessment': assessment,
                'reasons': reasons
            })
    
    # Sort by combined score
    candidates.sort(key=lambda x: x['scores']['combined_score'], reverse=True)
    
    print(f"✅ Screening Complete: {len(candidates)} candidates qualify")
    print("=" * 60)
    
    # Display results
    print("\n🏆 TOP DAY TRADING CANDIDATES")
    print("-" * 60)
    
    for i, candidate in enumerate(candidates, 1):
        stock = candidate['stock']
        scores = candidate['scores']
        assessment = candidate['assessment']
        reasons = candidate['reasons']
        
        # Format display
        price_str = f"₩{stock.price:,}"
        change_str = f"{stock.change_percent:+.1f}%"
        volume_str = f"{stock.volume:,}"
        
        print(f"\n{i:2d}. {stock.name} ({stock.symbol})")
        print(f"    💰 Price: {price_str} ({change_str})")
        print(f"    📊 Score: {scores['combined_score']:.1f}/100")
        print(f"    📈 Volume: {volume_str} ({stock.volume_ratio:.1f}x avg)")
        print(f"    🎯 Risk: {assessment['risk_level']} | Position: {assessment['position_size']:.1%}")
        
        # Show momentum metrics
        print(f"    📈 Momentum: 1D={stock.momentum_1d:+.1f}% | 5D={stock.momentum_5d:+.1f}%")
        print(f"    🔧 RSI: {stock.rsi:.0f} | MA5: {stock.ma5_position:+.1f}% | MA20: {stock.ma20_position:+.1f}%")
        
        # Show score breakdown
        print(f"    📊 Scores: M={scores['momentum_score']}/30 | V={scores['volume_score']}/25 | T={scores['technical_score']}/25 | P={scores['pattern_score']}/20")
        
        # Show screening reasons
        if reasons:
            reasons_str = " | ".join(reasons[:3])
            print(f"    ✅ Reasons: {reasons_str}")
        
        # Show suitability flags
        flags = []
        if assessment['day_trading_suitable']:
            flags.append("데이트레이딩 적합")
        if assessment['high_liquidity']:
            flags.append("고유동성")
        if assessment['strong_momentum']:
            flags.append("강한 모멘텀")
        
        if flags:
            print(f"    🏷️  Flags: {' | '.join(flags)}")
    
    # Show detailed analysis for top candidate
    if candidates:
        print(f"\n🔍 DETAILED ANALYSIS: TOP CANDIDATE")
        print("-" * 50)
        
        top = candidates[0]
        stock = top['stock']
        scores = top['scores']
        assessment = top['assessment']
        
        print(f"🏆 {stock.name} ({stock.symbol})")
        print(f"💰 Price: ₩{stock.price:,} ({stock.change_percent:+.1f}%)")
        print(f"📊 Market Cap: ₩{stock.market_cap:,}")
        print()
        
        print("📈 MOMENTUM ANALYSIS:")
        print(f"  1-Day Momentum: {stock.momentum_1d:+.1f}% (Score: {scores['momentum_score']}/30)")
        print(f"  5-Day Momentum: {stock.momentum_5d:+.1f}%")
        print(f"  Trend Quality: {'Strong' if stock.momentum_1d > 0 and stock.momentum_5d > 0 else 'Mixed'}")
        print()
        
        print("📊 VOLUME ANALYSIS:")
        print(f"  Current Volume: {stock.volume:,}")
        print(f"  Volume Ratio: {stock.volume_ratio:.1f}x average (Score: {scores['volume_score']}/25)")
        print(f"  Liquidity: {'High' if stock.volume > 300000 else 'Good' if stock.volume > 200000 else 'Moderate'}")
        print()
        
        print("🔧 TECHNICAL ANALYSIS:")
        print(f"  RSI: {stock.rsi:.0f} ({'Ideal' if 45 <= stock.rsi <= 65 else 'Good' if 40 <= stock.rsi <= 70 else 'Caution'})")
        print(f"  MA5 Position: {stock.ma5_position:+.1f}% ({'Above' if stock.ma5_position > 0 else 'Below'})")
        print(f"  MA20 Position: {stock.ma20_position:+.1f}% ({'Above' if stock.ma20_position > 0 else 'Below'})")
        print(f"  Technical Score: {scores['technical_score']}/25")
        print()
        
        print("🎯 PATTERN ANALYSIS:")
        print(f"  Bid-Ask Spread: {stock.bid_ask_spread:.3f}% ({'Tight' if stock.bid_ask_spread <= 0.003 else 'Wide'})")
        print(f"  Pattern Score: {scores['pattern_score']}/20")
        print(f"  Day Trading Suitability: {'✅ Suitable' if assessment['day_trading_suitable'] else '⚠️ Marginal'}")
        print()
        
        print("⚖️ RISK ASSESSMENT:")
        print(f"  Risk Level: {assessment['risk_level']}")
        print(f"  Recommended Position Size: {assessment['position_size']:.1%}")
        print(f"  High Liquidity: {'✅ Yes' if assessment['high_liquidity'] else '❌ No'}")
        print(f"  Strong Momentum: {'✅ Yes' if assessment['strong_momentum'] else '❌ No'}")
    
    # Show screening statistics
    print(f"\n📊 SCREENING STATISTICS")
    print("-" * 30)
    
    total_analyzed = len(stocks)
    total_qualified = len(candidates)
    qualification_rate = (total_qualified / total_analyzed) * 100
    
    print(f"Total Stocks Analyzed: {total_analyzed}")
    print(f"Qualified Candidates: {total_qualified}")
    print(f"Qualification Rate: {qualification_rate:.1f}%")
    
    # Risk distribution
    risk_counts = {}
    for candidate in candidates:
        risk_level = candidate['assessment']['risk_level']
        risk_counts[risk_level] = risk_counts.get(risk_level, 0) + 1
    
    print(f"\nRisk Distribution:")
    for risk_level in ['LOW', 'MEDIUM', 'HIGH']:
        count = risk_counts.get(risk_level, 0)
        print(f"  {risk_level}: {count} stocks")
    
    # Score distribution
    high_score = len([c for c in candidates if c['scores']['combined_score'] >= 70])
    medium_score = len([c for c in candidates if 60 <= c['scores']['combined_score'] < 70])
    low_score = len([c for c in candidates if c['scores']['combined_score'] < 60])
    
    print(f"\nScore Distribution:")
    print(f"  High (70+): {high_score} stocks")
    print(f"  Medium (60-69): {medium_score} stocks")
    print(f"  Low (50-59): {low_score} stocks")
    
    print(f"\n🎯 TRADING RECOMMENDATIONS")
    print("-" * 30)
    
    if candidates:
        top_3 = candidates[:3]
        print("Top 3 candidates for immediate consideration:")
        for i, candidate in enumerate(top_3, 1):
            stock = candidate['stock']
            assessment = candidate['assessment']
            print(f"{i}. {stock.name} - {assessment['risk_level']} risk, {assessment['position_size']:.1%} position")
    
    print(f"\n✅ Realistic screening demo complete!")
    print("This shows how our system identifies the best day trading opportunities in Korean stocks.")

if __name__ == "__main__":
    asyncio.run(demo_realistic_screening())