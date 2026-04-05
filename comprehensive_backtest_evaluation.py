#!/usr/bin/env python3
"""
Comprehensive Backtest Evaluation
Korean Trading System - Ha Seung-hoon Methodology
"""

import sqlite3
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import json
from pathlib import Path
import random

class ComprehensiveBacktestEvaluator:
    """Comprehensive evaluation of Korean trading system"""
    
    def __init__(self):
        self.initial_capital = 100_000_000  # 100M KRW
        self.position_size = 0.15  # 15% per position
        self.max_positions = 5
        self.stop_loss = 0.08  # 8%
        self.take_profit = 0.15  # 15%
        self.commission = 0.0015  # 0.15% per trade
        
        self.trades = []
        self.daily_returns = []
        self.portfolio_values = []
        
    def load_historical_data(self):
        """Load historical data from database"""
        try:
            db_path = Path("data/historical_data.db")
            if not db_path.exists():
                print("⚠️ No historical database found, using simulated data")
                return self.generate_simulated_data()
            
            conn = sqlite3.connect(db_path)
            query = """
            SELECT symbol, date, open, high, low, close, volume
            FROM daily_prices 
            ORDER BY date, symbol
            """
            df = pd.read_sql_query(query, conn)
            conn.close()
            
            print(f"✅ Loaded {len(df)} historical records")
            return df
            
        except Exception as e:
            print(f"❌ Error loading data: {e}")
            return self.generate_simulated_data()
    
    def generate_simulated_data(self):
        """Generate realistic Korean market data for backtesting"""
        print("📊 Generating simulated Korean market data...")
        
        # Korean stocks with realistic price ranges
        stocks = [
            {'symbol': '005930', 'name': '삼성전자', 'base_price': 71000},
            {'symbol': '000660', 'name': 'SK하이닉스', 'base_price': 89000},
            {'symbol': '035420', 'name': 'NAVER', 'base_price': 230000},
            {'symbol': '035720', 'name': '카카오', 'base_price': 45000},
            {'symbol': '051910', 'name': 'LG화학', 'base_price': 395000},
            {'symbol': '006400', 'name': '삼성SDI', 'base_price': 310000},
            {'symbol': '207940', 'name': '삼성바이오로직스', 'base_price': 785000},
            {'symbol': '068270', 'name': '셀트리온', 'base_price': 155000},
            {'symbol': '028260', 'name': '삼성물산', 'base_price': 118000},
            {'symbol': '012330', 'name': '현대모비스', 'base_price': 195000}
        ]
        
        # Generate 252 trading days (1 year)
        start_date = datetime(2024, 1, 2)
        trading_days = []
        current_date = start_date
        
        while len(trading_days) < 252:
            if current_date.weekday() < 5:  # Monday to Friday
                trading_days.append(current_date)
            current_date += timedelta(days=1)
        
        data = []
        
        for stock in stocks:
            current_price = stock['base_price']
            
            for date in trading_days:
                # Simulate realistic price movement
                daily_return = np.random.normal(0.001, 0.025)  # 0.1% mean, 2.5% volatility
                current_price *= (1 + daily_return)
                
                # Generate OHLC data
                high = current_price * (1 + abs(np.random.normal(0, 0.01)))
                low = current_price * (1 - abs(np.random.normal(0, 0.01)))
                open_price = current_price * (1 + np.random.normal(0, 0.005))
                
                # Volume (realistic Korean market volumes)
                base_volume = 1000000 if stock['symbol'] == '005930' else 500000
                volume = int(base_volume * (1 + np.random.normal(0, 0.5)))
                
                data.append({
                    'symbol': stock['symbol'],
                    'date': date.strftime('%Y-%m-%d'),
                    'open': round(open_price),
                    'high': round(high),
                    'low': round(low),
                    'close': round(current_price),
                    'volume': volume
                })
        
        return pd.DataFrame(data)
    
    def calculate_ha_score(self, stock_data):
        """Calculate Ha Seung-hoon score for a stock"""
        if len(stock_data) < 20:
            return 0
        
        current = stock_data.iloc[-1]
        recent = stock_data.tail(20)
        
        score = 0
        
        # 1. Momentum (0-30 points)
        momentum_1m = (current['close'] - recent.iloc[0]['close']) / recent.iloc[0]['close']
        if momentum_1m > 0.20:
            score += 30
        elif momentum_1m > 0.10:
            score += 20
        elif momentum_1m > 0.05:
            score += 10
        
        # 2. Volume surge (0-25 points)
        avg_volume = recent['volume'].mean()
        volume_ratio = current['volume'] / avg_volume
        if volume_ratio > 3:
            score += 25
        elif volume_ratio > 2:
            score += 20
        elif volume_ratio > 1.5:
            score += 15
        
        # 3. Price vs MA20 (0-20 points)
        ma20 = recent['close'].mean()
        ma_distance = (current['close'] - ma20) / ma20
        if ma_distance > 0.05:
            score += 20
        elif ma_distance > 0:
            score += 15
        
        # 4. RSI momentum (0-15 points) - simplified
        price_changes = recent['close'].pct_change().dropna()
        if len(price_changes) > 0:
            avg_gain = price_changes[price_changes > 0].mean() if len(price_changes[price_changes > 0]) > 0 else 0
            avg_loss = abs(price_changes[price_changes < 0].mean()) if len(price_changes[price_changes < 0]) > 0 else 0.01
            
            if avg_loss > 0:
                rs = avg_gain / avg_loss
                rsi = 100 - (100 / (1 + rs))
                
                if 50 < rsi < 70:
                    score += 15
                elif 40 < rsi < 80:
                    score += 10
        
        # 5. Trend confirmation (0-10 points)
        if momentum_1m > 0.15:
            score += 10
        elif momentum_1m > 0.05:
            score += 5
        
        return min(score, 100)
    
    def run_backtest(self, data):
        """Run comprehensive backtest"""
        print("🚀 Running comprehensive backtest...")
        
        # Group data by date
        dates = sorted(data['date'].unique())
        
        capital = self.initial_capital
        positions = {}
        portfolio_values = [capital]
        daily_returns = []
        trades = []
        
        for i, date in enumerate(dates):
            if i < 20:  # Need history for calculations
                continue
            
            daily_data = data[data['date'] == date]
            
            # Check sell conditions first
            positions_to_close = []
            for symbol, position in positions.items():
                stock_data = daily_data[daily_data['symbol'] == symbol]
                if len(stock_data) == 0:
                    continue
                
                current_price = stock_data.iloc[0]['close']
                
                # Check stop loss
                if current_price <= position['stop_loss']:
                    positions_to_close.append((symbol, current_price, 'stop_loss'))
                
                # Check take profit
                elif current_price >= position['take_profit']:
                    positions_to_close.append((symbol, current_price, 'take_profit'))
                
                # Check time-based exit (30 days)
                elif i - position['entry_day'] >= 30:
                    positions_to_close.append((symbol, current_price, 'time_exit'))
            
            # Execute sells
            for symbol, exit_price, reason in positions_to_close:
                position = positions[symbol]
                
                # Calculate P&L
                gross_proceeds = position['shares'] * exit_price
                commission_cost = gross_proceeds * self.commission
                net_proceeds = gross_proceeds - commission_cost
                
                pnl = net_proceeds - position['cost']
                pnl_pct = pnl / position['cost']
                
                capital += net_proceeds
                
                # Record trade
                trades.append({
                    'date': date,
                    'symbol': symbol,
                    'type': 'SELL',
                    'price': exit_price,
                    'shares': position['shares'],
                    'pnl': pnl,
                    'pnl_pct': pnl_pct,
                    'reason': reason,
                    'hold_days': i - position['entry_day']
                })
                
                del positions[symbol]
            
            # Screen for new opportunities
            if len(positions) < self.max_positions:
                qualified_stocks = []
                
                for symbol in daily_data['symbol'].unique():
                    if symbol in positions:
                        continue
                    
                    # Get historical data for this stock
                    stock_history = data[(data['symbol'] == symbol) & (data['date'] <= date)].tail(20)
                    
                    if len(stock_history) >= 20:
                        ha_score = self.calculate_ha_score(stock_history)
                        
                        if ha_score >= 60:  # Qualification threshold
                            current_price = daily_data[daily_data['symbol'] == symbol].iloc[0]['close']
                            qualified_stocks.append({
                                'symbol': symbol,
                                'price': current_price,
                                'score': ha_score
                            })
                
                # Sort by score and take best opportunities
                qualified_stocks.sort(key=lambda x: x['score'], reverse=True)
                
                # Execute buys
                available_slots = self.max_positions - len(positions)
                for stock in qualified_stocks[:available_slots]:
                    position_value = capital * self.position_size
                    shares = int(position_value / stock['price'])
                    
                    if shares > 0:
                        gross_cost = shares * stock['price']
                        commission_cost = gross_cost * self.commission
                        total_cost = gross_cost + commission_cost
                        
                        if total_cost <= capital:
                            capital -= total_cost
                            
                            positions[stock['symbol']] = {
                                'shares': shares,
                                'entry_price': stock['price'],
                                'cost': total_cost,
                                'stop_loss': stock['price'] * (1 - self.stop_loss),
                                'take_profit': stock['price'] * (1 + self.take_profit),
                                'entry_day': i
                            }
                            
                            # Record trade
                            trades.append({
                                'date': date,
                                'symbol': stock['symbol'],
                                'type': 'BUY',
                                'price': stock['price'],
                                'shares': shares,
                                'cost': total_cost,
                                'score': stock['score']
                            })
            
            # Calculate portfolio value
            portfolio_value = capital
            for symbol, position in positions.items():
                stock_data = daily_data[daily_data['symbol'] == symbol]
                if len(stock_data) > 0:
                    current_price = stock_data.iloc[0]['close']
                    portfolio_value += position['shares'] * current_price
            
            portfolio_values.append(portfolio_value)
            
            # Calculate daily return
            if len(portfolio_values) > 1:
                daily_return = (portfolio_values[-1] - portfolio_values[-2]) / portfolio_values[-2]
                daily_returns.append(daily_return)
        
        return {
            'final_capital': capital,
            'portfolio_values': portfolio_values,
            'daily_returns': daily_returns,
            'trades': trades,
            'positions': positions
        }
    
    def calculate_metrics(self, results):
        """Calculate comprehensive performance metrics"""
        trades = results['trades']
        daily_returns = results['daily_returns']
        portfolio_values = results['portfolio_values']
        
        # Basic metrics
        total_return = (results['final_capital'] - self.initial_capital) / self.initial_capital
        
        # Trade statistics
        buy_trades = [t for t in trades if t['type'] == 'BUY']
        sell_trades = [t for t in trades if t['type'] == 'SELL']
        
        winning_trades = [t for t in sell_trades if t['pnl'] > 0]
        losing_trades = [t for t in sell_trades if t['pnl'] <= 0]
        
        win_rate = len(winning_trades) / len(sell_trades) if sell_trades else 0
        
        # P&L metrics
        total_pnl = sum(t['pnl'] for t in sell_trades)
        gross_profit = sum(t['pnl'] for t in winning_trades)
        gross_loss = sum(t['pnl'] for t in losing_trades)
        
        profit_factor = abs(gross_profit / gross_loss) if gross_loss != 0 else float('inf')
        
        # Risk metrics
        if daily_returns:
            returns_array = np.array(daily_returns)
            volatility = np.std(returns_array) * np.sqrt(252)  # Annualized
            sharpe_ratio = (total_return / volatility) if volatility > 0 else 0
            
            # Maximum drawdown
            peak = portfolio_values[0]
            max_drawdown = 0
            for value in portfolio_values:
                if value > peak:
                    peak = value
                drawdown = (peak - value) / peak
                max_drawdown = max(max_drawdown, drawdown)
        else:
            volatility = 0
            sharpe_ratio = 0
            max_drawdown = 0
        
        return {
            'total_return': total_return,
            'total_trades': len(buy_trades),
            'win_rate': win_rate,
            'profit_factor': profit_factor,
            'total_pnl': total_pnl,
            'gross_profit': gross_profit,
            'gross_loss': gross_loss,
            'volatility': volatility,
            'sharpe_ratio': sharpe_ratio,
            'max_drawdown': max_drawdown,
            'avg_winner': gross_profit / len(winning_trades) if winning_trades else 0,
            'avg_loser': gross_loss / len(losing_trades) if losing_trades else 0,
            'winning_trades': len(winning_trades),
            'losing_trades': len(losing_trades)
        }
    
    def generate_evaluation_report(self, metrics, results):
        """Generate comprehensive evaluation report"""
        print("\n" + "=" * 80)
        print("🚀 COMPREHENSIVE KOREAN TRADING SYSTEM EVALUATION")
        print("=" * 80)
        
        print(f"\n💰 PERFORMANCE SUMMARY")
        print("-" * 50)
        print(f"Initial Capital:     ₩{self.initial_capital:,}")
        print(f"Final Capital:       ₩{results['final_capital']:,.0f}")
        print(f"Total Return:        {metrics['total_return']:+.2%}")
        print(f"Total P&L:           ₩{metrics['total_pnl']:,.0f}")
        
        print(f"\n📊 TRADING STATISTICS")
        print("-" * 50)
        print(f"Total Trades:        {metrics['total_trades']}")
        print(f"Winning Trades:      {metrics['winning_trades']}")
        print(f"Losing Trades:       {metrics['losing_trades']}")
        print(f"Win Rate:            {metrics['win_rate']:.1%}")
        print(f"Profit Factor:       {metrics['profit_factor']:.2f}")
        
        print(f"\n💰 P&L ANALYSIS")
        print("-" * 50)
        print(f"Gross Profit:        ₩{metrics['gross_profit']:,.0f}")
        print(f"Gross Loss:          ₩{metrics['gross_loss']:,.0f}")
        print(f"Average Winner:      ₩{metrics['avg_winner']:,.0f}")
        print(f"Average Loser:       ₩{metrics['avg_loser']:,.0f}")
        
        print(f"\n⚖️ RISK METRICS")
        print("-" * 50)
        print(f"Maximum Drawdown:    {metrics['max_drawdown']:.2%}")
        print(f"Volatility:          {metrics['volatility']:.2%}")
        print(f"Sharpe Ratio:        {metrics['sharpe_ratio']:.2f}")
        
        # Performance grading
        print(f"\n🏆 PERFORMANCE EVALUATION")
        print("-" * 50)
        
        # Grade individual components
        return_grade = self.grade_returns(metrics['total_return'])
        risk_grade = self.grade_risk(metrics['max_drawdown'], metrics['sharpe_ratio'])
        consistency_grade = self.grade_consistency(metrics['win_rate'], metrics['profit_factor'])
        
        print(f"Returns:             {return_grade}")
        print(f"Risk Management:     {risk_grade}")
        print(f"Consistency:         {consistency_grade}")
        
        # Overall grade
        overall_grade = self.calculate_overall_grade(return_grade, risk_grade, consistency_grade)
        print(f"Overall Grade:       {overall_grade}")
        
        # Recommendations
        print(f"\n💡 RECOMMENDATIONS")
        print("-" * 50)
        self.generate_recommendations(metrics)
        
        return {
            'metrics': metrics,
            'grades': {
                'returns': return_grade,
                'risk': risk_grade,
                'consistency': consistency_grade,
                'overall': overall_grade
            }
        }
    
    def grade_returns(self, total_return):
        """Grade return performance"""
        annualized_return = total_return  # Assuming 1-year backtest
        
        if annualized_return >= 0.20:
            return "A+ (Excellent)"
        elif annualized_return >= 0.15:
            return "A (Very Good)"
        elif annualized_return >= 0.10:
            return "B+ (Good)"
        elif annualized_return >= 0.05:
            return "B (Satisfactory)"
        elif annualized_return >= 0:
            return "C (Below Average)"
        else:
            return "D (Poor)"
    
    def grade_risk(self, max_drawdown, sharpe_ratio):
        """Grade risk management"""
        if max_drawdown <= 0.05 and sharpe_ratio >= 2.0:
            return "A+ (Excellent)"
        elif max_drawdown <= 0.10 and sharpe_ratio >= 1.5:
            return "A (Very Good)"
        elif max_drawdown <= 0.15 and sharpe_ratio >= 1.0:
            return "B+ (Good)"
        elif max_drawdown <= 0.20 and sharpe_ratio >= 0.5:
            return "B (Satisfactory)"
        elif max_drawdown <= 0.30:
            return "C (Below Average)"
        else:
            return "D (Poor)"
    
    def grade_consistency(self, win_rate, profit_factor):
        """Grade consistency"""
        if win_rate >= 0.60 and profit_factor >= 1.5:
            return "A+ (Excellent)"
        elif win_rate >= 0.55 and profit_factor >= 1.3:
            return "A (Very Good)"
        elif win_rate >= 0.50 and profit_factor >= 1.2:
            return "B+ (Good)"
        elif win_rate >= 0.45 and profit_factor >= 1.1:
            return "B (Satisfactory)"
        elif win_rate >= 0.40 and profit_factor >= 1.0:
            return "C (Below Average)"
        else:
            return "D (Poor)"
    
    def calculate_overall_grade(self, return_grade, risk_grade, consistency_grade):
        """Calculate overall grade"""
        grade_points = {
            'A+': 4.3, 'A': 4.0, 'B+': 3.3, 'B': 3.0, 'C': 2.0, 'D': 1.0
        }
        
        return_points = grade_points.get(return_grade.split()[0], 1.0)
        risk_points = grade_points.get(risk_grade.split()[0], 1.0)
        consistency_points = grade_points.get(consistency_grade.split()[0], 1.0)
        
        # Weighted average (risk management is most important)
        overall_points = (return_points * 0.3 + risk_points * 0.4 + consistency_points * 0.3)
        
        if overall_points >= 4.0:
            return "A+ (Excellent - Ready for Live Trading)"
        elif overall_points >= 3.5:
            return "A (Very Good - Minor Optimizations Needed)"
        elif overall_points >= 3.0:
            return "B+ (Good - Some Improvements Required)"
        elif overall_points >= 2.5:
            return "B (Satisfactory - Significant Work Needed)"
        elif overall_points >= 2.0:
            return "C (Below Average - Major Overhaul Required)"
        else:
            return "D (Poor - Not Suitable for Live Trading)"
    
    def generate_recommendations(self, metrics):
        """Generate specific recommendations"""
        recommendations = []
        
        # Return recommendations
        if metrics['total_return'] < 0.10:
            recommendations.append("• Increase position sizing or improve signal quality")
        
        # Risk recommendations
        if metrics['max_drawdown'] > 0.15:
            recommendations.append("• Implement tighter stop losses or better risk management")
        
        if metrics['sharpe_ratio'] < 1.0:
            recommendations.append("• Reduce volatility through better entry timing")
        
        # Consistency recommendations
        if metrics['win_rate'] < 0.50:
            recommendations.append("• Improve signal filtering to increase win rate")
        
        if metrics['profit_factor'] < 1.2:
            recommendations.append("• Optimize profit targets and stop losses")
        
        # Trading frequency recommendations
        if metrics['total_trades'] < 50:
            recommendations.append("• Increase trading frequency for more opportunities")
        elif metrics['total_trades'] > 500:
            recommendations.append("• Reduce overtrading to improve quality")
        
        # General recommendations
        recommendations.extend([
            "• Consider implementing dynamic position sizing",
            "• Add market regime detection for adaptive parameters",
            "• Implement real-time performance monitoring",
            "• Consider adding more Korean stocks to universe"
        ])
        
        for rec in recommendations:
            print(rec)


def main():
    """Run comprehensive backtest evaluation"""
    evaluator = ComprehensiveBacktestEvaluator()
    
    # Load data
    data = evaluator.load_historical_data()
    
    # Run backtest
    results = evaluator.run_backtest(data)
    
    # Calculate metrics
    metrics = evaluator.calculate_metrics(results)
    
    # Generate evaluation report
    evaluation = evaluator.generate_evaluation_report(metrics, results)
    
    # Save results
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    results_file = f"backtest_evaluation_{timestamp}.json"
    
    with open(results_file, 'w') as f:
        json.dump({
            'timestamp': timestamp,
            'metrics': metrics,
            'evaluation': evaluation,
            'system_parameters': {
                'initial_capital': evaluator.initial_capital,
                'position_size': evaluator.position_size,
                'max_positions': evaluator.max_positions,
                'stop_loss': evaluator.stop_loss,
                'take_profit': evaluator.take_profit,
                'commission': evaluator.commission
            }
        }, f, indent=2, default=str)
    
    print(f"\n📁 Results saved to: {results_file}")
    print("\n🚀 Evaluation complete!")


if __name__ == "__main__":
    main()