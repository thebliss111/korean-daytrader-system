#!/usr/bin/env python3
"""
Korea Investment Integrated Dashboard
실제 모의투자 계좌 연동 대시보드
"""

from flask import Flask, render_template_string, jsonify
import json
import os
from datetime import datetime
import pytz
from pathlib import Path

app = Flask(__name__)

# HTML Template with Korean content
DASHBOARD_HTML = '''
<!DOCTYPE html>
<html>
<head>
    <title>한국투자 모의투자 대시보드</title>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <style>
        body {
            font-family: -apple-system, 'Malgun Gothic', sans-serif;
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
        .portfolio-item {
            display: grid;
            grid-template-columns: 2fr 1fr 1fr 1fr 1fr 1fr;
            gap: 10px;
            padding: 10px;
            background: #2a2a2a;
            margin: 5px 0;
            border-radius: 5px;
            align-items: center;
        }
        .portfolio-header {
            display: grid;
            grid-template-columns: 2fr 1fr 1fr 1fr 1fr 1fr;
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
        .live-indicator {
            display: inline-block;
            width: 8px;
            height: 8px;
            background: #4CAF50;
            border-radius: 50%;
            animation: pulse 2s infinite;
            margin-left: 10px;
        }
        @keyframes pulse {
            0% { opacity: 1; }
            50% { opacity: 0.5; }
            100% { opacity: 1; }
        }
        .strategy-box {
            background: #1e1e1e;
            border: 2px solid #4CAF50;
            border-radius: 10px;
            padding: 20px;
            margin: 20px 0;
        }
        .market-open {
            color: #4CAF50;
            font-weight: bold;
        }
        .market-closed {
            color: #f44336;
            font-weight: bold;
        }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>
                🇰🇷 한국투자 실제 모의투자 대시보드
                <span class="live-indicator"></span>
            </h1>
            <div style="display: flex; justify-content: space-between; margin-top: 10px;">
                <div>📊 장 상태: <span id="market-status">확인중...</span></div>
                <div>🕐 <span id="current-time">확인중...</span></div>
            </div>
        </div>

        <div class="status-grid">
            <div class="card">
                <h2>💰 계좌 정보</h2>
                <div>
                    <div class="status-item">
                        <span>계좌번호</span>
                        <span>${KI_ACCOUNT_NO} (모의투자)</span>
                    </div>
                    <div class="status-item">
                        <span>주문가능현금</span>
                        <span id="available-cash">확인중...</span>
                    </div>
                    <div class="status-item">
                        <span>총 평가금액</span>
                        <span id="total-evaluation">확인중...</span>
                    </div>
                    <div class="status-item">
                        <span>손익</span>
                        <span id="daily-pnl" class="neutral">확인중...</span>
                    </div>
                    <div class="status-item">
                        <span>손익률</span>
                        <span id="profit-rate" class="neutral">확인중...</span>
                    </div>
                </div>
            </div>

            <div class="card">
                <h2>📈 트레이딩 전략</h2>
                <div>
                    <div class="status-item">
                        <span>전략</span>
                        <span>하승훈 서지 트레이딩</span>
                    </div>
                    <div class="status-item">
                        <span>포지션 크기</span>
                        <span>10% (최대 100만원)</span>
                    </div>
                    <div class="status-item">
                        <span>손절선</span>
                        <span class="negative">-1.5%</span>
                    </div>
                    <div class="status-item">
                        <span>익절선</span>
                        <span class="positive">+2.0%</span>
                    </div>
                    <div class="status-item">
                        <span>마감시간</span>
                        <span>14:30 이후 신규진입 금지</span>
                    </div>
                </div>
            </div>

            <div class="card">
                <h2>🎯 오늘의 성과</h2>
                <div>
                    <div class="status-item">
                        <span>보유종목수</span>
                        <span id="position-count">0</span>
                    </div>
                    <div class="status-item">
                        <span>실현손익</span>
                        <span id="realized-pnl" class="neutral">₩0</span>
                    </div>
                    <div class="status-item">
                        <span>평가손익</span>
                        <span id="unrealized-pnl" class="neutral">₩0</span>
                    </div>
                    <div class="status-item">
                        <span>승률</span>
                        <span id="win-rate">0%</span>
                    </div>
                    <div class="status-item">
                        <span>서지 알림</span>
                        <span id="surge-count">0건</span>
                    </div>
                </div>
            </div>
        </div>

        <div class="card">
            <h2>📊 보유 포트폴리오</h2>
            <div class="portfolio-header">
                <div>종목명</div>
                <div>보유수량</div>
                <div>매입가</div>
                <div>현재가</div>
                <div>손익</div>
                <div>수익률</div>
            </div>
            <div id="portfolio-holdings">
                <div style="text-align: center; color: #666; padding: 20px;">
                    보유 종목이 없습니다
                </div>
            </div>
        </div>

        <div class="strategy-box">
            <h2 style="color: #4CAF50;">🚀 실시간 트레이딩 전략</h2>
            <ul style="margin: 10px 0;">
                <li>거래량 서지 감지 (3배 이상)</li>
                <li>중형주 위주 (고변동성)</li>
                <li>빠른 진입/청산 (1.5~2% 목표)</li>
                <li>14:30 이후 신규진입 금지</li>
                <li>실제 한국투자 모의계좌 체결</li>
            </ul>
        </div>

        <div style="text-align: center; color: #666; margin-top: 20px;">
            자동 새로고침 (5초) | 한국투자증권 모의투자 API 연동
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
            fetch('/api/ki_status')
                .then(response => response.json())
                .then(data => {
                    // Update time and market status
                    document.getElementById('current-time').textContent = data.current_time;
                    const marketStatus = document.getElementById('market-status');
                    marketStatus.textContent = data.market_status;
                    marketStatus.className = data.market_open ? 'market-open' : 'market-closed';

                    // Update account info
                    document.getElementById('available-cash').textContent = formatKoreanWon(data.account.available_cash);
                    document.getElementById('total-evaluation').textContent = formatKoreanWon(data.account.total_evaluation);
                    
                    const dailyPnl = document.getElementById('daily-pnl');
                    dailyPnl.textContent = formatKoreanWon(data.account.daily_pnl);
                    dailyPnl.className = data.account.daily_pnl >= 0 ? 'positive' : 'negative';
                    
                    const profitRate = document.getElementById('profit-rate');
                    profitRate.textContent = formatPercent(data.account.profit_rate);
                    profitRate.className = data.account.profit_rate >= 0 ? 'positive' : 'negative';

                    // Update performance
                    document.getElementById('position-count').textContent = data.performance.position_count;
                    document.getElementById('realized-pnl').textContent = formatKoreanWon(data.performance.realized_pnl);
                    document.getElementById('unrealized-pnl').textContent = formatKoreanWon(data.performance.unrealized_pnl);
                    document.getElementById('win-rate').textContent = data.performance.win_rate + '%';
                    document.getElementById('surge-count').textContent = data.performance.surge_count + '건';

                    // Update portfolio
                    const portfolioHoldings = document.getElementById('portfolio-holdings');
                    if (data.portfolio && data.portfolio.length > 0) {
                        portfolioHoldings.innerHTML = data.portfolio.map(holding => `
                            <div class="portfolio-item">
                                <div><strong>${holding.name}</strong> (${holding.code})</div>
                                <div>${holding.shares}주</div>
                                <div>₩${holding.avg_price.toLocaleString()}</div>
                                <div>₩${holding.current_price.toLocaleString()}</div>
                                <div class="${holding.profit_loss >= 0 ? 'positive' : 'negative'}">
                                    ${formatKoreanWon(holding.profit_loss)}
                                </div>
                                <div class="${holding.profit_loss_pct >= 0 ? 'positive' : 'negative'}">
                                    ${formatPercent(holding.profit_loss_pct)}
                                </div>
                            </div>
                        `).join('');
                    } else {
                        portfolioHoldings.innerHTML = '<div style="text-align: center; color: #666; padding: 20px;">보유 종목이 없습니다</div>';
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
'''

@app.route('/')
def index():
    return render_template_string(DASHBOARD_HTML)

@app.route('/api/ki_status')
def ki_status():
    """한국투자 실제 계좌 상태 반환"""
    
    # 현재 시간
    kst = pytz.timezone('Asia/Seoul')
    current_time = datetime.now(kst)
    
    # 장 상태 확인
    market_open = False
    if current_time.weekday() < 5:  # 평일
        if 9 <= current_time.hour < 15 or (current_time.hour == 15 and current_time.minute < 30):
            market_open = True
    
    # KI 포트폴리오 상태 읽기
    portfolio_data = {}
    if Path('ki_portfolio_state.json').exists():
        with open('ki_portfolio_state.json', 'r') as f:
            portfolio_data = json.load(f)
    
    # 서지 알림 카운트
    surge_count = 0
    today = datetime.now().strftime('%Y%m%d')
    surge_file = f'surge_alerts_{today}.json'
    if Path(surge_file).exists():
        with open(surge_file, 'r') as f:
            surge_count = len(f.readlines())
    
    # 포트폴리오 데이터 포맷
    portfolio_list = []
    total_profit_loss = 0
    
    for code, position in portfolio_data.get('positions', {}).items():
        profit_loss = position.get('profit_loss', 0)
        total_profit_loss += profit_loss
        
        portfolio_list.append({
            'code': code,
            'name': get_stock_name(code),
            'shares': position.get('shares', 0),
            'avg_price': position.get('avg_price', 0),
            'current_price': position.get('current_price', 0),
            'profit_loss': profit_loss,
            'profit_loss_pct': position.get('profit_loss_pct', 0)
        })
    
    # 계좌 정보
    available_cash = portfolio_data.get('available_cash', 10000000)
    total_evaluation = portfolio_data.get('total_evaluation', 10000000)
    
    response = {
        'current_time': current_time.strftime('%Y-%m-%d %H:%M:%S KST'),
        'market_status': '장중' if market_open else '장마감',
        'market_open': market_open,
        'account': {
            'available_cash': available_cash,
            'total_evaluation': total_evaluation,
            'daily_pnl': total_profit_loss,
            'profit_rate': (total_profit_loss / 10000000) * 100 if total_profit_loss else 0
        },
        'performance': {
            'position_count': len(portfolio_list),
            'realized_pnl': 0,  # TODO: 실현손익 추적
            'unrealized_pnl': total_profit_loss,
            'win_rate': 0,  # TODO: 승률 계산
            'surge_count': surge_count
        },
        'portfolio': portfolio_list
    }
    
    return jsonify(response)

def get_stock_name(code):
    """종목코드로 종목명 가져오기"""
    stock_names = {
        "112040": "위메이드",
        "214450": "파마리서치",
        "247540": "에코프로비엠",
        "122870": "와이지엔터테인먼트",
        "376300": "디어유",
        "036570": "엔씨소프트",
        "251270": "넷마블",
        "263750": "펄어비스",
        "328130": "루닛",
        "450080": "에코프로머티리얼즈",
        "086520": "에코프로",
        "078600": "대주전자재료",
        "041510": "에스엠",
        "352820": "하이브",
        "039030": "이오테크닉스",
        "000990": "DB하이텍",
        "060280": "큐렉소",
        "336260": "두산에너빌리티",
        "067310": "하나마이크론"
    }
    return stock_names.get(code, "Unknown")

if __name__ == '__main__':
    print("🚀 한국투자 실제 모의투자 대시보드 시작...")
    print("📊 브라우저에서 확인: http://localhost:8889")
    app.run(host='0.0.0.0', port=8889, debug=False)