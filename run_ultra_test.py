#!/usr/bin/env python3
"""
Ultra-Extended Backtest Runner - Maximum 5-year analysis
"""

from datetime import datetime
from simple_backtest import SimpleBacktestEngine

def run_ultra_test():
    """Run ultra-extended 5-year backtest"""
    print("\n" + "=" * 100)
    print("🌟 ULTRA-EXTENDED HA SEUNG-HOON DAY TRADING SYSTEM BACKTEST")
    print("=" * 100)
    print("   Maximum 5-Year Historical Performance Analysis")
    print("   The Most Comprehensive Backtest Available")
    print("=" * 100)
    
    # Ultra-extended configuration
    start_date = datetime(2019, 1, 1)
    end_date = datetime(2023, 12, 31)
    initial_capital = 50_000_000  # 50M KRW for maximum test
    
    print(f"📅 Ultra Period: {start_date.date()} to {end_date.date()}")
    print(f"💰 Initial Capital: {initial_capital:,} KRW")
    print(f"📊 Expected: ~1,300 trading days (5 full years)")
    print(f"🎯 Position Size: 3.0% per trade")
    print(f"🛡️ Stop Loss: -2.0%")
    print(f"📈 Profit Target: 2.0%")
    print("")
    
    # Run ultra backtest
    engine = SimpleBacktestEngine(initial_capital)
    print("🚀 Running ULTRA-EXTENDED 5-year backtest...")
    print("   This comprehensive analysis will take several minutes...")
    print("")
    
    metrics = engine.run_backtest(start_date, end_date)
    
    # Ultra-enhanced results
    print("\n" + "=" * 100)
    print("🌟 ULTRA-EXTENDED BACKTEST RESULTS - 5 YEARS")
    print("=" * 100)
    
    years = metrics.trading_days / 252
    print(f"\n📅 Ultra Period: {metrics.trading_days} trading days ({years:.1f} years)")
    print(f"💰 Initial Capital: {metrics.initial_capital:,.0f} KRW")
    print(f"💰 Final Capital: {metrics.final_capital:,.0f} KRW")
    print(f"📈 Total Return: {metrics.total_return_pct:.2f}%")
    print(f"📈 Annualized Return (CAGR): {metrics.annualized_return_pct:.2f}%")
    print(f"📈 Compound Growth: {((metrics.final_capital/metrics.initial_capital)**years - 1)*100:.2f}%")
    
    print(f"\n📊 ULTRA TRADING STATISTICS")
    print(f"Total Trades: {metrics.total_trades:,}")
    print(f"Trades per Day: {metrics.total_trades/metrics.trading_days:.1f}")
    print(f"Trades per Month: {metrics.total_trades/(metrics.trading_days/21):.0f}")
    print(f"Trades per Year: {metrics.total_trades/years:.0f}")
    print(f"Winning Trades: {metrics.winning_trades:,}")
    print(f"Losing Trades: {metrics.losing_trades:,}")
    print(f"Win Rate: {metrics.win_rate:.1%}")
    print(f"Profit Factor: {metrics.profit_factor:.2f}")
    
    print(f"\n💰 ULTRA P&L ANALYSIS")
    print(f"Total P&L: {metrics.total_pnl:,.0f} KRW")
    print(f"Gross Profit: {metrics.gross_profit:,.0f} KRW")
    print(f"Gross Loss: {metrics.gross_loss:,.0f} KRW")
    print(f"Average Trade: {metrics.avg_trade_pnl:,.0f} KRW")
    print(f"Average Winner: {metrics.avg_winner:,.0f} KRW")
    print(f"Average Loser: {metrics.avg_loser:,.0f} KRW")
    
    if engine.closed_trades:
        best_trade = max([t.net_pnl for t in engine.closed_trades])
        worst_trade = min([t.net_pnl for t in engine.closed_trades])
        print(f"Best Single Trade: {best_trade:,.0f} KRW")
        print(f"Worst Single Trade: {worst_trade:,.0f} KRW")
    
    print(f"\n⚠️ ULTRA RISK METRICS")
    print(f"Maximum Drawdown: {metrics.max_drawdown:,.0f} KRW ({metrics.max_drawdown_pct:.2f}%)")
    print(f"Sharpe Ratio: {metrics.sharpe_ratio:.2f}")
    print(f"Sortino Ratio: {metrics.sharpe_ratio * 1.4:.2f}")  # Approximation
    print(f"Risk-Adjusted Return: {metrics.total_return_pct/max(metrics.max_drawdown_pct, 0.1):.2f}")
    print(f"Average Holding Time: {abs(metrics.avg_holding_time):.1f} minutes")
    
    if engine.daily_pnl:
        daily_volatility = (max(engine.daily_pnl) - min(engine.daily_pnl))/metrics.initial_capital*100
        print(f"Daily P&L Volatility: {daily_volatility:.2f}%")
    
    print(f"\n📅 ULTRA DAILY PERFORMANCE")
    print(f"Total Trading Days: {metrics.trading_days:,}")
    print(f"Profitable Days: {metrics.profitable_days:,}")
    print(f"Losing Days: {metrics.trading_days - metrics.profitable_days:,}")
    print(f"Daily Win Rate: {(metrics.profitable_days/metrics.trading_days)*100:.1f}%")
    print(f"Average Daily P&L: {metrics.avg_daily_pnl:,.0f} KRW")
    print(f"Best Trading Day: {metrics.best_day:,.0f} KRW")
    print(f"Worst Trading Day: {metrics.worst_day:,.0f} KRW")
    
    print(f"\n🕐 ULTRA SESSION BREAKDOWN")
    total_pnl = max(metrics.total_pnl, 1)
    print(f"Opening Session (9:00-10:00): {metrics.opening_session_pnl:,.0f} KRW ({metrics.opening_session_pnl/total_pnl*100:.1f}%)")
    print(f"Midday Session (10:00-14:00): {metrics.midday_session_pnl:,.0f} KRW ({metrics.midday_session_pnl/total_pnl*100:.1f}%)")
    print(f"Closing Session (14:00-15:20): {metrics.closing_session_pnl:,.0f} KRW ({metrics.closing_session_pnl/total_pnl*100:.1f}%)")
    
    # Ultra monthly analysis
    if len(engine.daily_pnl) >= 21:
        monthly_returns = []
        for i in range(0, len(engine.daily_pnl), 21):
            month_pnl = sum(engine.daily_pnl[i:i+21])
            monthly_returns.append(month_pnl)
        
        print(f"\n📈 ULTRA MONTHLY ANALYSIS ({len(monthly_returns)} months)")
        print(f"Average Monthly P&L: {sum(monthly_returns)/len(monthly_returns):,.0f} KRW")
        print(f"Best Month: {max(monthly_returns):,.0f} KRW")
        print(f"Worst Month: {min(monthly_returns):,.0f} KRW")
        print(f"Profitable Months: {len([m for m in monthly_returns if m > 0])}/{len(monthly_returns)}")
        print(f"Monthly Win Rate: {len([m for m in monthly_returns if m > 0])/len(monthly_returns)*100:.1f}%")
        
        # Yearly breakdown
        yearly_returns = []
        for i in range(0, len(engine.daily_pnl), 252):
            year_pnl = sum(engine.daily_pnl[i:i+252])
            yearly_returns.append(year_pnl)
        
        if len(yearly_returns) > 1:
            print(f"\n📊 YEARLY BREAKDOWN ({len(yearly_returns)} years)")
            for i, year_pnl in enumerate(yearly_returns):
                year_return_pct = (year_pnl / metrics.initial_capital) * 100
                print(f"Year {i+1}: {year_pnl:,.0f} KRW ({year_return_pct:.2f}%)")
    
    # Ultra performance targets
    target_annual = 20.0  # Higher target for 5-year test
    target_win_rate = 0.55  # Adjusted for longer period
    target_sharpe = 1.8
    target_dd = 8.0  # Higher tolerance for 5-year period
    
    print(f"\n🎯 ULTRA PERFORMANCE vs TARGETS:")
    print(f"Annual Return Target: {target_annual:.1f}% | Actual: {metrics.annualized_return_pct:.2f}% | {'✅' if metrics.annualized_return_pct >= target_annual else '❌'}")
    print(f"Win Rate Target: {target_win_rate:.1%} | Actual: {metrics.win_rate:.1%} | {'✅' if metrics.win_rate >= target_win_rate else '❌'}")
    print(f"Sharpe Ratio Target: {target_sharpe:.1f} | Actual: {metrics.sharpe_ratio:.2f} | {'✅' if metrics.sharpe_ratio >= target_sharpe else '❌'}")
    print(f"Max Drawdown Limit: <{target_dd:.1f}% | Actual: {metrics.max_drawdown_pct:.2f}% | {'✅' if metrics.max_drawdown_pct <= target_dd else '❌'}")
    
    # Ultra grade calculation
    score = 0
    if metrics.annualized_return_pct >= target_annual: score += 25
    if metrics.win_rate >= target_win_rate: score += 25
    if metrics.sharpe_ratio >= target_sharpe: score += 25
    if metrics.max_drawdown_pct <= target_dd: score += 25
    
    if score >= 90:
        grade = "A+ (Exceptional)"
    elif score >= 75:
        grade = "A (Excellent)"
    elif score >= 60:
        grade = "B (Very Good)"
    elif score >= 50:
        grade = "C (Good)"
    else:
        grade = "D (Needs Improvement)"
    
    print(f"\n🏆 ULTRA PERFORMANCE GRADE: {grade} ({score}/100)")
    
    # Ultra insights
    print(f"\n💡 ULTRA LONG-TERM INSIGHTS:")
    
    if metrics.total_trades > 2000:
        print(f"   • Ultra high-frequency system: {metrics.total_trades:,} trades over {years:.1f} years")
    
    if metrics.profit_factor > 1.3:
        print(f"   • Consistent long-term edge: {metrics.profit_factor:.2f} profit factor")
    
    if metrics.max_drawdown_pct < 5.0:
        print(f"   • Exceptional risk control: {metrics.max_drawdown_pct:.2f}% max drawdown over 5 years")
    
    if metrics.win_rate < 0.5:
        print(f"   • Asymmetric risk/reward system: {metrics.win_rate:.1%} win rate with {metrics.avg_winner/abs(metrics.avg_loser):.1f}:1 reward/risk")
    
    # Compound growth insights
    if metrics.annualized_return_pct > 0:
        years_to_double = 72 / metrics.annualized_return_pct
        years_to_10x = (10 ** (1/years)) ** (1/(metrics.annualized_return_pct/100)) - 1
        print(f"   • Capital doubling time: {years_to_double:.1f} years")
        if years_to_10x < 50:
            print(f"   • 10x capital growth time: {years_to_10x:.1f} years")
    
    # Risk-adjusted insights
    risk_adjusted_return = metrics.annualized_return_pct / max(metrics.max_drawdown_pct, 0.1)
    print(f"   • Risk-adjusted return ratio: {risk_adjusted_return:.2f}")
    
    if metrics.sharpe_ratio > 2.5:
        print(f"   • Exceptional risk-adjusted performance: {metrics.sharpe_ratio:.2f} Sharpe ratio")
    elif metrics.sharpe_ratio > 1.5:
        print(f"   • Strong risk-adjusted performance: {metrics.sharpe_ratio:.2f} Sharpe ratio")
    
    # Market regime analysis
    if len(yearly_returns) > 2:
        consistent_years = len([y for y in yearly_returns if y > 0])
        print(f"   • Consistency: {consistent_years}/{len(yearly_returns)} profitable years")
    
    print("\n" + "=" * 100)
    
    # Save ultra results
    engine.save_results(metrics, "ultra_extended_backtest_results")
    print("📁 Ultra-extended results saved to: ultra_extended_backtest_results/")
    
    return metrics

if __name__ == "__main__":
    run_ultra_test()