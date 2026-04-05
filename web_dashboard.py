#!/usr/bin/env python3
"""
Web Dashboard for Korean Day Trading System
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

# HTML Template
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
            max-width: 1200px;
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
        .card {
            background: #1a1a1a;
            border: 1px solid #333;
            border-radius: 10px;
            padding: 20px;
            box-shadow: 0 2px 4px rgba(0,0,0,0.2);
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
                <h2>💰 Trading Configuration</h2>
                <div>
                    <div class="status-item">
                        <span>Account</span>
                        <span>${KI_ACCOUNT_NO}</span>
                    </div>
                    <div class="status-item">
                        <span>Capital</span>
                        <span>₩10,000,000</span>
                    </div>
                    <div class="status-item">
                        <span>Position Size</span>
                        <span>2.0% per trade</span>
                    </div>
                    <div class="status-item">
                        <span>Daily Loss Limit</span>
                        <span>3.0%</span>
                    </div>
                    <div class="status-item">
                        <span>Target Return</span>
                        <span class="metric">8-12% annually</span>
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
                        <span>P&L</span>
                        <span id="pnl">₩0</span>
                    </div>
                    <div class="status-item">
                        <span>Surge Alerts</span>
                        <span id="alert-count">0</span>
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

        <div class="alert-box">
            <h2 style="color: #ff9800;">🚨 Recent Surge Alerts</h2>
            <div id="surge-alerts">
                <p style="color: #666;">Monitoring for 3x, 5x, 10x volume surges...</p>
            </div>
        </div>

        <div class="refresh-info">
            Auto-refreshes every 5 seconds | Ha Seung-hoon Methodology
        </div>
    </div>

    <script>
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

                    // Update performance
                    document.getElementById('alert-count').textContent = data.alert_count;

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
        'recent_alerts': get_recent_alerts(),
        'alert_count': len(get_recent_alerts()),
        'session_focus': get_session_focus()
    }
    
    return jsonify(data)

def main():
    """Run the web dashboard"""
    print("🚀 Starting Korean Day Trading Web Dashboard...")
    print("=" * 60)
    print("📊 Open your browser and go to:")
    print("👉 http://localhost:8888")
    print("=" * 60)
    print("🛑 Press Ctrl+C to stop the dashboard")
    
    # Run Flask app
    app.run(host='0.0.0.0', port=8888, debug=False)

if __name__ == '__main__':
    main()