---
name: backtest-analysis
description: "백테스트 실행 및 파라미터 최적화 분석. Ha Seung-hoon 거래량 급등 전략의 백테스트 실행, 결과 비교, 최적 파라미터 도출. 키워드: 백테스트, backtest, 파라미터 최적화, 수익률 분석, 성과 비교, 전략 검증"
---

# Backtest Analysis (Korean Day Trader)

## 실행 모드: 서브 에이전트 (단일 에이전트)

## 에이전트 구성
| 에이전트 | 파일 | 역할 |
|---------|------|------|
| backtest-analyst | `.claude/agents/backtest-analyst.md` | 백테스트 실행 + 정량 분석 |

## 워크플로우

### Phase 1: 준비
1. 사용자 요청에서 파라미터 범위, 기간, 유니버스 추출
2. 백테스트 엔진 선택 (`src/backtest/backtest_engine.py` 또는 `src/backtesting/backtest_engine.py`)
3. 히스토리컬 데이터 가용성 확인

### Phase 2: 백테스트 실행 + 분석
```
Agent(
  subagent_type: "backtest-analyst",
  model: "opus",
  prompt: """
  .claude/agents/backtest-analyst.md 를 읽고 역할과 원칙을 따르라.
  
  파라미터: {거래량 임계값, 손절, 익절, 보유시간 조합}
  기간: {시작 ~ 종료}
  유니버스: {종목 수}개
  
  핵심 지표: 총수익률, 승률(WR), MDD, 샤프비율, 거래수, 평균보유시간
  
  결과를 _workspace/backtest_analysis_YYYYMMDD.md 에 저장하라.
  형식: 파라미터별 결과 비교 표 + 최적 추천 + 과적합 주의사항
  """
)
```

### Phase 3: 정리
1. 분석 결과 요약 사용자에게 전달
2. `_workspace/` 산출물 보존

## 에러 핸들링
| 상황 | 전략 |
|------|------|
| 데이터 부족 | `src/data_collection/` 모듈로 수집 시도. 실패 시 가용 범위만 |
| 엔진 오류 | 에러 분석 후 대안 엔진 시도 |
| 파라미터 조합 과다 | 핵심 3-5개 조합 우선 → 범위 좁혀 추가 |
