#!/usr/bin/env python3
"""
Stock Screening Demo
Demonstrates how our Korean stock screening system works
"""

import asyncio
import sys
from pathlib import Path
from datetime import datetime
import json

# Add src to path
sys.path.append(str(Path(__file__).parent / "src"))

from screening.stock_screener import KoreanStockScreener

async def demo_screening():
    """Demonstrate the stock screening system"""
    print("🔍 Korean Day Trading Stock Screener Demo")
    print("=" * 50)
    
    # Initialize screener
    screener = KoreanStockScreener()
    
    if not await screener.initialize():
        print("❌ Failed to initialize screener")
        return
    
    print("✅ Screener initialized successfully")
    print(f"📊 Focus Universe: {len(screener.focus_universe)} Korean stocks")
    print(f"🎯 Target: Top {screener.max_candidates} day trading candidates")
    print()
    
    # Run screening
    print("🚀 Running day trading screening...")
    candidates = await screener.screen_for_day_trading()
    
    if not candidates:
        print("❌ No candidates found")
        return
    
    # Display results
    print(f"\n✅ Screening Complete: {len(candidates)} candidates found")
    print("=" * 60)
    
    # Show top candidates
    print("\n🏆 TOP DAY TRADING CANDIDATES")
    print("-" * 60)
    
    for i, candidate in enumerate(candidates[:10], 1):
        # Format price with Korean won
        price_str = f"₩{candidate.price:,.0f}"
        change_str = f"{candidate.change_percent:+.1f}%"
        volume_str = f"{candidate.volume:,}"
        
        print(f"\n{i:2d}. {candidate.name} ({candidate.symbol})")
        print(f"    💰 Price: {price_str} ({change_str})")
        print(f"    📊 Score: {candidate.combined_score:.1f}/100")
        print(f"    📈 Volume: {volume_str} ({candidate.volume_ratio:.1f}x avg)")
        print(f"    🎯 Risk: {candidate.risk_level} | Position: {candidate.recommended_position_size:.1%}")
        
        # Show momentum metrics
        print(f"    📈 Momentum: 1D={candidate.momentum_1d:+.1f}% | 5D={candidate.momentum_5d:+.1f}%")
        print(f"    🔧 RSI: {candidate.rsi:.0f} | MA5: {candidate.ma5_position:+.1f}%")
        
        # Show screening reasons
        if candidate.screening_reasons:
            reasons_str = " | ".join(candidate.screening_reasons[:3])  # Show first 3 reasons
            print(f"    ✅ Reasons: {reasons_str}")
        
        # Show suitability flags
        flags = []
        if candidate.day_trading_suitable:
            flags.append("데이트레이딩 적합")
        if candidate.high_liquidity:
            flags.append("고유동성")
        if candidate.strong_momentum:
            flags.append("강한 모멘텀")
        
        if flags:
            print(f"    🏷️  Flags: {' | '.join(flags)}")
    
    # Show screening statistics
    print(f"\n📊 SCREENING STATISTICS")
    print("-" * 30)
    
    # Risk distribution
    risk_counts = {}
    for candidate in candidates:
        risk_counts[candidate.risk_level] = risk_counts.get(candidate.risk_level, 0) + 1
    
    print(f"Risk Distribution:")
    for risk_level, count in sorted(risk_counts.items()):
        print(f"  {risk_level}: {count} stocks")
    
    # Score distribution
    high_score = len([c for c in candidates if c.combined_score >= 70])
    medium_score = len([c for c in candidates if 60 <= c.combined_score < 70])
    low_score = len([c for c in candidates if c.combined_score < 60])
    
    print(f"\nScore Distribution:")
    print(f"  High (70+): {high_score} stocks")
    print(f"  Medium (60-69): {medium_score} stocks") 
    print(f"  Low (<60): {low_score} stocks")
    
    # Suitability flags
    day_trading_suitable = len([c for c in candidates if c.day_trading_suitable])
    high_liquidity = len([c for c in candidates if c.high_liquidity])
    strong_momentum = len([c for c in candidates if c.strong_momentum])
    
    print(f"\nSuitability Flags:")
    print(f"  Day Trading Suitable: {day_trading_suitable} stocks")
    print(f"  High Liquidity: {high_liquidity} stocks")
    print(f"  Strong Momentum: {strong_momentum} stocks")
    
    # Show detailed analysis for top candidate
    if candidates:
        top_candidate = candidates[0]
        print(f"\n🔍 DETAILED ANALYSIS: {top_candidate.name}")
        print("-" * 50)
        
        print(f"Symbol: {top_candidate.symbol}")
        print(f"Market: {top_candidate.market}")
        print(f"Market Cap: ₩{top_candidate.market_cap:,.0f}")
        print()
        
        print("Score Breakdown:")
        print(f"  Momentum Score: {top_candidate.momentum_score:.1f}/30")
        print(f"  Volume Score: {top_candidate.volume_score:.1f}/25") 
        print(f"  Technical Score: {top_candidate.technical_score:.1f}/25")
        print(f"  Pattern Score: {top_candidate.pattern_score:.1f}/20")
        print(f"  Combined Score: {top_candidate.combined_score:.1f}/100")
        print()
        
        print("Technical Indicators:")
        print(f"  RSI: {top_candidate.rsi:.1f}")
        print(f"  MA5 Position: {top_candidate.ma5_position:+.1f}%")
        print(f"  MA20 Position: {top_candidate.ma20_position:+.1f}%")
        print(f"  Volume Ratio: {top_candidate.volume_ratio:.1f}x")
        print()
        
        print("Risk Assessment:")
        print(f"  Risk Level: {top_candidate.risk_level}")
        print(f"  Recommended Position Size: {top_candidate.recommended_position_size:.1%}")
        print()
        
        print("Screening Reasons:")
        for reason in top_candidate.screening_reasons:
            print(f"  ✅ {reason}")
    
    # Show file outputs
    print(f"\n💾 OUTPUT FILES")
    print("-" * 20)
    print("Detailed Results: data/screening/day_trading_screen_[timestamp].json")
    print("Simple Watchlist: data/screening/day_trading_watchlist.json")
    
    # Show next steps
    print(f"\n🚀 NEXT STEPS")
    print("-" * 15)
    print("1. Review the top candidates above")
    print("2. Check detailed analysis files")
    print("3. Use candidates in your trading strategies")
    print("4. Monitor performance and adjust parameters")
    print("5. Run screening again before each trading session")
    
    print(f"\n✅ Demo Complete! Found {len(candidates)} day trading opportunities.")

async def show_screening_methodology():
    """Show how the screening methodology works"""
    print("\n🧠 SCREENING METHODOLOGY EXPLAINED")
    print("=" * 50)
    
    print("\n📊 4-Component Scoring System:")
    print("1. Momentum Score (0-30 points)")
    print("   - 1-day momentum: Recent price movement")
    print("   - 5-day momentum: Short-term trend strength") 
    print("   - Consistency: Alignment of timeframes")
    
    print("\n2. Volume Score (0-25 points)")
    print("   - Volume ratio: Current vs 20-day average")
    print("   - Absolute volume: Total liquidity available")
    print("   - Surge detection: Unusual activity identification")
    
    print("\n3. Technical Score (0-25 points)")
    print("   - RSI positioning: Overbought/oversold levels")
    print("   - Moving average position: Trend confirmation")
    print("   - Price action quality: Volatility assessment")
    
    print("\n4. Pattern Score (0-20 points)")
    print("   - Volume surge patterns: Breakout confirmation")
    print("   - Momentum patterns: Trend acceleration")
    print("   - Liquidity patterns: Spread and depth analysis")
    
    print("\n🎯 Selection Criteria:")
    print("- Minimum combined score: 50/100 points")
    print("- Market cap: ≥₩1000억 (liquidity requirement)")
    print("- Daily volume: ≥100,000 shares")
    print("- Price range: ₩5,000 - ₩500,000")
    print("- Volume ratio: ≥1.2x (above average activity)")
    print("- Bid-ask spread: ≤0.5% (tight spreads)")
    
    print("\n🏷️ Quality Flags:")
    print("- Day Trading Suitable: Score ≥60, good liquidity")
    print("- High Liquidity: Volume >200K, spread <0.3%")
    print("- Strong Momentum: 1-day >2%, volume >2x")
    
    print("\n⚖️ Risk Assessment:")
    print("- LOW: Tight spreads, moderate volatility, high score")
    print("- MEDIUM: Some risk factors present")
    print("- HIGH: Wide spreads, high volatility, or low score")

async def main():
    """Main demo function"""
    await show_screening_methodology()
    await demo_screening()

if __name__ == "__main__":
    asyncio.run(main())