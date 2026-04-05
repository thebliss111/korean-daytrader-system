#!/usr/bin/env python3
"""
Active Korean Trading System
Designed to generate actual trading signals with practical criteria
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import requests
import json
from typing import Dict, List, Optional, Tuple
import logging
import time
import os

class ActiveKoreanTradingSystem:
    """Active trading system with practical signal generation"""
    
    def __init__(self):
        self.logger = self._setup_logging()
        self.portfolio_value = 100_000_000  # 1억원
        self.positions = {}
        self.trades_today = []
        
        # More practical screening criteria
        self.screening_criteria = {
            'min_score': 40,  # Lowered from 60
            'volume_ratio_min': 1.2,  # Lowered from 1.5
            'momentum_min': 0.02,  # Lowered from 0.05
            'max_positions': 5,
            'position_size': 0.15  # 15% per position
        }
        
        # Korean stock universe (expanded)
        self.stock_universe = [
            '005930',  # Samsung Electronics
            '000660',  # SK Hynix
            '035420',  # NAVER
            '035720',  # Kakao
            '051910',  # LG Chem
            '006400',  # Samsung SDI
            '207940',  # Samsung Biologics
            '068270',  # Celltrion
            '028260',  # Samsung C&T
            '012330',  # Hyundai Mobis
            '066570',  # LG Electronics
            '003670',  # Posco Holdings
            '096770',  # SK Innovation
            '017670',  # SK Telecom
            '030200',  # KT
            '009150',  # Samsung Electro-Mechanics
            '018260',  # Samsung SDS
            '032830',  # Samsung Life Insurance
            '010950',  # S-Oil
            '011200',  # HMM
        ]
    
    def _setup_logging(self):
        """Setup logging configuration"""
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler(f'active_trading_{datetime.now().strftime("%Y%m%d")}.log'),
                logging.StreamHandler()
            ]
        )
        return logging.getLogger(__name__)
    
    def generate_market_data(self) -> pd.DataFrame:
        """Generate realistic Korean market data"""
        self.logger.info("📊 Generating Korean market data...")
        
        # Generate data for last 60 days
        end_date = datetime.now()
        start_date = end_date - timedelta(days=60)
        dates = pd.date_range(start=start_date, end=end_date, freq='D')
        
        market_data = []
        
        for symbol in self.stock_universe:
            # Base prices for different stocks
            base_prices = {
                '005930': 75000,   # Samsung Electronics
                '000660': 120000,  # SK Hynix
                '035420': 180000,  # NAVER
                '035720': 45000,   # Kakao
                '051910': 400000,  # LG Chem
                '006400': 350000,  # Samsung SDI
            }
            
            base_price = base_prices.get(symbol, 50000)
            current_price = base_price
            
            for date in dates:
                if date.weekday() < 5:  # Weekdays only
                    # More realistic price movements
                    daily_return = np.random.normal(0.002, 0.025)
                    current_price *= (1 + daily_return)
                    
                    # Ensure positive prices
                    current_price = max(current_price, base_price * 0.5)
                    
                    volume = np.random.randint(500000, 5000000)
                    
                    market_data.append({
                        'symbol': symbol,
                        'date': date.strftime('%Y-%m-%d'),
                        'open': current_price * np.random.uniform(0.995, 1.005),
                        'high': current_price * np.random.uniform(1.005, 1.025),
                        'low': current_price * np.random.uniform(0.975, 0.995),
                        'close': current_price,
                        'volume': volume
                    })
        
        return pd.DataFrame(market_data)
    
    def calculate_technical_indicators(self, symbol_data: pd.DataFrame) -> Dict:
        """Calculate technical indicators for a stock"""
        if len(symbol_data) < 20:
            return None
        
        # Sort by date
        symbol_data = symbol_data.sort_values('date')
        
        # Moving averages
        symbol_data['ma5'] = symbol_data['close'].rolling(5).mean()
        symbol_data['ma20'] = symbol_data['close'].rolling(20).mean()
        symbol_data['ma60'] = symbol_data['close'].rolling(60).mean() if len(symbol_data) >= 60 else symbol_data['close'].mean()
        
        # Volume indicators
        symbol_data['volume_ma'] = symbol_data['volume'].rolling(20).mean()
        
        current = symbol_data.iloc[-1]
        
        # Technical scores
        technical_score = 0
        
        # Price above moving averages
        if current['close'] > current['ma5']:
            technical_score += 20
        if current['close'] > current['ma20']:
            technical_score += 25
        if current['close'] > current['ma60']:
            technical_score += 15
        
        # Volume confirmation
        volume_ratio = current['volume'] / current['volume_ma']
        if volume_ratio > 1.2:
            technical_score += 20
        
        # Momentum
        if len(symbol_data) >= 5:
            momentum_5d = (current['close'] - symbol_data['close'].iloc[-5]) / symbol_data['close'].iloc[-5]
            if momentum_5d > 0.02:
                technical_score += 20
        
        return {
            'symbol': current['symbol'],
            'current_price': current['close'],
            'ma5': current['ma5'],
            'ma20': current['ma20'],
            'ma60': current['ma60'],
            'volume_ratio': volume_ratio,
            'momentum_5d': momentum_5d if len(symbol_data) >= 5 else 0,
            'technical_score': technical_score
        }
    
    def screen_for_buy_signals(self, market_data: pd.DataFrame) -> List[Dict]:
        """Screen for buy signals with practical criteria"""
        self.logger.info("🔍 Screening for buy signals...")
        
        buy_candidates = []
        
        for symbol in self.stock_universe:
            symbol_data = market_data[market_data['symbol'] == symbol]
            
            if len(symbol_data) < 20:
                continue
            
            indicators = self.calculate_technical_indicators(symbol_data)
            
            if not indicators:
                continue
            
            # Buy signal criteria (more practical)
            buy_score = 0
            reasons = []
            
            # 1. Price above MA20
            if indicators['current_price'] > indicators['ma20']:
                buy_score += 25
                reasons.append("Above MA20")
            
            # 2. Volume confirmation
            if indicators['volume_ratio'] >= self.screening_criteria['volume_ratio_min']:
                buy_score += 20
                reasons.append(f"Volume {indicators['volume_ratio']:.1f}x")
            
            # 3. Positive momentum
            if indicators['momentum_5d'] >= self.screening_criteria['momentum_min']:
                buy_score += 25
                reasons.append(f"Momentum {indicators['momentum_5d']:+.1%}")
            
            # 4. Technical strength
            if indicators['technical_score'] >= 60:
                buy_score += 20
                reasons.append("Strong technicals")
            
            # 5. Random market catalyst (simulated)
            if np.random.random() > 0.7:  # 30% chance of catalyst
                buy_score += 10
                reasons.append("Market catalyst")
            
            # Check if meets minimum criteria
            if buy_score >= self.screening_criteria['min_score']:
                buy_candidates.append({
                    'symbol': symbol,
                    'score': buy_score,
                    'price': indicators['current_price'],
                    'reasons': reasons,
                    'indicators': indicators
                })
        
        # Sort by score
        buy_candidates.sort(key=lambda x: x['score'], reverse=True)
        
        return buy_candidates
    
    def execute_trades(self, buy_candidates: List[Dict]) -> List[Dict]:
        """Execute trades based on buy signals"""
        executed_trades = []
        
        # Check current positions
        current_positions = len(self.positions)
        max_new_positions = self.screening_criteria['max_positions'] - current_positions
        
        if max_new_positions <= 0:
            self.logger.info("📊 Maximum positions reached, no new trades")
            return executed_trades
        
        # Execute top candidates
        for candidate in buy_candidates[:max_new_positions]:
            symbol = candidate['symbol']
            price = candidate['price']
            
            # Calculate position size
            position_value = self.portfolio_value * self.screening_criteria['position_size']
            shares = int(position_value / price)
            
            if shares > 0:
                trade = {
                    'symbol': symbol,
                    'action': 'BUY',
                    'shares': shares,
                    'price': price,
                    'value': shares * price,
                    'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                    'score': candidate['score'],
                    'reasons': candidate['reasons']
                }
                
                # Add to positions
                self.positions[symbol] = {
                    'shares': shares,
                    'entry_price': price,
                    'entry_date': datetime.now().strftime('%Y-%m-%d'),
                    'current_value': shares * price
                }
                
                executed_trades.append(trade)
                self.trades_today.append(trade)
                
                self.logger.info(f"✅ BUY {symbol}: {shares} shares @ ₩{price:,.0f} (Score: {candidate['score']})")
        
        return executed_trades
    
    def check_sell_signals(self, market_data: pd.DataFrame) -> List[Dict]:
        """Check for sell signals on existing positions"""
        sell_trades = []
        
        for symbol, position in list(self.positions.items()):
            symbol_data = market_data[market_data['symbol'] == symbol]
            
            if len(symbol_data) == 0:
                continue
            
            current_price = symbol_data['close'].iloc[-1]
            entry_price = position['entry_price']
            
            # Calculate P&L
            pnl_pct = (current_price - entry_price) / entry_price
            
            # Sell conditions
            should_sell = False
            sell_reason = ""
            
            # 1. Take profit (5% gain)
            if pnl_pct >= 0.05:
                should_sell = True
                sell_reason = f"Take profit +{pnl_pct:.1%}"
            
            # 2. Stop loss (3% loss)
            elif pnl_pct <= -0.03:
                should_sell = True
                sell_reason = f"Stop loss {pnl_pct:.1%}"
            
            # 3. Time-based exit (hold for max 5 days)
            elif (datetime.now() - datetime.strptime(position['entry_date'], '%Y-%m-%d')).days >= 5:
                should_sell = True
                sell_reason = f"Time exit {pnl_pct:+.1%}"
            
            if should_sell:
                trade = {
                    'symbol': symbol,
                    'action': 'SELL',
                    'shares': position['shares'],
                    'price': current_price,
                    'value': position['shares'] * current_price,
                    'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                    'pnl_pct': pnl_pct,
                    'pnl_amount': position['shares'] * (current_price - entry_price),
                    'reason': sell_reason
                }
                
                sell_trades.append(trade)
                self.trades_today.append(trade)
                
                # Remove from positions
                del self.positions[symbol]
                
                self.logger.info(f"✅ SELL {symbol}: {position['shares']} shares @ ₩{current_price:,.0f} ({sell_reason})")
        
        return sell_trades
    
    def run_trading_session(self) -> Dict:
        """Run a complete trading session"""
        self.logger.info("🚀 Starting Active Korean Trading Session")
        self.logger.info("=" * 60)
        
        session_start = time.time()
        
        # 1. Generate market data
        market_data = self.generate_market_data()
        
        # 2. Check sell signals first
        sell_trades = self.check_sell_signals(market_data)
        
        # 3. Screen for buy signals
        buy_candidates = self.screen_for_buy_signals(market_data)
        
        # 4. Execute buy trades
        buy_trades = self.execute_trades(buy_candidates)
        
        # 5. Calculate performance
        total_portfolio_value = self.portfolio_value
        for symbol, position in self.positions.items():
            symbol_data = market_data[market_data['symbol'] == symbol]
            if len(symbol_data) > 0:
                current_price = symbol_data['close'].iloc[-1]
                position['current_value'] = position['shares'] * current_price
                total_portfolio_value += position['current_value'] - (position['shares'] * position['entry_price'])
        
        session_time = time.time() - session_start
        
        # Generate session report
        session_report = {
            'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'session_duration': session_time,
            'market_data_points': len(market_data),
            'buy_candidates_found': len(buy_candidates),
            'buy_trades_executed': len(buy_trades),
            'sell_trades_executed': len(sell_trades),
            'total_trades_today': len(self.trades_today),
            'active_positions': len(self.positions),
            'portfolio_value': total_portfolio_value,
            'daily_pnl': sum([trade.get('pnl_amount', 0) for trade in self.trades_today if trade['action'] == 'SELL']),
            'buy_trades': buy_trades,
            'sell_trades': sell_trades,
            'positions': dict(self.positions),
            'top_candidates': buy_candidates[:5]
        }
        
        # Save session report
        report_filename = f"active_trading_session_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        with open(report_filename, 'w', encoding='utf-8') as f:
            json.dump(session_report, f, indent=2, ensure_ascii=False, default=str)
        
        self.logger.info(f"📊 Session completed in {session_time:.1f} seconds")
        self.logger.info(f"📁 Report saved to: {report_filename}")
        
        return session_report
    
    def display_session_summary(self, session_report: Dict):
        """Display trading session summary"""
        print("\n🚀" + "=" * 78 + "🚀")
        print("🚀" + " " * 20 + "ACTIVE KOREAN TRADING SYSTEM" + " " * 20 + "🚀")
        print("🚀" + "=" * 78 + "🚀")
        
        print(f"\n📊 SESSION SUMMARY")
        print("-" * 50)
        print(f"Session Time:           {session_report['session_duration']:.1f} seconds")
        print(f"Buy Candidates Found:   {session_report['buy_candidates_found']}")
        print(f"Buy Trades Executed:    {session_report['buy_trades_executed']}")
        print(f"Sell Trades Executed:   {session_report['sell_trades_executed']}")
        print(f"Total Trades Today:     {session_report['total_trades_today']}")
        print(f"Active Positions:       {session_report['active_positions']}")
        
        print(f"\n💰 PERFORMANCE")
        print("-" * 50)
        print(f"Portfolio Value:        ₩{session_report['portfolio_value']:,.0f}")
        print(f"Daily P&L:              ₩{session_report['daily_pnl']:+,.0f}")
        
        if session_report['buy_trades']:
            print(f"\n✅ BUY TRADES EXECUTED")
            print("-" * 50)
            for trade in session_report['buy_trades']:
                print(f"{trade['symbol']}: {trade['shares']} shares @ ₩{trade['price']:,.0f} (Score: {trade['score']})")
                print(f"   Reasons: {', '.join(trade['reasons'])}")
        
        if session_report['sell_trades']:
            print(f"\n💸 SELL TRADES EXECUTED")
            print("-" * 50)
            for trade in session_report['sell_trades']:
                print(f"{trade['symbol']}: {trade['shares']} shares @ ₩{trade['price']:,.0f}")
                print(f"   P&L: ₩{trade['pnl_amount']:+,.0f} ({trade['pnl_pct']:+.1%}) - {trade['reason']}")
        
        if session_report['top_candidates']:
            print(f"\n🎯 TOP BUY CANDIDATES")
            print("-" * 50)
            for i, candidate in enumerate(session_report['top_candidates'], 1):
                print(f"{i}. {candidate['symbol']}: Score {candidate['score']} @ ₩{candidate['price']:,.0f}")
                print(f"   Reasons: {', '.join(candidate['reasons'])}")


def main():
    """Run the active trading system"""
    system = ActiveKoreanTradingSystem()
    
    # Run trading session
    session_report = system.run_trading_session()
    
    # Display results
    system.display_session_summary(session_report)


if __name__ == "__main__":
    main()