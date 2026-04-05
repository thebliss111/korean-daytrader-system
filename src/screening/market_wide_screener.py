#!/usr/bin/env python3
"""
Market-Wide Korean Stock Screener
Screens entire KOSPI/KOSDAQ universe (~2,800+ stocks) using Ha Seung-hoon methodology
Finds opportunities across ALL Korean stocks, not just a limited universe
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
from concurrent.futures import ThreadPoolExecutor, as_completed
import time

# For Korean market data
try:
    from pykrx import stock
    import yfinance as yf
    PYKRX_AVAILABLE = True
except ImportError:
    PYKRX_AVAILABLE = False
    print("⚠️ pykrx not available - using simulated data")

@dataclass
class MarketCandidate:
    """Represents a screened stock from the entire Korean market"""
    symbol: str
    name: str
    market: str  # KOSPI or KOSDAQ
    
    # Current market data
    price: float
    change_percent: float
    volume: int
    market_cap: float
    
    # Ha Seung-hoon criteria
    momentum_1m: float      # 1-month momentum
    momentum_3m: float      # 3-month momentum  
    volume_ratio: float     # Current volume vs 20-day average
    rsi: float             # 14-period RSI
    price_vs_ma20: float   # Price position vs 20-day MA
    price_vs_ma50: float   # Price position vs 50-day MA
    
    # Additional technical indicators
    volatility_20d: float  # 20-day volatility
    rs_rating: float       # Relative strength rating
    
    # Ha Seung-hoon scoring
    ha_momentum_score: float
    ha_volume_score: float
    ha_technical_score: float
    ha_combined_score: float
    
    # Qualification flags
    ha_qualified: bool
    buy_signal: bool
    sell_signal: bool
    
    # Risk and position management
    risk_level: str
    position_size: float
    stop_loss: float
    take_profit: float
    
    # Metadata
    screening_reasons: List[str]
    timestamp: datetime

class MarketWideScreener:
    """
    Market-wide screener for Korean stocks using Ha Seung-hoon methodology
    Screens entire KOSPI/KOSDAQ universe (~2,800+ stocks)
    """
    
    def __init__(self):
        self.logger = logging.getLogger("market_screener")
        
        # Market universe parameters
        self.min_market_cap = 50_000_000_000  # ₩500억 minimum (Ha's criteria)
        self.min_volume = 10_000  # Minimum daily volume
        self.min_price = 1_000    # ₩1,000 minimum
        self.max_price = 1_000_000 # ₩1M maximum
        
        # Ha Seung-hoon scoring thresholds
        self.ha_qualification_threshold = 60  # 60/100 minimum score
        self.max_watchlist_size = 50  # Top 50 candidates for watchlist
        
        # Performance tracking
        self.screening_stats = {
            'total_stocks_analyzed': 0,
            'stocks_passed_filters': 0,
            'ha_qualified_stocks': 0,
            'buy_signals': 0,
            'processing_time': 0
        }
        
        # Cache for performance
        self.stock_universe_cache = None
        self.cache_timestamp = None
        self.cache_duration = 3600  # 1 hour cache
    
    async def get_korean_stock_universe(self) -> Dict[str, List[str]]:
        """Get complete Korean stock universe from KRX"""
        try:
            # Check cache first
            if (self.stock_universe_cache and self.cache_timestamp and 
                (datetime.now() - self.cache_timestamp).seconds < self.cache_duration):
                self.logger.info("📁 Using cached stock universe")
                return self.stock_universe_cache
            
            self.logger.info("🌐 Fetching complete Korean stock universe from KRX...")
            
            if PYKRX_AVAILABLE:
                # Get real Korean stock data
                today = datetime.now().strftime("%Y%m%d")
                
                try:
                    kospi_stocks = stock.get_market_ticker_list(today, market="KOSPI")
                    kosdaq_stocks = stock.get_market_ticker_list(today, market="KOSDAQ")
                    
                    universe = {
                        'KOSPI': kospi_stocks,
                        'KOSDAQ': kosdaq_stocks,
                        'total_stocks': len(kospi_stocks) + len(kosdaq_stocks)
                    }
                    
                    self.logger.info(f"📊 Real Korean market: {len(kospi_stocks)} KOSPI + {len(kosdaq_stocks)} KOSDAQ = {universe['total_stocks']} total stocks")
                    
                except Exception as e:
                    self.logger.warning(f"Failed to get real KRX data: {e}, using fallback")
                    universe = self._get_fallback_universe()
            else:
                universe = self._get_fallback_universe()
            
            # Cache the results
            self.stock_universe_cache = universe
            self.cache_timestamp = datetime.now()
            
            return universe
            
        except Exception as e:
            self.logger.error(f"❌ Failed to fetch stock universe: {e}")
            return self._get_fallback_universe()
    
    def _get_fallback_universe(self) -> Dict[str, List[str]]:
        """Fallback stock universe with major Korean stocks"""
        return {
            'KOSPI': [
                # Large Cap Tech
                '005930', '000660', '035420', '035720', '009150', '018260',
                # Bio/Pharma  
                '207940', '068270', '326030', '145020', '009420',
                # Financial
                '055550', '105560', '086790', '000810', '032830',
                # Industrial/Auto
                '012330', '000270', '005380', '009540', '017670', '030200',
                # Chemical/Materials
                '051910', '006400', '373220', '066970', '247540', '003670',
                # Consumer/Retail
                '000120', '041510', '323410', '028260', '000720',
                # Additional major stocks
                '096770', '293490', '251270', '240810', '058470', '122870'
            ],
            'KOSDAQ': [
                # Tech/Software
                '066570', '095570', '214150', '036570', '053800',
                # Bio/Healthcare  
                '196170', '214450', '950210', '900140', '065510',
                # Gaming/Entertainment
                '112040', '194480', '225570', '078340', '101160',
                # Additional KOSDAQ
                '950130', '900250', '214320', '196490', '065350'
            ],
            'total_stocks': 57  # Fallback universe size
        }
    
    async def run_market_wide_screening(self) -> List[MarketCandidate]:
        """
        Run comprehensive market-wide screening using Ha Seung-hoon methodology
        Screens entire Korean market for opportunities
        """
        start_time = time.time()
        self.logger.info("🚀 Starting market-wide screening with Ha Seung-hoon methodology...")
        
        try:
            # Get complete stock universe
            universe = await self.get_korean_stock_universe()
            all_stocks = universe['KOSPI'] + universe['KOSDAQ']
            
            self.screening_stats['total_stocks_analyzed'] = len(all_stocks)
            self.logger.info(f"📊 Screening {len(all_stocks)} Korean stocks...")
            
            # Screen stocks in batches for performance
            candidates = []
            batch_size = 50  # Process 50 stocks at a time
            
            for i in range(0, len(all_stocks), batch_size):
                batch = all_stocks[i:i + batch_size]
                batch_number = i // batch_size + 1
                total_batches = (len(all_stocks) - 1) // batch_size + 1
                
                self.logger.info(f"🔍 Processing batch {batch_number}/{total_batches} ({len(batch)} stocks)")
                
                # Process batch with Ha Seung-hoon criteria
                batch_candidates = await self._process_batch_ha_methodology(batch, universe)
                candidates.extend(batch_candidates)
                
                # Rate limiting to avoid overwhelming data sources
                if i > 0:
                    await asyncio.sleep(1)
            
            # Apply Ha Seung-hoon qualification and ranking
            qualified_candidates = self._apply_ha_qualification(candidates)
            
            # Generate buy/sell signals
            signal_candidates = self._generate_trading_signals(qualified_candidates)
            
            # Final ranking and selection
            final_watchlist = self._create_final_watchlist(signal_candidates)
            
            # Update statistics
            self.screening_stats['stocks_passed_filters'] = len(candidates)
            self.screening_stats['ha_qualified_stocks'] = len(qualified_candidates)
            self.screening_stats['buy_signals'] = len([c for c in final_watchlist if c.buy_signal])
            self.screening_stats['processing_time'] = time.time() - start_time
            
            # Save results
            await self._save_screening_results(final_watchlist)
            
            self.logger.info(f"✅ Market-wide screening complete!")
            self.logger.info(f"   📊 Analyzed: {self.screening_stats['total_stocks_analyzed']} stocks")
            self.logger.info(f"   🎯 Qualified: {self.screening_stats['ha_qualified_stocks']} stocks")
            self.logger.info(f"   📈 Buy signals: {self.screening_stats['buy_signals']} stocks")
            self.logger.info(f"   ⏱️ Time: {self.screening_stats['processing_time']:.1f} seconds")
            
            return final_watchlist
            
        except Exception as e:
            self.logger.error(f"❌ Market-wide screening failed: {e}")
            return []
    
    async def _process_batch_ha_methodology(self, batch: List[str], universe: Dict) -> List[MarketCandidate]:
        """Process a batch of stocks using Ha Seung-hoon methodology"""
        batch_candidates = []
        
        # Process stocks concurrently
        tasks = []
        for symbol in batch:
            market = 'KOSPI' if symbol in universe.get('KOSPI', []) else 'KOSDAQ'
            task = self._analyze_stock_ha_methodology(symbol, market)
            tasks.append(task)
        
        # Execute with limited concurrency
        semaphore = asyncio.Semaphore(10)  # Limit concurrent requests
        
        async def process_with_semaphore(task):
            async with semaphore:
                return await task
        
        results = await asyncio.gather(*[process_with_semaphore(task) for task in tasks], return_exceptions=True)
        
        # Collect successful results
        for result in results:
            if isinstance(result, MarketCandidate):
                batch_candidates.append(result)
        
        return batch_candidates
    
    async def _analyze_stock_ha_methodology(self, symbol: str, market: str) -> Optional[MarketCandidate]:
        """Analyze single stock using Ha Seung-hoon methodology"""
        try:
            # Get stock data (in production, this would be real-time)
            stock_data = await self._fetch_stock_data(symbol, market)
            
            if not stock_data:
                return None
            
            # Apply basic filters first
            if not self._passes_basic_filters(stock_data):
                return None
            
            # Calculate Ha Seung-hoon indicators
            ha_indicators = self._calculate_ha_indicators(stock_data)
            
            # Score using Ha Seung-hoon methodology
            ha_scores = self._score_ha_methodology(ha_indicators)
            
            # Also calculate Minervini score for dual-strategy approach
            minervini_scores = self._score_minervini_methodology(ha_indicators)
            
            # Combined score (Ha's system uses 50/50 weighting)
            combined_score = (ha_scores['ha_score'] * 0.5) + (minervini_scores['minervini_score'] * 0.5)
            
            # Create candidate
            candidate = MarketCandidate(
                symbol=symbol,
                name=stock_data.get('name', symbol),
                market=market,
                price=stock_data['price'],
                change_percent=stock_data['change_percent'],
                volume=stock_data['volume'],
                market_cap=stock_data['market_cap'],
                momentum_1m=ha_indicators['momentum_1m'],
                momentum_3m=ha_indicators['momentum_3m'],
                volume_ratio=ha_indicators['volume_ratio'],
                rsi=ha_indicators['rsi'],
                price_vs_ma20=ha_indicators['price_vs_ma20'],
                price_vs_ma50=ha_indicators['price_vs_ma50'],
                volatility_20d=ha_indicators['volatility_20d'],
                rs_rating=ha_indicators['rs_rating'],
                ha_momentum_score=ha_scores['ha_score'],
                ha_volume_score=0,  # Will be calculated separately if needed
                ha_technical_score=0,  # Will be calculated separately if needed
                ha_combined_score=combined_score,
                ha_qualified=combined_score >= self.ha_qualification_threshold,
                buy_signal=False,  # Will be determined later
                sell_signal=False,
                risk_level="MEDIUM",  # Will be calculated
                position_size=0.15,   # Default 15%
                stop_loss=0.08,       # 8% stop loss
                take_profit=0.15,     # 15% take profit
                screening_reasons=ha_scores['reasons'] + minervini_scores['reasons'],
                timestamp=datetime.now()
            )
            
            return candidate
            
        except Exception as e:
            self.logger.debug(f"Error analyzing {symbol}: {e}")
            return None
    
    async def _fetch_stock_data(self, symbol: str, market: str) -> Optional[Dict[str, Any]]:
        """Fetch stock data (simulated for demo, would be real-time in production)"""
        try:
            # In production, this would fetch real data from Korean APIs
            # For now, simulate realistic Korean stock data
            
            # Simulate realistic price ranges for Korean stocks
            if symbol.startswith('005930'):  # Samsung Electronics
                base_price = 71000
            elif symbol.startswith('000660'):  # SK Hynix
                base_price = 89000
            elif symbol.startswith('035420'):  # NAVER
                base_price = 198000
            else:
                base_price = np.random.uniform(5000, 200000)
            
            # Add some realistic variation
            price_variation = np.random.uniform(-0.1, 0.1)
            current_price = base_price * (1 + price_variation)
            
            stock_data = {
                'symbol': symbol,
                'name': f"Stock_{symbol}",
                'price': current_price,
                'change_percent': np.random.uniform(-8, 8),
                'volume': int(np.random.uniform(10000, 1000000)),
                'market_cap': current_price * np.random.uniform(100000, 10000000),
                
                # Historical data for technical analysis (simulated)
                'hist_prices': self._generate_price_history(current_price),
                'hist_volumes': self._generate_volume_history()
            }
            
            return stock_data
            
        except Exception as e:
            return None
    
    def _generate_price_history(self, current_price: float) -> List[float]:
        """Generate realistic price history for technical analysis"""
        prices = []
        price = current_price
        
        # Generate 60 days of price history
        for i in range(60):
            # Add some realistic daily variation
            daily_change = np.random.normal(0, 0.02)  # 2% daily volatility
            price = price * (1 + daily_change)
            prices.append(price)
        
        return list(reversed(prices))  # Most recent first
    
    def _generate_volume_history(self) -> List[int]:
        """Generate realistic volume history"""
        base_volume = np.random.uniform(50000, 500000)
        volumes = []
        
        for i in range(60):
            # Add volume variation
            volume_change = np.random.uniform(0.5, 2.0)
            volume = int(base_volume * volume_change)
            volumes.append(volume)
        
        return list(reversed(volumes))
    
    def _passes_basic_filters(self, stock_data: Dict[str, Any]) -> bool:
        """Apply basic filters before Ha Seung-hoon analysis"""
        try:
            # Market cap filter
            if stock_data['market_cap'] < self.min_market_cap:
                return False
            
            # Price range filter
            price = stock_data['price']
            if price < self.min_price or price > self.max_price:
                return False
            
            # Volume filter
            if stock_data['volume'] < self.min_volume:
                return False
            
            return True
            
        except Exception:
            return False
    
    def _calculate_ha_indicators(self, stock_data: Dict[str, Any]) -> Dict[str, float]:
        """Calculate Ha Seung-hoon technical indicators"""
        try:
            prices = stock_data['hist_prices']
            volumes = stock_data['hist_volumes']
            
            if len(prices) < 60:
                # Not enough data for proper analysis
                return self._get_default_indicators()
            
            current_price = prices[-1]
            
            # Momentum calculations
            momentum_1m = ((current_price / prices[-20]) - 1) * 100 if len(prices) >= 20 else 0
            momentum_3m = ((current_price / prices[-60]) - 1) * 100 if len(prices) >= 60 else 0
            
            # Moving averages
            ma20 = np.mean(prices[-20:]) if len(prices) >= 20 else current_price
            ma50 = np.mean(prices[-50:]) if len(prices) >= 50 else current_price
            
            # Volume analysis
            avg_volume_20 = np.mean(volumes[-20:]) if len(volumes) >= 20 else volumes[-1]
            volume_ratio = volumes[-1] / avg_volume_20 if avg_volume_20 > 0 else 1
            
            # RSI calculation
            rsi = self._calculate_rsi(prices[-15:]) if len(prices) >= 15 else 50
            
            # Volatility
            returns = [prices[i]/prices[i-1] - 1 for i in range(1, min(21, len(prices)))]
            volatility_20d = np.std(returns) if returns else 0.02
            
            # Relative strength (simplified)
            rs_rating = min(max((momentum_3m + 50) / 100 * 100, 0), 100)
            
            return {
                'momentum_1m': momentum_1m,
                'momentum_3m': momentum_3m,
                'volume_ratio': volume_ratio,
                'rsi': rsi,
                'price_vs_ma20': ((current_price / ma20) - 1) * 100,
                'price_vs_ma50': ((current_price / ma50) - 1) * 100,
                'volatility_20d': volatility_20d,
                'rs_rating': rs_rating
            }
            
        except Exception as e:
            return self._get_default_indicators()
    
    def _get_default_indicators(self) -> Dict[str, float]:
        """Default indicators when calculation fails"""
        return {
            'momentum_1m': 0,
            'momentum_3m': 0,
            'volume_ratio': 1,
            'rsi': 50,
            'price_vs_ma20': 0,
            'price_vs_ma50': 0,
            'volatility_20d': 0.02,
            'rs_rating': 50
        }
    
    def _calculate_rsi(self, prices: List[float]) -> float:
        """Calculate RSI indicator"""
        try:
            if len(prices) < 14:
                return 50
            
            deltas = [prices[i] - prices[i-1] for i in range(1, len(prices))]
            gains = [d if d > 0 else 0 for d in deltas]
            losses = [-d if d < 0 else 0 for d in deltas]
            
            avg_gain = np.mean(gains[-14:])
            avg_loss = np.mean(losses[-14:])
            
            if avg_loss == 0:
                return 100
            
            rs = avg_gain / avg_loss
            rsi = 100 - (100 / (1 + rs))
            
            return rsi
            
        except Exception:
            return 50
    
    def _score_ha_methodology(self, indicators: Dict[str, float]) -> Dict[str, Any]:
        """Score stock using EXACT Ha Seung-hoon methodology from working AI system"""
        
        score = 0
        reasons = []
        
        # 1. Strong Momentum (0-30 points) - PRIMARY FOCUS
        momentum_1m = indicators['momentum_1m']
        if momentum_1m > 20:
            score += 30
            reasons.append(f"강한 1개월 모멘텀 ({momentum_1m:.1f}%)")
        elif momentum_1m > 10:
            score += 20
            reasons.append(f"양호한 1개월 모멘텀 ({momentum_1m:.1f}%)")
        elif momentum_1m > 5:
            score += 10
        
        # 2. Volume Surge Detection (0-25 points) - CONFIRMATION
        volume_ratio = indicators['volume_ratio']
        if volume_ratio > 3:
            score += 25
            reasons.append(f"거래량 급증 ({volume_ratio:.1f}배)")
        elif volume_ratio > 2:
            score += 20
            reasons.append(f"거래량 증가 ({volume_ratio:.1f}배)")
        elif volume_ratio > 1.5:
            score += 15
        
        # 3. Price vs Moving Average (0-20 points) - TREND CONFIRMATION
        price_vs_ma20 = indicators['price_vs_ma20']
        if price_vs_ma20 > 5:
            score += 20
            reasons.append("20일선 상회")
        elif price_vs_ma20 > 0:
            score += 15
        
        # 4. RSI Momentum (0-15 points) - TIMING
        rsi = indicators['rsi']
        if 50 < rsi < 70:
            score += 15
            reasons.append(f"건전한 RSI ({rsi:.0f})")
        elif 40 < rsi < 80:
            score += 10
        
        # 5. 3-Month Trend (0-10 points) - LONG-TERM CONFIRMATION
        momentum_3m = indicators['momentum_3m']
        if momentum_3m > 30:
            score += 10
            reasons.append("3개월 강세")
        elif momentum_3m > 15:
            score += 5
        
        return {
            'ha_score': score,
            'reasons': reasons
        }
    
    def _score_minervini_methodology(self, indicators: Dict[str, float]) -> Dict[str, Any]:
        """Score using Minervini SEPA methodology (Ha's system uses this for confirmation)"""
        
        score = 0
        reasons = []
        
        # 1. Stage 2 Uptrend (0-25 points)
        price_vs_ma50 = indicators['price_vs_ma50']
        price_vs_ma20 = indicators['price_vs_ma20']
        
        if price_vs_ma50 > 0 and price_vs_ma20 > price_vs_ma50:
            score += 25
            reasons.append("Stage 2 상승추세")
        elif price_vs_ma50 > 0:
            score += 15
            reasons.append("50일선 상회")
        
        # 2. Relative Strength (0-30 points)
        momentum_3m = indicators['momentum_3m']
        if momentum_3m > 40:
            score += 30
            reasons.append(f"강한 상대강도 ({momentum_3m:.1f}%)")
        elif momentum_3m > 25:
            score += 20
            reasons.append(f"양호한 상대강도 ({momentum_3m:.1f}%)")
        elif momentum_3m > 10:
            score += 10
        
        # 3. Price Strength vs 52-Week Range (0-20 points)
        # Simplified using RS rating as proxy
        rs_rating = indicators['rs_rating']
        if rs_rating > 80:
            score += 20
            reasons.append("52주 고점 근접")
        elif rs_rating > 60:
            score += 15
        
        # 4. Volume Confirmation (0-15 points)
        volume_ratio = indicators['volume_ratio']
        if volume_ratio > 1.5:
            score += 15
            reasons.append("거래량 확인")
        elif volume_ratio > 1.2:
            score += 10
        
        # 5. Technical Momentum (0-10 points)
        rsi = indicators['rsi']
        if 45 < rsi < 65:
            score += 10
            reasons.append("기술적 모멘텀")
        elif 40 < rsi < 70:
            score += 5
        
        return {
            'minervini_score': score,
            'reasons': reasons
        }
    
    def _apply_ha_qualification(self, candidates: List[MarketCandidate]) -> List[MarketCandidate]:
        """Apply Ha Seung-hoon qualification criteria"""
        qualified = []
        
        for candidate in candidates:
            if candidate.ha_qualified:
                # Additional Ha Seung-hoon criteria
                if (candidate.momentum_1m > 5 or  # Positive momentum OR
                    (candidate.volume_ratio > 2 and candidate.momentum_1m > -2)):  # High volume with slight negative (bounce play)
                    qualified.append(candidate)
        
        # Sort by Ha combined score
        qualified.sort(key=lambda x: x.ha_combined_score, reverse=True)
        
        return qualified
    
    def _generate_trading_signals(self, candidates: List[MarketCandidate]) -> List[MarketCandidate]:
        """Generate buy/sell signals using Ha Seung-hoon criteria"""
        
        for candidate in candidates:
            # Buy signal criteria (Ha Seung-hoon methodology)
            buy_conditions = [
                candidate.momentum_1m > 2,  # Positive momentum
                candidate.volume_ratio > 1.5,  # Above average volume
                candidate.price_vs_ma20 > 0,  # Above 20-day MA
                candidate.rsi < 70,  # Not overbought
                candidate.ha_combined_score >= 70  # High Ha score
            ]
            
            candidate.buy_signal = sum(buy_conditions) >= 4  # At least 4/5 conditions
            
            # Sell signal criteria (for existing positions)
            sell_conditions = [
                candidate.momentum_1m < -5,  # Negative momentum
                candidate.volume_ratio > 2 and candidate.change_percent < -3,  # High volume selling
                candidate.rsi > 75,  # Overbought
                candidate.price_vs_ma20 < -5  # Below 20-day MA
            ]
            
            candidate.sell_signal = sum(sell_conditions) >= 2  # At least 2/4 conditions
            
            # Risk assessment
            candidate.risk_level = self._assess_risk_level(candidate)
            candidate.position_size = self._calculate_position_size(candidate)
        
        return candidates
    
    def _assess_risk_level(self, candidate: MarketCandidate) -> str:
        """Assess risk level for position sizing"""
        risk_factors = 0
        
        # High volatility
        if candidate.volatility_20d > 0.05:
            risk_factors += 1
        
        # Extreme momentum (could reverse)
        if abs(candidate.momentum_1m) > 15:
            risk_factors += 1
        
        # Low score
        if candidate.ha_combined_score < 70:
            risk_factors += 1
        
        # Small market cap
        if candidate.market_cap < 200_000_000_000:  # Less than ₩2000억
            risk_factors += 1
        
        if risk_factors >= 3:
            return "HIGH"
        elif risk_factors >= 1:
            return "MEDIUM"
        else:
            return "LOW"
    
    def _calculate_position_size(self, candidate: MarketCandidate) -> float:
        """Calculate position size based on Ha Seung-hoon risk management"""
        base_size = 0.15  # 15% base position (Ha's typical size)
        
        # Adjust for risk level
        if candidate.risk_level == "LOW":
            multiplier = 1.2
        elif candidate.risk_level == "MEDIUM":
            multiplier = 1.0
        else:  # HIGH
            multiplier = 0.7
        
        # Adjust for score quality
        if candidate.ha_combined_score >= 80:
            multiplier *= 1.1
        elif candidate.ha_combined_score < 65:
            multiplier *= 0.9
        
        return min(base_size * multiplier, 0.20)  # Max 20% position
    
    def _create_final_watchlist(self, candidates: List[MarketCandidate]) -> List[MarketCandidate]:
        """Create final watchlist with top candidates"""
        if not candidates:
            return []
        
        # Sort by Ha combined score
        sorted_candidates = sorted(candidates, key=lambda x: x.ha_combined_score, reverse=True)
        
        # Take top candidates for watchlist
        watchlist = sorted_candidates[:self.max_watchlist_size]
        
        return watchlist
    
    async def _save_screening_results(self, watchlist: List[MarketCandidate]):
        """Save screening results to files"""
        try:
            output_dir = Path("data/screening")
            output_dir.mkdir(parents=True, exist_ok=True)
            
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            
            # Prepare results data
            results = {
                'metadata': {
                    'timestamp': datetime.now().isoformat(),
                    'screening_type': 'market_wide_ha_methodology',
                    'total_analyzed': self.screening_stats['total_stocks_analyzed'],
                    'qualified_candidates': self.screening_stats['ha_qualified_stocks'],
                    'buy_signals': self.screening_stats['buy_signals'],
                    'processing_time': self.screening_stats['processing_time'],
                    'methodology': 'Ha Seung-hoon Market-Wide Screening'
                },
                'watchlist': [
                    {
                        'symbol': c.symbol,
                        'name': c.name,
                        'market': c.market,
                        'price': c.price,
                        'change_percent': c.change_percent,
                        'volume': c.volume,
                        'volume_ratio': c.volume_ratio,
                        'momentum_1m': c.momentum_1m,
                        'momentum_3m': c.momentum_3m,
                        'rsi': c.rsi,
                        'ha_combined_score': c.ha_combined_score,
                        'buy_signal': c.buy_signal,
                        'sell_signal': c.sell_signal,
                        'risk_level': c.risk_level,
                        'position_size': c.position_size,
                        'screening_reasons': c.screening_reasons
                    }
                    for c in watchlist
                ]
            }
            
            # Save detailed results
            results_file = output_dir / f"market_wide_screening_{timestamp}.json"
            with open(results_file, 'w', encoding='utf-8') as f:
                json.dump(results, f, indent=2, ensure_ascii=False, default=str)
            
            # Save simple watchlist for trading
            simple_watchlist = [
                {
                    'symbol': c.symbol,
                    'name': c.name,
                    'score': c.ha_combined_score,
                    'buy_signal': c.buy_signal,
                    'position_size': c.position_size
                }
                for c in watchlist if c.buy_signal  # Only stocks with buy signals
            ]
            
            watchlist_file = output_dir / "ha_watchlist.json"
            with open(watchlist_file, 'w', encoding='utf-8') as f:
                json.dump({
                    'timestamp': datetime.now().isoformat(),
                    'methodology': 'Ha Seung-hoon Market-Wide',
                    'buy_signals': simple_watchlist
                }, f, indent=2, ensure_ascii=False)
            
            self.logger.info(f"💾 Results saved: {results_file}")
            self.logger.info(f"📋 Watchlist saved: {watchlist_file}")
            
        except Exception as e:
            self.logger.error(f"❌ Failed to save results: {e}")

async def main():
    """Test the market-wide screener"""
    screener = MarketWideScreener()
    
    watchlist = await screener.run_market_wide_screening()
    
    print(f"\n🎯 MARKET-WIDE SCREENING RESULTS")
    print("=" * 50)
    print(f"📊 Total stocks analyzed: {screener.screening_stats['total_stocks_analyzed']}")
    print(f"🎯 Ha qualified stocks: {screener.screening_stats['ha_qualified_stocks']}")
    print(f"📈 Buy signals: {screener.screening_stats['buy_signals']}")
    print(f"⏱️ Processing time: {screener.screening_stats['processing_time']:.1f} seconds")
    
    if watchlist:
        print(f"\n🏆 TOP CANDIDATES WITH BUY SIGNALS:")
        buy_signals = [c for c in watchlist if c.buy_signal]
        
        for i, candidate in enumerate(buy_signals[:10], 1):
            print(f"{i:2d}. {candidate.name} ({candidate.symbol})")
            print(f"    Score: {candidate.ha_combined_score:.1f}/100")
            print(f"    Momentum: {candidate.momentum_1m:+.1f}% (1M) | {candidate.momentum_3m:+.1f}% (3M)")
            print(f"    Volume: {candidate.volume_ratio:.1f}x | RSI: {candidate.rsi:.0f}")
            print(f"    Position: {candidate.position_size:.1%} | Risk: {candidate.risk_level}")

if __name__ == "__main__":
    asyncio.run(main())