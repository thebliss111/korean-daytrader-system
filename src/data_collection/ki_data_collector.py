"""
Korea Investment API Data Collector
- Fetches historical data from KI API
- Populates local database
- Handles rate limiting and error recovery
- Calculates technical indicators
"""

import asyncio
import aiohttp
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
import pandas as pd
import numpy as np
from pathlib import Path
import json

from ..api.korea_investment.rest_client import KoreaInvestmentClient
from ..utils.logger import setup_logger
from .database_manager import HistoricalDataDB


class KIDataCollector:
    """Korea Investment API data collector"""
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.logger = setup_logger("KIDataCollector")
        
        # Initialize KI API client
        api_config = config['api']['korea_investment']
        self.ki_client = KoreaInvestmentClient(
            app_key=api_config['app_key'],
            app_secret=api_config['app_secret'],
            account_no=api_config['account_no'],
            is_paper=api_config['is_paper']
        )
        
        # Initialize database
        self.db = HistoricalDataDB()
        
        # Korean stock universe
        self.korean_stocks = self._get_korean_stock_universe()
        
        # Rate limiting - More conservative to avoid API limits
        self.requests_per_minute = 10  # Very conservative rate limit
        self.request_delay = 60 / self.requests_per_minute  # 6 seconds between requests

    def _get_korean_stock_universe(self) -> Dict[str, str]:
        """Get comprehensive Korean stock universe"""
        return {
            # Large Cap Tech
            '005930': '삼성전자',
            '000660': 'SK하이닉스',
            '035420': 'NAVER',
            '035720': '카카오',
            '018260': 'Samsung SDS',
            '009150': '삼성전기',
            
            # Chemical & Materials
            '051910': 'LG화학',
            '006400': '삼성SDI',
            '373220': 'LG에너지솔루션',
            '066970': 'POSCO케미칼',
            '247540': '에코프로비엠',
            '003670': 'POSCO',
            
            # Bio & Healthcare
            '207940': '삼성바이오로직스',
            '068270': '셀트리온',
            '326030': 'SK바이오팜',
            '145020': 'HuonsQnC',
            '009420': '한올바이오파마',
            
            # Financial
            '055550': '신한지주',
            '105560': 'KB금융',
            '086790': '하나금융지주',
            '000810': '삼성화재',
            '032830': '삼성생명',
            
            # Industrial & Automotive
            '012330': '현대모비스',
            '000270': '기아',
            '005380': '현대차',
            '009540': 'HD한국조선해양',
            
            # Telecom & Utilities
            '017670': 'SK텔레콤',
            '030200': 'KT',
            '096770': 'SK이노베이션',
            
            # Consumer & Retail
            '000120': 'CJ ENM',
            '041510': 'SM엔터테인먼트',
            '323410': '카카오뱅크',
            
            # Construction & Real Estate
            '028260': '삼성물산',
            '000720': '현대건설',
            
            # Gaming & Entertainment
            '293490': '카카오게임즈',
            '251270': '넷마블',
            
            # Additional Growth Stocks
            '240810': '원익IPS',
            '058470': '리노공업',
            '122870': '와이지엔터테인먼트'
        }

    async def collect_all_historical_data(self, start_date: str = None, max_days: int = 1000) -> Dict[str, Any]:
        """Collect historical data for all stocks"""
        if not start_date:
            start_date = (datetime.now() - timedelta(days=max_days)).strftime('%Y-%m-%d')
        
        self.logger.info(f"Starting data collection for {len(self.korean_stocks)} symbols")
        self.logger.info(f"Date range: {start_date} to present")
        
        collection_summary = {
            'start_time': datetime.now(),
            'symbols_processed': 0,
            'symbols_success': 0,
            'symbols_failed': 0,
            'total_records': 0,
            'errors': []
        }
        
        for symbol, company_name in self.korean_stocks.items():
            try:
                self.logger.info(f"Collecting data for {symbol} ({company_name})...")
                
                # Check what data we already have
                coverage = await self.db.get_data_coverage(symbol)
                
                if coverage:
                    # If we have data, get only recent missing data
                    last_date = coverage['last_date']
                    collection_start = max(start_date, last_date)
                    self.logger.info(f"Incremental update from {collection_start}")
                else:
                    # Full historical collection
                    collection_start = start_date
                    self.logger.info(f"Full historical collection from {collection_start}")
                
                # Fetch data from KI API with retry logic
                records_added = await self._collect_symbol_data_with_retry(symbol, company_name, collection_start)
                
                collection_summary['symbols_processed'] += 1
                if records_added > 0:
                    collection_summary['symbols_success'] += 1
                    collection_summary['total_records'] += records_added
                else:
                    collection_summary['symbols_failed'] += 1
                
                # Rate limiting
                await asyncio.sleep(self.request_delay)
                
            except Exception as e:
                self.logger.error(f"Failed to collect data for {symbol}: {e}")
                collection_summary['symbols_failed'] += 1
                collection_summary['errors'].append(f"{symbol}: {str(e)}")
                
                # Continue with next symbol
                continue
        
        collection_summary['end_time'] = datetime.now()
        collection_summary['duration'] = collection_summary['end_time'] - collection_summary['start_time']
        
        # Generate summary report
        await self._generate_collection_report(collection_summary)
        
        return collection_summary

    async def _collect_symbol_data_with_retry(self, symbol: str, company_name: str, start_date: str, max_retries: int = 3) -> int:
        """Collect symbol data with retry logic for rate limits"""
        for attempt in range(max_retries):
            try:
                return await self._collect_symbol_data(symbol, company_name, start_date)
            except Exception as e:
                error_msg = str(e)
                
                # Check if it's a rate limit error
                if "초당 거래건수를 초과하였습니다" in error_msg or "EGW00201" in error_msg:
                    if attempt < max_retries - 1:
                        wait_time = (attempt + 1) * 10  # Progressive backoff: 10s, 20s, 30s
                        self.logger.warning(f"Rate limit hit for {symbol}, waiting {wait_time}s before retry {attempt + 2}/{max_retries}")
                        await asyncio.sleep(wait_time)
                        continue
                    else:
                        self.logger.error(f"Rate limit exceeded for {symbol} after {max_retries} attempts")
                        raise
                else:
                    # Non-rate limit error, don't retry
                    raise
        
        return 0

    async def _collect_symbol_data(self, symbol: str, company_name: str, start_date: str) -> int:
        """Collect historical data for a single symbol"""
        try:
            # Fetch daily candles from KI API
            candles = await self.ki_client.get_daily_candles(symbol, count=1000)
            
            if not candles:
                self.logger.warning(f"No data received for {symbol}")
                await self.db.log_collection_activity(
                    symbol, 0, start_date, datetime.now().strftime('%Y-%m-%d'), 
                    "NO_DATA", "No candles returned from API"
                )
                return 0
            
            # Filter candles to our date range
            filtered_candles = []
            start_dt = datetime.strptime(start_date, '%Y-%m-%d')
            
            for candle in candles:
                try:
                    candle_date = datetime.strptime(candle['date'], '%Y%m%d')
                    if candle_date >= start_dt:
                        # Convert to our format
                        filtered_candles.append({
                            'date': candle_date.strftime('%Y-%m-%d'),
                            'open': float(candle['open']),
                            'high': float(candle['high']),
                            'low': float(candle['low']),
                            'close': float(candle['close']),
                            'volume': int(candle['volume']),
                            'adj_close': float(candle.get('adj_close', candle['close']))
                        })
                except (ValueError, KeyError) as e:
                    self.logger.warning(f"Invalid candle data for {symbol}: {e}")
                    continue
            
            if not filtered_candles:
                self.logger.warning(f"No valid candles in date range for {symbol}")
                return 0
            
            # Sort by date
            filtered_candles.sort(key=lambda x: x['date'])
            
            # Insert price data
            records_added = await self.db.insert_daily_data(symbol, filtered_candles)
            
            # Calculate and insert technical indicators
            if records_added > 0:
                indicators = self._calculate_technical_indicators(filtered_candles)
                await self.db.insert_technical_indicators(symbol, indicators)
                
                # Update metadata
                await self.db.update_stock_metadata(
                    symbol, company_name, 
                    sector=self._get_sector(symbol),
                    market='KOSPI'  # Simplified
                )
                
                # Log successful collection
                end_date = filtered_candles[-1]['date']
                await self.db.log_collection_activity(
                    symbol, records_added, start_date, end_date, "SUCCESS"
                )
                
                self.logger.info(f"Successfully collected {records_added} records for {symbol}")
            
            return records_added
            
        except Exception as e:
            await self.db.log_collection_activity(
                symbol, 0, start_date, datetime.now().strftime('%Y-%m-%d'), 
                "ERROR", str(e)
            )
            raise

    def _calculate_technical_indicators(self, candles: List[Dict]) -> List[Dict]:
        """Calculate technical indicators from price data"""
        if len(candles) < 200:  # Need enough data for all indicators
            return []
        
        # Convert to DataFrame for calculations
        df = pd.DataFrame(candles)
        df['close'] = pd.to_numeric(df['close'])
        df['high'] = pd.to_numeric(df['high'])
        df['low'] = pd.to_numeric(df['low'])
        df['volume'] = pd.to_numeric(df['volume'])
        
        indicators = []
        
        for i in range(len(df)):
            # Skip if we don't have enough historical data
            if i < 200:
                continue
            
            # Get data up to current point
            current_data = df.iloc[:i+1].copy()
            
            # Moving averages
            ma5 = current_data['close'].tail(5).mean() if len(current_data) >= 5 else None
            ma10 = current_data['close'].tail(10).mean() if len(current_data) >= 10 else None
            ma20 = current_data['close'].tail(20).mean() if len(current_data) >= 20 else None
            ma50 = current_data['close'].tail(50).mean() if len(current_data) >= 50 else None
            ma200 = current_data['close'].tail(200).mean() if len(current_data) >= 200 else None
            
            # RSI
            rsi = self._calculate_rsi(current_data['close'].tail(15)) if len(current_data) >= 15 else None
            
            # Momentum
            momentum_5 = (current_data['close'].iloc[-1] / current_data['close'].iloc[-6] - 1) if len(current_data) >= 6 else None
            momentum_10 = (current_data['close'].iloc[-1] / current_data['close'].iloc[-11] - 1) if len(current_data) >= 11 else None
            momentum_20 = (current_data['close'].iloc[-1] / current_data['close'].iloc[-21] - 1) if len(current_data) >= 21 else None
            
            # Volume indicators
            volume_ma20 = current_data['volume'].tail(20).mean() if len(current_data) >= 20 else None
            volume_ratio = current_data['volume'].iloc[-1] / volume_ma20 if volume_ma20 and volume_ma20 > 0 else None
            
            # Volatility
            returns = current_data['close'].pct_change().tail(20)
            volatility_20 = returns.std() if len(returns) >= 20 else None
            
            # Relative strength (simplified - rank among recent performance)
            if len(current_data) >= 50:
                recent_performance = current_data['close'].tail(50).pct_change(20)
                rs_rating = (recent_performance.rank(pct=True).iloc[-1] * 100) if not recent_performance.empty else None
            else:
                rs_rating = None
            
            indicators.append({
                'date': df.iloc[i]['date'],
                'ma5': ma5,
                'ma10': ma10,
                'ma20': ma20,
                'ma50': ma50,
                'ma200': ma200,
                'rsi': rsi,
                'momentum_5': momentum_5,
                'momentum_10': momentum_10,
                'momentum_20': momentum_20,
                'volume_ma20': volume_ma20,
                'volume_ratio': volume_ratio,
                'volatility_20': volatility_20,
                'rs_rating': rs_rating
            })
        
        return indicators

    def _calculate_rsi(self, prices: pd.Series, periods: int = 14) -> Optional[float]:
        """Calculate RSI indicator"""
        if len(prices) < periods + 1:
            return None
        
        delta = prices.diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=periods).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=periods).mean()
        
        rs = gain / loss
        rsi = 100 - (100 / (1 + rs))
        
        return rsi.iloc[-1] if not pd.isna(rsi.iloc[-1]) else None

    def _get_sector(self, symbol: str) -> str:
        """Get sector for symbol (simplified mapping)"""
        tech_stocks = ['005930', '000660', '035420', '035720', '018260', '009150']
        bio_stocks = ['207940', '068270', '326030', '145020', '009420']
        chemical_stocks = ['051910', '006400', '373220', '066970', '247540', '003670']
        financial_stocks = ['055550', '105560', '086790', '000810', '032830']
        auto_stocks = ['012330', '000270', '005380', '009540']
        
        if symbol in tech_stocks:
            return 'Technology'
        elif symbol in bio_stocks:
            return 'Biotechnology'
        elif symbol in chemical_stocks:
            return 'Chemical'
        elif symbol in financial_stocks:
            return 'Financial'
        elif symbol in auto_stocks:
            return 'Automotive'
        else:
            return 'Other'

    async def update_incremental_data(self) -> Dict[str, Any]:
        """Update with recent data only"""
        # Get yesterday's date
        yesterday = (datetime.now() - timedelta(days=1)).strftime('%Y-%m-%d')
        
        return await self.collect_all_historical_data(start_date=yesterday, max_days=7)

    async def _generate_collection_report(self, summary: Dict[str, Any]):
        """Generate data collection report"""
        report_dir = Path("reports/data_collection")
        report_dir.mkdir(parents=True, exist_ok=True)
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        report_file = report_dir / f"collection_report_{timestamp}.json"
        
        # Add database stats
        db_stats = await self.db.database_stats()
        summary['database_stats'] = db_stats
        
        # Convert datetime objects to strings for JSON serialization
        summary['start_time'] = summary['start_time'].isoformat()
        summary['end_time'] = summary['end_time'].isoformat()
        summary['duration'] = str(summary['duration'])
        
        with open(report_file, 'w', encoding='utf-8') as f:
            json.dump(summary, f, indent=2, ensure_ascii=False)
        
        self.logger.info(f"Collection report saved to {report_file}")

    async def get_database_status(self) -> Dict[str, Any]:
        """Get current database status"""
        stats = await self.db.database_stats()
        coverage = await self.db.get_data_coverage()
        
        return {
            'stats': stats,
            'coverage': coverage,
            'symbols_available': len(coverage) if coverage else 0
        }

    async def close(self):
        """Clean up resources"""
        await self.db.close()
        if hasattr(self.ki_client, 'close'):
            await self.ki_client.close()