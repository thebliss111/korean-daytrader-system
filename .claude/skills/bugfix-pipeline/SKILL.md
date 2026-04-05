---
name: bugfix-pipeline
description: "버그 헌팅+수정+검증 파이프라인. 코드 버그 탐지, 주간 코드 리뷰, placeholder 정리, 수정 요청 시 트리거. Codex 정밀 헌팅 후 수정->자체검증. 키워드: 버그, bug hunt, 코드 리뷰, 수정해줘, find bugs, 점검, placeholder, 안전성 검사"
---

# Bugfix Pipeline (Codex 헌팅 → 수정 → 검증)

## 실행 모드: 서브 에이전트

순차 파이프라인(헌팅→수정→검증)이므로 서브 에이전트 모드를 사용한다.

## 에이전트 구성
| 에이전트 | 파일 | 역할 | 출력 |
|---------|------|------|------|
| bug-hunter-codex | `.claude/agents/bug-hunter-codex.md` | Codex CLI 라인별 정밀 헌팅 | `_workspace/01_bug-hunter-codex_findings.md` |
| bug-fixer | `.claude/agents/bug-fixer.md` | 발견 기반 수정 + Codex 자체 검증 | `_workspace/02_bug-fixer_changes.md`, `_workspace/bugfix_summary.md` |

## 워크플로우

### Phase 1: 준비
1. 스캔 범위 결정:
   - **전체 스캔**: `src/core/*.py`, `src/strategies/*.py`, `src/risk/*.py`, `src/signals/*.py`, `src/api/korea_investment/*.py`, `main.py`
   - **변경분 스캔**: `git diff HEAD~N -- src/` 기반
   - **특정 파일**: 사용자 지정
2. `_workspace/` 디렉토리 생성
3. 핵심 파일 우선순위 목록 작성

### Phase 2: Codex 정밀 헌팅 (bug-hunter-codex)
```
Agent(
  subagent_type: "bug-hunter-codex",
  model: "opus",
  prompt: """
  .claude/agents/bug-hunter-codex.md 를 읽고 역할과 원칙을 따르라.
  
  범위: {파일 목록}
  집중 영역: None 참조, 타입 오류, placeholder 코드, 빈 DataFrame, 광범위 except, KI API 응답 미처리
  방법: codex "find bugs and unsafe patterns in this Korean stock trading code" <file> (파일별 순차)
  
  결과를 _workspace/01_bug-hunter-codex_findings.md 에 저장하라.
  """
)
```

### Phase 3: 수정 + 자체 검증 (bug-fixer)
```
Agent(
  subagent_type: "bug-fixer",
  model: "opus",
  prompt: """
  .claude/agents/bug-fixer.md 를 읽고 역할과 원칙을 따르라.
  
  _workspace/01_bug-hunter-codex_findings.md 를 읽고:
  1. Critical → High → Medium 순서로 수정
  2. 각 수정에 회귀 테스트 동반
  3. 수정 후 Codex 자체 재검증
  
  결과를 _workspace/02_bug-fixer_changes.md 와 _workspace/bugfix_summary.md 에 저장하라.
  """
)
```

### Phase 4: 정리
1. 최종 요약: 발견 N건, 수정 N건, PASS N건
2. 미수정 항목 (Low 또는 설계 변경 필요) 목록 사용자에게 보고
3. `_workspace/` 산출물 보존

## 에러 핸들링
| 상황 | 전략 |
|------|------|
| Codex CLI 실패 | 자체 분석으로 대체. "Codex 미사용 — 외부 검증 없음" 명시 |
| 수정-검증 루프 | 최대 2회 반복. 2회 FAIL 시 사용자 에스컬레이션 |
| Critical 버그 발견 | 즉시 사용자에게 P0 알림. 장중 수정은 금지 |
| 수정 불가 (설계 변경 필요) | "수정 불가" 표기 후 사용자 에스컬레이션 |

## 테스트 시나리오

### 정상 흐름 (주간 코드 리뷰)
1. 사용자: "이번 주 변경분 버그 헌팅해줘"
2. codex: "execution_engine.py line 87에서 KI API 응답 None 미체크" (High)
3. codex: "main.py line 294에서 placeholder current_price" (Medium)
4. fixer: 두 건 수정 + 테스트 작성 + Codex 재검증 PASS

### 에러 흐름
1. 사용자: "전체 코드베이스 버그 헌팅"
2. codex: Critical 발견 "intraday_risk.py에서 일일 손실 한도 체크 누락 경로 존재"
3. fixer: Critical 수정 + Codex 재검증 PASS
4. 추가 발견 "session_manager.py 설계 변경 필요" → 사용자 에스컬레이션
