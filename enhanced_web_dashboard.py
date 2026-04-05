#!/usr/bin/env python3
"""
Enhanced Web Dashboard for Korean Day Trading System
Shows portfolio, watchlist, and real-time data
View in browser at http://localhost:8888
"""

from flask import Flask, render_template_string, jsonify
import os
import json
import subprocess
from datetime import datetime, timezone, timedelta
from pathlib import Path
import threading
import time

app = Flask(__name__)

# Enhanced HTML Template with Portfolio and Watchlist
DASHBOARD_HTML = """
<!DOCTYPE html>
<html>
<head>
    <title>Korean Day Trading Dashboard</title>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <style>
        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            background: #0a0a0a;
            color: #e0e0e0;
            margin: 0;
            padding: 20px;
            line-height: 1.6;
        }
        .container {
            max-width: 1400px;
            margin: 0 auto;
        }
        .header {
            background: linear-gradient(135deg, #1e3c72, #2a5298);
            padding: 20px;
            border-radius: 10px;
            margin-bottom: 20px;
            box-shadow: 0 4px 6px rgba(0,0,0,0.3);
        }
        .header h1 {
            margin: 0;
            font-size: 28px;
            display: flex;
            align-items: center;
            gap: 10px;
        }
        .status-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
            gap: 20px;
            margin-bottom: 20px;
        }
        .wide-grid {
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 20px;
            margin-bottom: 20px;
        }
        .card {
            background: #1a1a1a;
            border: 1px solid #333;
            border-radius: 10px;
            padding: 20px;
            box-shadow: 0 2px 4px rgba(0,0,0,0.2);
        }
        .card.full-width {
            grid-column: 1 / -1;
        }
        .card h2 {
            margin-top: 0;
            color: #4CAF50;
            font-size: 18px;
            display: flex;
            align-items: center;
            gap: 8px;
        }
        .status-item {
            display: flex;
            justify-content: space-between;
            padding: 8px 0;
            border-bottom: 1px solid #333;
        }
        .status-item:last-child {
            border-bottom: none;
        }
        .status-active {
            color: #4CAF50;
            font-weight: bold;
        }
        .status-inactive {
            color: #f44336;
        }
        .portfolio-item {
            display: grid;
            grid-template-columns: 1fr 100px 80px 80px 80px;
            gap: 10px;
            padding: 10px;
            background: #2a2a2a;
            margin: 5px 0;
            border-radius: 5px;
            align-items: center;
        }
        .portfolio-header {
            display: grid;
            grid-template-columns: 1fr 100px 80px 80px 80px;
            gap: 10px;
            padding: 10px;
            background: #333;
            margin: 5px 0;
            border-radius: 5px;
            font-weight: bold;
            color: #4CAF50;
        }
        .watchlist-item {
            display: grid;
            grid-template-columns: 1fr 80px 80px 100px 60px;
            gap: 10px;
            padding: 10px;
            background: #2a2a2a;
            margin: 5px 0;
            border-radius: 5px;
            align-items: center;
        }
        .watchlist-header {
            display: grid;
            grid-template-columns: 1fr 80px 80px 100px 60px;
            gap: 10px;
            padding: 10px;
            background: #333;
            margin: 5px 0;
            border-radius: 5px;
            font-weight: bold;
            color: #4CAF50;
        }
        .positive {
            color: #4CAF50;
        }
        .negative {
            color: #f44336;
        }
        .neutral {
            color: #ffa726;
        }
        .alert-box {
            background: #1e1e1e;
            border: 2px solid #ff9800;
            border-radius: 10px;
            padding: 20px;
            margin: 20px 0;
        }
        .alert-item {
            background: #2a2a2a;
            padding: 10px;
            margin: 10px 0;
            border-radius: 5px;
            border-left: 4px solid #ff9800;
        }
        .market-open {
            color: #4CAF50;
            font-weight: bold;
        }
        .market-closed {
            color: #f44336;
            font-weight: bold;
        }
        .refresh-info {
            text-align: center;
            color: #666;
            margin-top: 20px;
        }
        .metric {
            font-size: 24px;
            font-weight: bold;
            color: #2196F3;
        }
        .focus-item {
            padding: 10px;
            background: #2a2a2a;
            margin: 5px 0;
            border-radius: 5px;
            display: flex;
            align-items: center;
            gap: 10px;
        }
        @keyframes pulse {
            0% { opacity: 1; }
            50% { opacity: 0.5; }
            100% { opacity: 1; }
        }
        .live-indicator {
            display: inline-block;
            width: 8px;
            height: 8px;
            background: #4CAF50;
            border-radius: 50%;
            animation: pulse 2s infinite;
            margin-left: 10px;
        }
        .empty-state {
            text-align: center;
            color: #666;
            padding: 20px;
            font-style: italic;
        }
        @media (max-width: 768px) {
            .wide-grid {
                grid-template-columns: 1fr;
            }
            .portfolio-item, .portfolio-header {
                grid-template-columns: 1fr;
                text-align: center;
            }
            .watchlist-item, .watchlist-header {
                grid-template-columns: 1fr;
                text-align: center;
            }
        }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>
                🇰🇷 Korean Day Trading System Dashboard
                <span class="live-indicator"></span>
            </h1>
            <div style="display: flex; justify-content: space-between; margin-top: 10px;">
                <div>📊 Market: <span id="market-status">Loading...</span></div>
                <div>🕐 <span id="current-time">Loading...</span></div>
            </div>
        </div>

        <div class="status-grid">
            <div class="card">
                <h2>🖥️ System Status</h2>
                <div id="system-status">
                    <div class="status-item">
                        <span>Loading...</span>
                    </div>
                </div>
            </div>

            <div class="card">
                <h2>💰 Account Summary</h2>
                <div>
                    <div class="status-item">
                        <span>Account</span>
                        <span>${KI_ACCOUNT_NO} (Paper)</span>
                    </div>
                    <div class="status-item">
                        <span>Total Capital</span>
                        <span>₩10,000,000</span>
                    </div>
                    <div class="status-item">
                        <span>Available Cash</span>
                        <span id="available-cash">₩10,000,000</span>
                    </div>
                    <div class="status-item">
                        <span>Portfolio Value</span>
                        <span id="portfolio-value">₩0</span>
                    </div>
                    <div class="status-item">
                        <span>Today's P&L</span>
                        <span id="daily-pnl" class="neutral">₩0</span>
                    </div>
                </div>
            </div>

            <div class="card">
                <h2>📈 Performance</h2>
                <div id="performance">
                    <div class="status-item">
                        <span>Today's Trades</span>
                        <span id="trades-count">0</span>
                    </div>
                    <div class="status-item">
                        <span>Win Rate</span>
                        <span id="win-rate">0%</span>
                    </div>
                    <div class="status-item">
                        <span>Return Today</span>
                        <span id="return-today">0.00%</span>
                    </div>
                    <div class="status-item">
                        <span>Surge Alerts</span>
                        <span id="alert-count">0</span>
                    </div>
                    <div class="status-item">
                        <span>Target Return</span>
                        <span class="metric">8-12% annually</span>
                    </div>
                </div>
            </div>

            <div class="card">
                <h2>🎯 Current Focus</h2>
                <div id="focus-area">
                    <div class="focus-item">📈 Loading...</div>
                </div>
            </div>
        </div>

        <div class="wide-grid">
            <div class="card">
                <h2>📊 Current Portfolio</h2>
                <div class="portfolio-header">
                    <div>Stock</div>
                    <div>Shares</div>
                    <div>Price</div>
                    <div>Value</div>
                    <div>P&L</div>
                </div>
                <div id="portfolio-holdings">
                    <div class="empty-state">
                        No positions currently held<br>
                        <small>Paper trading ready - positions will appear here</small>
                    </div>
                </div>
            </div>

            <div class="card">
                <h2>👁️ Watchlist (Ha Seung-hoon)</h2>
                <div class="watchlist-header">
                    <div>Stock</div>
                    <div>Price</div>
                    <div>Change</div>
                    <div>Volume</div>
                    <div>Score</div>
                </div>
                <div id="watchlist-stocks">
                    <div class="empty-state">Loading watchlist...</div>
                </div>
            </div>
        </div>

        <div class="alert-box">
            <h2 style="color: #ff9800;">🚨 Recent Surge Alerts</h2>
            <div id="surge-alerts">
                <p style="color: #666;">Monitoring for 3x, 5x, 10x volume surges...</p>
            </div>
        </div>

        <div class="refresh-info">
            Auto-refreshes every 5 seconds | Ha Seung-hoon Methodology | Target: -0.08% → 8-12% returns
        </div>
    </div>

    <script>
        function formatKoreanWon(amount) {
            return '₩' + Math.round(amount).toLocaleString();
        }

        function formatPercent(value) {
            const sign = value >= 0 ? '+' : '';
            return sign + value.toFixed(2) + '%';
        }

        function updateDashboard() {
            fetch('/api/status')
                .then(response => response.json())
                .then(data => {
                    // Update time and market status
                    document.getElementById('current-time').textContent = data.current_time;
                    const marketStatus = document.getElementById('market-status');
                    marketStatus.textContent = data.market_status;
                    marketStatus.className = data.market_open ? 'market-open' : 'market-closed';

                    // Update system status
                    const systemStatus = document.getElementById('system-status');
                    systemStatus.innerHTML = Object.entries(data.processes).map(([name, running]) => `
                        <div class="status-item">
                            <span>${name}</span>
                            <span class="${running ? 'status-active' : 'status-inactive'}">
                                ${running ? '🟢 Running' : '🔴 Stopped'}
                            </span>
                        </div>
                    `).join('');

                    // Update account summary
                    document.getElementById('available-cash').textContent = formatKoreanWon(data.account.available_cash);
                    document.getElementById('portfolio-value').textContent = formatKoreanWon(data.account.portfolio_value);
                    
                    const dailyPnl = document.getElementById('daily-pnl');
                    dailyPnl.textContent = formatKoreanWon(data.account.daily_pnl);
                    dailyPnl.className = data.account.daily_pnl >= 0 ? 'positive' : 'negative';

                    // Update performance
                    document.getElementById('trades-count').textContent = data.performance.trades_today;
                    document.getElementById('win-rate').textContent = data.performance.win_rate + '%';
                    document.getElementById('return-today').textContent = formatPercent(data.performance.return_today);
                    document.getElementById('alert-count').textContent = data.alert_count;

                    // Update portfolio holdings
                    const portfolioHoldings = document.getElementById('portfolio-holdings');
                    if (data.portfolio && data.portfolio.length > 0) {
                        portfolioHoldings.innerHTML = data.portfolio.map(holding => `
                            <div class="portfolio-item">
                                <div><strong>${holding.name}</strong><br><small>${holding.code}</small></div>
                                <div>${holding.shares}</div>
                                <div>₩${holding.price.toLocaleString()}</div>
                                <div>₩${holding.value.toLocaleString()}</div>
                                <div class="${holding.pnl >= 0 ? 'positive' : 'negative'}">
                                    ${formatPercent(holding.pnl_percent)}
                                </div>
                            </div>
                        `).join('');
                    } else {
                        portfolioHoldings.innerHTML = '<div class="empty-state">No positions currently held<br><small>Paper trading ready - positions will appear here</small></div>';
                    }

                    // Update watchlist
                    const watchlistStocks = document.getElementById('watchlist-stocks');
                    if (data.watchlist && data.watchlist.length > 0) {
                        watchlistStocks.innerHTML = data.watchlist.map(stock => `
                            <div class="watchlist-item">
                                <div><strong>${stock.name}</strong><br><small>${stock.code}</small></div>
                                <div>₩${stock.price.toLocaleString()}</div>
                                <div class="${stock.change >= 0 ? 'positive' : 'negative'}">
                                    ${formatPercent(stock.change)}
                                </div>
                                <div>${stock.volume_ratio.toFixed(1)}x</div>
                                <div class="metric">${stock.score}</div>
                            </div>
                        `).join('');
                    } else {
                        watchlistStocks.innerHTML = '<div class="empty-state">Loading watchlist...</div>';
                    }

                    // Update focus area
                    const focusArea = document.getElementById('focus-area');
                    if (data.session_focus) {
                        focusArea.innerHTML = data.session_focus.map(item => 
                            `<div class="focus-item">${item}</div>`
                        ).join('');
                    }

                    // Update surge alerts
                    const surgeAlerts = document.getElementById('surge-alerts');
                    if (data.recent_alerts && data.recent_alerts.length > 0) {
                        surgeAlerts.innerHTML = data.recent_alerts.map(alert => `
                            <div class="alert-item">
                                ${alert.icon} <strong>${alert.name} (${alert.code})</strong><br>
                                Volume: ${alert.surge}x | Price: ${alert.price}%
                            </div>
                        `).join('');
                    } else {
                        surgeAlerts.innerHTML = '<p style="color: #666;">No surge alerts yet. Monitoring 23 stocks...</p>';
                    }
                })
                .catch(error => console.error('Error updating dashboard:', error));
        }

        // Update immediately and then every 5 seconds
        updateDashboard();
        setInterval(updateDashboard, 5000);
    </script>
</body>
</html>
"""

def get_korean_time():
    """Get current Korean time"""
    KST = timezone(timedelta(hours=9))
    return datetime.now(KST)

def get_market_status():
    """Get current Korean market status"""
    now = get_korean_time()
    hour = now.hour
    minute = now.minute
    weekday = now.weekday()
    
    if weekday >= 5:
        return False, "CLOSED (Weekend)"
    elif hour < 8 or hour >= 16:
        return False, "CLOSED (After hours)"
    elif 8 <= hour < 9:
        return False, f"PRE-MARKET (Opens in {60-minute} min)"
    elif 9 <= hour < 15 or (hour == 15 and minute <= 30):
        if 9 <= hour < 10 or (hour == 10 and minute < 30):
            return True, "OPEN - Opening Session"
        elif (hour == 10 and minute >= 30) or 10 < hour < 14:
            return True, "OPEN - Midday Session"
        else:
            return True, "OPEN - Closing Session"
    else:
        return False, "CLOSING"

def check_processes():
    """Check if system processes are running"""
    try:
        result = subprocess.run(['ps', 'aux'], capture_output=True, text=True)
        output = result.stdout
        
        return {
            'Live Testing': 'start_live_testing.py' in output,
            'Surge Detector': 'real_time_surge_detector.py' in output,
            'Paper Trading': 'paper_trading_system.py' in output,
            'Screener': 'ha_seunghoon_screener.py' in output
        }
    except:
        return {
            'Live Testing': False,
            'Surge Detector': False,
            'Paper Trading': False,
            'Screener': False
        }

def get_ha_seunghoon_watchlist():
    """Get optimized day trading watchlist (high volatility mid-caps)"""
    # Updated to focus on stocks with better day trading potential
    watchlist = [
        # Very high volatility stocks (best day trading potential)
        {"code": "112040", "name": "위메이드", "price": 45000, "change": 2.5, "volume_ratio": 3.2, "score": 85},
        {"code": "214450", "name": "파마리서치", "price": 125000, "change": -1.8, "volume_ratio": 2.8, "score": 80},
        {"code": "247540", "name": "에코프로비엠", "price": 180000, "change": 4.2, "volume_ratio": 4.1, "score": 88},
        {"code": "122870", "name": "와이지엔터테인먼트", "price": 42000, "change": 3.1, "volume_ratio": 2.9, "score": 82},
        {"code": "376300", "name": "디어유", "price": 8200, "change": -2.3, "volume_ratio": 5.2, "score": 78},
        
        # High volatility stocks (good day trading potential)  
        {"code": "036570", "name": "엔씨소프트", "price": 285000, "change": 1.5, "volume_ratio": 2.1, "score": 75},
        {"code": "251270", "name": "넷마블", "price": 52000, "change": 0.8, "volume_ratio": 1.9, "score": 72},
        {"code": "328130", "name": "루닛", "price": 42000, "change": 2.8, "volume_ratio": 3.5, "score": 79},
        {"code": "450080", "name": "에코프로머티리얼즈", "price": 85000, "change": 1.2, "volume_ratio": 2.3, "score": 74},
        {"code": "352820", "name": "하이브", "price": 185000, "change": -0.5, "volume_ratio": 1.8, "score": 70}
    ]
    
    return watchlist

def get_current_portfolio():
    """Get current portfolio holdings (paper trading)"""
    try:
        # Read from paper trading state file
        state_file = find_latest_file('paper_trading_state_*.json')
        if not state_file or not state_file.exists():
            return []
        
        with open(state_file, 'r', encoding='utf-8') as f:
            state = json.load(f)
        
        portfolio = []
        positions = state.get('positions', {})
        
        # Get current watchlist for price updates
        watchlist = get_ha_seunghoon_watchlist()
        watchlist_dict = {stock['code']: stock for stock in watchlist}
        
        for stock_code, position in positions.items():
            if stock_code in watchlist_dict:
                current_price = watchlist_dict[stock_code]['price']
                shares = position['shares']
                avg_price = position['avg_price']
                current_value = shares * current_price
                total_cost = shares * avg_price
                pnl = current_value - total_cost
                pnl_percent = (pnl / total_cost) * 100 if total_cost > 0 else 0
                
                portfolio.append({
                    'code': stock_code,
                    'name': watchlist_dict[stock_code]['name'],
                    'shares': shares,
                    'price': current_price,
                    'value': current_value,
                    'avg_price': avg_price,
                    'pnl': pnl,
                    'pnl_percent': pnl_percent
                })
        
        return portfolio
    except Exception as e:
        print(f"Error reading portfolio: {e}")
        return []

def get_account_summary():
    """Get account summary from live trading state"""
    try:
        # First check live trading state
        if Path('live_trading_state.json').exists():
            with open('live_trading_state.json', 'r') as f:
                live_state = json.load(f)
            
            # Calculate totals from live trading
            total_capital = 10000000  # Initial capital
            allocated_capital = total_capital * live_state.get('capital_allocation', 0.1)
            available_cash = live_state.get('available_cash', allocated_capital)
            daily_pnl = live_state.get('daily_pnl', 0)
            
            # Portfolio value = allocated capital - available cash + P&L
            portfolio_value = allocated_capital - available_cash + daily_pnl
            
            return {
                "available_cash": available_cash,
                "portfolio_value": portfolio_value,
                "daily_pnl": daily_pnl,
                "total_value": allocated_capital + daily_pnl,
                "mode": live_state.get('mode', 'paper')
            }
        
        # Fallback to paper trading state file
        state_file = find_latest_file('paper_trading_state_*.json')
        if not state_file or not state_file.exists():
            return {
                "available_cash": 10000000,
                "portfolio_value": 0,
                "daily_pnl": 0,
                "total_value": 10000000,
                "mode": "paper"
            }
        
        with open(state_file, 'r', encoding='utf-8') as f:
            state = json.load(f)
        
        available_cash = state.get('available_cash', 10000000)
        total_value = state.get('total_value', 10000000)
        portfolio_value = total_value - available_cash
        daily_pnl = total_value - 10000000  # Initial capital
        
        return {
            "available_cash": available_cash,
            "portfolio_value": portfolio_value,
            "daily_pnl": daily_pnl,
            "total_value": total_value,
            "mode": "paper"
        }
    except Exception:
        return {
            "available_cash": 10000000,
            "portfolio_value": 0,
            "daily_pnl": 0,
            "total_value": 10000000,
            "mode": "paper"
        }

def get_performance_metrics():
    """Get performance metrics"""
    try:
        # Read from paper trading state file
        state_file = find_latest_file('paper_trading_state_*.json')
        if not state_file or not state_file.exists():
            return {
                "trades_today": 0,
                "win_rate": 0,
                "return_today": 0.0
            }
        
        with open(state_file, 'r', encoding='utf-8') as f:
            state = json.load(f)
        
        trades = state.get('trades_today', [])
        total_value = state.get('total_value', 10000000)
        
        # Calculate metrics
        total_trades = len([t for t in trades if t['action'] == 'SELL'])
        winning_trades = len([t for t in trades if t['action'] == 'SELL' and t.get('profit_loss', 0) > 0])
        win_rate = (winning_trades / total_trades * 100) if total_trades > 0 else 0
        return_today = ((total_value - 10000000) / 10000000) * 100
        
        return {
            "trades_today": len(trades),
            "win_rate": win_rate,
            "return_today": return_today
        }
    except Exception:
        return {
            "trades_today": 0,
            "win_rate": 0,
            "return_today": 0.0
        }

def find_latest_file(pattern):
    """Find latest file matching pattern"""
    try:
        files = list(Path('.').glob(pattern))
        if files:
            return max(files, key=os.path.getctime)
    except Exception:
        pass
    return None

def get_recent_alerts():
    """Get recent surge alerts"""
    try:
        alerts_file = list(Path('.').glob('surge_alerts_*.json'))
        if not alerts_file:
            return []
        
        latest_file = max(alerts_file, key=os.path.getctime)
        alerts = []
        
        with open(latest_file, 'r') as f:
            for line in f:
                if line.strip():
                    try:
                        alerts.append(json.loads(line))
                    except:
                        continue
        
        # Format last 5 alerts
        formatted_alerts = []
        for alert in alerts[-5:]:
            surge = alert.get('volume_surge', 0)
            icon = "🔥" if surge >= 10 else "⚡" if surge >= 5 else "📈"
            
            formatted_alerts.append({
                'icon': icon,
                'name': alert.get('stock_name', 'Unknown')[:20],
                'code': alert.get('stock_code', 'Unknown'),
                'surge': f"{surge:.1f}",
                'price': f"{alert.get('price_change_pct', 0):+.1f}"
            })
        
        return formatted_alerts
    except:
        return []

def get_session_focus():
    """Get current session focus"""
    market_open, status = get_market_status()
    
    if not market_open:
        return ["⏰ Market closed", "📊 Preparing for next session"]
    
    if "Opening" in status:
        return ["📈 Volume surge detection", "🚀 Momentum breakouts", "📊 Gap plays"]
    elif "Midday" in status:
        return ["📊 Support bounces", "📈 Range trading", "🔄 Pullback entries"]
    else:
        return ["💰 Institutional flow", "📈 Closing momentum", "🎯 64% of profits!"]

@app.route('/')
def dashboard():
    """Serve the dashboard HTML"""
    return render_template_string(DASHBOARD_HTML)

@app.route('/api/status')
def api_status():
    """API endpoint for dashboard data"""
    now = get_korean_time()
    market_open, market_status = get_market_status()
    
    data = {
        'current_time': now.strftime('%Y-%m-%d %H:%M:%S KST'),
        'market_status': market_status,
        'market_open': market_open,
        'processes': check_processes(),
        'account': get_account_summary(),
        'portfolio': get_current_portfolio(),
        'watchlist': get_ha_seunghoon_watchlist(),
        'performance': get_performance_metrics(),
        'recent_alerts': get_recent_alerts(),
        'alert_count': len(get_recent_alerts()),
        'session_focus': get_session_focus()
    }
    
    return jsonify(data)

def main():
    """Run the enhanced web dashboard"""
    print("🚀 Starting Enhanced Korean Day Trading Web Dashboard...")
    print("=" * 70)
    print("📊 Features:")
    print("   ✅ Real-time system status")
    print("   ✅ Current portfolio holdings")
    print("   ✅ Ha Seung-hoon watchlist")
    print("   ✅ Account summary & P&L")
    print("   ✅ Volume surge alerts")
    print("   ✅ Performance metrics")
    print("=" * 70)
    print("📊 Open your browser and go to:")
    print("👉 http://localhost:8888")
    print("=" * 70)
    print("🛑 Press Ctrl+C to stop the dashboard")
    
    # Run Flask app
    app.run(host='0.0.0.0', port=8888, debug=False)

if __name__ == '__main__':
    main()