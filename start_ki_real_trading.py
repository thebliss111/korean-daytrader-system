#!/usr/bin/env python3
"""
한국투자 실제 모의투자 시스템 시작
Start Korea Investment REAL Paper Trading System
"""

import subprocess
import time
import os
import psutil
from datetime import datetime
import pytz

def kill_existing_processes():
    """기존 프로세스 종료"""
    processes_to_kill = [
        "real_time_surge_detector.py",
        "ki_real_paper_trading.py", 
        "ki_integrated_dashboard.py",
        "enhanced_web_dashboard.py",
        "integrated_live_trading.py"
    ]
    
    killed = False
    for proc in psutil.process_iter(['pid', 'name', 'cmdline']):
        try:
            cmdline = proc.info.get('cmdline', [])
            if cmdline and any(p in ' '.join(cmdline) for p in processes_to_kill):
                print(f"🛑 기존 프로세스 종료: {proc.info['name']} (PID: {proc.info['pid']})")
                proc.kill()
                killed = True
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            pass
    
    if killed:
        time.sleep(2)

def check_market_hours():
    """한국 주식시장 개장 시간 확인"""
    kst = pytz.timezone('Asia/Seoul')
    current_time = datetime.now(kst)
    
    # 주식시장: 09:00 - 15:30 KST, 월-금
    if current_time.weekday() > 4:  # 주말
        return False, "주말 - 장 마감"
    
    market_open = current_time.replace(hour=9, minute=0, second=0)
    market_close = current_time.replace(hour=15, minute=30, second=0)
    
    if current_time < market_open:
        minutes_until = (market_open - current_time).seconds // 60
        return False, f"장 시작 전 - 09:00 개장 ({minutes_until}분 후)"
    elif current_time > market_close:
        return False, "장 마감 - 15:30 종료"
    else:
        minutes_remaining = (market_close - current_time).seconds // 60
        return True, f"장 중 - 15:30 마감 ({minutes_remaining}분 남음)"

def test_ki_connection():
    """한국투자 API 연결 테스트"""
    print("\n🔍 한국투자 API 연결 확인...")
    
    # .env 파일 확인
    if not os.path.exists('.env'):
        print("❌ .env 파일이 없습니다!")
        return False
    
    # 필수 환경변수 확인
    from dotenv import load_dotenv
    load_dotenv()
    
    required_vars = ['KI_APP_KEY', 'KI_APP_SECRET']
    missing = []
    
    for var in required_vars:
        if not os.getenv(var):
            missing.append(var)
    
    if missing:
        print(f"❌ 누락된 환경변수: {', '.join(missing)}")
        return False
    
    print("✅ API 자격증명 확인 완료")
    return True

def start_component(script_name, description):
    """컴포넌트 시작"""
    print(f"\n🚀 {description} 시작중...")
    process = subprocess.Popen(
        ['python3', script_name],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL
    )
    time.sleep(3)
    
    if process.poll() is None:
        print(f"✅ {description} 시작됨 (PID: {process.pid})")
        return process
    else:
        print(f"❌ {description} 시작 실패")
        return None

def main():
    print("=" * 70)
    print("🇰🇷 한국투자 실제 모의투자 시스템")
    print("=" * 70)
    print(f"⏰ 현재시간: {datetime.now(pytz.timezone('Asia/Seoul')).strftime('%Y-%m-%d %H:%M:%S KST')}")
    
    # 시장 시간 확인
    is_open, status = check_market_hours()
    print(f"📊 시장 상태: {status}")
    
    if not is_open:
        print("\n⚠️ 주의: 현재 장이 마감되었습니다!")
        response = input("그래도 시스템을 시작하시겠습니까? (y/n): ")
        if response.lower() != 'y':
            print("종료합니다...")
            return
    
    # API 연결 테스트
    if not test_ki_connection():
        print("\n❌ API 설정을 확인하세요!")
        return
    
    # 기존 프로세스 종료
    print("\n🧹 기존 프로세스 정리중...")
    kill_existing_processes()
    
    # 컴포넌트 시작
    processes = []
    
    # 1. 한국투자 연동 대시보드
    dashboard = start_component(
        'ki_integrated_dashboard.py',
        '한국투자 대시보드 (http://localhost:8889)'
    )
    if dashboard:
        processes.append(dashboard)
    
    # 2. 서지 감지기
    detector = start_component(
        'real_time_surge_detector.py',
        '실시간 서지 감지기'
    )
    if detector:
        processes.append(detector)
    
    # 3. 한국투자 실제 트레이딩
    trader = start_component(
        'ki_real_paper_trading.py',
        '한국투자 실제 모의투자 시스템'
    )
    if trader:
        processes.append(trader)
    
    # 요약
    print("\n" + "=" * 70)
    print("📊 시스템 상태")
    print("=" * 70)
    
    if len(processes) == 3:
        print("✅ 모든 컴포넌트가 정상적으로 시작되었습니다!")
        print("\n🎯 트레이딩 설정:")
        print("   • 계좌: ${KI_ACCOUNT_NO} (모의투자)")
        print("   • 자본금: ₩10,000,000")
        print("   • 포지션 크기: 10% (최대 ₩1,000,000)")
        print("   • 손절선: -1.5%")
        print("   • 익절선: +2.0%")
        print("   • 거래시간: 09:00-14:30")
        print("\n📊 모니터링:")
        print("   • 대시보드: http://localhost:8889")
        print("   • 포트폴리오: ki_portfolio_state.json")
        print("   • 트레이딩 로그: ki_paper_trading_*.log")
        
        if is_open:
            print("\n🟢 실제 모의투자 준비 완료!")
            print("   한국투자증권 모의계좌에서 실제 주문이 체결됩니다.")
        else:
            print("\n🟡 시스템 준비 완료 (장 마감)")
    else:
        print(f"⚠️ {len(processes)}/3 컴포넌트만 시작됨")
        print("로그를 확인하세요")
    
    print("\n💡 팁: 이 터미널을 열어두세요. Ctrl+C로 모든 시스템을 종료할 수 있습니다.")
    print("=" * 70)
    
    # 실행 유지
    try:
        while True:
            time.sleep(60)
    except KeyboardInterrupt:
        print("\n\n🛑 시스템 종료중...")
        for proc in processes:
            try:
                proc.terminate()
            except:
                pass
        print("✅ 시스템이 종료되었습니다")

if __name__ == "__main__":
    main()