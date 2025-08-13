#!/usr/bin/env python3
"""
Extended Backtest Runner - Multi-year analysis
"""

from datetime import datetime
from simple_backtest import SimpleBacktestEngine

def run_extended_test():
    """Run extended 3-year backtest"""
    print("\n" + "=" * 90)
    print("🚀 EXTENDED HA SEUNG-HOON DAY TRADING SYSTEM BACKTEST")
    print("=" * 90)
    print("   3-Year Comprehensive Performance Analysis")
    print("=" * 90)
    
    # Extended configuration
    start_date = datetime(2021, 1, 1)
    end_date = datetime(2023, 12, 31)
    initial_capital = 20_000_000  # 20M KRW
    
    print(f"📅 Period: {start_date.date()} to {end_date.date()}")
    print(f"💰 Initial Capital: {initial_capital:,} KRW")
    print(f"📊 Expected: ~780 trading days")
    print("")
    
    # Run backtest
    engine = SimpleBacktestEngine(initial_capital)
    print("🚀 Running extended backtest...")
    
    metrics = engine.run_backtest(start_date, end_date)
    
    # Enhanced results
    print("\n" + "=" * 90)
    print("🚀 EXTENDED BACKTEST RESULTS")
    print("=" * 90)
    
    years = metrics.trading_days / 252
    print(f"\n📅 Extended Period: {metrics.trading_days} days ({years:.1f} years)")
    print(f"💰 Initial Capital: {metrics.initial_capital:,.0f} KRW")
    print(f"💰 Final Capital: {metrics.final_capital:,.0f} KRW")
    print(f"📈 Total Return: {metrics.total_return_pct:.2f}%")
    print(f"📈 Annualized Return: {metrics.annualized_return_pct:.2f}%")
    
    print(f"\n📊 EXTENDED STATISTICS")
    print(f"Total Trades: {metrics.total_trades:,}")
    print(f"Trades/Day: {metrics.total_trades/metrics.trading_days:.1f}")
    print(f"Win Rate: {metrics.win_rate:.1%}")
    print(f"Profit Factor: {metrics.profit_factor:.2f}")
    
    print(f"\n💰 P&L ANALYSIS")
    print(f"Total P&L: {metrics.total_pnl:,.0f} KRW")
    print(f"Average Trade: {metrics.avg_trade_pnl:,.0f} KRW")
    print(f"Average Winner: {metrics.avg_winner:,.0f} KRW")
    print(f"Average Loser: {metrics.avg_loser:,.0f} KRW")
    
    print(f"\n⚠️ RISK METRICS")
    print(f"Max Drawdown: {metrics.max_drawdown_pct:.2f}%")
    print(f"Sharpe Ratio: {metrics.sharpe_ratio:.2f}")
    print(f"Risk-Adjusted Return: {metrics.total_return_pct/max(metrics.max_drawdown_pct, 0.1):.2f}")
    
    print(f"\n📅 DAILY PERFORMANCE")
    print(f"Profitable Days: {metrics.profitable_days}/{metrics.trading_days}")
    print(f"Daily Win Rate: {(metrics.profitable_days/metrics.trading_days)*100:.1f}%")
    print(f"Best Day: {metrics.best_day:,.0f} KRW")
    print(f"Worst Day: {metrics.worst_day:,.0f} KRW")
    
    # Monthly analysis
    if len(engine.daily_pnl) >= 21:
        monthly_returns = []
        for i in range(0, len(engine.daily_pnl), 21):
            month_pnl = sum(engine.daily_pnl[i:i+21])
            monthly_returns.append(month_pnl)
        
        print(f"\n📈 MONTHLY ANALYSIS")
        print(f"Avg Monthly P&L: {sum(monthly_returns)/len(monthly_returns):,.0f} KRW")
        print(f"Best Month: {max(monthly_returns):,.0f} KRW")
        print(f"Worst Month: {min(monthly_returns):,.0f} KRW")
        print(f"Monthly Win Rate: {len([m for m in monthly_returns if m > 0])/len(monthly_returns)*100:.1f}%")
    
    # Performance grade
    target_annual = 15.0
    target_win_rate = 0.60
    target_sharpe = 1.5
    target_dd = 5.0
    
    print(f"\n🎯 PERFORMANCE vs TARGETS:")
    print(f"Annual Return: {target_annual:.1f}% | Actual: {metrics.annualized_return_pct:.2f}% | {'✅' if metrics.annualized_return_pct >= target_annual else '❌'}")
    print(f"Win Rate: {target_win_rate:.1%} | Actual: {metrics.win_rate:.1%} | {'✅' if metrics.win_rate >= target_win_rate else '❌'}")
    print(f"Sharpe Ratio: {target_sharpe:.1f} | Actual: {metrics.sharpe_ratio:.2f} | {'✅' if metrics.sharpe_ratio >= target_sharpe else '❌'}")
    print(f"Max Drawdown: <{target_dd:.1f}% | Actual: {metrics.max_drawdown_pct:.2f}% | {'✅' if metrics.max_drawdown_pct <= target_dd else '❌'}")
    
    # Calculate grade
    score = 0
    if metrics.annualized_return_pct >= target_annual: score += 25
    if metrics.win_rate >= target_win_rate: score += 25
    if metrics.sharpe_ratio >= target_sharpe: score += 25
    if metrics.max_drawdown_pct <= target_dd: score += 25
    
    grade = "A+" if score >= 90 else "A" if score >= 75 else "B" if score >= 60 else "C" if score >= 50 else "D"
    print(f"\n🏆 EXTENDED PERFORMANCE GRADE: {grade} ({score}/100)")
    
    # Insights
    print(f"\n💡 EXTENDED INSIGHTS:")
    if metrics.total_trades > 1000:
        print(f"   • High-frequency system: {metrics.total_trades:,} trades")
    if metrics.profit_factor > 1.3:
        print(f"   • Consistent edge: {metrics.profit_factor:.2f} profit factor")
    if metrics.max_drawdown_pct < 3.0:
        print(f"   • Excellent risk control: {metrics.max_drawdown_pct:.2f}% max drawdown")
    if metrics.annualized_return_pct > 0:
        years_to_double = 72 / metrics.annualized_return_pct
        print(f"   • Capital doubling time: {years_to_double:.1f} years")
    
    print("\n" + "=" * 90)
    
    # Save results
    engine.save_results(metrics, "extended_backtest_results")
    print("📁 Extended results saved to: extended_backtest_results/")
    
    return metrics

if __name__ == "__main__":
    run_extended_test()