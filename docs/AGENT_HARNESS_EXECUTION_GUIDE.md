# Korean Day Trader System — Agent Harness Execution Guide
**작성일**: 2026-04-05
**용도**: Claude Code 터미널에서 에이전트 팀을 실행하는 완전 가이드

---

## 전체 팀 구성 (8 에이전트 / 4 스킬)

### 에이전트 맵

```
┌──────────────────────────────────────────────────────────────┐
│               Korean Day Trader Agent Harness                 │
├──────────────┬──────────────┬──────────────┬─────────────────┤
│ A. Code      │ B. Bug Fix   │ C. Monitor   │ D. Backtest     │
│ implementer  │ hunter-codex │ victoria     │ backtest-analyst│
│ reviewer     │ fixer        │ daily-monitor│                 │
│ approver     │              │              │                 │
│ (opus)       │              │              │                 │
└──────────────┴──────────────┴──────────────┴─────────────────┘
```

---

## 1. 일일 운영 — Victoria 기동/정리

### 1-1. 장전 기동 (08:50 전)

```
프롬프트:
─────────────────────────────────────────────────────
victoria 에이전트 역할로 장전 기동 점검을 실행해줘.

참조: .claude/skills/paper-trading-monitor/SKILL.md

체크리스트:
1. KI API OAuth 토큰 유효성 확인
2. Paper trading 계좌(${KI_ACCOUNT_NO}) 잔고 확인
3. 서지 디텍터 기동 상태 확인
4. 유니버스 27종목 로딩 확인
5. 리스크 파라미터 확인 (손절 -1.5%, 익절 +2%, 포지션 10%)
6. 전일 미청산 포지션 없음 확인
─────────────────────────────────────────────────────
```

### 1-2. 장 마감 후 Daily Health (15:35~)

```
프롬프트:
─────────────────────────────────────────────────────
victoria 에이전트 역할로 장후 정리를 실행하고,
daily-monitor 역할로 Daily Health Report를 생성해줘.

참조: .claude/skills/paper-trading-monitor/SKILL.md

포맷:
[{오늘 날짜}] Korean Day Trader Daily Health
신호: N건 (3x: X / 5x: Y / 10x: Z)
체결: N건 / 요청 N건 (성공률 XX%)
잔고: ₩{금액} (초기 대비 {변동%})
포지션: {열림 N건 / 청산 N건}
에러: 없음 / [내용]

Emergency Stop 판단:
- 일일 손실 > -5% → 즉시 보고
- 시스템 crash → 즉시 보고
─────────────────────────────────────────────────────
```

---

## 2. 버그 수정 파이프라인

### 2-1. 주간 버그 헌팅

```
프롬프트:
─────────────────────────────────────────────────────
bugfix-pipeline 스킬을 실행해줘.

참조: .claude/skills/bugfix-pipeline/SKILL.md

범위: 이번 주 변경분 (git diff HEAD~5 -- src/)

팀 구성:
- bug-hunter-codex: Codex CLI 라인별 정밀 (None 참조, 타입 오류, placeholder, 빈 DataFrame)
- bug-fixer: 발견 기반 수정 (Critical/High만 즉시 수정) + Codex 자체 검증

주의: Critical만 수정하고, High 이하는 목록화.
장중(09:00~15:30) 수정 금지.
─────────────────────────────────────────────────────
```

### 2-2. 전체 코드베이스 스캔

```
프롬프트:
─────────────────────────────────────────────────────
bugfix-pipeline을 전체 스캔 모드로 실행해줘.

범위: 전체 핵심 모듈
- main.py
- src/core/execution_engine.py
- src/strategies/ha_seunghoon_intraday.py
- src/risk/intraday_risk.py
- src/signals/*.py
- src/api/korea_investment/*.py

특히 placeholder 코드 탐지에 집중:
- current_price = entry_price * 1.01  (실제 시세 조회 필요)
- # Placeholder 주석
- pass로 끝나는 함수
─────────────────────────────────────────────────────
```

---

## 3. 코드 구현 파이프라인

### 3-1. 신규 기능 구현

```
프롬프트:
─────────────────────────────────────────────────────
code-implementation 스킬을 실행해줘.

참조: .claude/skills/code-implementation/SKILL.md

구현 요청: {기능 설명}
대상 파일: {파일 목록}
성공 기준: {테스트 조건}

팀 구성:
- code-implementer: 스펙 기반 구현 + 유닛 테스트 작성
- code-reviewer: Codex CLI 트레이딩 특화 리뷰
- implementation-approver: 최종 PASS/FAIL

제약사항:
- KI API paper trading 엔드포인트만 사용
- 전략 파라미터 변경 시 사용자 승인 필요
─────────────────────────────────────────────────────
```

### 3-2. Placeholder 교체

```
프롬프트:
─────────────────────────────────────────────────────
code-implementation 스킬을 실행해줘.

구현 요청: main.py의 placeholder 코드를 실제 KI API 호출로 교체
대상: _manage_existing_positions(), _close_position()
성공 기준:
- KI API rest_client로 실시간 현재가 조회
- API 응답 None 시 폴백 (마지막 알려진 가격 사용)
- 유닛 테스트에서 API 실패 시나리오 포함
─────────────────────────────────────────────────────
```

---

## 4. 백테스트 분석

```
프롬프트:
─────────────────────────────────────────────────────
backtest-analysis 스킬을 실행해줘.

참조: .claude/skills/backtest-analysis/SKILL.md

파라미터 비교:
- 거래량 임계값: 2x / 3x / 5x
- 손절: -1.0% / -1.5% / -2.0%
- 익절: +1.5% / +2.0% / +3.0%
- 보유시간: 30m / 60m / 120m

기간: 최근 3개월
유니버스: 27개 중소형주

핵심 지표: 총수익률, 승률, MDD, 샤프비율, 거래수
─────────────────────────────────────────────────────
```

---

## 5. 에이전트 호출 Quick Reference

```bash
# Victoria 장전 기동
claude "victoria 에이전트 역할로 장전 기동 점검해줘"

# Daily Health
claude "daily-monitor 역할로 오늘 Daily Health Report 생성해줘"

# 버그 헌팅
claude "bugfix-pipeline 스킬 실행해줘. 범위: 이번 주 변경분"

# 코드 구현
claude "code-implementation 스킬로 {기능} 구현해줘"

# 백테스트
claude "backtest-analysis 스킬로 거래량 임계값 비교 백테스트 실행해줘"
```

### Codex CLI 명령 (에이전트 내부에서 사용)

```bash
# Codex 버그 헌팅
codex "find bugs and unsafe patterns in this Korean stock trading code" <file>

# Codex 코드 리뷰
codex "review this trading code for safety issues, None refs, empty DataFrame" <file>

# Codex 수정 검증
codex "verify this bug fix is correct and has no regression" <file>
```

---

## 6. 우선순위별 실행 순서

### 즉시 (시스템 안정화)
1. **전체 버그 헌팅** (2-2) — placeholder, Critical 버그 탐지
2. **Placeholder 교체** (3-2) — main.py 실제 API 연동

### 주간 루틴
3. **장전 기동** (1-1) — 매일 08:50
4. **Daily Health** (1-2) — 매일 15:35
5. **주간 버그 헌팅** (2-1) — 주 1회

### 전략 개선
6. **백테스트 분석** (4) — 파라미터 최적화
7. **기능 구현** (3-1) — 새 기능 추가

---

*이 가이드는 Claude Code 터미널에서 복사-붙여넣기로 즉시 실행 가능하도록 설계됨.*
*에이전트 정의 파일: .claude/agents/ (8개)*
*스킬 정의 파일: .claude/skills/ (4개)*
