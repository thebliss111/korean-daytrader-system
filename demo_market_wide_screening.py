#!/usr/bin/env python3
"""
Market-Wide Screening Demo
Demonstrates proper Ha Seung-hoon methodology across entire Korean market
"""

import asyncio
import sys
from pathlib import Path

# Add src to path
sys.path.append(str(Path(__file__).parent / "src"))

from screening.market_wide_screener import MarketWideScreener

async def demo_market_wide_screening():
    """Demonstrate market-wide screening with Ha Seung-hoon methodology"""
    print("🌐 MARKET-WIDE KOREAN STOCK SCREENING")
    print("Using Ha Seung-hoon Methodology Across Entire Market")
    print("=" * 60)
    
    # Initialize market-wide screener
    screener = MarketWideScreener()
    
    print("🔍 Initializing market-wide screener...")
    print("📊 Target: Screen entire Korean market (~2,800+ stocks)")
    print("🎯 Methodology: Ha Seung-hoon momentum + volume criteria")
    print("📈 Goal: Find ALL opportunities, not just limited universe")
    print()
    
    # Run market-wide screening
    print("🚀 Starting comprehensive market screening...")
    watchlist = await screener.run_market_wide_screening()
    
    # Display results
    print("\n" + "=" * 60)
    print("📊 MARKET-WIDE SCREENING RESULTS")
    print("=" * 60)
    
    stats = screener.screening_stats
    print(f"📈 Total Stocks Analyzed: {stats['total_stocks_analyzed']:,}")
    print(f"🎯 Stocks Passed Filters: {stats['stocks_passed_filters']:,}")
    print(f"✅ Ha Qualified Stocks: {stats['ha_qualified_stocks']:,}")
    print(f"📈 Buy Signals Generated: {stats['buy_signals']:,}")
    print(f"⏱️ Processing Time: {stats['processing_time']:.1f} seconds")
    print(f"🚀 Processing Speed: {stats['total_stocks_analyzed']/stats['processing_time']:.1f} stocks/second")
    
    # Show qualification rate
    if stats['total_stocks_analyzed'] > 0:
        qualification_rate = (stats['ha_qualified_stocks'] / stats['total_stocks_analyzed']) * 100
        buy_signal_rate = (stats['buy_signals'] / stats['total_stocks_analyzed']) * 100
        
        print(f"\n📊 SCREENING EFFICIENCY:")
        print(f"   Qualification Rate: {qualification_rate:.2f}% of market")
        print(f"   Buy Signal Rate: {buy_signal_rate:.2f}% of market")
        print(f"   Selectivity: {100-qualification_rate:.1f}% filtered out")
    
    if not watchlist:
        print("\n❌ No candidates found in current market conditions")
        return
    
    # Show top candidates with buy signals
    buy_signals = [c for c in watchlist if c.buy_signal]
    
    if buy_signals:
        print(f"\n🏆 TOP CANDIDATES WITH BUY SIGNALS ({len(buy_signals)} total)")
        print("-" * 60)
        
        for i, candidate in enumerate(buy_signals[:15], 1):  # Show top 15
            print(f"\n{i:2d}. {candidate.name} ({candidate.symbol}) - {candidate.market}")
            print(f"    💰 Price: ₩{candidate.price:,.0f} ({candidate.change_percent:+.1f}%)")
            print(f"    📊 Ha Score: {candidate.ha_combined_score:.1f}/100")
            print(f"    📈 Momentum: 1M={candidate.momentum_1m:+.1f}% | 3M={candidate.momentum_3m:+.1f}%")
            print(f"    📊 Volume: {candidate.volume:,} ({candidate.volume_ratio:.1f}x avg)")
            print(f"    🔧 RSI: {candidate.rsi:.0f} | MA20: {candidate.price_vs_ma20:+.1f}%")
            print(f"    ⚖️ Risk: {candidate.risk_level} | Position: {candidate.position_size:.1%}")
            
            # Show Ha scoring breakdown
            print(f"    📊 Ha Scores: M={candidate.ha_momentum_score:.0f} | V={candidate.ha_volume_score:.0f} | T={candidate.ha_technical_score:.0f}")
            
            # Show screening reasons
            if candidate.screening_reasons:
                reasons = " | ".join(candidate.screening_reasons[:3])
                print(f"    ✅ Reasons: {reasons}")
    
    # Show all qualified candidates (watchlist)
    print(f"\n📋 COMPLETE WATCHLIST ({len(watchlist)} candidates)")
    print("-" * 50)
    
    # Group by market
    kospi_candidates = [c for c in watchlist if c.market == 'KOSPI']
    kosdaq_candidates = [c for c in watchlist if c.market == 'KOSDAQ']
    
    print(f"KOSPI Candidates: {len(kospi_candidates)}")
    for candidate in kospi_candidates[:10]:  # Show top 10 KOSPI
        signal_indicator = "🟢 BUY" if candidate.buy_signal else "🟡 WATCH"
        print(f"  {candidate.symbol} - {candidate.name} | Score: {candidate.ha_combined_score:.0f} | {signal_indicator}")
    
    print(f"\nKOSDAQ Candidates: {len(kosdaq_candidates)}")
    for candidate in kosdaq_candidates[:10]:  # Show top 10 KOSDAQ
        signal_indicator = "🟢 BUY" if candidate.buy_signal else "🟡 WATCH"
        print(f"  {candidate.symbol} - {candidate.name} | Score: {candidate.ha_combined_score:.0f} | {signal_indicator}")
    
    # Show detailed analysis for top candidate
    if buy_signals:
        print(f"\n🔍 DETAILED ANALYSIS: TOP BUY SIGNAL")
        print("-" * 50)
        
        top_candidate = buy_signals[0]
        print(f"🏆 {top_candidate.name} ({top_candidate.symbol})")
        print(f"Market: {top_candidate.market}")
        print(f"Market Cap: ₩{top_candidate.market_cap:,.0f}")
        print()
        
        print("📈 HA SEUNG-HOON ANALYSIS:")
        print(f"  Combined Score: {top_candidate.ha_combined_score:.1f}/100")
        print(f"  Momentum Score: {top_candidate.ha_momentum_score:.1f}/40")
        print(f"  Volume Score: {top_candidate.ha_volume_score:.1f}/30") 
        print(f"  Technical Score: {top_candidate.ha_technical_score:.1f}/30")
        print()
        
        print("📊 KEY METRICS:")
        print(f"  1-Month Momentum: {top_candidate.momentum_1m:+.1f}%")
        print(f"  3-Month Momentum: {top_candidate.momentum_3m:+.1f}%")
        print(f"  Volume Ratio: {top_candidate.volume_ratio:.1f}x average")
        print(f"  RSI: {top_candidate.rsi:.1f}")
        print(f"  Price vs MA20: {top_candidate.price_vs_ma20:+.1f}%")
        print(f"  Price vs MA50: {top_candidate.price_vs_ma50:+.1f}%")
        print()
        
        print("🎯 TRADING SETUP:")
        print(f"  Buy Signal: {'✅ YES' if top_candidate.buy_signal else '❌ NO'}")
        print(f"  Risk Level: {top_candidate.risk_level}")
        print(f"  Position Size: {top_candidate.position_size:.1%}")
        print(f"  Stop Loss: {top_candidate.stop_loss:.1%}")
        print(f"  Take Profit: {top_candidate.take_profit:.1%}")
        print()
        
        print("✅ Ha Seung-hoon Criteria:")
        for reason in top_candidate.screening_reasons:
            print(f"  ✅ {reason}")
    
    # Show market distribution
    print(f"\n📊 MARKET DISTRIBUTION")
    print("-" * 30)
    
    # Score distribution
    high_score = len([c for c in watchlist if c.ha_combined_score >= 80])
    medium_score = len([c for c in watchlist if 70 <= c.ha_combined_score < 80])
    low_score = len([c for c in watchlist if c.ha_combined_score < 70])
    
    print(f"Score Distribution:")
    print(f"  High (80+): {high_score} stocks")
    print(f"  Medium (70-79): {medium_score} stocks")
    print(f"  Low (60-69): {low_score} stocks")
    
    # Risk distribution
    risk_counts = {}
    for candidate in watchlist:
        risk_counts[candidate.risk_level] = risk_counts.get(candidate.risk_level, 0) + 1
    
    print(f"\nRisk Distribution:")
    for risk_level in ['LOW', 'MEDIUM', 'HIGH']:
        count = risk_counts.get(risk_level, 0)
        print(f"  {risk_level}: {count} stocks")
    
    # Signal distribution
    buy_count = len([c for c in watchlist if c.buy_signal])
    sell_count = len([c for c in watchlist if c.sell_signal])
    watch_count = len(watchlist) - buy_count - sell_count
    
    print(f"\nSignal Distribution:")
    print(f"  Buy Signals: {buy_count} stocks")
    print(f"  Sell Signals: {sell_count} stocks")
    print(f"  Watch Only: {watch_count} stocks")
    
    # Show methodology comparison
    print(f"\n🔄 METHODOLOGY COMPARISON")
    print("-" * 40)
    print("❌ Limited Universe Approach (20 stocks):")
    print("   - Misses opportunities in broader market")
    print("   - Biased toward large caps only")
    print("   - May miss emerging momentum stocks")
    print()
    print("✅ Market-Wide Ha Seung-hoon Approach:")
    print(f"   - Analyzes {stats['total_stocks_analyzed']:,} stocks across entire market")
    print("   - Finds opportunities in all market segments")
    print("   - Uses proven Ha Seung-hoon criteria")
    print("   - Generates systematic buy/sell signals")
    print("   - Risk-adjusted position sizing")
    
    print(f"\n🎯 NEXT STEPS")
    print("-" * 15)
    print("1. Review buy signal candidates above")
    print("2. Check detailed analysis files in data/screening/")
    print("3. Enter positions with proper risk management")
    print("4. Monitor for sell signals on existing positions")
    print("5. Re-run screening before each trading session")
    
    print(f"\n✅ Market-wide screening complete!")
    print(f"Found {len(buy_signals)} immediate buy opportunities from {stats['total_stocks_analyzed']:,} stocks analyzed.")

async def show_ha_methodology():
    """Explain Ha Seung-hoon methodology"""
    print("\n🧠 HA SEUNG-HOON METHODOLOGY EXPLAINED")
    print("=" * 50)
    
    print("\n📈 Core Philosophy:")
    print("- Screen ENTIRE market for opportunities")
    print("- Focus on momentum + volume confirmation")
    print("- Buy strength, sell weakness")
    print("- Risk management through position sizing")
    
    print("\n🎯 Screening Criteria (100-point system):")
    print("\n1. Momentum Score (0-40 points) - PRIMARY FOCUS")
    print("   - 1-month momentum: 0-25 points")
    print("     >20%: 25 points | >10%: 20 points | >5%: 15 points")
    print("   - 3-month momentum: 0-15 points")
    print("     >30%: 15 points | >15%: 10 points | >0%: 5 points")
    
    print("\n2. Volume Score (0-30 points) - CONFIRMATION")
    print("   - Volume ratio vs 20-day average:")
    print("     >3x: 30 points | >2x: 25 points | >1.5x: 20 points")
    
    print("\n3. Technical Score (0-30 points) - TIMING")
    print("   - Price vs MA20: 0-15 points")
    print("   - RSI positioning: 0-10 points (50-70 ideal)")
    print("   - Relative strength: 0-5 points")
    
    print("\n🎯 Buy Signal Criteria (4/5 conditions):")
    print("   ✅ Positive momentum (>2%)")
    print("   ✅ Above average volume (>1.5x)")
    print("   ✅ Above 20-day MA")
    print("   ✅ Not overbought (RSI <70)")
    print("   ✅ High Ha score (≥70)")
    
    print("\n⚖️ Risk Management:")
    print("   - Position size: 10-20% based on risk level")
    print("   - Stop loss: 8% (Ha's standard)")
    print("   - Take profit: 15% (Ha's target)")
    print("   - Max 5 concurrent positions")

async def main():
    """Main demo function"""
    await show_ha_methodology()
    await demo_market_wide_screening()

if __name__ == "__main__":
    asyncio.run(main())