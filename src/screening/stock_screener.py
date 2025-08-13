#!/usr/bin/env python3
"""
Advanced Stock Screener for Korean Day Trading
Combines market-wide screening with real-time pattern detection
"""

import asyncio
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Tuple, Optional, Any
from dataclasses import dataclass
from enum import Enum
import json
import logging
from pathlib import Path

# Import our data infrastructure
import sys
sys.path.append(str(Path(__file__).parent.parent.parent))

class ScreeningCriteria(Enum):
    """Screening criteria types"""
    MOMENTUM = "momentum"
    VOLUME_BREAKOUT = "volume_breakout"
    TECHNICAL_SETUP = "technical_setup"
    INTRADAY_PATTERN = "intraday_pattern"
    MARKET_STRENGTH = "market_strength"

@dataclass
class ScreenedStock:
    """Represents a screened stock candidate"""
    symbol: str
    name: str
    market: str  # KOSPI/KOSDAQ
    
    # Current data
    price: float
    change_percent: float
    volume: int
    market_cap: float
    
    # Technical indicators
    momentum_1d: float
    momentum_5d: float
    momentum_20d: float
    volume_ratio: float
    rsi: float
    ma5_position: float
    ma20_position: float
    
    # Screening scores
    momentum_score: float
    volume_score: float
    technical_score: float
    pattern_score: float
    combined_score: float
    
    # Qualification flags
    day_trading_suitable: bool
    high_liquidity: bool
    strong_momentum: bool
    
    # Metadata
    screening_reasons: List[str]
    risk_level: str  # LOW, MEDIUM, HIGH
    recommended_position_size: float
    timestamp: datetime

class KoreanStockScreener:
    """
    Advanced stock screener optimized for Korean day trading
    Focuses on liquid, high-momentum stocks suitable for intraday trading
    """
    
    def __init__(self):
        self.logger = logging.getLogger("daytrading.screener")
        
        # Screening parameters for day trading
        self.min_market_cap = 100_000_000_000  # 1000억 minimum (day trading needs liquidity)
        self.min_daily_volume = 100_000  # Minimum daily volume for day trading
        self.min_price = 5_000   # 5,000원 minimum (avoid penny stocks)
        self.max_price = 500_000 # 500,000원 maximum (manageable position sizes)
        
        # Day trading specific filters
        self.min_volume_ratio = 1.2  # At least 20% above average volume
        self.max_volatility = 0.15   # Maximum 15% daily volatility
        self.min_momentum_1d = -0.05 # Allow slight negative momentum for bounce plays
        
        # Output limits
        self.max_candidates = 20  # Focus on top 20 for day trading
        
        # Korean market focus stocks (liquid, day-tradeable)
        self.focus_universe = {
            # Large Cap Tech (high liquidity)
            '005930': '삼성전자',
            '000660': 'SK하이닉스', 
            '035420': 'NAVER',
            '035720': '카카오',
            
            # Bio/Pharma (volatile, good for day trading)
            '207940': '삼성바이오로직스',
            '068270': '셀트리온',
            '326030': 'SK바이오팜',
            
            # Financial (stable, liquid)
            '055550': '신한지주',
            '105560': 'KB금융',
            '086790': '하나금융지주',
            
            # Industrial (momentum plays)
            '012330': '현대모비스',
            '000270': '기아',
            '005380': '현대차',
            
            # Chemical/Materials (cyclical momentum)
            '051910': 'LG화학',
            '006400': '삼성SDI',
            '373220': 'LG에너지솔루션',
            
            # Additional liquid stocks
            '009150': '삼성전기',
            '018260': 'Samsung SDS',
            '066970': 'POSCO케미칼',
            '003670': 'POSCO'
        }
    
    async def initialize(self) -> bool:
        """Initialize the screener"""
        try:
            self.logger.info("🔍 Initializing Korean Stock Screener...")
            
            # Initialize data connections
            # In production, this would connect to real-time data feeds
            
            self.logger.info("✅ Stock Screener initialized")
            return True
            
        except Exception as e:
            self.logger.error(f"❌ Failed to initialize screener: {e}")
            return False
    
    async def screen_for_day_trading(self) -> List[ScreenedStock]:
        """
        Screen stocks specifically for day trading opportunities
        Focus on liquid, momentum-driven stocks
        """
        self.logger.info("🎯 Screening for day trading opportunities...")
        
        try:
            # Get real-time data for focus universe
            candidates = []
            
            for symbol, name in self.focus_universe.items():
                try:
                    # Get stock data (in production, this would be real-time)
                    stock_data = await self._get_stock_data(symbol, name)
                    
                    if stock_data:
                        # Apply day trading filters
                        if self._passes_day_trading_filters(stock_data):
                            # Score the candidate
                            screened_stock = await self._score_for_day_trading(stock_data)
                            if screened_stock:
                                candidates.append(screened_stock)
                    
                    # Rate limiting
                    await asyncio.sleep(0.1)
                    
                except Exception as e:
                    self.logger.debug(f"Error processing {symbol}: {e}")
                    continue
            
            # Rank and filter final candidates
            final_candidates = self._rank_day_trading_candidates(candidates)
            
            # Save results
            await self._save_screening_results(final_candidates)
            
            self.logger.info(f"✅ Day trading screening complete: {len(final_candidates)} candidates")
            return final_candidates
            
        except Exception as e:
            self.logger.error(f"❌ Day trading screening failed: {e}")
            return []
    
    async def _get_stock_data(self, symbol: str, name: str) -> Optional[Dict[str, Any]]:
        """Get comprehensive stock data for screening"""
        try:
            # In production, this would fetch real-time data
            # For now, we'll simulate with realistic Korean market data
            
            # Simulate realistic Korean stock data
            base_price = np.random.uniform(10000, 100000)  # 10K-100K won range
            
            stock_data = {
                'symbol': symbol,
                'name': name,
                'market': 'KOSPI',  # Simplified
                'price': base_price,
                'change_percent': np.random.uniform(-5, 5),
                'volume': int(np.random.uniform(50000, 500000)),
                'market_cap': base_price * 1000000,  # Simplified calculation
                
                # Technical indicators (simulated)
                'momentum_1d': np.random.uniform(-3, 8),
                'momentum_5d': np.random.uniform(-10, 15),
                'momentum_20d': np.random.uniform(-20, 30),
                'volume_ratio': np.random.uniform(0.8, 4.0),
                'rsi': np.random.uniform(30, 70),
                'ma5_position': np.random.uniform(-5, 10),
                'ma20_position': np.random.uniform(-10, 15),
                
                # Volatility and liquidity metrics
                'daily_volatility': np.random.uniform(0.02, 0.12),
                'bid_ask_spread': np.random.uniform(0.001, 0.01),
                'avg_volume_20d': int(np.random.uniform(30000, 300000))
            }
            
            return stock_data
            
        except Exception as e:
            self.logger.debug(f"Error getting data for {symbol}: {e}")
            return None
    
    def _passes_day_trading_filters(self, stock_data: Dict[str, Any]) -> bool:
        """Apply day trading specific filters"""
        try:
            # Market cap filter
            if stock_data['market_cap'] < self.min_market_cap:
                return False
            
            # Price range filter
            price = stock_data['price']
            if price < self.min_price or price > self.max_price:
                return False
            
            # Volume filter
            if stock_data['volume'] < self.min_daily_volume:
                return False
            
            # Volume ratio filter (need above-average volume)
            if stock_data['volume_ratio'] < self.min_volume_ratio:
                return False
            
            # Volatility filter (too volatile = too risky for day trading)
            if stock_data['daily_volatility'] > self.max_volatility:
                return False
            
            # Momentum filter (allow slight negative for bounce plays)
            if stock_data['momentum_1d'] < self.min_momentum_1d:
                return False
            
            # Liquidity filter (tight bid-ask spread needed)
            if stock_data['bid_ask_spread'] > 0.005:  # 0.5% max spread
                return False
            
            return True
            
        except Exception as e:
            self.logger.debug(f"Error in day trading filters: {e}")
            return False
    
    async def _score_for_day_trading(self, stock_data: Dict[str, Any]) -> Optional[ScreenedStock]:
        """Score stock for day trading suitability"""
        try:
            # Momentum scoring (0-30 points)
            momentum_score = self._score_momentum(stock_data)
            
            # Volume scoring (0-25 points)
            volume_score = self._score_volume(stock_data)
            
            # Technical setup scoring (0-25 points)
            technical_score = self._score_technical_setup(stock_data)
            
            # Pattern scoring (0-20 points)
            pattern_score = self._score_intraday_patterns(stock_data)
            
            # Combined score
            combined_score = momentum_score + volume_score + technical_score + pattern_score
            
            # Only keep high-scoring candidates
            if combined_score < 50:  # Minimum 50/100 for day trading
                return None
            
            # Determine suitability flags
            day_trading_suitable = combined_score >= 60
            high_liquidity = stock_data['volume'] >= 200000 and stock_data['bid_ask_spread'] <= 0.003
            strong_momentum = stock_data['momentum_1d'] >= 2 and stock_data['volume_ratio'] >= 2
            
            # Risk assessment
            risk_level = self._assess_risk_level(stock_data, combined_score)
            
            # Position size recommendation
            recommended_position_size = self._calculate_position_size(stock_data, risk_level)
            
            # Generate screening reasons
            reasons = self._generate_screening_reasons(stock_data, momentum_score, volume_score, technical_score, pattern_score)
            
            return ScreenedStock(
                symbol=stock_data['symbol'],
                name=stock_data['name'],
                market=stock_data['market'],
                price=stock_data['price'],
                change_percent=stock_data['change_percent'],
                volume=stock_data['volume'],
                market_cap=stock_data['market_cap'],
                momentum_1d=stock_data['momentum_1d'],
                momentum_5d=stock_data['momentum_5d'],
                momentum_20d=stock_data['momentum_20d'],
                volume_ratio=stock_data['volume_ratio'],
                rsi=stock_data['rsi'],
                ma5_position=stock_data['ma5_position'],
                ma20_position=stock_data['ma20_position'],
                momentum_score=momentum_score,
                volume_score=volume_score,
                technical_score=technical_score,
                pattern_score=pattern_score,
                combined_score=combined_score,
                day_trading_suitable=day_trading_suitable,
                high_liquidity=high_liquidity,
                strong_momentum=strong_momentum,
                screening_reasons=reasons,
                risk_level=risk_level,
                recommended_position_size=recommended_position_size,
                timestamp=datetime.now()
            )
            
        except Exception as e:
            self.logger.debug(f"Error scoring stock {stock_data.get('symbol', 'unknown')}: {e}")
            return None
    
    def _score_momentum(self, stock_data: Dict[str, Any]) -> float:
        """Score momentum characteristics (0-30 points)"""
        score = 0
        
        # 1-day momentum (0-15 points)
        momentum_1d = stock_data['momentum_1d']
        if momentum_1d > 5:
            score += 15
        elif momentum_1d > 2:
            score += 10
        elif momentum_1d > 0:
            score += 5
        elif momentum_1d > -2:  # Allow slight negative for bounce plays
            score += 2
        
        # 5-day momentum (0-10 points)
        momentum_5d = stock_data['momentum_5d']
        if momentum_5d > 10:
            score += 10
        elif momentum_5d > 5:
            score += 7
        elif momentum_5d > 0:
            score += 4
        
        # Momentum consistency (0-5 points)
        if momentum_1d > 0 and momentum_5d > 0:
            score += 5
        elif momentum_1d > 0 or momentum_5d > 0:
            score += 2
        
        return min(score, 30)
    
    def _score_volume(self, stock_data: Dict[str, Any]) -> float:
        """Score volume characteristics (0-25 points)"""
        score = 0
        
        # Volume ratio (0-20 points)
        volume_ratio = stock_data['volume_ratio']
        if volume_ratio > 3:
            score += 20
        elif volume_ratio > 2:
            score += 15
        elif volume_ratio > 1.5:
            score += 10
        elif volume_ratio > 1.2:
            score += 5
        
        # Absolute volume (0-5 points)
        volume = stock_data['volume']
        if volume > 300000:
            score += 5
        elif volume > 200000:
            score += 3
        elif volume > 100000:
            score += 1
        
        return min(score, 25)
    
    def _score_technical_setup(self, stock_data: Dict[str, Any]) -> float:
        """Score technical setup (0-25 points)"""
        score = 0
        
        # RSI positioning (0-10 points)
        rsi = stock_data['rsi']
        if 45 <= rsi <= 65:  # Ideal range for day trading
            score += 10
        elif 40 <= rsi <= 70:
            score += 7
        elif 35 <= rsi <= 75:
            score += 4
        
        # Moving average position (0-10 points)
        ma5_pos = stock_data['ma5_position']
        ma20_pos = stock_data['ma20_position']
        
        if ma5_pos > 0 and ma20_pos > 0:  # Above both MAs
            score += 10
        elif ma5_pos > 0:  # Above 5-day MA
            score += 6
        elif ma5_pos > -2:  # Close to 5-day MA
            score += 3
        
        # Price action quality (0-5 points)
        if abs(stock_data['change_percent']) <= 8:  # Not too volatile
            score += 5
        elif abs(stock_data['change_percent']) <= 12:
            score += 2
        
        return min(score, 25)
    
    def _score_intraday_patterns(self, stock_data: Dict[str, Any]) -> float:
        """Score intraday pattern potential (0-20 points)"""
        score = 0
        
        # Volume surge pattern (0-8 points)
        if stock_data['volume_ratio'] > 2.5 and stock_data['momentum_1d'] > 1:
            score += 8
        elif stock_data['volume_ratio'] > 2:
            score += 5
        elif stock_data['volume_ratio'] > 1.5:
            score += 3
        
        # Momentum pattern (0-7 points)
        if stock_data['momentum_1d'] > 3 and stock_data['rsi'] < 70:
            score += 7
        elif stock_data['momentum_1d'] > 1:
            score += 4
        elif stock_data['momentum_1d'] > -1:  # Bounce potential
            score += 2
        
        # Liquidity pattern (0-5 points)
        if stock_data['bid_ask_spread'] <= 0.002:  # Very tight spread
            score += 5
        elif stock_data['bid_ask_spread'] <= 0.003:
            score += 3
        elif stock_data['bid_ask_spread'] <= 0.005:
            score += 1
        
        return min(score, 20)
    
    def _assess_risk_level(self, stock_data: Dict[str, Any], combined_score: float) -> str:
        """Assess risk level for day trading"""
        risk_factors = 0
        
        # High volatility
        if stock_data['daily_volatility'] > 0.08:
            risk_factors += 1
        
        # Wide bid-ask spread
        if stock_data['bid_ask_spread'] > 0.004:
            risk_factors += 1
        
        # Extreme momentum
        if abs(stock_data['momentum_1d']) > 6:
            risk_factors += 1
        
        # Low score
        if combined_score < 60:
            risk_factors += 1
        
        if risk_factors >= 3:
            return "HIGH"
        elif risk_factors >= 1:
            return "MEDIUM"
        else:
            return "LOW"
    
    def _calculate_position_size(self, stock_data: Dict[str, Any], risk_level: str) -> float:
        """Calculate recommended position size as percentage of capital"""
        base_size = 0.15  # 15% base position size
        
        # Adjust for risk level
        if risk_level == "LOW":
            multiplier = 1.2
        elif risk_level == "MEDIUM":
            multiplier = 1.0
        else:  # HIGH
            multiplier = 0.7
        
        # Adjust for liquidity
        if stock_data['volume'] > 300000:
            multiplier *= 1.1
        elif stock_data['volume'] < 150000:
            multiplier *= 0.8
        
        return min(base_size * multiplier, 0.25)  # Max 25% position size
    
    def _generate_screening_reasons(self, stock_data: Dict[str, Any], momentum_score: float, 
                                  volume_score: float, technical_score: float, pattern_score: float) -> List[str]:
        """Generate human-readable screening reasons"""
        reasons = []
        
        # Momentum reasons
        if momentum_score >= 20:
            reasons.append(f"강한 모멘텀 ({stock_data['momentum_1d']:.1f}% 일간)")
        elif momentum_score >= 10:
            reasons.append(f"양호한 모멘텀 ({stock_data['momentum_1d']:.1f}% 일간)")
        
        # Volume reasons
        if volume_score >= 15:
            reasons.append(f"거래량 급증 ({stock_data['volume_ratio']:.1f}배)")
        elif volume_score >= 10:
            reasons.append(f"거래량 증가 ({stock_data['volume_ratio']:.1f}배)")
        
        # Technical reasons
        if technical_score >= 15:
            reasons.append("기술적 강세 패턴")
        elif technical_score >= 10:
            reasons.append("기술적 양호")
        
        # Pattern reasons
        if pattern_score >= 12:
            reasons.append("데이트레이딩 패턴 확인")
        elif pattern_score >= 8:
            reasons.append("단기 패턴 감지")
        
        # Liquidity reasons
        if stock_data['volume'] > 300000:
            reasons.append("고유동성")
        
        return reasons
    
    def _rank_day_trading_candidates(self, candidates: List[ScreenedStock]) -> List[ScreenedStock]:
        """Rank and filter candidates for day trading"""
        if not candidates:
            return []
        
        # Sort by combined score
        ranked = sorted(candidates, key=lambda x: x.combined_score, reverse=True)
        
        # Apply final filters
        filtered = []
        for candidate in ranked:
            if len(filtered) >= self.max_candidates:
                break
            
            # Final quality check
            if (candidate.combined_score >= 50 and
                candidate.volume >= self.min_daily_volume and
                candidate.day_trading_suitable):
                
                filtered.append(candidate)
        
        return filtered
    
    async def _save_screening_results(self, candidates: List[ScreenedStock]):
        """Save screening results"""
        try:
            output_dir = Path("data/screening")
            output_dir.mkdir(parents=True, exist_ok=True)
            
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            
            # Prepare results data
            results = {
                'metadata': {
                    'timestamp': datetime.now().isoformat(),
                    'screening_type': 'day_trading',
                    'total_candidates': len(candidates),
                    'focus_universe_size': len(self.focus_universe)
                },
                'candidates': [
                    {
                        'symbol': c.symbol,
                        'name': c.name,
                        'market': c.market,
                        'price': c.price,
                        'change_percent': c.change_percent,
                        'volume': c.volume,
                        'momentum_1d': c.momentum_1d,
                        'volume_ratio': c.volume_ratio,
                        'rsi': c.rsi,
                        'combined_score': c.combined_score,
                        'day_trading_suitable': c.day_trading_suitable,
                        'high_liquidity': c.high_liquidity,
                        'strong_momentum': c.strong_momentum,
                        'risk_level': c.risk_level,
                        'recommended_position_size': c.recommended_position_size,
                        'screening_reasons': c.screening_reasons
                    }
                    for c in candidates
                ]
            }
            
            # Save detailed results
            results_file = output_dir / f"day_trading_screen_{timestamp}.json"
            with open(results_file, 'w', encoding='utf-8') as f:
                json.dump(results, f, indent=2, ensure_ascii=False, default=str)
            
            # Save simple watchlist
            watchlist = [
                {
                    'symbol': c.symbol,
                    'name': c.name,
                    'score': c.combined_score,
                    'risk': c.risk_level,
                    'position_size': c.recommended_position_size
                }
                for c in candidates
            ]
            
            watchlist_file = output_dir / "day_trading_watchlist.json"
            with open(watchlist_file, 'w', encoding='utf-8') as f:
                json.dump({
                    'timestamp': datetime.now().isoformat(),
                    'watchlist': watchlist
                }, f, indent=2, ensure_ascii=False)
            
            self.logger.info(f"💾 Screening results saved: {results_file}")
            
        except Exception as e:
            self.logger.error(f"❌ Failed to save screening results: {e}")

async def main():
    """Test the Korean stock screener"""
    screener = KoreanStockScreener()
    
    if await screener.initialize():
        candidates = await screener.screen_for_day_trading()
        
        print(f"\n✅ Day Trading Screening Complete!")
        print(f"📊 Found {len(candidates)} candidates")
        
        for i, candidate in enumerate(candidates[:5], 1):
            print(f"\n{i}. {candidate.name} ({candidate.symbol})")
            print(f"   Score: {candidate.combined_score:.1f}/100")
            print(f"   Price: ₩{candidate.price:,.0f} ({candidate.change_percent:+.1f}%)")
            print(f"   Volume: {candidate.volume:,} ({candidate.volume_ratio:.1f}x)")
            print(f"   Risk: {candidate.risk_level}")
            print(f"   Reasons: {', '.join(candidate.screening_reasons)}")

if __name__ == "__main__":
    asyncio.run(main())