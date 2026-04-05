#!/usr/bin/env python3
"""
Integrated Professional Korean Trading System
Combines institutional-grade screening with enhanced trading execution
"""

import asyncio
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import json
from pathlib import Path
import logging
from typing import Dict, List, Optional

from professional_korean_screener import ProfessionalKoreanScreener, MarketHealthMetrics, StockMetrics
from enhanced_trading_system import EnhancedKoreanTradingSystem

class IntegratedProfessionalTradingSystem:
    """
    Professional Korean trading system integrating:
    - Institutional-grade market screening
    - Advanced risk management
    - Professional execution engine
    """
    
    def __init__(self, initial_capital: float = 100_000_000):
        self.screener = ProfessionalKoreanScreener()
        self.trading_system = EnhancedKoreanTradingSystem(initial_capital)
        
        # Professional parameters
        self.screening_frequency = 300  # 5 minutes
        self.max_daily_trades = 5
        self.daily_trade_count = 0
        self.last_screening_time = None
        
        # Market regime tracking
        self.current_market_regime = "neutral"
        self.market_health_history = []
        
        # Performance tracking
        self.daily_performance = []
        self.screening_results_history = []
        
        self.logger = self._setup_logging()
    
    def _setup_logging(self):
        """Setup comprehensive logging"""
        log_dir = Path("logs/professional_system")
        log_dir.mkdir(parents=True, exist_ok=True)
        
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler(log_dir / f"professional_system_{datetime.now().strftime('%Y%m%d')}.log"),
                logging.StreamHandler()
            ]
        )
        return logging.getLogger(__name__)
    
    async def run_professional_trading_session(self, market_data: pd.DataFrame):
        """
        Run a complete professional trading session
        """
        self.logger.info("🚀 Starting Professional Korean Trading Session")
        self.logger.info("=" * 70)
        
        session_start = datetime.now()
        
        try:
            # 1. Market Health Assessment
            self.logger.info("📊 Phase 1: Market Health Assessment")
            market_health = self.screener.assess_market_health(market_data)
            self._update_market_regime(market_health)
            
            # 2. Sector Leadership Analysis
            self.logger.info("🎯 Phase 2: Sector Leadership Analysis")
            leading_sectors = self.screener.identify_leading_sectors(market_data)
            
            # 3. Comprehensive Stock Screening
            self.logger.info("🔍 Phase 3: Comprehensive Stock Screening")
            screening_results = self.screener.run_comprehensive_screening(market_data)
            
            # 4. Trading Decision Engine
            self.logger.info("💡 Phase 4: Trading Decision Engine")
            trading_decisions = await self._make_trading_decisions(screening_results, market_data)
            
            # 5. Risk-Managed Execution
            self.logger.info("⚖️ Phase 5: Risk-Managed Execution")
            execution_results = await self._execute_trading_decisions(trading_decisions, market_data)
            
            # 6. Performance Analysis
            self.logger.info("📈 Phase 6: Performance Analysis")
            performance_summary = self._analyze_session_performance(execution_results)
            
            # 7. Generate Professional Report
            session_report = self._generate_session_report(
                market_health, leading_sectors, screening_results, 
                trading_decisions, execution_results, performance_summary
            )
            
            session_duration = (datetime.now() - session_start).total_seconds()
            self.logger.info(f"✅ Professional trading session completed in {session_duration:.1f} seconds")
            
            return session_report
            
        except Exception as e:
            self.logger.error(f"❌ Professional trading session failed: {e}")
            return None
    
    def _update_market_regime(self, market_health: MarketHealthMetrics):
        """Update market regime based on health metrics"""
        
        self.market_health_history.append({
            'timestamp': datetime.now(),
            'score': market_health.market_health_score,
            'kospi_ma_position': market_health.kospi_ma_position,
            'trading_volume': market_health.trading_volume_kospi
        })
        
        # Keep only last 20 readings
        if len(self.market_health_history) > 20:
            self.market_health_history = self.market_health_history[-20:]
        
        # Determine market regime
        avg_score = np.mean([h['score'] for h in self.market_health_history[-5:]])
        
        if avg_score >= 80:
            self.current_market_regime = "bull_market"
        elif avg_score >= 60:
            self.current_market_regime = "healthy"
        elif avg_score >= 40:
            self.current_market_regime = "neutral"
        elif avg_score >= 20:
            self.current_market_regime = "weak"
        else:
            self.current_market_regime = "bear_market"
        
        self.logger.info(f"📊 Market Regime: {self.current_market_regime} (Score: {market_health.market_health_score})")
    
    async def _make_trading_decisions(self, screening_results: Dict, market_data: pd.DataFrame) -> Dict:
        """
        Professional trading decision engine
        """
        
        decisions = {
            'buy_candidates': [],
            'sell_candidates': [],
            'hold_decisions': [],
            'market_regime_adjustment': None
        }
        
        # Market regime-based position sizing adjustment
        regime_multiplier = self._get_regime_position_multiplier()
        
        # Analyze buy candidates
        for candidate in screening_results['final_candidates']:
            
            # Professional entry criteria
            entry_decision = self._evaluate_entry_criteria(candidate, screening_results['market_health'])
            
            if entry_decision['should_enter']:
                
                # Calculate professional position size
                position_size = self._calculate_professional_position_size(
                    candidate, screening_results['market_health'], regime_multiplier
                )
                
                decisions['buy_candidates'].append({
                    'stock': candidate,
                    'entry_price': candidate.current_price,
                    'position_size': position_size,
                    'entry_reason': entry_decision['reason'],
                    'confidence': entry_decision['confidence'],
                    'stop_loss': candidate.current_price * 0.94,  # 6% stop
                    'take_profit': candidate.current_price * 1.12,  # 12% target
                    'max_hold_days': 30
                })
        
        # Analyze current positions for exits
        for symbol, position in self.trading_system.positions.items():
            
            # Get current stock data
            current_data = market_data[market_data['symbol'] == symbol].tail(1)
            if len(current_data) == 0:
                continue
            
            current_price = current_data.iloc[0]['close']
            
            # Professional exit criteria
            exit_decision = self._evaluate_exit_criteria(position, current_price, screening_results['market_health'])
            
            if exit_decision['should_exit']:
                decisions['sell_candidates'].append({
                    'symbol': symbol,
                    'exit_price': current_price,
                    'exit_reason': exit_decision['reason'],
                    'expected_pnl': (current_price - position['entry_price']) * position['shares']
                })
            else:
                decisions['hold_decisions'].append({
                    'symbol': symbol,
                    'hold_reason': exit_decision['hold_reason'],
                    'current_pnl': (current_price - position['entry_price']) * position['shares']
                })
        
        # Market regime adjustment
        if self.current_market_regime in ['bear_market', 'weak']:
            decisions['market_regime_adjustment'] = 'reduce_exposure'
        elif self.current_market_regime == 'bull_market':
            decisions['market_regime_adjustment'] = 'increase_exposure'
        
        return decisions
    
    def _evaluate_entry_criteria(self, candidate: StockMetrics, market_health: MarketHealthMetrics) -> Dict:
        """
        Professional entry criteria evaluation
        Based on institutional trading standards
        """
        
        confidence = 0
        reasons = []
        
        # 1. Breakout confirmation (돌파 확인)
        if candidate.breakout_level in ["52w_high_breakout", "3m_high_breakout"]:
            confidence += 25
            reasons.append(f"Strong breakout: {candidate.breakout_level}")
        elif candidate.breakout_level == "box_breakout":
            confidence += 15
            reasons.append("Box breakout confirmed")
        
        # 2. Volume confirmation (거래량 확인)
        if candidate.volume_ratio >= 3.0:
            confidence += 20
            reasons.append(f"Exceptional volume: {candidate.volume_ratio:.1f}x")
        elif candidate.volume_ratio >= 2.0:
            confidence += 15
            reasons.append(f"Strong volume: {candidate.volume_ratio:.1f}x")
        elif candidate.volume_ratio >= 1.5:
            confidence += 10
            reasons.append(f"Good volume: {candidate.volume_ratio:.1f}x")
        
        # 3. Momentum confirmation (모멘텀 확인)
        if candidate.price_momentum_1m >= 0.15:
            confidence += 20
            reasons.append(f"Strong momentum: {candidate.price_momentum_1m:.1%}")
        elif candidate.price_momentum_1m >= 0.08:
            confidence += 15
            reasons.append(f"Good momentum: {candidate.price_momentum_1m:.1%}")
        
        # 4. Technical alignment (차트 정배열)
        if (candidate.ma20_position > 0 and candidate.ma60_position > 0 and 
            candidate.ma120_position > 0):
            confidence += 15
            reasons.append("Perfect MA alignment")
        elif candidate.ma20_position > 0 and candidate.ma60_position > 0:
            confidence += 10
            reasons.append("Good MA alignment")
        
        # 5. Fundamental strength (펀더멘탈)
        if candidate.fundamental_score >= 80:
            confidence += 15
            reasons.append("Excellent fundamentals")
        elif candidate.fundamental_score >= 60:
            confidence += 10
            reasons.append("Good fundamentals")
        
        # 6. Market health consideration
        if market_health.market_health_score >= 70:
            confidence += 10
            reasons.append("Healthy market environment")
        elif market_health.market_health_score < 30:
            confidence -= 20
            reasons.append("Weak market environment")
        
        # 7. News catalyst (재료)
        if candidate.news_catalyst:
            confidence += 10
            reasons.append("News catalyst present")
        
        # 8. Supply/demand (수급)
        if candidate.foreign_net_buying > 0:
            confidence += 5
            reasons.append("Foreign buying support")
        
        # Decision threshold
        should_enter = confidence >= 60 and len(reasons) >= 3
        
        return {
            'should_enter': should_enter,
            'confidence': confidence,
            'reason': '; '.join(reasons[:3])  # Top 3 reasons
        }
    
    def _evaluate_exit_criteria(self, position: Dict, current_price: float, 
                              market_health: MarketHealthMetrics) -> Dict:
        """
        Professional exit criteria evaluation
        """
        
        pnl_pct = (current_price - position['entry_price']) / position['entry_price']
        days_held = (datetime.now() - position['entry_date']).days
        
        # Stop loss
        if current_price <= position['stop_loss']:
            return {
                'should_exit': True,
                'reason': 'stop_loss_hit',
                'hold_reason': None
            }
        
        # Take profit
        if current_price >= position['take_profit']:
            return {
                'should_exit': True,
                'reason': 'take_profit_hit',
                'hold_reason': None
            }
        
        # Trailing stop
        if position.get('trailing_stop') and current_price <= position['trailing_stop']:
            return {
                'should_exit': True,
                'reason': 'trailing_stop_hit',
                'hold_reason': None
            }
        
        # Time-based exit
        if days_held >= 30:
            return {
                'should_exit': True,
                'reason': 'max_hold_time',
                'hold_reason': None
            }
        
        # Market regime exit
        if self.current_market_regime == 'bear_market' and pnl_pct > 0.03:
            return {
                'should_exit': True,
                'reason': 'market_regime_protection',
                'hold_reason': None
            }
        
        # Profit protection (lock in gains)
        if pnl_pct > 0.20:  # 20% profit
            return {
                'should_exit': True,
                'reason': 'profit_protection',
                'hold_reason': None
            }
        
        # Hold decision
        hold_reasons = []
        
        if pnl_pct > 0:
            hold_reasons.append("position_profitable")
        
        if days_held < 7:
            hold_reasons.append("early_stage")
        
        if market_health.market_health_score > 50:
            hold_reasons.append("healthy_market")
        
        return {
            'should_exit': False,
            'reason': None,
            'hold_reason': '; '.join(hold_reasons) if hold_reasons else "monitoring"
        }
    
    def _get_regime_position_multiplier(self) -> float:
        """Get position size multiplier based on market regime"""
        
        multipliers = {
            'bull_market': 1.2,
            'healthy': 1.0,
            'neutral': 0.8,
            'weak': 0.5,
            'bear_market': 0.3
        }
        
        return multipliers.get(self.current_market_regime, 0.8)
    
    def _calculate_professional_position_size(self, candidate: StockMetrics, 
                                            market_health: MarketHealthMetrics,
                                            regime_multiplier: float) -> float:
        """
        Calculate professional position size
        """
        
        base_size = 0.12  # 12% base
        
        # Confidence adjustment
        confidence_multiplier = candidate.total_score / 100
        
        # Volatility adjustment
        if candidate.volume_ratio > 3.0:
            volatility_multiplier = 0.8  # Reduce for high volatility
        else:
            volatility_multiplier = 1.0
        
        # Market health adjustment
        if market_health.market_health_score < 40:
            health_multiplier = 0.6
        else:
            health_multiplier = 1.0
        
        final_size = (base_size * confidence_multiplier * volatility_multiplier * 
                     health_multiplier * regime_multiplier)
        
        return max(0.05, min(0.20, final_size))  # 5-20% range
    
    async def _execute_trading_decisions(self, decisions: Dict, market_data: pd.DataFrame) -> Dict:
        """
        Execute trading decisions with professional risk management
        """
        
        execution_results = {
            'executed_buys': [],
            'executed_sells': [],
            'rejected_trades': [],
            'execution_summary': {}
        }
        
        # Execute sell orders first
        for sell_decision in decisions['sell_candidates']:
            try:
                success = self.trading_system.execute_enhanced_sell({
                    'symbol': sell_decision['symbol'],
                    'price': sell_decision['exit_price'],
                    'reason': sell_decision['exit_reason'],
                    'pnl': sell_decision['expected_pnl'],
                    'pnl_pct': sell_decision['expected_pnl'] / self.trading_system.positions[sell_decision['symbol']]['cost']
                })
                
                if success:
                    execution_results['executed_sells'].append(sell_decision)
                    self.logger.info(f"✅ SELL executed: {sell_decision['symbol']} - {sell_decision['exit_reason']}")
                
            except Exception as e:
                self.logger.error(f"❌ SELL failed: {sell_decision['symbol']} - {e}")
                execution_results['rejected_trades'].append({
                    'type': 'SELL',
                    'symbol': sell_decision['symbol'],
                    'reason': str(e)
                })
        
        # Execute buy orders
        for buy_decision in decisions['buy_candidates']:
            
            # Check daily trade limit
            if self.daily_trade_count >= self.max_daily_trades:
                execution_results['rejected_trades'].append({
                    'type': 'BUY',
                    'symbol': buy_decision['stock'].symbol,
                    'reason': 'daily_trade_limit_exceeded'
                })
                continue
            
            try:
                # Prepare opportunity data for enhanced system
                opportunity = {
                    'symbol': buy_decision['stock'].symbol,
                    'price': buy_decision['entry_price'],
                    'ha_score': buy_decision['stock'].total_score,
                    'sector': buy_decision['stock'].sector,
                    'volume': buy_decision['stock'].volume_ratio * 1000000,  # Simulated
                    'avg_volume': 1000000,  # Simulated
                    'market_regime': {
                        'volatility': 0.02,
                        'trend_strength': 0.05,
                        'regime': self.current_market_regime
                    }
                }
                
                success = self.trading_system.execute_enhanced_buy(opportunity)
                
                if success:
                    execution_results['executed_buys'].append(buy_decision)
                    self.daily_trade_count += 1
                    self.logger.info(f"✅ BUY executed: {buy_decision['stock'].symbol} - {buy_decision['entry_reason']}")
                
            except Exception as e:
                self.logger.error(f"❌ BUY failed: {buy_decision['stock'].symbol} - {e}")
                execution_results['rejected_trades'].append({
                    'type': 'BUY',
                    'symbol': buy_decision['stock'].symbol,
                    'reason': str(e)
                })
        
        # Update execution summary
        execution_results['execution_summary'] = {
            'buys_executed': len(execution_results['executed_buys']),
            'sells_executed': len(execution_results['executed_sells']),
            'trades_rejected': len(execution_results['rejected_trades']),
            'daily_trade_count': self.daily_trade_count
        }
        
        return execution_results
    
    def _analyze_session_performance(self, execution_results: Dict) -> Dict:
        """
        Analyze session performance
        """
        
        system_status = self.trading_system.get_system_status()
        
        performance_summary = {
            'portfolio_value': system_status['performance']['portfolio_value'],
            'total_return': system_status['performance']['total_return'],
            'active_positions': system_status['performance']['active_positions'],
            'current_drawdown': system_status['performance']['current_drawdown'],
            'session_trades': execution_results['execution_summary']['buys_executed'] + execution_results['execution_summary']['sells_executed'],
            'win_rate': system_status['trading_stats']['win_rate'],
            'total_pnl': system_status['trading_stats']['total_pnl']
        }
        
        return performance_summary
    
    def _generate_session_report(self, market_health: MarketHealthMetrics, 
                                leading_sectors: Dict, screening_results: Dict,
                                trading_decisions: Dict, execution_results: Dict,
                                performance_summary: Dict) -> Dict:
        """
        Generate comprehensive session report
        """
        
        report = {
            'timestamp': datetime.now().isoformat(),
            'session_type': 'professional_trading',
            'market_analysis': {
                'market_health_score': market_health.market_health_score,
                'market_regime': self.current_market_regime,
                'leading_sectors': list(leading_sectors.keys())[:3],
                'qualified_stocks_count': len(screening_results['qualified_stocks']),
                'final_candidates_count': len(screening_results['final_candidates'])
            },
            'trading_activity': {
                'buy_signals_generated': len(trading_decisions['buy_candidates']),
                'sell_signals_generated': len(trading_decisions['sell_candidates']),
                'trades_executed': execution_results['execution_summary']['buys_executed'] + execution_results['execution_summary']['sells_executed'],
                'trades_rejected': execution_results['execution_summary']['trades_rejected']
            },
            'performance_metrics': performance_summary,
            'risk_metrics': {
                'current_drawdown': performance_summary['current_drawdown'],
                'active_positions': performance_summary['active_positions'],
                'market_regime': self.current_market_regime
            }
        }
        
        return report
    
    def display_professional_dashboard(self, session_report: Dict):
        """
        Display professional trading dashboard
        """
        
        print("\n" + "🚀" + "=" * 78 + "🚀")
        print("🚀" + " " * 20 + "PROFESSIONAL KOREAN TRADING SYSTEM" + " " * 23 + "🚀")
        print("🚀" + "=" * 78 + "🚀")
        
        # Market Analysis
        print(f"\n📊 MARKET ANALYSIS")
        print("-" * 50)
        print(f"Market Health Score:    {session_report['market_analysis']['market_health_score']}/100")
        print(f"Market Regime:          {session_report['market_analysis']['market_regime'].upper()}")
        print(f"Leading Sectors:        {', '.join(session_report['market_analysis']['leading_sectors'])}")
        print(f"Qualified Stocks:       {session_report['market_analysis']['qualified_stocks_count']}")
        print(f"Final Candidates:       {session_report['market_analysis']['final_candidates_count']}")
        
        # Trading Activity
        print(f"\n🎯 TRADING ACTIVITY")
        print("-" * 50)
        print(f"Buy Signals:            {session_report['trading_activity']['buy_signals_generated']}")
        print(f"Sell Signals:           {session_report['trading_activity']['sell_signals_generated']}")
        print(f"Trades Executed:        {session_report['trading_activity']['trades_executed']}")
        print(f"Trades Rejected:        {session_report['trading_activity']['trades_rejected']}")
        
        # Performance
        print(f"\n📈 PERFORMANCE METRICS")
        print("-" * 50)
        print(f"Portfolio Value:        ₩{session_report['performance_metrics']['portfolio_value']:,.0f}")
        print(f"Total Return:           {session_report['performance_metrics']['total_return']:+.2%}")
        print(f"Active Positions:       {session_report['performance_metrics']['active_positions']}")
        print(f"Win Rate:               {session_report['performance_metrics']['win_rate']:.1%}")
        print(f"Total P&L:              ₩{session_report['performance_metrics']['total_pnl']:,.0f}")
        
        # Risk Metrics
        print(f"\n⚖️ RISK METRICS")
        print("-" * 50)
        print(f"Current Drawdown:       {session_report['risk_metrics']['current_drawdown']:.2%}")
        print(f"Market Regime:          {session_report['risk_metrics']['market_regime'].upper()}")
        
        print("\n🚀" + "=" * 78 + "🚀")
        print("🚀" + " " * 25 + "PROFESSIONAL SYSTEM OPERATIONAL" + " " * 22 + "🚀")
        print("🚀" + "=" * 78 + "🚀")


async def main():
    """
    Demonstration of integrated professional system
    """
    print("🚀 Integrated Professional Korean Trading System")
    print("=" * 70)
    
    # Initialize system
    system = IntegratedProfessionalTradingSystem()
    
    # Generate sample market data
    print("📊 Generating comprehensive market data...")
    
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
    
    # Run professional trading session
    print("🔍 Running professional trading session...")
    session_report = await system.run_professional_trading_session(market_df)
    
    if session_report:
        # Display results
        system.display_professional_dashboard(session_report)
        
        # Save report
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        report_file = f"professional_session_report_{timestamp}.json"
        
        with open(report_file, 'w') as f:
            json.dump(session_report, f, indent=2, default=str)
        
        print(f"\n📁 Session report saved to: {report_file}")
    
    print("\n✅ Professional Korean trading system demonstration complete!")


if __name__ == "__main__":
    asyncio.run(main())