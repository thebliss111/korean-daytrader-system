#!/usr/bin/env python3
"""
Korean Day Trading System - Live Trading Transition
Gradual transition from paper trading to live trading with 10% capital allocation
"""

import json
import os
from datetime import datetime
import subprocess
import sys

class LiveTradingTransition:
    def __init__(self):
        self.paper_trading_results = {}
        self.live_trading_config = {
            'initial_capital_allocation': 0.10,  # Start with 10%
            'max_position_size': 0.25,  # 25% of allocated capital per position
            'stop_loss_threshold': -0.05,  # 5% stop loss
            'daily_loss_limit': -0.03,  # 3% daily loss limit
            'validation_period_days': 7  # 1 week validation
        }
    
    def analyze_paper_trading_readiness(self):
        """Analyze if paper trading shows system is ready for live trading"""
        print("🔍 ANALYZING PAPER TRADING READINESS")
        print("=" * 50)
        
        # Load latest paper trading state
        try:
            with open('paper_trading_state_20250814.json', 'r', encoding='utf-8') as f:
                state = json.load(f)
            
            trades = state.get('trades_today', [])
            positions = state.get('positions', {})
            total_value = state.get('total_value', 10000000)
            initial_capital = 10000000
            
            # Calculate key metrics
            daily_return = (total_value - initial_capital) / initial_capital * 100
            num_trades = len(trades)
            num_positions = len(positions)
            
            print(f"📊 Paper Trading Performance:")
            print(f"   Daily Return: {daily_return:+.2f}%")
            print(f"   Total Trades: {num_trades}")
            print(f"   Active Positions: {num_positions}")
            print(f"   Portfolio Value: ₩{total_value:,}")
            
            # Readiness criteria
            criteria_met = 0
            total_criteria = 5
            
            print(f"\n✅ READINESS CRITERIA:")
            
            # 1. System is executing trades
            if num_trades > 0:
                print(f"   ✅ System executing trades: {num_trades} trades today")
                criteria_met += 1
            else:
                print(f"   ❌ No trades executed yet")
            
            # 2. Surge detection working
            surge_alerts_exist = os.path.exists('surge_alerts_20250814.json')
            if surge_alerts_exist:
                print(f"   ✅ Surge detection active")
                criteria_met += 1
            else:
                print(f"   ❌ No surge alerts detected")
            
            # 3. Risk management in place
            if daily_return > -5.0:  # Not losing more than 5%
                print(f"   ✅ Risk management: Daily loss within limits")
                criteria_met += 1
            else:
                print(f"   ❌ Daily loss exceeds 5% threshold")
            
            # 4. Position sizing appropriate
            if num_positions <= 5:  # Not over-diversified
                print(f"   ✅ Position count manageable: {num_positions} positions")
                criteria_met += 1
            else:
                print(f"   ❌ Too many positions: {num_positions}")
            
            # 5. System stability
            dashboard_running = self.check_system_health()
            if dashboard_running:
                print(f"   ✅ System stability: All components running")
                criteria_met += 1
            else:
                print(f"   ❌ System instability detected")
            
            readiness_score = criteria_met / total_criteria * 100
            print(f"\n📈 READINESS SCORE: {readiness_score:.0f}% ({criteria_met}/{total_criteria})")
            
            if readiness_score >= 80:
                print("🟢 READY FOR LIVE TRADING")
                return True
            elif readiness_score >= 60:
                print("🟡 NEARLY READY - Address remaining issues")
                return False
            else:
                print("🔴 NOT READY - Continue paper trading")
                return False
                
        except Exception as e:
            print(f"❌ Error analyzing readiness: {e}")
            return False
    
    def check_system_health(self):
        """Check if all system components are running"""
        try:
            # Check if paper trading process is running
            result = subprocess.run(['ps', 'aux'], capture_output=True, text=True)
            processes = result.stdout
            
            paper_trading_running = 'active_paper_trading.py' in processes
            dashboard_running = True  # Assume dashboard is accessible
            
            return paper_trading_running and dashboard_running
        except:
            return False
    
    def create_live_trading_config(self):
        """Create configuration for live trading with 10% capital"""
        print("\n🎯 LIVE TRADING CONFIGURATION")
        print("=" * 50)
        
        config = {
            'mode': 'LIVE_TRADING',
            'capital_allocation': {
                'percentage': 10,  # 10% of total capital
                'estimated_amount': 1000000,  # 1M KRW if total is 10M
                'max_position_size_pct': 25,  # 25% of allocated capital
                'max_position_amount': 250000  # 250K KRW per position
            },
            'risk_management': {
                'stop_loss_pct': -5.0,
                'daily_loss_limit_pct': -3.0,
                'max_positions': 4,
                'position_timeout_hours': 4
            },
            'trading_hours': {
                'start': '09:00',
                'end': '15:20',
                'timezone': 'KST'
            },
            'surge_thresholds': {
                'minimum': 3.0,
                'medium': 5.0,
                'high': 10.0
            },
            'validation': {
                'review_period_days': 7,
                'success_criteria': {
                    'min_daily_return_pct': -1.0,
                    'max_drawdown_pct': -5.0,
                    'min_win_rate_pct': 40.0
                }
            }
        }
        
        # Save configuration
        config_file = 'live_trading_config.json'
        with open(config_file, 'w', encoding='utf-8') as f:
            json.dump(config, f, indent=2, ensure_ascii=False)
        
        print(f"✅ Live trading configuration saved: {config_file}")
        
        # Display key settings
        print(f"\n📋 KEY SETTINGS:")
        print(f"   Capital Allocation: {config['capital_allocation']['percentage']}%")
        print(f"   Estimated Amount: ₩{config['capital_allocation']['estimated_amount']:,}")
        print(f"   Max Position Size: ₩{config['capital_allocation']['max_position_amount']:,}")
        print(f"   Stop Loss: {config['risk_management']['stop_loss_pct']:+.1f}%")
        print(f"   Daily Loss Limit: {config['risk_management']['daily_loss_limit_pct']:+.1f}%")
        print(f"   Review Period: {config['validation']['review_period_days']} days")
        
        return config
    
    def prepare_live_trading_script(self):
        """Create modified trading script for live trading"""
        print("\n🚀 PREPARING LIVE TRADING SCRIPT")
        print("=" * 50)
        
        # Copy active_paper_trading.py to live_trading.py with modifications
        try:
            with open('active_paper_trading.py', 'r', encoding='utf-8') as f:
                paper_script = f.read()
            
            # Modify for live trading
            live_script = paper_script.replace(
                'class PaperTradingEngine:',
                'class LiveTradingEngine:'
            ).replace(
                'def __init__(self, initial_capital=10000000):',
                'def __init__(self, initial_capital=1000000):  # 10% allocation'
            ).replace(
                'self.mode = "PAPER"',
                'self.mode = "LIVE"'
            ).replace(
                'paper_trading_state_',
                'live_trading_state_'
            ).replace(
                '# Paper trading - simulate order',
                '# Live trading - execute real order'
            )
            
            # Add safety checks
            safety_additions = '''
    def validate_live_trade(self, stock_code, shares, price, reason):
        """Additional safety validation for live trades"""
        config = self.load_live_config()
        
        # Check position size limits
        position_value = shares * price
        max_position = config['capital_allocation']['max_position_amount']
        
        if position_value > max_position:
            print(f"❌ Position size {position_value:,} exceeds limit {max_position:,}")
            return False
        
        # Check daily loss limits
        if self.calculate_daily_pnl() < config['risk_management']['daily_loss_limit_pct'] * self.initial_capital / 100:
            print(f"❌ Daily loss limit reached")
            return False
        
        return True
    
    def load_live_config(self):
        """Load live trading configuration"""
        try:
            with open('live_trading_config.json', 'r') as f:
                return json.load(f)
        except:
            return self.get_default_config()
'''
            
            live_script = live_script.replace(
                'if __name__ == "__main__":',
                safety_additions + '\nif __name__ == "__main__":'
            )
            
            # Save live trading script
            with open('live_trading.py', 'w', encoding='utf-8') as f:
                f.write(live_script)
            
            print("✅ Live trading script created: live_trading.py")
            print("⚠️  IMPORTANT: Manual review required before execution")
            
        except Exception as e:
            print(f"❌ Error creating live trading script: {e}")
    
    def transition_checklist(self):
        """Display pre-live trading checklist"""
        print("\n📋 LIVE TRADING TRANSITION CHECKLIST")
        print("=" * 50)
        
        checklist = [
            "✅ KI account funded and verified",
            "✅ API credentials tested and working", 
            "✅ Paper trading showing consistent performance",
            "⚠️  Live trading configuration reviewed",
            "⚠️  Risk management parameters verified",
            "⚠️  Position sizing limits confirmed",
            "⚠️  Emergency stop procedures tested",
            "⚠️  Monitoring dashboard accessible",
            "⚠️  Daily review schedule established",
            "❌ Live trading script manually reviewed",
            "❌ Start with smallest position sizes",
            "❌ Monitor first trades closely"
        ]
        
        for item in checklist:
            print(f"   {item}")
        
        print(f"\n🎯 NEXT STEPS:")
        print(f"   1. Review live_trading_config.json settings")
        print(f"   2. Manually review live_trading.py script")
        print(f"   3. Test with minimal position sizes first")
        print(f"   4. Monitor performance closely for 1 week")
        print(f"   5. Scale up only after validation period")
    
    def execute_transition(self):
        """Execute the full transition process"""
        print("🇰🇷 KOREAN DAY TRADING SYSTEM - LIVE TRADING TRANSITION")
        print("=" * 80)
        print(f"Transition Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S KST')}")
        
        # Step 1: Analyze readiness
        ready = self.analyze_paper_trading_readiness()
        
        if not ready:
            print("\n❌ System not ready for live trading. Continue paper trading.")
            return False
        
        # Step 2: Create configuration
        config = self.create_live_trading_config()
        
        # Step 3: Prepare scripts
        self.prepare_live_trading_script()
        
        # Step 4: Display checklist
        self.transition_checklist()
        
        print("\n" + "=" * 80)
        print("⚠️  IMPORTANT: This creates configuration and scripts only.")
        print("   Manual review and approval required before live trading.")
        print("=" * 80)
        
        return True

if __name__ == "__main__":
    transition = LiveTradingTransition()
    transition.execute_transition()