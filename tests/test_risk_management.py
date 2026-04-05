"""
Test Risk Management Module
"""
import unittest
import sys
import os

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '../src'))
from risk.risk_manager import MinerviniPositionSizing, WilliamsStopLoss

class TestRiskManagement(unittest.TestCase):
    
    def setUp(self):
        self.sizer = MinerviniPositionSizing()
        self.stopper = WilliamsStopLoss()
        
    def test_minervini_sizing(self):
        # Account: 10,000,000
        # Entry: 10,000
        # Stop: 9,500 (Risk 500 per share)
        # Risk Pct: 1% (100,000 total risk)
        
        # Shares by risk: 100,000 / 500 = 200 shares
        # Shares by equity (25% cap): 2,500,000 / 10,000 = 250 shares
        # Should return 200
        
        shares = self.sizer.calculate_position_size(
            account_value=10_000_000,
            entry_price=10_000,
            stop_price=9_500,
            max_risk_pct=0.01
        )
        self.assertEqual(shares, 200)
        
    def test_minervini_sizing_equity_cap(self):
        # Account: 10,000,000
        # Entry: 10,000
        # Stop: 9,900 (Risk 100 per share)
        # Risk Pct: 1% (100,000 total risk)
        
        # Shares by risk: 100,000 / 100 = 1000 shares (Value 10,000,000 - 100% of portfolio!)
        # Shares by equity (25% cap): 2,500,000 / 10,000 = 250 shares
        # Should return 250 (capped)
        
        shares = self.sizer.calculate_position_size(
            account_value=10_000_000,
            entry_price=10_000,
            stop_price=9_900,
            max_risk_pct=0.01
        )
        self.assertEqual(shares, 250)

    def test_williams_stop_neutral(self):
        # Entry: 10,000
        # ATR: 200
        # Neutral %R: -50
        
        # Multiplier: 2.5
        # Stop distance: 200 * 2.5 = 500
        # Stop price: 9,500
        
        stop = self.stopper.calculate_stop(10_000, 200, -50)
        self.assertEqual(stop, 9_500)
        
    def test_williams_stop_overbought(self):
        # Entry: 10,000
        # ATR: 200
        # Overbought %R: -10 (Tighten stop)
        
        # Multiplier: 2.0
        # Stop distance: 200 * 2.0 = 400
        # Stop price: 9,600
        
        stop = self.stopper.calculate_stop(10_000, 200, -10)
        self.assertEqual(stop, 9_600)

    def test_williams_stop_oversold(self):
        # Entry: 10,000
        # ATR: 200
        # Oversold %R: -90 (Loosen stop)
        
        # Multiplier: 3.0
        # Stop distance: 200 * 3.0 = 600
        # Stop price: 9,400
        
        stop = self.stopper.calculate_stop(10_000, 200, -90)
        self.assertEqual(stop, 9_400)

if __name__ == '__main__':
    unittest.main()
