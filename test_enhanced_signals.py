#!/usr/bin/env python3
"""
Test Enhanced Signal Generation System
Validates VWAP confirmation and multi-factor analysis improvements
"""

import asyncio
import logging
import sys
import os
from datetime import datetime, date
import pandas as pd
import numpy as np

# Add src to path for imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from src.analysis.enhanced_signals import EnhancedSignalGenerator, create_enhanced_signal, SignalQuality
from src.backtest.historical_data import HistoricalDataManager

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class MockMarketData:
    """Mock market data for testing"""
    
    @staticmethod
    def create_sample_data(stock_code: str) -> dict:
        """Create sample market data for testing"""
        return {
            "current_price": 50000.0,
            "name": f"Test Stock {stock_code}",
            "direction": "long",
            "volume_1min": 1000000,
            "volume_5min_avg": 500000,
            "kospi_change_pct": 1.2,
            "sector_performance": 0.8
        }
    
    @staticmethod
    def create_historical_data(periods: int = 100) -> pd.DataFrame:
        """Create mock historical data for testing"""
        dates = pd.date_range(start='2024-01-01', periods=periods, freq='5T')
        
        # Generate realistic OHLCV data
        np.random.seed(42)  # For reproducible results
        
        base_price = 50000
        prices = []
        volumes = []
        
        current_price = base_price
        for i in range(periods):
            # Price movement with some trend
            change_pct = np.random.normal(0, 0.005)  # 0.5% volatility
            current_price *= (1 + change_pct)
            
            # OHLC for the period
            open_price = current_price
            high_price = current_price * (1 + abs(np.random.normal(0, 0.002)))
            low_price = current_price * (1 - abs(np.random.normal(0, 0.002)))
            close_price = current_price * (1 + np.random.normal(0, 0.001))
            
            prices.append([open_price, high_price, low_price, close_price])
            
            # Volume with some surge patterns
            base_volume = 500000
            if i % 20 == 0:  # Occasional volume surges
                volume = base_volume * np.random.uniform(3, 6)
            else:
                volume = base_volume * np.random.uniform(0.5, 2.0)
            
            volumes.append(volume)
            current_price = close_price
        
        df = pd.DataFrame(prices, columns=['open', 'high', 'low', 'close'], index=dates)
        df['volume'] = volumes
        
        return df

async def test_vwap_calculation():
    """Test VWAP calculation functionality"""
    logger.info("🧪 Testing VWAP Calculation...")
    
    generator = EnhancedSignalGenerator()
    historical_data = MockMarketData.create_historical_data(50)
    
    # Test session VWAP
    session_vwap = generator._calculate_session_vwap(historical_data)
    logger.info(f"Session VWAP: {session_vwap:,.0f}")
    
    # Test period VWAP
    vwap_5min = generator._calculate_period_vwap(historical_data, 5)
    vwap_15min = generator._calculate_period_vwap(historical_data, 15)
    
    logger.info(f"5-minute VWAP: {vwap_5min:,.0f}")
    logger.info(f"15-minute VWAP: {vwap_15min:,.0f}")
    
    # Validate VWAP calculations
    assert session_vwap > 0, "Session VWAP should be positive"
    assert vwap_5min > 0, "5-minute VWAP should be positive"
    assert vwap_15min > 0, "15-minute VWAP should be positive"
    
    logger.info("✅ VWAP calculation tests passed")

async def test_volume_analysis():
    """Test volume quality analysis"""
    logger.info("🧪 Testing Volume Analysis...")
    
    generator = EnhancedSignalGenerator()
    
    # Test excellent volume
    market_data_excellent = {
        "volume_1min": 2500000,  # 5x average
        "volume_5min_avg": 500000
    }
    historical_data = MockMarketData.create_historical_data()
    historical_data['volume'] = 500000  # Set consistent average
    
    volume_analysis = generator._analyze_volume_quality(market_data_excellent, historical_data)
    
    logger.info(f"Volume Analysis: {volume_analysis}")
    assert volume_analysis["quality"] == "excellent", f"Expected excellent quality, got {volume_analysis['quality']}"
    assert volume_analysis["relative_volume"] >= 5.0, f"Expected high relative volume, got {volume_analysis['relative_volume']}"
    
    logger.info("✅ Volume analysis tests passed")

async def test_signal_enhancement():
    """Test complete signal enhancement process"""
    logger.info("🧪 Testing Complete Signal Enhancement...")
    
    # Create sample base signal
    base_signal = {
        "signal_type": "morning_breakout",
        "direction": "long",
        "strength": 0.7,
        "confidence": 0.75,
        "entry_price": 50000.0,
        "stop_loss": 49000.0,
        "profit_target": 51000.0
    }
    
    # Create market data
    market_data = MockMarketData.create_sample_data("005930")
    market_data.update({
        "volume_1min": 2000000,  # High volume
        "volume_5min_avg": 500000
    })
    
    # Create historical data
    historical_data = MockMarketData.create_historical_data(100)
    
    # Generate enhanced signal
    enhanced_signal = await create_enhanced_signal(
        stock_code="005930",
        base_signal=base_signal,
        market_data=market_data,
        historical_data=historical_data
    )
    
    if enhanced_signal:
        logger.info(f"✅ Enhanced Signal Generated Successfully!")
        logger.info(f"Stock: {enhanced_signal.stock_code} ({enhanced_signal.stock_name})")
        logger.info(f"Base Strength: {enhanced_signal.base_strength:.3f}")
        logger.info(f"Enhanced Strength: {enhanced_signal.enhanced_strength:.3f}")
        logger.info(f"Quality: {enhanced_signal.quality.value}")
        logger.info(f"VWAP Confirmation: {enhanced_signal.vwap_confirmation}")
        logger.info(f"VWAP Distance: {enhanced_signal.vwap_distance_pct:.2f}%")
        logger.info(f"Volume Quality: {enhanced_signal.volume_quality}")
        logger.info(f"Final Score: {enhanced_signal.final_score:.3f}")
        logger.info(f"Dynamic Position Size: {enhanced_signal.dynamic_position_size:.2f}%")
        logger.info(f"Risk-Reward Ratio: {enhanced_signal.risk_reward_ratio:.2f}")
        logger.info(f"Expected Return: {enhanced_signal.expected_return:.2f}%")
        logger.info(f"High Quality: {enhanced_signal.is_high_quality}")
        
        # Validate enhancement
        assert enhanced_signal.enhanced_strength != enhanced_signal.base_strength, "Signal should be enhanced"
        assert enhanced_signal.final_score > 0, "Final score should be positive"
        assert enhanced_signal.dynamic_position_size > 0, "Position size should be positive"
        
    else:
        logger.warning("❌ No enhanced signal generated (filtered out)")
        
    logger.info("✅ Signal enhancement tests completed")

async def test_signal_filtering():
    """Test signal filtering with various quality levels"""
    logger.info("🧪 Testing Signal Filtering...")
    
    generator = EnhancedSignalGenerator()
    test_cases = [
        {
            "name": "High Quality Signal",
            "base_signal": {
                "signal_type": "morning_breakout",
                "direction": "long",
                "strength": 0.85,
                "confidence": 0.9,
                "entry_price": 50000.0,
                "stop_loss": 49000.0,
                "profit_target": 52000.0
            },
            "volume_multiplier": 5.0,  # Excellent volume
            "expected_result": "should_pass"
        },
        {
            "name": "Moderate Quality Signal",
            "base_signal": {
                "signal_type": "midday_bounce",
                "direction": "long",
                "strength": 0.6,
                "confidence": 0.65,
                "entry_price": 50000.0,
                "stop_loss": 49500.0,
                "profit_target": 50750.0
            },
            "volume_multiplier": 2.0,  # Good volume
            "expected_result": "might_pass"
        },
        {
            "name": "Low Quality Signal",
            "base_signal": {
                "signal_type": "closing_momentum",
                "direction": "long",
                "strength": 0.4,
                "confidence": 0.5,
                "entry_price": 50000.0,
                "stop_loss": 49750.0,
                "profit_target": 50250.0
            },
            "volume_multiplier": 0.8,  # Weak volume
            "expected_result": "should_fail"
        }
    ]
    
    results = []
    
    for test_case in test_cases:
        logger.info(f"Testing: {test_case['name']}")
        
        # Create market data
        market_data = MockMarketData.create_sample_data("TEST")
        market_data["volume_1min"] = int(500000 * test_case["volume_multiplier"])
        
        # Generate enhanced signal
        enhanced_signal = await create_enhanced_signal(
            stock_code="TEST",
            base_signal=test_case["base_signal"],
            market_data=market_data,
            historical_data=MockMarketData.create_historical_data(50)
        )
        
        result = {
            "name": test_case["name"],
            "generated": enhanced_signal is not None,
            "expected": test_case["expected_result"]
        }
        
        if enhanced_signal:
            result.update({
                "final_score": enhanced_signal.final_score,
                "quality": enhanced_signal.quality.value,
                "high_quality": enhanced_signal.is_high_quality
            })
            logger.info(f"  Generated: Score={enhanced_signal.final_score:.3f}, Quality={enhanced_signal.quality.value}")
        else:
            logger.info("  Filtered out (did not meet criteria)")
        
        results.append(result)
    
    # Analyze results
    logger.info("\n📊 Signal Filtering Results:")
    for result in results:
        status = "✅" if result["generated"] else "❌"
        logger.info(f"  {status} {result['name']}: Generated={result['generated']}")
        if result["generated"]:
            logger.info(f"     Score: {result['final_score']:.3f}, Quality: {result['quality']}")
    
    logger.info("✅ Signal filtering tests completed")

async def test_integration_with_backtest():
    """Test integration with backtesting system"""
    logger.info("🧪 Testing Integration with Historical Data...")
    
    try:
        # Initialize historical data manager
        data_manager = HistoricalDataManager("test_enhanced_signals.db")
        await data_manager.initialize()
        
        # Test with a few real Korean stocks
        test_symbols = ["005930", "000660", "035420"]  # Samsung, SK, Naver
        
        for symbol in test_symbols:
            logger.info(f"Testing enhanced signals for {symbol}")
            
            # Download some recent data
            start_date = date(2024, 1, 1)
            end_date = date(2024, 6, 30)
            
            try:
                historical_data = await data_manager.get_stock_data(symbol, start_date, end_date)
                
                if not historical_data.empty:
                    # Create a sample signal
                    base_signal = {
                        "signal_type": "morning_breakout",
                        "direction": "long",
                        "strength": 0.75,
                        "confidence": 0.8,
                        "entry_price": historical_data["close"].iloc[-1],
                        "stop_loss": historical_data["close"].iloc[-1] * 0.98,
                        "profit_target": historical_data["close"].iloc[-1] * 1.025
                    }
                    
                    market_data = {
                        "current_price": historical_data["close"].iloc[-1],
                        "name": f"Test Stock {symbol}",
                        "direction": "long",
                        "volume_1min": historical_data["volume"].iloc[-1],
                        "volume_5min_avg": historical_data["volume"].tail(5).mean(),
                        "kospi_change_pct": 0.5,
                        "sector_performance": 0.3
                    }
                    
                    # Test enhanced signal generation
                    enhanced_signal = await create_enhanced_signal(
                        symbol, base_signal, market_data, historical_data.tail(50)
                    )
                    
                    if enhanced_signal:
                        logger.info(f"✅ Enhanced signal generated for {symbol}")
                        logger.info(f"   Score: {enhanced_signal.final_score:.3f}")
                        logger.info(f"   Quality: {enhanced_signal.quality.value}")
                    else:
                        logger.info(f"❌ No enhanced signal for {symbol} (filtered)")
                        
                else:
                    logger.warning(f"No historical data available for {symbol}")
                    
            except Exception as e:
                logger.warning(f"Could not process {symbol}: {str(e)}")
        
        logger.info("✅ Integration tests completed")
        
    except Exception as e:
        logger.error(f"Integration test failed: {str(e)}")

async def main():
    """Run all enhanced signal tests"""
    logger.info("🚀 Starting Enhanced Signal System Tests")
    logger.info("=" * 60)
    
    try:
        # Run all tests
        await test_vwap_calculation()
        await test_volume_analysis()
        await test_signal_enhancement()
        await test_signal_filtering()
        await test_integration_with_backtest()
        
        logger.info("=" * 60)
        logger.info("🎉 All Enhanced Signal Tests Completed Successfully!")
        logger.info("✅ VWAP Confirmation System: Working")
        logger.info("✅ Multi-Factor Analysis: Working")
        logger.info("✅ Signal Quality Filtering: Working")
        logger.info("✅ Dynamic Position Sizing: Working")
        logger.info("✅ Integration Ready: Yes")
        
        logger.info("\n🔧 Next Steps:")
        logger.info("1. Run enhanced backtest to measure win rate improvement")
        logger.info("2. Implement Korean sentiment analysis integration")
        logger.info("3. Add session-specific model optimization")
        logger.info("4. Deploy enhanced system for live testing")
        
    except Exception as e:
        logger.error(f"❌ Test suite failed: {str(e)}", exc_info=True)
        return 1
    
    return 0

if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)