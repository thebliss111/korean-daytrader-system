"""
Risk Management Module
Implements professional risk management strategies from legendary traders.
"""

import numpy as np

class MinerviniPositionSizing:
    """
    Mark Minervini's Position Sizing Strategy
    Focuses on risk-based position sizing to protect capital.
    """
    
    def calculate_position_size(self, account_value: float, entry_price: float, stop_price: float, max_risk_pct: float = 0.01) -> int:
        """
        Calculate position size based on risk per trade.
        
        Args:
            account_value: Total account value
            entry_price: Planned entry price
            stop_price: Planned stop loss price
            max_risk_pct: Maximum risk percentage per trade (default 1-2%)
            
        Returns:
            Number of shares to buy
        """
        if entry_price <= 0 or stop_price >= entry_price:
            return 0
            
        # Calculate risk per share
        risk_per_share = entry_price - stop_price
        
        # Calculate total risk amount allowed
        total_risk_amount = account_value * max_risk_pct
        
        # Calculate shares based on risk
        shares_by_risk = int(total_risk_amount / risk_per_share)
        
        # Minervini Rule: Never put more than 25% of equity in one trade
        max_position_value = account_value * 0.25
        shares_by_equity = int(max_position_value / entry_price)
        
        # Return the smaller of the two (conservative approach)
        return min(shares_by_risk, shares_by_equity)

class WilliamsStopLoss:
    """
    Larry Williams' Volatility-Based Stop Loss
    Uses ATR (Average True Range) to adapt stops to market volatility.
    """
    
    def calculate_stop(self, entry_price: float, atr: float, williams_r: float = -50.0) -> float:
        """
        Calculate stop loss price based on ATR and %R.
        
        Args:
            entry_price: Entry price
            atr: Average True Range (usually 14 periods)
            williams_r: Williams %R value (0 to -100)
            
        Returns:
            Stop loss price
        """
        # Base stop: 2.5x ATR below entry (standard volatility buffer)
        atr_multiplier = 2.5
        
        # Adjust based on overbought/oversold conditions (Williams %R)
        # If overbought (> -20), market might snap back, so tighten stop
        if williams_r > -20:
            atr_multiplier = 2.0
        # If oversold (< -80), market might be bottoming, give more room? 
        # Actually Williams often uses tighter stops when catching falling knives, 
        # but for trend following, let's stick to the plan's logic:
        # "Tighter stops when overbought" -> implied looser when oversold or neutral?
        # The plan says:
        # if williams_r > -20: multiplier = 2.0
        # elif williams_r < -80: multiplier = 3.0 (Give it room to breathe if bottom fishing)
        # else: multiplier = 2.5
        
        if williams_r > -20:
            atr_multiplier = 2.0
        elif williams_r < -80:
            atr_multiplier = 3.0
            
        stop_price = entry_price - (atr * atr_multiplier)
        
        return stop_price
