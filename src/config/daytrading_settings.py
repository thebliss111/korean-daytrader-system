"""
Day Trading System Configuration
Enhanced Ha Seung-hoon methodology for intraday Korean stock trading
"""

from pydantic_settings import BaseSettings
from typing import Optional, List, Dict
from datetime import time
import os

class DayTradingSettings(BaseSettings):
    """Day trading specific configuration settings"""
    
    # Application
    APP_NAME: str = "Korean Day Trader - Enhanced Ha Seung-hoon"
    APP_ENV: str = "development"
    DEBUG: bool = False
    LOG_LEVEL: str = "INFO"
    TIMEZONE: str = "Asia/Seoul"
    
    # Database (inherit from main system)
    DATABASE_URL: str = "postgresql://trader:password@localhost:5432/daytrading"
    REDIS_URL: str = "redis://localhost:6379/1"  # Different DB from swing trading
    
    # Korea Investment API (same as main system)
    KI_APP_KEY: str = ""
    KI_APP_SECRET: str = ""
    KI_ACCOUNT_NO: str = ""
    KI_ACCOUNT_TYPE: str = "01"  # 01: Real, 02: Paper
    KI_BASE_URL: str = "https://openapi.koreainvestment.com:9443"
    
    # Telegram Notifications
    TELEGRAM_BOT_TOKEN: str = ""
    TELEGRAM_CHAT_IDS: List[int] = []
    
    # === DAY TRADING SPECIFIC PARAMETERS ===
    
    # Position Management
    MIN_ENTRY_SCORE: float = 70.0  # Higher threshold for day trading
    MAX_POSITIONS: int = 5  # Fewer positions for better focus
    POSITION_SIZE_PCT: float = 3.0  # Smaller positions (3% vs 10%)
    MAX_POSITION_SIZE_PCT: float = 8.0  # Maximum single position
    
    # Risk Management (Tighter controls)
    STOP_LOSS_PCT: float = -2.0  # Tighter stops (-2% vs -7%)
    PROFIT_TARGET_PCT: float = 2.5  # Smaller targets (2.5% vs 5%+)
    MAX_DAILY_LOSS_PCT: float = -2.0  # Stricter daily limit (-2% vs -5%)
    MAX_PORTFOLIO_RISK_PCT: float = 15.0  # Lower portfolio risk
    
    # Execution Speed Requirements
    MAX_ORDER_LATENCY_MS: int = 500  # Sub-second execution
    MAX_PATTERN_DETECTION_MS: int = 200  # Fast pattern recognition
    MAX_RISK_CHECK_MS: int = 100  # Rapid risk validation
    
    # === KOREAN MARKET TRADING HOURS ===
    
    # Market Hours (KST)
    MARKET_OPEN: time = time(9, 0)  # 9:00 AM
    MARKET_CLOSE: time = time(15, 30)  # 3:30 PM
    
    # Trading Session Times
    PRE_MARKET_START: time = time(8, 30)  # Pre-market analysis
    OPENING_SESSION_END: time = time(10, 0)  # High-volume opening
    MIDDAY_SESSION_START: time = time(10, 0)  # Scalping period
    MIDDAY_SESSION_END: time = time(14, 0)  # Before closing rush
    CLOSING_SESSION_START: time = time(14, 0)  # Final momentum
    POSITION_CLOSURE_TIME: time = time(15, 20)  # Mandatory closure
    POST_MARKET_END: time = time(16, 0)  # Analysis and reporting
    
    # === HA SEUNG-HOON INTRADAY PARAMETERS ===
    
    # Volume Surge Detection (Intraday adapted)
    INTRADAY_VOLUME_THRESHOLDS: Dict = {
        "morning_breakout": {  # 9:00-10:00 AM
            "large_cap": 300,   # 300% vs 5-min average (lowered from 500%)
            "mid_cap": 400,     # 400% vs 5-min average (lowered from 800%)
            "small_cap": 600    # 600% vs 5-min average (lowered from 1200%)
        },
        "midday_scalping": {   # 10:00-14:00 PM
            "large_cap": 150,   # 150% vs 5-min average (lowered from 300%)
            "mid_cap": 250,     # 250% vs 5-min average (lowered from 500%)
            "small_cap": 400    # 400% vs 5-min average (lowered from 800%)
        },
        "closing_momentum": {  # 14:00-15:20 PM
            "large_cap": 200,   # 200% vs 5-min average (lowered from 400%)
            "mid_cap": 300,     # 300% vs 5-min average (lowered from 600%)
            "small_cap": 500    # 500% vs 5-min average (lowered from 1000%)
        }
    }
    
    # Market Condition Thresholds (Intraday)
    INTRADAY_MARKET_CONDITIONS: Dict = {
        "strong": {
            "kospi_volume_1h": 2_000_000_000_000,  # 2조/hour
            "breakout_multiplier": 1.2,
            "position_size_multiplier": 1.0
        },
        "normal": {
            "kospi_volume_1h": 1_000_000_000_000,  # 1조/hour
            "breakout_multiplier": 1.0,
            "position_size_multiplier": 0.8
        },
        "weak": {
            "kospi_volume_1h": 500_000_000_000,    # 0.5조/hour
            "breakout_multiplier": 0.8,
            "position_size_multiplier": 0.6
        }
    }
    
    # Pattern Recognition Parameters
    PATTERN_TIMEFRAMES: Dict = {
        "primary": "1min",      # Primary analysis timeframe
        "confirmation": "5min", # Pattern confirmation
        "trend": "15min"        # Trend context
    }
    
    # Breakout Confirmation
    BREAKOUT_THRESHOLDS: Dict = {
        "price_move_pct": 1.5,      # 1.5% price move minimum
        "volume_confirmation": 2.0,  # 2x volume confirmation
        "time_confirmation_min": 2   # 2-minute confirmation period
    }
    
    # === REGIME DETECTION PARAMETERS ===
    
    # Market Regime Indicators
    REGIME_INDICATORS: Dict = {
        "vix_equivalent": {
            "low_volatility": 15.0,    # Calm market
            "normal_volatility": 25.0,  # Normal market
            "high_volatility": 35.0     # Volatile market
        },
        "market_breadth": {
            "strong_breadth": 0.7,      # 70% stocks advancing
            "normal_breadth": 0.5,      # 50% stocks advancing
            "weak_breadth": 0.3         # 30% stocks advancing
        }
    }
    
    # === PERFORMANCE TARGETS ===
    
    # Daily Performance Targets
    DAILY_TARGETS: Dict = {
        "min_profit_target": 0.5,      # 0.5% daily minimum
        "optimal_profit_target": 1.5,   # 1.5% daily optimal
        "max_profit_target": 3.0,       # 3.0% daily maximum
        "win_rate_target": 0.65,        # 65% win rate target
        "profit_factor_target": 2.0     # 2.0 profit factor target
    }
    
    # === MONITORING AND ALERTS ===
    
    # Performance Monitoring
    MONITORING_INTERVALS: Dict = {
        "risk_check_seconds": 10,       # Risk monitoring frequency
        "performance_update_seconds": 30, # P&L update frequency
        "position_review_minutes": 5,   # Position review frequency
        "market_scan_seconds": 15       # Market scanning frequency
    }
    
    # Alert Thresholds
    ALERT_THRESHOLDS: Dict = {
        "position_loss_pct": -1.0,      # Alert at -1% position loss
        "daily_loss_warning_pct": -1.0, # Warning at -1% daily loss
        "execution_latency_ms": 1000,   # Alert if execution > 1s
        "pattern_detection_ms": 500     # Alert if detection > 500ms
    }
    
    # === MACHINE LEARNING PARAMETERS ===
    
    # ML Model Configuration
    ML_CONFIG: Dict = {
        "model_update_frequency": "hourly",  # Update models every hour
        "feature_window_minutes": 60,        # 1-hour feature window
        "prediction_horizon_minutes": 15,    # 15-minute prediction
        "confidence_threshold": 0.75,        # High confidence required
        "retraining_threshold": 0.05         # Retrain if accuracy drops 5%
    }
    
    # Feature Engineering
    FEATURE_CONFIG: Dict = {
        "price_features": ["returns", "volatility", "momentum"],
        "volume_features": ["relative_volume", "volume_profile", "flow"],
        "technical_features": ["rsi", "macd", "bollinger", "support_resistance"],
        "market_features": ["breadth", "sentiment", "regime"]
    }
    
    class Config:
        env_file = ".env"
        case_sensitive = True
        extra = "ignore"

# Global settings instance
daytrading_settings = DayTradingSettings()

# Validation functions
def validate_trading_hours():
    """Validate trading hour configuration"""
    settings = daytrading_settings
    
    assert settings.PRE_MARKET_START < settings.MARKET_OPEN
    assert settings.MARKET_OPEN < settings.OPENING_SESSION_END
    assert settings.OPENING_SESSION_END <= settings.MIDDAY_SESSION_START
    assert settings.MIDDAY_SESSION_START < settings.MIDDAY_SESSION_END
    assert settings.MIDDAY_SESSION_END <= settings.CLOSING_SESSION_START
    assert settings.CLOSING_SESSION_START < settings.POSITION_CLOSURE_TIME
    assert settings.POSITION_CLOSURE_TIME < settings.MARKET_CLOSE
    assert settings.MARKET_CLOSE < settings.POST_MARKET_END

def validate_risk_parameters():
    """Validate risk management parameters"""
    settings = daytrading_settings
    
    assert 0 < settings.POSITION_SIZE_PCT <= settings.MAX_POSITION_SIZE_PCT
    assert settings.STOP_LOSS_PCT < 0
    assert settings.PROFIT_TARGET_PCT > 0
    assert settings.MAX_DAILY_LOSS_PCT < 0
    assert 0 < settings.MAX_PORTFOLIO_RISK_PCT <= 100

def validate_performance_targets():
    """Validate performance target parameters"""
    settings = daytrading_settings
    targets = settings.DAILY_TARGETS
    
    assert 0 < targets["min_profit_target"] <= targets["optimal_profit_target"]
    assert targets["optimal_profit_target"] <= targets["max_profit_target"]
    assert 0 < targets["win_rate_target"] <= 1.0
    assert targets["profit_factor_target"] > 1.0

# Run validations on import
if __name__ == "__main__":
    validate_trading_hours()
    validate_risk_parameters()
    validate_performance_targets()
    print("✅ All day trading configuration validations passed")