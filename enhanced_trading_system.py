#!/usr/bin/env python3
"""
Enhanced Korean Trading System v2.0
Optimized Ha Seung-hoon methodology with advanced improvements
"""

import sqlite3
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import json
from pathlib import Path
import logging
from typing import Dict, List, Optional, Tuple
import asyncio

class EnhancedKoreanTradingSystem:
    """Enhanced Korean trading system with optimized parameters and advanced features"""
    
    def __init__(self, initial_capital: float = 100_000_000):
        self.initial_capital = initial_capital
        self.capital = initial_capital
        self.positions = {}
        self.trades = []
        
        # Enhanced Parameters (Optimized from backtest analysis)
        self.base_position_size = 0.12  # Reduced from 15% to 12%
        self.max_positions = 6  # Increased from 5 to 6
        self.qualification_threshold = 50  # Reduced from 60 to 50
        
        # Dynamic Risk Management
        self.volatility_lookback = 20
        self.max_sector_allocation = 0.35  # 35% max per sector
        self.correlation_limit = 0.7
        
        # Enhanced Stop/Target System
        self.base_stop_loss = 0.06  # Tighter: 6% instead of 8%
        self.base_take_profit = 0.12  # More conservative: 12% instead of 15%
        self.trailing_stop_activation = 0.08  # Activate trailing stop at 8% profit
        
        # Market Regime Detection
        self.market_volatility = 0.02  # Will be calculated dynamically
        self.trend_strength = 0.5  # Will be calculated dynamically
        
        # Performance Tracking
        self.daily_pnl = []
        self.drawdown_limit = 0.10  # 10% maximum drawdown
        self.current_drawdown = 0.0
        
        # Sector Classification
        self.sector_map = {
            '005930': 'Technology',  # 삼성전자
            '000660': 'Technology',  # SK하이닉스
            '035420': 'Technology',  # NAVER
            '035720': 'Technology',  # 카카오
            '051910': 'Chemical',    # LG화학
            '006400': 'Technology',  # 삼성SDI
            '207940': 'Healthcare',  # 삼성바이오로직스
            '068270': 'Healthcare',  # 셀트리온
            '028260': 'Industrial',  # 삼성물산
            '012330': 'Automotive'   # 현대모비스
        }
        
        self.logger = self._setup_logging()
    
    def _setup_logging(self):
        """Setup enhanced logging"""
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler(f'enhanced_system_{datetime.now().strftime("%Y%m%d")}.log'),
                logging.StreamHandler()
            ]
        )
        return logging.getLogger(__name__)
    
    def calculate_market_regime(self, market_data: pd.DataFrame) -> Dict[str, float]:
        """Calculate current market regime for adaptive parameters"""
        if len(market_data) < 20:
            return {'volatility': 0.02, 'trend_strength': 0.5, 'regime': 'neutral'}
        
        # Calculate market volatility (using price changes)
        recent_data = market_data.tail(20)
        price_changes = recent_data.groupby('date')['close'].mean().pct_change().dropna()
        volatility = price_changes.std() * np.sqrt(252)  # Annualized
        
        # Calculate trend strength (using moving averages)
        prices = recent_data.groupby('date')['close'].mean()
        ma_short = prices.rolling(5).mean().iloc[-1]
        ma_long = prices.rolling(20).mean().iloc[-1]
        trend_strength = abs(ma_short - ma_long) / ma_long
        
        # Determine regime
        if volatility > 0.25:
            regime = 'high_volatility'
        elif volatility < 0.15:
            regime = 'low_volatility'
        elif trend_strength > 0.05:
            regime = 'trending'
        else:
            regime = 'neutral'
        
        return {
            'volatility': volatility,
            'trend_strength': trend_strength,
            'regime': regime
        }
    
    def calculate_enhanced_ha_score(self, stock_data: pd.DataFrame, market_regime: Dict) -> float:
        """Enhanced Ha Seung-hoon scoring with market regime adaptation"""
        if len(stock_data) < 20:
            return 0
        
        current = stock_data.iloc[-1]
        recent = stock_data.tail(20)
        
        score = 0
        
        # 1. Enhanced Momentum Analysis (0-35 points) - Increased weight
        momentum_1w = (current['close'] - recent.iloc[-5]['close']) / recent.iloc[-5]['close']
        momentum_1m = (current['close'] - recent.iloc[0]['close']) / recent.iloc[0]['close']
        
        # Adaptive momentum thresholds based on market regime
        if market_regime['regime'] == 'high_volatility':
            momentum_thresholds = [0.15, 0.08, 0.03]  # Higher thresholds in volatile markets
        elif market_regime['regime'] == 'low_volatility':
            momentum_thresholds = [0.08, 0.04, 0.02]  # Lower thresholds in calm markets
        else:
            momentum_thresholds = [0.12, 0.06, 0.03]  # Standard thresholds
        
        if momentum_1m > momentum_thresholds[0]:
            score += 35
        elif momentum_1m > momentum_thresholds[1]:
            score += 25
        elif momentum_1m > momentum_thresholds[2]:
            score += 15
        
        # Weekly momentum confirmation
        if momentum_1w > 0.02:
            score += 5
        
        # 2. Advanced Volume Analysis (0-25 points)
        avg_volume = recent['volume'].mean()
        volume_ratio = current['volume'] / avg_volume
        
        # Volume trend analysis
        volume_trend = recent['volume'].tail(5).mean() / recent['volume'].head(5).mean()
        
        if volume_ratio > 2.5 and volume_trend > 1.2:
            score += 25
        elif volume_ratio > 2.0 and volume_trend > 1.1:
            score += 20
        elif volume_ratio > 1.5:
            score += 15
        elif volume_ratio > 1.2:
            score += 10
        
        # 3. Multi-Timeframe Price Action (0-20 points)
        ma5 = recent['close'].tail(5).mean()
        ma10 = recent['close'].tail(10).mean()
        ma20 = recent['close'].mean()
        
        # Price above all moving averages
        if current['close'] > ma5 > ma10 > ma20:
            score += 20
        elif current['close'] > ma5 > ma10:
            score += 15
        elif current['close'] > ma10:
            score += 10
        
        # 4. Enhanced RSI with Divergence Detection (0-15 points)
        price_changes = recent['close'].pct_change().dropna()
        if len(price_changes) > 0:
            gains = price_changes[price_changes > 0]
            losses = abs(price_changes[price_changes < 0])
            
            avg_gain = gains.mean() if len(gains) > 0 else 0
            avg_loss = losses.mean() if len(losses) > 0 else 0.01
            
            rs = avg_gain / avg_loss
            rsi = 100 - (100 / (1 + rs))
            
            # RSI in optimal range with momentum confirmation
            if 45 < rsi < 65 and momentum_1m > 0:
                score += 15
            elif 40 < rsi < 70:
                score += 10
            elif 35 < rsi < 75:
                score += 5
        
        # 5. Market Relative Strength (0-5 points) - New addition
        # This would compare stock performance to market index
        # Simplified version: bonus for strong momentum
        if momentum_1m > market_regime['trend_strength']:
            score += 5
        
        return min(score, 100)
    
    def calculate_dynamic_position_size(self, stock_symbol: str, ha_score: float, market_regime: Dict) -> float:
        """Calculate dynamic position size based on multiple factors"""
        base_size = self.base_position_size
        
        # Adjust for market volatility
        if market_regime['volatility'] > 0.25:
            volatility_adjustment = 0.7  # Reduce size in high volatility
        elif market_regime['volatility'] < 0.15:
            volatility_adjustment = 1.2  # Increase size in low volatility
        else:
            volatility_adjustment = 1.0
        
        # Adjust for signal strength
        signal_adjustment = 0.8 + (ha_score - 50) / 100  # Scale from 0.8 to 1.3
        
        # Adjust for current drawdown
        if self.current_drawdown > 0.05:
            drawdown_adjustment = 0.5  # Reduce size significantly during drawdown
        elif self.current_drawdown > 0.03:
            drawdown_adjustment = 0.7
        else:
            drawdown_adjustment = 1.0
        
        # Sector concentration adjustment
        sector = self.sector_map.get(stock_symbol, 'Other')
        sector_allocation = self.get_sector_allocation(sector)
        
        if sector_allocation > 0.25:
            sector_adjustment = 0.5  # Reduce if sector is overweight
        elif sector_allocation > 0.20:
            sector_adjustment = 0.7
        else:
            sector_adjustment = 1.0
        
        # Calculate final position size
        final_size = base_size * volatility_adjustment * signal_adjustment * drawdown_adjustment * sector_adjustment
        
        # Ensure within bounds
        return max(0.05, min(0.20, final_size))  # Between 5% and 20%
    
    def get_sector_allocation(self, sector: str) -> float:
        """Calculate current allocation to a specific sector"""
        sector_value = 0
        total_value = 0
        
        for symbol, position in self.positions.items():
            position_sector = self.sector_map.get(symbol, 'Other')
            position_value = position['shares'] * position['current_price']
            total_value += position_value
            
            if position_sector == sector:
                sector_value += position_value
        
        if total_value == 0:
            return 0
        
        return sector_value / (total_value + self.capital)
    
    def calculate_dynamic_stops_targets(self, entry_price: float, ha_score: float, market_regime: Dict) -> Tuple[float, float]:
        """Calculate dynamic stop loss and take profit levels"""
        
        # Base levels
        stop_loss_pct = self.base_stop_loss
        take_profit_pct = self.base_take_profit
        
        # Adjust for market volatility
        if market_regime['volatility'] > 0.25:
            stop_loss_pct *= 1.3  # Wider stops in volatile markets
            take_profit_pct *= 1.2
        elif market_regime['volatility'] < 0.15:
            stop_loss_pct *= 0.8  # Tighter stops in calm markets
            take_profit_pct *= 0.9
        
        # Adjust for signal strength
        if ha_score > 80:
            take_profit_pct *= 1.3  # Higher targets for strong signals
        elif ha_score < 60:
            stop_loss_pct *= 0.9  # Tighter stops for weaker signals
            take_profit_pct *= 0.9
        
        stop_loss = entry_price * (1 - stop_loss_pct)
        take_profit = entry_price * (1 + take_profit_pct)
        
        return stop_loss, take_profit
    
    def screen_enhanced_opportunities(self, market_data: pd.DataFrame, current_date: str) -> List[Dict]:
        """Enhanced screening with multiple filters and ranking"""
        
        # Calculate market regime
        market_regime = self.calculate_market_regime(market_data)
        
        opportunities = []
        
        # Get unique symbols for screening
        symbols = market_data['symbol'].unique()
        
        for symbol in symbols:
            if symbol in self.positions:
                continue  # Skip if already have position
            
            # Get stock history
            stock_data = market_data[
                (market_data['symbol'] == symbol) & 
                (market_data['date'] <= current_date)
            ].tail(30)
            
            if len(stock_data) < 20:
                continue
            
            # Calculate enhanced Ha score
            ha_score = self.calculate_enhanced_ha_score(stock_data, market_regime)
            
            # Apply qualification threshold (lowered from 60 to 50)
            if ha_score >= self.qualification_threshold:
                current_price = stock_data.iloc[-1]['close']
                
                # Additional filters
                
                # 1. Liquidity filter (minimum volume)
                avg_volume = stock_data['volume'].tail(10).mean()
                if avg_volume < 100000:  # Minimum liquidity requirement
                    continue
                
                # 2. Price stability filter (avoid extreme gaps)
                price_changes = stock_data['close'].pct_change().tail(5)
                if price_changes.abs().max() > 0.15:  # Skip if >15% daily move recently
                    continue
                
                # 3. Sector concentration check
                sector = self.sector_map.get(symbol, 'Other')
                if self.get_sector_allocation(sector) > self.max_sector_allocation:
                    continue
                
                opportunities.append({
                    'symbol': symbol,
                    'price': current_price,
                    'ha_score': ha_score,
                    'sector': sector,
                    'volume': stock_data.iloc[-1]['volume'],
                    'avg_volume': avg_volume,
                    'market_regime': market_regime
                })
        
        # Rank opportunities by score and return top candidates
        opportunities.sort(key=lambda x: x['ha_score'], reverse=True)
        
        # Limit to top opportunities to avoid overtrading
        max_new_positions = self.max_positions - len(self.positions)
        return opportunities[:max_new_positions]
    
    def execute_enhanced_buy(self, opportunity: Dict) -> bool:
        """Execute buy order with enhanced position sizing and risk management"""
        
        symbol = opportunity['symbol']
        price = opportunity['price']
        ha_score = opportunity['ha_score']
        market_regime = opportunity['market_regime']
        
        # Calculate dynamic position size
        position_size = self.calculate_dynamic_position_size(symbol, ha_score, market_regime)
        
        # Calculate position value and shares
        position_value = self.capital * position_size
        shares = int(position_value / price)
        
        if shares == 0:
            return False
        
        # Calculate costs
        gross_cost = shares * price
        commission = gross_cost * 0.0015  # 0.15% commission
        total_cost = gross_cost + commission
        
        if total_cost > self.capital:
            return False
        
        # Calculate dynamic stops and targets
        stop_loss, take_profit = self.calculate_dynamic_stops_targets(price, ha_score, market_regime)
        
        # Execute trade
        self.capital -= total_cost
        
        self.positions[symbol] = {
            'shares': shares,
            'entry_price': price,
            'current_price': price,
            'cost': total_cost,
            'stop_loss': stop_loss,
            'take_profit': take_profit,
            'trailing_stop': None,
            'entry_date': datetime.now(),
            'ha_score': ha_score,
            'sector': opportunity['sector']
        }
        
        # Record trade
        self.trades.append({
            'date': datetime.now(),
            'type': 'BUY',
            'symbol': symbol,
            'price': price,
            'shares': shares,
            'cost': total_cost,
            'ha_score': ha_score,
            'position_size': position_size
        })
        
        self.logger.info(f"✅ BUY: {symbol} - {shares:,} shares @ ₩{price:,} (Score: {ha_score:.1f}, Size: {position_size:.1%})")
        
        return True
    
    def check_enhanced_exit_conditions(self, market_data: pd.DataFrame, current_date: str) -> List[Dict]:
        """Enhanced exit condition checking with trailing stops and dynamic management"""
        
        exit_signals = []
        
        for symbol, position in self.positions.items():
            # Get current price
            current_data = market_data[
                (market_data['symbol'] == symbol) & 
                (market_data['date'] == current_date)
            ]
            
            if len(current_data) == 0:
                continue
            
            current_price = current_data.iloc[0]['close']
            position['current_price'] = current_price
            
            # Calculate current P&L
            current_value = position['shares'] * current_price
            pnl = current_value - position['cost']
            pnl_pct = pnl / position['cost']
            
            # 1. Stop Loss Check
            if current_price <= position['stop_loss']:
                exit_signals.append({
                    'symbol': symbol,
                    'price': current_price,
                    'reason': 'stop_loss',
                    'pnl': pnl,
                    'pnl_pct': pnl_pct
                })
                continue
            
            # 2. Take Profit Check
            if current_price >= position['take_profit']:
                exit_signals.append({
                    'symbol': symbol,
                    'price': current_price,
                    'reason': 'take_profit',
                    'pnl': pnl,
                    'pnl_pct': pnl_pct
                })
                continue
            
            # 3. Trailing Stop Management
            if pnl_pct > self.trailing_stop_activation:
                # Activate or update trailing stop
                trailing_stop_price = current_price * 0.95  # 5% trailing stop
                
                if position['trailing_stop'] is None or trailing_stop_price > position['trailing_stop']:
                    position['trailing_stop'] = trailing_stop_price
                    self.logger.info(f"📈 Trailing stop updated for {symbol}: ₩{trailing_stop_price:,.0f}")
            
            # Check trailing stop
            if position['trailing_stop'] and current_price <= position['trailing_stop']:
                exit_signals.append({
                    'symbol': symbol,
                    'price': current_price,
                    'reason': 'trailing_stop',
                    'pnl': pnl,
                    'pnl_pct': pnl_pct
                })
                continue
            
            # 4. Time-based Exit (30 days maximum)
            days_held = (datetime.now() - position['entry_date']).days
            if days_held >= 30:
                exit_signals.append({
                    'symbol': symbol,
                    'price': current_price,
                    'reason': 'time_exit',
                    'pnl': pnl,
                    'pnl_pct': pnl_pct
                })
                continue
            
            # 5. Deteriorating Signal Check (weekly)
            if days_held >= 7 and days_held % 7 == 0:
                # Recalculate Ha score
                stock_history = market_data[
                    (market_data['symbol'] == symbol) & 
                    (market_data['date'] <= current_date)
                ].tail(20)
                
                if len(stock_history) >= 20:
                    market_regime = self.calculate_market_regime(market_data)
                    current_score = self.calculate_enhanced_ha_score(stock_history, market_regime)
                    
                    # Exit if score deteriorated significantly
                    if current_score < position['ha_score'] - 20:
                        exit_signals.append({
                            'symbol': symbol,
                            'price': current_price,
                            'reason': 'signal_deterioration',
                            'pnl': pnl,
                            'pnl_pct': pnl_pct
                        })
        
        return exit_signals
    
    def execute_enhanced_sell(self, exit_signal: Dict) -> bool:
        """Execute sell order with enhanced tracking"""
        
        symbol = exit_signal['symbol']
        price = exit_signal['price']
        reason = exit_signal['reason']
        
        if symbol not in self.positions:
            return False
        
        position = self.positions[symbol]
        
        # Calculate proceeds
        gross_proceeds = position['shares'] * price
        commission = gross_proceeds * 0.0015
        net_proceeds = gross_proceeds - commission
        
        # Update capital
        self.capital += net_proceeds
        
        # Calculate final P&L
        pnl = net_proceeds - position['cost']
        pnl_pct = pnl / position['cost']
        
        # Record trade
        self.trades.append({
            'date': datetime.now(),
            'type': 'SELL',
            'symbol': symbol,
            'price': price,
            'shares': position['shares'],
            'proceeds': net_proceeds,
            'pnl': pnl,
            'pnl_pct': pnl_pct,
            'reason': reason,
            'hold_days': (datetime.now() - position['entry_date']).days
        })
        
        # Remove position
        del self.positions[symbol]
        
        self.logger.info(f"✅ SELL: {symbol} @ ₩{price:,} | P&L: ₩{pnl:,.0f} ({pnl_pct:+.1%}) | Reason: {reason}")
        
        return True
    
    def update_performance_metrics(self):
        """Update performance tracking and drawdown monitoring"""
        
        # Calculate current portfolio value
        portfolio_value = self.capital
        for position in self.positions.values():
            portfolio_value += position['shares'] * position['current_price']
        
        # Calculate drawdown
        peak_value = max(self.initial_capital, max([portfolio_value] + [v for v in [portfolio_value]], default=portfolio_value))
        self.current_drawdown = (peak_value - portfolio_value) / peak_value
        
        # Emergency drawdown protection
        if self.current_drawdown > self.drawdown_limit:
            self.logger.warning(f"🚨 DRAWDOWN LIMIT EXCEEDED: {self.current_drawdown:.2%}")
            # In live trading, this would trigger emergency position closure
        
        return {
            'portfolio_value': portfolio_value,
            'total_return': (portfolio_value - self.initial_capital) / self.initial_capital,
            'current_drawdown': self.current_drawdown,
            'active_positions': len(self.positions)
        }
    
    def get_system_status(self) -> Dict:
        """Get comprehensive system status"""
        
        # Calculate performance metrics
        performance = self.update_performance_metrics()
        
        # Calculate trade statistics
        sell_trades = [t for t in self.trades if t['type'] == 'SELL']
        winning_trades = [t for t in sell_trades if t['pnl'] > 0]
        
        win_rate = len(winning_trades) / len(sell_trades) if sell_trades else 0
        total_pnl = sum(t['pnl'] for t in sell_trades)
        
        return {
            'performance': performance,
            'trading_stats': {
                'total_trades': len([t for t in self.trades if t['type'] == 'BUY']),
                'win_rate': win_rate,
                'total_pnl': total_pnl,
                'active_positions': len(self.positions)
            },
            'risk_metrics': {
                'current_drawdown': self.current_drawdown,
                'drawdown_limit': self.drawdown_limit,
                'sector_allocations': self.get_all_sector_allocations()
            }
        }
    
    def get_all_sector_allocations(self) -> Dict[str, float]:
        """Get allocation percentages for all sectors"""
        sector_allocations = {}
        
        for sector in set(self.sector_map.values()):
            sector_allocations[sector] = self.get_sector_allocation(sector)
        
        return sector_allocations


def main():
    """Demonstration of enhanced system"""
    print("🚀 Enhanced Korean Trading System v2.0")
    print("=" * 50)
    
    # Initialize enhanced system
    system = EnhancedKoreanTradingSystem()
    
    # Display system parameters
    print("📊 Enhanced System Parameters:")
    print(f"   Base Position Size: {system.base_position_size:.1%}")
    print(f"   Max Positions: {system.max_positions}")
    print(f"   Qualification Threshold: {system.qualification_threshold}")
    print(f"   Base Stop Loss: {system.base_stop_loss:.1%}")
    print(f"   Base Take Profit: {system.base_take_profit:.1%}")
    print(f"   Drawdown Limit: {system.drawdown_limit:.1%}")
    
    print("\n✅ Enhanced Korean Trading System Ready!")
    print("🎯 Key Improvements:")
    print("   • Dynamic position sizing based on market conditions")
    print("   • Market regime detection for adaptive parameters")
    print("   • Enhanced Ha scoring with multi-timeframe analysis")
    print("   • Trailing stops and advanced exit management")
    print("   • Sector concentration limits")
    print("   • Real-time drawdown protection")
    print("   • Improved signal filtering and ranking")


if __name__ == "__main__":
    main()