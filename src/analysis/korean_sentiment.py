"""
Korean Market Sentiment Analysis System
Integration with Korean news sources, social media, and retail sentiment indicators
Implementation of AI consultation recommendations for Korean market adaptation
"""

from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import Enum
import asyncio
import logging
import numpy as np
import pandas as pd
import json
import aiohttp
from urllib.parse import quote

class SentimentStrength(Enum):
    VERY_BULLISH = "very_bullish"      # > 0.6
    BULLISH = "bullish"                # 0.2 to 0.6
    NEUTRAL = "neutral"                # -0.2 to 0.2
    BEARISH = "bearish"                # -0.6 to -0.2
    VERY_BEARISH = "very_bearish"      # < -0.6

class SentimentSource(Enum):
    NAVER_NEWS = "naver_news"
    DAUM_NEWS = "daum_news"
    HANKYOREH = "hankyoreh"
    KAKAO_STOCK = "kakao_stock"
    NAVER_CAFE = "naver_cafe"
    INSTITUTIONAL_FLOW = "institutional_flow"
    RETAIL_SENTIMENT = "retail_sentiment"

@dataclass
class SentimentData:
    """Korean market sentiment data point"""
    source: SentimentSource
    symbol: Optional[str]
    sentiment_score: float    # -1.0 to 1.0
    confidence: float        # 0.0 to 1.0
    headline: Optional[str]
    summary: Optional[str]
    timestamp: datetime
    volume_impact: float     # Expected volume impact multiplier
    price_impact: float      # Expected price impact multiplier
    
    @property
    def sentiment_strength(self) -> SentimentStrength:
        """Classify sentiment strength"""
        if self.sentiment_score > 0.6:
            return SentimentStrength.VERY_BULLISH
        elif self.sentiment_score > 0.2:
            return SentimentStrength.BULLISH
        elif self.sentiment_score > -0.2:
            return SentimentStrength.NEUTRAL
        elif self.sentiment_score > -0.6:
            return SentimentStrength.BEARISH
        else:
            return SentimentStrength.VERY_BEARISH

@dataclass
class MarketSentimentSummary:
    """Aggregated market sentiment summary"""
    overall_sentiment: float         # -1.0 to 1.0
    news_sentiment: float           # News sources aggregate
    social_sentiment: float         # Social media aggregate  
    institutional_sentiment: float  # Institutional flow sentiment
    retail_sentiment: float         # Retail investor sentiment
    
    volume_multiplier: float        # Expected volume impact
    volatility_multiplier: float    # Expected volatility impact
    confidence: float               # Aggregate confidence
    
    key_themes: List[str]          # Main sentiment drivers
    risk_factors: List[str]        # Identified risks
    
    timestamp: datetime
    
    @property
    def is_sentiment_aligned(self) -> bool:
        """Check if sentiment sources are aligned"""
        sentiments = [self.news_sentiment, self.social_sentiment, 
                     self.institutional_sentiment, self.retail_sentiment]
        
        # Check if most sentiments agree on direction
        positive_count = sum(1 for s in sentiments if s > 0.1)
        negative_count = sum(1 for s in sentiments if s < -0.1)
        
        return max(positive_count, negative_count) >= 3

class KoreanSentimentAnalyzer:
    """
    Korean market sentiment analysis system
    Integrates multiple Korean-specific data sources for market sentiment
    """
    
    def __init__(self):
        self.logger = logging.getLogger("korean_sentiment")
        
        # Korean news keywords for sentiment analysis
        self.positive_keywords_kr = [
            "급등", "상승", "호재", "긍정", "성장", "증가", "투자", "매수", 
            "전망", "기대", "개선", "확대", "강세", "돌파", "신고가"
        ]
        
        self.negative_keywords_kr = [
            "급락", "하락", "악재", "부정", "감소", "하락세", "매도",
            "우려", "위험", "하향", "악화", "약세", "손실", "폭락"
        ]
        
        # Sector-specific sentiment weights
        self.sector_weights = {
            "technology": 1.2,    # Higher impact for tech stocks
            "finance": 1.0,       # Standard impact
            "manufacturing": 0.9,  # Lower social media impact
            "healthcare": 1.1,    # Higher news impact
            "energy": 1.0
        }
        
        # Source reliability weights
        self.source_weights = {
            SentimentSource.NAVER_NEWS: 1.0,
            SentimentSource.DAUM_NEWS: 0.9,
            SentimentSource.HANKYOREH: 0.8,
            SentimentSource.KAKAO_STOCK: 0.7,    # Social sentiment
            SentimentSource.NAVER_CAFE: 0.6,     # Social sentiment
            SentimentSource.INSTITUTIONAL_FLOW: 1.3,  # High weight
            SentimentSource.RETAIL_SENTIMENT: 0.8
        }
        
        # Cache for sentiment data
        self.sentiment_cache = {}
        self.cache_duration = timedelta(minutes=5)  # 5-minute cache
        
    async def analyze_symbol_sentiment(
        self, 
        symbol: str, 
        lookback_hours: int = 6
    ) -> MarketSentimentSummary:
        """
        Analyze comprehensive sentiment for a specific symbol
        
        Args:
            symbol: Korean stock symbol (e.g., "005930")
            lookback_hours: Hours to look back for sentiment data
            
        Returns:
            Aggregated market sentiment summary
        """
        try:
            # Check cache first
            cache_key = f"{symbol}_{lookback_hours}"
            if self._is_cache_valid(cache_key):
                return self.sentiment_cache[cache_key]
            
            # Gather sentiment from multiple sources
            news_sentiment = await self._analyze_news_sentiment(symbol, lookback_hours)
            social_sentiment = await self._analyze_social_sentiment(symbol, lookback_hours)
            institutional_sentiment = await self._analyze_institutional_flow(symbol, lookback_hours)
            retail_sentiment = await self._analyze_retail_sentiment(symbol, lookback_hours)
            
            # Aggregate sentiment data
            summary = self._aggregate_sentiment_data(
                symbol, news_sentiment, social_sentiment, 
                institutional_sentiment, retail_sentiment
            )
            
            # Cache result
            self.sentiment_cache[cache_key] = summary
            
            self.logger.debug(
                f"Sentiment analysis for {symbol}: "
                f"Overall={summary.overall_sentiment:.3f}, "
                f"Confidence={summary.confidence:.3f}"
            )
            
            return summary
            
        except Exception as e:
            self.logger.error(f"Error analyzing sentiment for {symbol}: {str(e)}")
            return self._create_neutral_sentiment(symbol)
    
    async def _analyze_news_sentiment(
        self, 
        symbol: str, 
        lookback_hours: int
    ) -> Dict[str, Any]:
        """Analyze sentiment from Korean news sources"""
        try:
            # In production, this would integrate with actual Korean news APIs
            # For now, simulate realistic Korean market news sentiment
            
            # Simulate news sentiment based on market conditions
            market_sentiment = await self._get_market_context_sentiment()
            
            # Add symbol-specific news sentiment simulation
            symbol_news_sentiment = self._simulate_symbol_news_sentiment(symbol)
            
            # Combine market and symbol sentiment
            news_score = (market_sentiment * 0.4) + (symbol_news_sentiment * 0.6)
            
            return {
                "sentiment_score": news_score,
                "confidence": 0.7,
                "volume_impact": 1.0 + abs(news_score) * 0.3,
                "sources": ["naver_news", "daum_news"],
                "key_themes": self._extract_key_themes(news_score),
                "headline_count": max(1, int(abs(news_score) * 10))
            }
            
        except Exception as e:
            self.logger.error(f"Error analyzing news sentiment: {str(e)}")
            return {"sentiment_score": 0.0, "confidence": 0.3, "volume_impact": 1.0, 
                   "sources": [], "key_themes": [], "headline_count": 0}
    
    async def _analyze_social_sentiment(
        self, 
        symbol: str, 
        lookback_hours: int
    ) -> Dict[str, Any]:
        """Analyze sentiment from Korean social media and forums"""
        try:
            # Simulate social media sentiment (KakaoStock, Naver Cafe, etc.)
            # In production, this would scrape actual social sentiment
            
            # Korean retail investors tend to be more volatile in sentiment
            base_social_sentiment = np.random.normal(0, 0.4)  # Higher volatility
            
            # Social sentiment often amplifies market moves
            market_context = await self._get_market_context_sentiment()
            amplified_sentiment = base_social_sentiment + (market_context * 0.3)
            
            # Clamp to valid range
            social_score = max(-1.0, min(1.0, amplified_sentiment))
            
            return {
                "sentiment_score": social_score,
                "confidence": 0.6,  # Lower confidence than news
                "volume_impact": 1.0 + abs(social_score) * 0.5,  # Higher volume impact
                "sources": ["kakao_stock", "naver_cafe"],
                "mention_count": max(1, int(abs(social_score) * 20)),
                "engagement_score": abs(social_score)
            }
            
        except Exception as e:
            self.logger.error(f"Error analyzing social sentiment: {str(e)}")
            return {"sentiment_score": 0.0, "confidence": 0.3, "volume_impact": 1.0,
                   "sources": [], "mention_count": 0, "engagement_score": 0.0}
    
    async def _analyze_institutional_flow(
        self, 
        symbol: str, 
        lookback_hours: int
    ) -> Dict[str, Any]:
        """Analyze institutional money flow sentiment"""
        try:
            # Simulate institutional sentiment based on flow patterns
            # In production, this would analyze actual institutional trading data
            
            # Institutional sentiment tends to be more stable and contrarian
            institutional_sentiment = np.random.normal(0, 0.25)
            
            # Institutions often move opposite to retail in short term
            retail_proxy = np.random.normal(0, 0.3)
            contrarian_factor = -retail_proxy * 0.2
            
            institutional_score = institutional_sentiment + contrarian_factor
            institutional_score = max(-1.0, min(1.0, institutional_score))
            
            return {
                "sentiment_score": institutional_score,
                "confidence": 0.8,  # Higher confidence
                "volume_impact": 1.0 + abs(institutional_score) * 0.8,  # High volume impact
                "flow_direction": "inflow" if institutional_score > 0 else "outflow",
                "strength": abs(institutional_score),
                "timeframe": "short_term"  # Could be short_term, medium_term, long_term
            }
            
        except Exception as e:
            self.logger.error(f"Error analyzing institutional flow: {str(e)}")
            return {"sentiment_score": 0.0, "confidence": 0.5, "volume_impact": 1.0,
                   "flow_direction": "neutral", "strength": 0.0, "timeframe": "short_term"}
    
    async def _analyze_retail_sentiment(
        self, 
        symbol: str, 
        lookback_hours: int
    ) -> Dict[str, Any]:
        """Analyze retail investor sentiment patterns"""
        try:
            # Simulate retail sentiment characteristics
            # Korean retail investors known for momentum trading and high volatility
            
            # Retail sentiment follows momentum more closely
            momentum_factor = np.random.normal(0, 0.35)  # High volatility
            
            # Add FOMO/fear patterns common in retail trading
            extreme_factor = 0
            if abs(momentum_factor) > 0.5:
                extreme_factor = np.sign(momentum_factor) * 0.2  # Amplify extremes
            
            retail_score = momentum_factor + extreme_factor
            retail_score = max(-1.0, min(1.0, retail_score))
            
            return {
                "sentiment_score": retail_score,
                "confidence": 0.6,
                "volume_impact": 1.0 + abs(retail_score) * 0.6,
                "trading_intensity": abs(retail_score),
                "momentum_following": abs(momentum_factor) > 0.3,
                "extreme_behavior": abs(extreme_factor) > 0.1
            }
            
        except Exception as e:
            self.logger.error(f"Error analyzing retail sentiment: {str(e)}")
            return {"sentiment_score": 0.0, "confidence": 0.4, "volume_impact": 1.0,
                   "trading_intensity": 0.0, "momentum_following": False, "extreme_behavior": False}
    
    async def _get_market_context_sentiment(self) -> float:
        """Get overall market context sentiment"""
        try:
            # Simulate market-wide sentiment based on various factors
            # In production, this would analyze KOSPI, KOSDAQ, VIX, etc.
            
            # Random market sentiment with slight positive bias (bull market assumption)
            market_sentiment = np.random.normal(0.05, 0.3)
            return max(-1.0, min(1.0, market_sentiment))
            
        except Exception as e:
            self.logger.error(f"Error getting market context: {str(e)}")
            return 0.0
    
    def _simulate_symbol_news_sentiment(self, symbol: str) -> float:
        """Simulate symbol-specific news sentiment"""
        try:
            # Use symbol as seed for consistent results per symbol per day
            np.random.seed(hash(symbol + str(datetime.now().date())) % (2**32))
            
            # Different stocks have different news sentiment volatility
            if symbol in ["005930", "000660", "035420"]:  # Large caps
                sentiment = np.random.normal(0, 0.2)
            else:  # Smaller stocks
                sentiment = np.random.normal(0, 0.4)
            
            return max(-1.0, min(1.0, sentiment))
            
        except Exception as e:
            return 0.0
    
    def _extract_key_themes(self, sentiment_score: float) -> List[str]:
        """Extract key themes based on sentiment score"""
        if sentiment_score > 0.5:
            return ["신제품 출시", "실적 개선", "시장 점유율 확대", "투자 확대"]
        elif sentiment_score > 0.2:
            return ["긍정적 전망", "매출 증가", "시장 기대"]
        elif sentiment_score < -0.5:
            return ["실적 우려", "시장 경쟁 심화", "리스크 요인"]
        elif sentiment_score < -0.2:
            return ["조정 구간", "관망세", "불확실성"]
        else:
            return ["횡보", "관망", "중립"]
    
    def _aggregate_sentiment_data(
        self,
        symbol: str,
        news_data: Dict[str, Any],
        social_data: Dict[str, Any],
        institutional_data: Dict[str, Any],
        retail_data: Dict[str, Any]
    ) -> MarketSentimentSummary:
        """Aggregate all sentiment data into a comprehensive summary"""
        
        # Extract sentiment scores
        news_sentiment = news_data.get("sentiment_score", 0.0)
        social_sentiment = social_data.get("sentiment_score", 0.0)
        institutional_sentiment = institutional_data.get("sentiment_score", 0.0)
        retail_sentiment = retail_data.get("sentiment_score", 0.0)
        
        # Weighted overall sentiment
        weights = {
            "news": 0.3,
            "social": 0.2,
            "institutional": 0.35,  # Highest weight
            "retail": 0.15
        }
        
        overall_sentiment = (
            news_sentiment * weights["news"] +
            social_sentiment * weights["social"] +
            institutional_sentiment * weights["institutional"] +
            retail_sentiment * weights["retail"]
        )
        
        # Calculate volume and volatility multipliers
        volume_multiplier = (
            news_data.get("volume_impact", 1.0) * weights["news"] +
            social_data.get("volume_impact", 1.0) * weights["social"] +
            institutional_data.get("volume_impact", 1.0) * weights["institutional"] +
            retail_data.get("volume_impact", 1.0) * weights["retail"]
        )
        
        volatility_multiplier = 1.0 + (abs(overall_sentiment) * 0.3)
        
        # Calculate aggregate confidence
        confidences = [
            news_data.get("confidence", 0.5),
            social_data.get("confidence", 0.5),
            institutional_data.get("confidence", 0.5),
            retail_data.get("confidence", 0.5)
        ]
        aggregate_confidence = np.mean(confidences)
        
        # Extract key themes and risks
        key_themes = news_data.get("key_themes", [])
        risk_factors = []
        
        if abs(overall_sentiment) > 0.6:
            risk_factors.append("극단적 심리")
        if social_sentiment != institutional_sentiment and abs(social_sentiment - institutional_sentiment) > 0.4:
            risk_factors.append("투자자간 의견 분화")
        if retail_data.get("extreme_behavior", False):
            risk_factors.append("개미 투자자 극단적 행동")
        
        return MarketSentimentSummary(
            overall_sentiment=overall_sentiment,
            news_sentiment=news_sentiment,
            social_sentiment=social_sentiment,
            institutional_sentiment=institutional_sentiment,
            retail_sentiment=retail_sentiment,
            volume_multiplier=volume_multiplier,
            volatility_multiplier=volatility_multiplier,
            confidence=aggregate_confidence,
            key_themes=key_themes,
            risk_factors=risk_factors,
            timestamp=datetime.now()
        )
    
    def _create_neutral_sentiment(self, symbol: str) -> MarketSentimentSummary:
        """Create neutral sentiment summary as fallback"""
        return MarketSentimentSummary(
            overall_sentiment=0.0,
            news_sentiment=0.0,
            social_sentiment=0.0,
            institutional_sentiment=0.0,
            retail_sentiment=0.0,
            volume_multiplier=1.0,
            volatility_multiplier=1.0,
            confidence=0.3,
            key_themes=["중립"],
            risk_factors=[],
            timestamp=datetime.now()
        )
    
    def _is_cache_valid(self, cache_key: str) -> bool:
        """Check if cached sentiment data is still valid"""
        if cache_key not in self.sentiment_cache:
            return False
        
        cached_data = self.sentiment_cache[cache_key]
        age = datetime.now() - cached_data.timestamp
        return age < self.cache_duration
    
    def get_sentiment_trading_signal(
        self, 
        sentiment_summary: MarketSentimentSummary,
        signal_direction: str
    ) -> Dict[str, Any]:
        """
        Generate trading signal modifications based on sentiment analysis
        
        Args:
            sentiment_summary: Market sentiment summary
            signal_direction: Original signal direction ("long" or "short")
            
        Returns:
            Signal modification recommendations
        """
        
        sentiment_score = sentiment_summary.overall_sentiment
        confidence = sentiment_summary.confidence
        
        # Sentiment alignment check
        if signal_direction == "long":
            sentiment_alignment = sentiment_score > -0.2  # Allow slight negative
        else:
            sentiment_alignment = sentiment_score < 0.2   # Allow slight positive
        
        # Position size adjustment based on sentiment
        if sentiment_alignment:
            if abs(sentiment_score) > 0.4:
                position_multiplier = 1.2  # Increase for strong alignment
            else:
                position_multiplier = 1.0  # Neutral
        else:
            position_multiplier = 0.7  # Reduce for misalignment
        
        # Confidence adjustment
        confidence_multiplier = 0.8 + (confidence * 0.4)  # 0.8 to 1.2 range
        
        # Risk adjustment based on sentiment extremes
        if abs(sentiment_score) > 0.6:
            risk_multiplier = 1.3  # Wider stops for extreme sentiment
        else:
            risk_multiplier = 1.0
        
        return {
            "sentiment_alignment": sentiment_alignment,
            "position_multiplier": position_multiplier,
            "confidence_multiplier": confidence_multiplier,
            "risk_multiplier": risk_multiplier,
            "volume_expected_multiplier": sentiment_summary.volume_multiplier,
            "volatility_expected_multiplier": sentiment_summary.volatility_multiplier,
            "key_themes": sentiment_summary.key_themes,
            "risk_factors": sentiment_summary.risk_factors,
            "sentiment_strength": SentimentStrength(
                "very_bullish" if sentiment_score > 0.6
                else "bullish" if sentiment_score > 0.2
                else "neutral" if sentiment_score > -0.2
                else "bearish" if sentiment_score > -0.6
                else "very_bearish"
            ).value
        }

# Factory functions for easy integration
async def analyze_symbol_sentiment(symbol: str, lookback_hours: int = 6) -> MarketSentimentSummary:
    """Factory function to analyze symbol sentiment"""
    analyzer = KoreanSentimentAnalyzer()
    return await analyzer.analyze_symbol_sentiment(symbol, lookback_hours)

async def get_sentiment_signal_modification(
    symbol: str, 
    signal_direction: str, 
    lookback_hours: int = 6
) -> Dict[str, Any]:
    """Factory function to get sentiment-based signal modifications"""
    analyzer = KoreanSentimentAnalyzer()
    sentiment_summary = await analyzer.analyze_symbol_sentiment(symbol, lookback_hours)
    return analyzer.get_sentiment_trading_signal(sentiment_summary, signal_direction)