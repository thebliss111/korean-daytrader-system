"""
Trading Session Manager
Manages different trading sessions and their specific requirements
"""

from typing import Dict, List, Optional, Any
from datetime import datetime, time
from enum import Enum
import asyncio
import logging

from ..config.daytrading_settings import daytrading_settings
from ..strategies.ha_seunghoon_intraday import TradingSession

class SessionManager:
    """
    Manages trading sessions and session-specific logic
    Coordinates different trading approaches for different times of day
    """
    
    def __init__(self):
        self.settings = daytrading_settings
        self.logger = logging.getLogger("daytrading.session")
        
        # Session-specific watchlists
        self.session_watchlists = {
            TradingSession.OPENING: [],     # High-volume breakout candidates
            TradingSession.MIDDAY: [],      # Scalping and mean reversion candidates
            TradingSession.CLOSING: []      # Momentum and closing candidates
        }
        
        # Session statistics
        self.session_performance = {
            TradingSession.OPENING: {"trades": 0, "wins": 0, "total_pnl": 0.0},
            TradingSession.MIDDAY: {"trades": 0, "wins": 0, "total_pnl": 0.0},
            TradingSession.CLOSING: {"trades": 0, "wins": 0, "total_pnl": 0.0}
        }
        
        # Default Korean stock universe for day trading
        self.base_universe = [
            "005930",  # Samsung Electronics
            "000660",  # SK Hynix
            "035420",  # NAVER
            "051910",  # LG Chem
            "006400",  # Samsung SDI
            "035720",  # Kakao
            "028260",  # Samsung C&T
            "096770",  # SK Innovation
            "068270",  # Celltrion
            "323410",  # Kakao Bank
            "207940",  # Samsung Biologics
            "066570",  # LG Electronics
            "003670",  # POSCO Future M
            "012330",  # Hyundai Mobis
            "017670",  # SK Telecom
            "030200",  # KT
            "009150",  # Samsung Electro-Mechanics
            "000270",  # Kia
            "005380",  # Hyundai Motor
            "105560",  # KB Financial
            "055550",  # Shinhan Financial
            "086790",  # Hana Financial
            "018260",  # Samsung SDS
            "036570",  # NCsoft
            "251270",  # Netmarble
            "352820",  # Hybe
            "377300",  # Kakao Pay
            "259960",  # Krafton
            "042700",  # Hanmi Semiconductor
            "000810"   # Samsung Fire & Marine Insurance
        ]
    
    async def initialize(self) -> bool:
        """Initialize session manager"""
        try:
            self.logger.info("Initializing Session Manager...")
            
            # Prepare initial watchlists
            await self._prepare_session_watchlists()
            
            self.logger.info("Session Manager initialized successfully")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to initialize session manager: {str(e)}", exc_info=True)
            return False
    
    async def prepare_trading_day(self):
        """Prepare for the trading day - called during pre-market"""
        try:
            self.logger.info("🌅 Preparing for trading day...")
            
            # Reset daily session performance
            for session in self.session_performance:
                self.session_performance[session] = {"trades": 0, "wins": 0, "total_pnl": 0.0}
            
            # Update watchlists based on overnight news, gaps, etc.
            await self._prepare_session_watchlists()
            
            # Log preparation summary
            total_stocks = sum(len(watchlist) for watchlist in self.session_watchlists.values())
            self.logger.info(
                f"📊 Trading day prepared - Total stocks across sessions: {total_stocks}"
            )
            
        except Exception as e:
            self.logger.error(f"Error preparing trading day: {str(e)}")
    
    async def get_session_watchlist(self, session: TradingSession) -> List[str]:
        """Get watchlist for specific trading session"""
        try:
            if session in self.session_watchlists:
                watchlist = self.session_watchlists[session]
                self.logger.debug(f"Retrieved {len(watchlist)} stocks for {session.value} session")
                return watchlist
            else:
                self.logger.warning(f"No watchlist available for session: {session.value}")
                return self.base_universe[:10]  # Fallback to top 10 stocks
                
        except Exception as e:
            self.logger.error(f"Error getting session watchlist: {str(e)}")
            return []
    
    async def _prepare_session_watchlists(self):
        """Prepare watchlists for each trading session"""
        try:
            # Opening session: Focus on high-volume, gap-up candidates
            self.session_watchlists[TradingSession.OPENING] = await self._prepare_opening_watchlist()
            
            # Midday session: Focus on liquid stocks for scalping
            self.session_watchlists[TradingSession.MIDDAY] = await self._prepare_midday_watchlist()
            
            # Closing session: Focus on momentum and institutional flow
            self.session_watchlists[TradingSession.CLOSING] = await self._prepare_closing_watchlist()
            
            self.logger.info(
                f"Watchlists prepared - "
                f"Opening: {len(self.session_watchlists[TradingSession.OPENING])}, "
                f"Midday: {len(self.session_watchlists[TradingSession.MIDDAY])}, "
                f"Closing: {len(self.session_watchlists[TradingSession.CLOSING])}"
            )
            
        except Exception as e:
            self.logger.error(f"Error preparing session watchlists: {str(e)}")
    
    async def _prepare_opening_watchlist(self) -> List[str]:
        """Prepare watchlist for opening session (9:00-10:00 AM)"""
        try:
            # Focus on stocks likely to have morning breakouts
            # In production, this would analyze:
            # - Overnight gaps
            # - Pre-market volume
            # - News and earnings
            # - Technical setups
            
            # For now, use stocks known for morning volatility
            opening_candidates = [
                "005930",  # Samsung Electronics - high volume
                "000660",  # SK Hynix - tech momentum
                "035420",  # NAVER - growth stock
                "051910",  # LG Chem - industrial momentum
                "006400",  # Samsung SDI - battery theme
                "035720",  # Kakao - tech/platform
                "068270",  # Celltrion - biotech volatility
                "323410",  # Kakao Bank - fintech
                "207940",  # Samsung Biologics - biotech
                "096770",  # SK Innovation - energy
                "028260",  # Samsung C&T - construction
                "066570",  # LG Electronics - tech
                "042700",  # Hanmi Semiconductor - semiconductor
                "259960",  # Krafton - gaming
                "352820"   # Hybe - entertainment
            ]
            
            # Filter based on minimum criteria
            filtered_candidates = []
            for stock_code in opening_candidates:
                # In production, would check:
                # - Market cap > 1 trillion KRW
                # - Average daily volume > 100 billion KRW
                # - Recent volatility suitable for breakouts
                filtered_candidates.append(stock_code)
            
            return filtered_candidates[:12]  # Top 12 for opening session
            
        except Exception as e:
            self.logger.error(f"Error preparing opening watchlist: {str(e)}")
            return self.base_universe[:12]
    
    async def _prepare_midday_watchlist(self) -> List[str]:
        """Prepare watchlist for midday session (10:00-14:00)"""
        try:
            # Focus on highly liquid stocks suitable for scalping
            # Prioritize stocks with:
            # - High daily volume
            # - Tight spreads
            # - Consistent intraday patterns
            
            midday_candidates = [
                "005930",  # Samsung Electronics - highest liquidity
                "000660",  # SK Hynix - high volume
                "035420",  # NAVER - consistent patterns
                "105560",  # KB Financial - banking liquidity
                "055550",  # Shinhan Financial - banking
                "086790",  # Hana Financial - banking
                "017670",  # SK Telecom - telecom stability
                "030200",  # KT - telecom
                "051910",  # LG Chem - industrial
                "066570",  # LG Electronics - consumer
                "012330",  # Hyundai Mobis - automotive
                "005380",  # Hyundai Motor - automotive
                "000270",  # Kia - automotive
                "009150",  # Samsung Electro-Mechanics - components
                "003670"   # POSCO Future M - materials
            ]
            
            return midday_candidates[:15]  # Top 15 for midday scalping
            
        except Exception as e:
            self.logger.error(f"Error preparing midday watchlist: {str(e)}")
            return self.base_universe[:15]
    
    async def _prepare_closing_watchlist(self) -> List[str]:
        """Prepare watchlist for closing session (14:00-15:20)"""
        try:
            # Focus on stocks with strong closing momentum patterns
            # Look for:
            # - Institutional buying patterns
            # - End-of-day momentum
            # - Index rebalancing effects
            
            closing_candidates = [
                "005930",  # Samsung Electronics - index weight
                "000660",  # SK Hynix - institutional favorite
                "035420",  # NAVER - growth momentum
                "207940",  # Samsung Biologics - institutional
                "051910",  # LG Chem - institutional
                "006400",  # Samsung SDI - thematic
                "068270",  # Celltrion - biotech momentum
                "323410",  # Kakao Bank - fintech growth
                "035720",  # Kakao - platform
                "096770",  # SK Innovation - energy
                "105560",  # KB Financial - banking
                "055550",  # Shinhan Financial - banking
                "259960",  # Krafton - gaming
                "352820",  # Hybe - entertainment
                "377300"   # Kakao Pay - fintech
            ]
            
            return closing_candidates[:10]  # Top 10 for closing session
            
        except Exception as e:
            self.logger.error(f"Error preparing closing watchlist: {str(e)}")
            return self.base_universe[:10]
    
    def update_session_performance(self, session: TradingSession, trade_result: Dict[str, Any]):
        """Update performance metrics for specific session"""
        try:
            if session not in self.session_performance:
                return
            
            perf = self.session_performance[session]
            perf["trades"] += 1
            
            pnl_pct = trade_result.get("pnl_pct", 0)
            perf["total_pnl"] += pnl_pct
            
            if pnl_pct > 0:
                perf["wins"] += 1
            
            # Log session performance update
            win_rate = (perf["wins"] / perf["trades"]) * 100 if perf["trades"] > 0 else 0
            self.logger.debug(
                f"Session {session.value} performance updated - "
                f"Trades: {perf['trades']}, Win Rate: {win_rate:.1f}%, "
                f"Total P&L: {perf['total_pnl']:.2f}%"
            )
            
        except Exception as e:
            self.logger.error(f"Error updating session performance: {str(e)}")
    
    def get_session_performance_summary(self) -> Dict[str, Any]:
        """Get comprehensive session performance summary"""
        try:
            summary = {}
            
            for session, perf in self.session_performance.items():
                win_rate = (perf["wins"] / perf["trades"]) * 100 if perf["trades"] > 0 else 0
                avg_pnl = perf["total_pnl"] / perf["trades"] if perf["trades"] > 0 else 0
                
                summary[session.value] = {
                    "trades": perf["trades"],
                    "wins": perf["wins"],
                    "losses": perf["trades"] - perf["wins"],
                    "win_rate_pct": win_rate,
                    "total_pnl_pct": perf["total_pnl"],
                    "avg_pnl_pct": avg_pnl,
                    "watchlist_size": len(self.session_watchlists.get(session, []))
                }
            
            # Overall summary
            total_trades = sum(perf["trades"] for perf in self.session_performance.values())
            total_wins = sum(perf["wins"] for perf in self.session_performance.values())
            total_pnl = sum(perf["total_pnl"] for perf in self.session_performance.values())
            
            summary["overall"] = {
                "total_trades": total_trades,
                "total_wins": total_wins,
                "overall_win_rate_pct": (total_wins / total_trades) * 100 if total_trades > 0 else 0,
                "total_pnl_pct": total_pnl,
                "avg_pnl_per_trade_pct": total_pnl / total_trades if total_trades > 0 else 0
            }
            
            return summary
            
        except Exception as e:
            self.logger.error(f"Error getting session performance summary: {str(e)}")
            return {}
    
    def get_best_performing_session(self) -> Optional[TradingSession]:
        """Get the best performing trading session"""
        try:
            best_session = None
            best_performance = -float('inf')
            
            for session, perf in self.session_performance.items():
                if perf["trades"] >= 3:  # Minimum trades for statistical significance
                    avg_pnl = perf["total_pnl"] / perf["trades"]
                    if avg_pnl > best_performance:
                        best_performance = avg_pnl
                        best_session = session
            
            return best_session
            
        except Exception as e:
            self.logger.error(f"Error getting best performing session: {str(e)}")
            return None
    
    def get_session_recommendations(self) -> Dict[str, str]:
        """Get recommendations for each trading session"""
        try:
            recommendations = {}
            
            for session, perf in self.session_performance.items():
                if perf["trades"] == 0:
                    recommendations[session.value] = "No trades yet - monitor for opportunities"
                elif perf["trades"] < 3:
                    recommendations[session.value] = "Limited data - continue monitoring"
                else:
                    win_rate = (perf["wins"] / perf["trades"]) * 100
                    avg_pnl = perf["total_pnl"] / perf["trades"]
                    
                    if win_rate >= 70 and avg_pnl > 0.5:
                        recommendations[session.value] = "Excellent performance - maintain strategy"
                    elif win_rate >= 60 and avg_pnl > 0.3:
                        recommendations[session.value] = "Good performance - consider increasing size"
                    elif win_rate >= 50 and avg_pnl > 0:
                        recommendations[session.value] = "Moderate performance - monitor closely"
                    elif win_rate < 50 or avg_pnl < 0:
                        recommendations[session.value] = "Poor performance - review strategy"
                    else:
                        recommendations[session.value] = "Mixed performance - needs analysis"
            
            return recommendations
            
        except Exception as e:
            self.logger.error(f"Error getting session recommendations: {str(e)}")
            return {}
    
    def is_session_active(self, session: TradingSession) -> bool:
        """Check if a trading session is currently active"""
        now = datetime.now().time()
        
        if session == TradingSession.PRE_MARKET:
            return self.settings.PRE_MARKET_START <= now < self.settings.MARKET_OPEN
        elif session == TradingSession.OPENING:
            return self.settings.MARKET_OPEN <= now < self.settings.OPENING_SESSION_END
        elif session == TradingSession.MIDDAY:
            return (self.settings.OPENING_SESSION_END <= now < self.settings.CLOSING_SESSION_START)
        elif session == TradingSession.CLOSING:
            return self.settings.CLOSING_SESSION_START <= now < self.settings.POSITION_CLOSURE_TIME
        elif session == TradingSession.POST_MARKET:
            return self.settings.MARKET_CLOSE <= now < self.settings.POST_MARKET_END
        else:
            return False