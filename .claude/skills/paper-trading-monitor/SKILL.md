---
name: paper-trading-monitor
description: "일일 시스템 헬스체크, 장전 기동, 장후 정리, 성과 모니터링. Victoria 에이전트를 통한 장 오픈/클로즈 관리와 Daily Health Report 생성. 키워드: 오늘 성과, daily health, 헬스체크, 시스템 상태, 장 마감 리포트, 모니터링, 장전 기동, 장후 정리, victoria"
---

# Paper Trading Monitor (Victoria + Daily Health)

## 실행 모드: 서브 에이전트

## 에이전트 구성
| 에이전트 | 파일 | 역할 |
|---------|------|------|
| victoria | `.claude/agents/victoria.md` | 장 오픈/클로즈 관리, 시스템 기동/정리 |
| daily-monitor | `.claude/agents/daily-monitor.md` | 데이터 수집 + 리포트 생성 |

## 워크플로우

### 모드 A: 장전 기동 (08:50~09:00)
```
Agent(
  subagent_type: "victoria",
  model: "opus",
  prompt: """
  .claude/agents/victoria.md 를 읽고 장전 기동 체크리스트를 실행하라.
  
  1. KI API OAuth 토큰 유효성 확인
  2. Paper trading 계좌 잔고 확인 (${KI_ACCOUNT_NO})
  3. 서지 디텍터 기동 상태 확인
  4. 유니버스 27종목 로딩 확인
  5. 리스크 파라미터 확인 (손절 -1.5%, 익절 +2%, 포지션 10%)
  
  결과를 _workspace/victoria_startup_YYYYMMDD.md 에 저장하라.
  """
)
```

### 모드 B: 장후 정리 + Daily Health (15:30~)
**순차 실행:** Victoria 정리 → Daily Monitor 리포트

```
# Step 1: Victoria 장후 정리
Agent(
  subagent_type: "victoria",
  model: "opus",
  prompt: """
  .claude/agents/victoria.md 를 읽고 장후 정리 체크리스트를 실행하라.
  미체결 주문 확인, 잔여 포지션 청산, 일일 P&L 집계.
  결과를 _workspace/victoria_eod_YYYYMMDD.md 에 저장하라.
  """
)

# Step 2: Daily Health Report
Agent(
  subagent_type: "daily-monitor",
  model: "opus",
  prompt: """
  .claude/agents/daily-monitor.md 를 읽고 Daily Health Report를 생성하라.
  
  리포트 형식:
  [{날짜}] Korean Day Trader Daily Health
  신호: N건 (3x: X / 5x: Y / 10x: Z)
  체결: N건 / 요청 N건 (성공률 XX%)
  잔고: ₩{금액} (초기 대비 {변동%})
  포지션: {열림 N건 / 청산 N건}
  에러: 없음 / [내용]
  
  Emergency Stop 판단:
  - 일일 손실 > -5% → 즉시 보고
  - 시스템 crash → 즉시 보고
  
  결과를 _workspace/daily_report_YYYYMMDD.md 에 저장하라.
  """
)
```

## 에러 핸들링
| 상황 | 전략 |
|------|------|
| KI API 인증 실패 | 재시도 1회 → 사용자 수동 갱신 안내 |
| 서지 디텍터 미기동 | 기동 시도 → 실패 시 사용자 알림 |
| 포지션 청산 실패 | 재시도 + 사용자 즉시 알림 (긴급) |
| 로그 파일 없음 | "시스템 미가동" 보고 |
| Emergency Stop 조건 | 리포트 생성 중단, 즉시 알림 |
