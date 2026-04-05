#!/usr/bin/env python3
"""
Professional Korean Market Screener
Based on institutional-grade Korean trading criteria
Implements comprehensive market health, sector leadership, and stock selection methodology
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import requests
import json
from typing import Dict, List, Optional, Tuple
import logging
from dataclasses import dataclass

@dataclass
class MarketHealthMetrics:
    """Market health assessment metrics"""
    kospi_ma_position: float  # Position relative to moving averages
    kosdaq_ma_position: float
    trading_volume_kospi: float  # Daily trading volume in trillion KRW
    trading_volume_kosdaq: float
    deposit_money: float  # 예탁금 in trillion KRW
    credit_balance_kosdaq: float  # 신용잔고 in trillion KRW
    market_health_score: int  # 0-100 score

@dataclass
class StockMetrics:
    """Individual stock screening metrics"""
    symbol: str
    name: str
    
    # Price & Technical
    current_price: float
    ma20_position: float  # % above/below MA20
    ma60_position: float  # % above/below MA60
    ma120_position: float  # % above/below MA120
    ma240_position: float  # % above/below MA240
    
    # Volume & Momentum
    volume_ratio: float  # Current volume vs average
    rs_index: float  # Relative strength vs market
    price_momentum_1m: float
    price_momentum_3m: float
    
    # Fundamentals
    market_cap: float  # in billion KRW
    operating_margin: float
    eps_growth: float  # EPS growth rate
    revenue_growth: float  # Revenue growth rate
    debt_ratio: float
    roe: float
    
    # Market Position
    new_high_distance: float  # % from 52-week high
    new_low_distance: float  # % from 52-week low
    breakout_level: str  # "52w_high", "3m_high", "box_breakout", etc.
    
    # Supply & Demand
    foreign_ownership: float  # % foreign ownership
    foreign_net_buying: float  # Recent foreign net buying
    institutional_net_buying: float
    
    # Theme & Catalyst
    sector: str
    theme_strength: int  # 0-100 theme momentum score
    news_catalyst: bool
    
    # Final Scores
    technical_score: int  # 0-100
    fundamental_score: int  # 0-100
    momentum_score: int  # 0-100
    total_score: int  # 0-100

class ProfessionalKoreanScreener:
    """Professional-grade Korean market screener"""
    
    def __init__(self):
        self.logger = self._setup_logging()
        
        # Market Health Thresholds (장세확인)
        self.market_health_weights = {
            'above_ma20': 100,
            'between_ma20_ma60': 50,
            'below_ma60': 20,
            'above_ma120': 10,
            'below_ma240': 5
        }
        
        # Trading Volume Thresholds (거래대금)
        self.volume_thresholds = {
            'kospi_excellent': 12_000_000_000_000,  # 12조 이상
            'kospi_normal': 10_000_000_000_000,     # 10조 기준
            'kospi_weak': 7_000_000_000_000,        # 7조 이하
            'deposit_healthy': 65_000_000_000_000,   # 예탁금 65조 이상
            'deposit_weak': 55_000_000_000_000,      # 55조 이하
            'credit_overheated': 9_000_000_000_000,  # 신용잔고 9조 이상
            'credit_weak': 7_000_000_000_000         # 7조 이하
        }
        
        # Stock Selection Criteria (종목선정기준)
        self.stock_criteria = {
            'min_market_cap': 90_000_000_000,        # 900억 이상
            'min_trading_value': 100_000_000_000,    # 1000억 이상 거래대금
            'preferred_trading_value': 500_000_000_000,  # 5000억 선호
            'min_foreign_ownership': 0.03,            # 외인지분 3% 이상
            'min_foreign_daily_buying': 5_000_000_000, # 일평균 50억 이상
            'max_debt_ratio': 0.5,                   # 부채비율 50% 이하
            'min_retention_ratio': 3.0,              # 유보율 300% 이상
            'min_eps_growth': 0.3,                   # EPS 30% 이상 증가
            'min_revenue_growth': 0.3,               # 매출 30% 이상 증가
            'new_high_range': (0.05, 0.25),         # 52주 신고가 5-25% 범위
            'min_low_distance': 0.30                 # 52주 신저가 대비 30% 이상
        }
        
        # Sector Classifications (주도섹터)
        self.sector_map = {
            'Technology': ['005930', '000660', '035420', '035720', '006400'],
            'Healthcare': ['207940', '068270', '326030', '145020'],
            'Chemical': ['051910', '009830', '011170'],
            'Automotive': ['012330', '005380', '000270'],
            'Financial': ['055550', '086790', '323410'],
            'Industrial': ['028260', '010140', '267250'],
            'Consumer': ['097950', '271560', '018880'],
            'Energy': ['010950', '267270', '078930']
        }
    
    def _setup_logging(self):
        """Setup logging for screener"""
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(levelname)s - %(message)s'
        )
        return logging.getLogger(__name__)
    
    def assess_market_health(self, market_data: pd.DataFrame) -> MarketHealthMetrics:
        """
        장세확인 - Comprehensive market health assessment
        """
        self.logger.info("📊 Assessing market health (장세확인)...")
        
        # Calculate KOSPI position relative to moving averages
        kospi_data = market_data[market_data['symbol'] == 'KOSPI'].tail(240)
        kosdaq_data = market_data[market_data['symbol'] == 'KOSDAQ'].tail(240)
        
        if len(kospi_data) < 240:
            self.logger.warning("Insufficient market data for full assessment")
            return self._default_market_health()
        
        # Calculate moving averages
        kospi_current = kospi_data['close'].iloc[-1]
        kospi_ma20 = kospi_data['close'].tail(20).mean()
        kospi_ma60 = kospi_data['close'].tail(60).mean()
        kospi_ma120 = kospi_data['close'].tail(120).mean()
        kospi_ma240 = kospi_data['close'].tail(240).mean()
        
        # Determine market position score
        market_score = 0
        
        if kospi_current > kospi_ma20:
            market_score += self.market_health_weights['above_ma20']
        elif kospi_current > kospi_ma60:
            market_score += self.market_health_weights['between_ma20_ma60']
        elif kospi_current > kospi_ma120:
            market_score += self.market_health_weights['above_ma120']
        elif kospi_current < kospi_ma240:
            market_score += self.market_health_weights['below_ma240']
        else:
            market_score += self.market_health_weights['below_ma60']
        
        # Simulate trading volume data (in production, get from real API)
        trading_volume_kospi = np.random.uniform(8e12, 15e12)  # 8-15조
        trading_volume_kosdaq = np.random.uniform(3e12, 8e12)   # 3-8조
        
        # Volume score adjustment
        if trading_volume_kospi >= self.volume_thresholds['kospi_excellent']:
            volume_multiplier = 1.0
        elif trading_volume_kospi >= self.volume_thresholds['kospi_normal']:
            volume_multiplier = 0.8
        else:
            volume_multiplier = 0.1
        
        final_score = int(market_score * volume_multiplier)
        
        return MarketHealthMetrics(
            kospi_ma_position=(kospi_current - kospi_ma20) / kospi_ma20,
            kosdaq_ma_position=0.02,  # Simulated
            trading_volume_kospi=trading_volume_kospi,
            trading_volume_kosdaq=trading_volume_kosdaq,
            deposit_money=np.random.uniform(55e12, 70e12),  # 예탁금
            credit_balance_kosdaq=np.random.uniform(6e12, 10e12),  # 신용잔고
            market_health_score=final_score
        )
    
    def _default_market_health(self) -> MarketHealthMetrics:
        """Default market health when data is insufficient"""
        return MarketHealthMetrics(
            kospi_ma_position=0.02,
            kosdaq_ma_position=0.01,
            trading_volume_kospi=10e12,
            trading_volume_kosdaq=5e12,
            deposit_money=60e12,
            credit_balance_kosdaq=8e12,
            market_health_score=50
        )
    
    def identify_leading_sectors(self, stock_data: pd.DataFrame) -> Dict[str, Dict]:
        """
        주도섹터 확인 - Identify leading sectors and stocks
        """
        self.logger.info("🎯 Identifying leading sectors (주도섹터)...")
        
        sector_performance = {}
        
        for sector, symbols in self.sector_map.items():
            sector_stocks = []
            
            for symbol in symbols:
                symbol_data = stock_data[stock_data['symbol'] == symbol].tail(20)
                if len(symbol_data) >= 20:
                    current_price = symbol_data['close'].iloc[-1]
                    price_20d_ago = symbol_data['close'].iloc[0]
                    momentum = (current_price - price_20d_ago) / price_20d_ago
                    
                    # Check for new highs
                    max_price_60d = symbol_data['close'].tail(60).max() if len(symbol_data) >= 60 else current_price
                    is_near_high = current_price >= max_price_60d * 0.95
                    
                    sector_stocks.append({
                        'symbol': symbol,
                        'momentum': momentum,
                        'is_near_high': is_near_high,
                        'current_price': current_price
                    })
            
            if sector_stocks:
                avg_momentum = np.mean([s['momentum'] for s in sector_stocks])
                new_high_count = sum([s['is_near_high'] for s in sector_stocks])
                
                sector_performance[sector] = {
                    'avg_momentum': avg_momentum,
                    'new_high_count': new_high_count,
                    'stock_count': len(sector_stocks),
                    'leadership_score': avg_momentum * 50 + new_high_count * 10,
                    'stocks': sector_stocks
                }
        
        # Sort sectors by leadership score
        sorted_sectors = sorted(sector_performance.items(), 
                              key=lambda x: x[1]['leadership_score'], 
                              reverse=True)
        
        return dict(sorted_sectors)
    
    def calculate_comprehensive_stock_score(self, symbol: str, stock_data: pd.DataFrame, 
                                         market_health: MarketHealthMetrics) -> StockMetrics:
        """
        종목 종합 평가 - Comprehensive stock evaluation
        """
        
        symbol_data = stock_data[stock_data['symbol'] == symbol].tail(240)
        if len(symbol_data) < 60:
            return None
        
        current = symbol_data.iloc[-1]
        
        # Technical Analysis (차트 분석)
        technical_score = self._calculate_technical_score(symbol_data)
        
        # Fundamental Analysis (펀더멘탈)
        fundamental_score = self._calculate_fundamental_score(symbol)
        
        # Momentum Analysis (모멘텀)
        momentum_score = self._calculate_momentum_score(symbol_data)
        
        # Supply & Demand (수급)
        supply_demand_score = self._calculate_supply_demand_score(symbol)
        
        # News & Catalyst (재료)
        catalyst_score = self._calculate_catalyst_score(symbol)
        
        # Calculate moving averages
        ma20 = symbol_data['close'].tail(20).mean()
        ma60 = symbol_data['close'].tail(60).mean()
        ma120 = symbol_data['close'].tail(120).mean()
        ma240 = symbol_data['close'].tail(240).mean()
        
        # Volume analysis
        avg_volume = symbol_data['volume'].tail(20).mean()
        volume_ratio = current['volume'] / avg_volume
        
        # Price momentum
        momentum_1m = (current['close'] - symbol_data['close'].iloc[-20]) / symbol_data['close'].iloc[-20]
        momentum_3m = (current['close'] - symbol_data['close'].iloc[-60]) / symbol_data['close'].iloc[-60]
        
        # 52-week high/low analysis
        high_52w = symbol_data['high'].max()
        low_52w = symbol_data['low'].min()
        new_high_distance = (high_52w - current['close']) / high_52w
        new_low_distance = (current['close'] - low_52w) / low_52w
        
        # Determine breakout level
        breakout_level = self._determine_breakout_level(symbol_data, current['close'])
        
        # Calculate final score
        total_score = int(
            technical_score * 0.3 +
            fundamental_score * 0.25 +
            momentum_score * 0.25 +
            supply_demand_score * 0.15 +
            catalyst_score * 0.05
        )
        
        # Market health adjustment
        if market_health.market_health_score < 30:
            total_score = int(total_score * 0.7)  # Reduce scores in bad market
        elif market_health.market_health_score > 80:
            total_score = int(total_score * 1.1)  # Boost scores in good market
        
        return StockMetrics(
            symbol=symbol,
            name=self._get_stock_name(symbol),
            current_price=current['close'],
            ma20_position=(current['close'] - ma20) / ma20,
            ma60_position=(current['close'] - ma60) / ma60,
            ma120_position=(current['close'] - ma120) / ma120,
            ma240_position=(current['close'] - ma240) / ma240,
            volume_ratio=volume_ratio,
            rs_index=self._calculate_rs_index(symbol_data),
            price_momentum_1m=momentum_1m,
            price_momentum_3m=momentum_3m,
            market_cap=self._get_market_cap(symbol),
            operating_margin=self._get_operating_margin(symbol),
            eps_growth=self._get_eps_growth(symbol),
            revenue_growth=self._get_revenue_growth(symbol),
            debt_ratio=self._get_debt_ratio(symbol),
            roe=self._get_roe(symbol),
            new_high_distance=new_high_distance,
            new_low_distance=new_low_distance,
            breakout_level=breakout_level,
            foreign_ownership=self._get_foreign_ownership(symbol),
            foreign_net_buying=self._get_foreign_net_buying(symbol),
            institutional_net_buying=self._get_institutional_net_buying(symbol),
            sector=self._get_sector(symbol),
            theme_strength=self._get_theme_strength(symbol),
            news_catalyst=self._has_news_catalyst(symbol),
            technical_score=technical_score,
            fundamental_score=fundamental_score,
            momentum_score=momentum_score,
            total_score=min(100, total_score)
        )
    
    def _calculate_technical_score(self, symbol_data: pd.DataFrame) -> int:
        """Calculate technical analysis score"""
        score = 0
        current = symbol_data.iloc[-1]
        
        # Moving average alignment (정배열)
        ma20 = symbol_data['close'].tail(20).mean()
        ma60 = symbol_data['close'].tail(60).mean()
        ma120 = symbol_data['close'].tail(120).mean()
        
        if current['close'] > ma20 > ma60 > ma120:
            score += 30  # Perfect alignment
        elif current['close'] > ma20 > ma60:
            score += 20
        elif current['close'] > ma20:
            score += 10
        
        # Volume trend
        recent_volume = symbol_data['volume'].tail(10).mean()
        older_volume = symbol_data['volume'].tail(30).head(20).mean()
        
        if recent_volume > older_volume * 1.5:
            score += 20  # Strong volume increase
        elif recent_volume > older_volume * 1.2:
            score += 15
        elif recent_volume > older_volume:
            score += 10
        
        # Price pattern (패턴)
        price_volatility = symbol_data['close'].tail(20).std() / symbol_data['close'].tail(20).mean()
        if price_volatility < 0.03:  # Low volatility = consolidation
            score += 15
        
        # Breakout confirmation
        recent_high = symbol_data['high'].tail(5).max()
        previous_resistance = symbol_data['high'].tail(60).head(55).max()
        
        if recent_high > previous_resistance * 1.02:  # 2% breakout
            score += 25
        
        return min(100, score)
    
    def _calculate_fundamental_score(self, symbol: str) -> int:
        """Calculate fundamental analysis score"""
        # Simulated fundamental data (in production, get from financial APIs)
        
        market_cap = np.random.uniform(500, 50000)  # Billion KRW
        eps_growth = np.random.uniform(-0.2, 0.8)   # -20% to 80%
        revenue_growth = np.random.uniform(-0.1, 0.6)  # -10% to 60%
        debt_ratio = np.random.uniform(0.1, 0.8)    # 10% to 80%
        roe = np.random.uniform(0.05, 0.25)         # 5% to 25%
        
        score = 0
        
        # Market cap requirement
        if market_cap >= 900:  # 900억 이상
            score += 15
        
        # EPS growth (3분기 이상 30% 증가)
        if eps_growth >= 0.30:
            score += 25
        elif eps_growth >= 0.15:
            score += 15
        elif eps_growth > 0:
            score += 5
        
        # Revenue growth
        if revenue_growth >= 0.30:
            score += 20
        elif revenue_growth >= 0.15:
            score += 10
        
        # Debt ratio (부채비율)
        if debt_ratio <= 0.30:
            score += 20  # 30% 이하 적정
        elif debt_ratio <= 0.50:
            score += 10
        elif debt_ratio > 0.50:
            score -= 10  # 50% 이상 위험
        
        # ROE
        if roe >= 0.15:
            score += 20
        elif roe >= 0.10:
            score += 10
        
        return max(0, min(100, score))
    
    def _calculate_momentum_score(self, symbol_data: pd.DataFrame) -> int:
        """Calculate momentum score"""
        score = 0
        current = symbol_data.iloc[-1]
        
        # 1-month momentum
        if len(symbol_data) >= 20:
            momentum_1m = (current['close'] - symbol_data['close'].iloc[-20]) / symbol_data['close'].iloc[-20]
            
            if momentum_1m > 0.20:
                score += 30
            elif momentum_1m > 0.10:
                score += 20
            elif momentum_1m > 0.05:
                score += 10
        
        # 3-month momentum
        if len(symbol_data) >= 60:
            momentum_3m = (current['close'] - symbol_data['close'].iloc[-60]) / symbol_data['close'].iloc[-60]
            
            if momentum_3m > 0.30:
                score += 25
            elif momentum_3m > 0.15:
                score += 15
            elif momentum_3m > 0.05:
                score += 5
        
        # Relative strength vs market
        rs_index = self._calculate_rs_index(symbol_data)
        if rs_index > 80:  # IBD 80 이상
            score += 25
        elif rs_index > 70:
            score += 15
        elif rs_index > 60:
            score += 10
        
        # 52-week high proximity (52주 신고가 부근 5-25%)
        high_52w = symbol_data['high'].max()
        distance_from_high = (high_52w - current['close']) / high_52w
        
        if 0.05 <= distance_from_high <= 0.25:
            score += 20
        
        return min(100, score)
    
    def _calculate_supply_demand_score(self, symbol: str) -> int:
        """Calculate supply & demand score (수급)"""
        # Simulated supply/demand data
        
        foreign_ownership = np.random.uniform(0.01, 0.30)  # 1-30%
        foreign_net_buying = np.random.uniform(-10, 20)    # Billion KRW
        institutional_net_buying = np.random.uniform(-5, 15)  # Billion KRW
        
        score = 0
        
        # Foreign ownership (외인지분 3% 이상)
        if foreign_ownership >= 0.03:
            score += 20
        
        # Foreign buying strength (일평균 50억 이상)
        if foreign_net_buying >= 5:
            score += 25
        elif foreign_net_buying > 0:
            score += 10
        
        # Institutional buying
        if institutional_net_buying > 0:
            score += 15
        
        # Program buying (simulated)
        program_buying = np.random.choice([True, False], p=[0.3, 0.7])
        if program_buying:
            score += 10
        
        return min(100, score)
    
    def _calculate_catalyst_score(self, symbol: str) -> int:
        """Calculate news/catalyst score (재료)"""
        # Simulated catalyst analysis
        
        has_recent_news = np.random.choice([True, False], p=[0.4, 0.6])
        theme_strength = np.random.randint(0, 100)
        is_theme_leader = np.random.choice([True, False], p=[0.2, 0.8])
        
        score = 0
        
        if has_recent_news:
            score += 20
        
        if theme_strength > 70:
            score += 25
        elif theme_strength > 50:
            score += 15
        
        if is_theme_leader:
            score += 30  # 테마 대장주
        
        return min(100, score)
    
    def _calculate_rs_index(self, symbol_data: pd.DataFrame) -> float:
        """Calculate Relative Strength Index (IBD style)"""
        if len(symbol_data) < 60:
            return 50
        
        # Simplified RS calculation
        stock_return = (symbol_data['close'].iloc[-1] - symbol_data['close'].iloc[-60]) / symbol_data['close'].iloc[-60]
        
        # Simulate market return
        market_return = np.random.uniform(-0.1, 0.2)
        
        relative_performance = stock_return - market_return
        
        # Convert to 0-100 scale
        rs_index = 50 + (relative_performance * 100)
        
        return max(0, min(100, rs_index))
    
    def _determine_breakout_level(self, symbol_data: pd.DataFrame, current_price: float) -> str:
        """Determine breakout level"""
        
        # 52-week high
        high_52w = symbol_data['high'].max()
        if current_price >= high_52w * 0.98:
            return "52w_high_breakout"
        
        # 3-month high
        high_3m = symbol_data['high'].tail(60).max()
        if current_price >= high_3m * 0.98:
            return "3m_high_breakout"
        
        # Box breakout (simplified)
        recent_high = symbol_data['high'].tail(20).max()
        if current_price >= recent_high * 0.98:
            return "box_breakout"
        
        return "no_breakout"
    
    # Utility methods for getting fundamental data (simulated)
    def _get_stock_name(self, symbol: str) -> str:
        name_map = {
            '005930': '삼성전자', '000660': 'SK하이닉스', '035420': 'NAVER',
            '035720': '카카오', '051910': 'LG화학', '006400': '삼성SDI'
        }
        return name_map.get(symbol, f"Stock_{symbol}")
    
    def _get_market_cap(self, symbol: str) -> float:
        return np.random.uniform(1000, 50000)  # Billion KRW
    
    def _get_operating_margin(self, symbol: str) -> float:
        return np.random.uniform(0.05, 0.25)
    
    def _get_eps_growth(self, symbol: str) -> float:
        return np.random.uniform(-0.2, 0.8)
    
    def _get_revenue_growth(self, symbol: str) -> float:
        return np.random.uniform(-0.1, 0.6)
    
    def _get_debt_ratio(self, symbol: str) -> float:
        return np.random.uniform(0.1, 0.8)
    
    def _get_roe(self, symbol: str) -> float:
        return np.random.uniform(0.05, 0.25)
    
    def _get_foreign_ownership(self, symbol: str) -> float:
        return np.random.uniform(0.01, 0.30)
    
    def _get_foreign_net_buying(self, symbol: str) -> float:
        return np.random.uniform(-10, 20)
    
    def _get_institutional_net_buying(self, symbol: str) -> float:
        return np.random.uniform(-5, 15)
    
    def _get_sector(self, symbol: str) -> str:
        for sector, symbols in self.sector_map.items():
            if symbol in symbols:
                return sector
        return "Other"
    
    def _get_theme_strength(self, symbol: str) -> int:
        return np.random.randint(0, 100)
    
    def _has_news_catalyst(self, symbol: str) -> bool:
        return np.random.choice([True, False], p=[0.3, 0.7])
    
    def run_comprehensive_screening(self, market_data: pd.DataFrame) -> Dict:
        """
        Run comprehensive Korean market screening
        """
        self.logger.info("🚀 Starting comprehensive Korean market screening...")
        
        # 1. Market Health Assessment
        market_health = self.assess_market_health(market_data)
        self.logger.info(f"📊 Market Health Score: {market_health.market_health_score}/100")
        
        # 2. Leading Sector Analysis
        leading_sectors = self.identify_leading_sectors(market_data)
        self.logger.info(f"🎯 Leading Sectors Identified: {len(leading_sectors)}")
        
        # 3. Individual Stock Screening
        qualified_stocks = []
        symbols = market_data['symbol'].unique()
        
        for symbol in symbols[:20]:  # Limit for demo
            stock_metrics = self.calculate_comprehensive_stock_score(symbol, market_data, market_health)
            
            if stock_metrics and stock_metrics.total_score >= 60:  # Qualification threshold
                qualified_stocks.append(stock_metrics)
        
        # Sort by total score
        qualified_stocks.sort(key=lambda x: x.total_score, reverse=True)
        
        # 4. Final Filtering (매매고려조건)
        final_candidates = self._apply_final_filters(qualified_stocks, market_health)
        
        return {
            'market_health': market_health,
            'leading_sectors': leading_sectors,
            'qualified_stocks': qualified_stocks,
            'final_candidates': final_candidates,
            'screening_summary': {
                'total_screened': len(symbols),
                'qualified_count': len(qualified_stocks),
                'final_candidates_count': len(final_candidates),
                'market_health_score': market_health.market_health_score
            }
        }
    
    def _apply_final_filters(self, qualified_stocks: List[StockMetrics], 
                           market_health: MarketHealthMetrics) -> List[StockMetrics]:
        """Apply final trading consideration filters (매매고려조건)"""
        
        final_candidates = []
        
        for stock in qualified_stocks:
            # 1. Breakout confirmation (돌파 첫 양봉)
            if stock.breakout_level in ["52w_high_breakout", "3m_high_breakout", "box_breakout"]:
                
                # 2. Volume confirmation (의미있는 거래량)
                if stock.volume_ratio >= 1.5:
                    
                    # 3. Momentum confirmation (상승 재료)
                    if stock.price_momentum_1m > 0.05 and stock.news_catalyst:
                        
                        # 4. Market health consideration
                        if market_health.market_health_score >= 30:
                            
                            # 5. Position in wave analysis (파동 확인)
                            if stock.new_high_distance <= 0.25:  # Not in late stage
                                
                                final_candidates.append(stock)
        
        return final_candidates[:10]  # Top 10 candidates


def main():
    """Demonstration of professional Korean screener"""
    print("🚀 Professional Korean Market Screener")
    print("=" * 60)
    
    # Initialize screener
    screener = ProfessionalKoreanScreener()
    
    # Generate sample market data
    print("📊 Generating sample Korean market data...")
    
    symbols = ['005930', '000660', '035420', '035720', '051910', '006400', 'KOSPI', 'KOSDAQ']
    dates = pd.date_range(start='2024-01-01', end='2024-12-31', freq='D')
    
    market_data = []
    for symbol in symbols:
        base_price = 100000 if symbol not in ['KOSPI', 'KOSDAQ'] else 2500
        current_price = base_price
        
        for date in dates:
            if date.weekday() < 5:  # Weekdays only
                daily_return = np.random.normal(0.001, 0.02)
                current_price *= (1 + daily_return)
                
                market_data.append({
                    'symbol': symbol,
                    'date': date.strftime('%Y-%m-%d'),
                    'open': current_price * 0.99,
                    'high': current_price * 1.02,
                    'low': current_price * 0.98,
                    'close': current_price,
                    'volume': np.random.randint(1000000, 10000000)
                })
    
    market_df = pd.DataFrame(market_data)
    
    # Run comprehensive screening
    print("🔍 Running comprehensive screening...")
    results = screener.run_comprehensive_screening(market_df)
    
    # Display results
    print("\n📊 SCREENING RESULTS")
    print("=" * 60)
    
    print(f"Market Health Score: {results['market_health'].market_health_score}/100")
    print(f"Qualified Stocks: {results['screening_summary']['qualified_count']}")
    print(f"Final Candidates: {results['screening_summary']['final_candidates_count']}")
    
    print("\n🎯 TOP CANDIDATES:")
    for i, stock in enumerate(results['final_candidates'][:5], 1):
        print(f"{i}. {stock.name} ({stock.symbol})")
        print(f"   Score: {stock.total_score}/100")
        print(f"   Breakout: {stock.breakout_level}")
        print(f"   Momentum: {stock.price_momentum_1m:+.1%}")
        print(f"   Volume Ratio: {stock.volume_ratio:.1f}x")
        print()
    
    print("✅ Professional Korean screening complete!")


if __name__ == "__main__":
    main()