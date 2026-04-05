---
name: code-implementation
description: "코드 구현 파이프라인. 새 기능 구현, 코드 수정, placeholder 교체, 리팩터링 요청 시 트리거. 구현->Codex리뷰->승인 3단계. 키워드: 구현해줘, 코드 작성, 기능 추가, 수정해줘, implement, feature, placeholder 교체, API 연동"
---

# Code Implementation Pipeline (Korean Day Trader)

## 실행 모드: 서브 에이전트

단일 파이프라인(구현→리뷰→승인)이므로 서브 에이전트 모드가 적합하다. 각 단계가 이전 단계의 산출물에 순차 의존한다.

## 에이전트 구성
| 에이전트 | 파일 | 역할 | 출력 |
|---------|------|------|------|
| code-implementer | `.claude/agents/code-implementer.md` | 스펙 기반 구현 + 유닛테스트 | `_workspace/01_code-implementer_summary.md` |
| code-reviewer | `.claude/agents/code-reviewer.md` | Codex CLI 트레이딩 특화 리뷰 | `_workspace/02_code-reviewer_review.md` |
| implementation-approver | `.claude/agents/implementation-approver.md` | 최종 PASS/FAIL | `_workspace/03_implementation-approver_decision.md` |

## 워크플로우

### Phase 1: 준비
1. 사용자 요청에서 구현 스펙 추출 (대상 파일, 변경 내용, 성공 기준)
2. `_workspace/` 디렉토리 생성
3. 영향 받는 파일 목록 확인

### Phase 2: 구현 (code-implementer)
```
Agent(
  subagent_type: "code-implementer",
  model: "opus",
  prompt: """
  구현 스펙: {사용자 요청}
  대상 파일: {파일 목록}
  성공 기준: {테스트 조건}
  
  .claude/agents/code-implementer.md 를 읽고 역할과 원칙을 따라 구현하라.
  결과를 _workspace/01_code-implementer_summary.md 에 저장하라.
  """
)
```

### Phase 3: 리뷰 (code-reviewer)
```
Agent(
  subagent_type: "code-reviewer",
  model: "opus",
  prompt: """
  code-implementer가 구현을 완료했다.
  _workspace/01_code-implementer_summary.md 를 읽고 변경 파일을 확인하라.
  
  .claude/agents/code-reviewer.md 를 읽고 트레이딩 특화 체크리스트로 리뷰하라.
  Codex CLI를 활용하라: codex "review this Korean stock trading code for safety" <file>
  결과를 _workspace/02_code-reviewer_review.md 에 저장하라.
  """
)
```

FAIL 시 → Phase 2로 복귀 (최대 2회)

### Phase 4: 승인 (implementation-approver)
```
Agent(
  subagent_type: "implementation-approver",
  model: "opus",
  prompt: """
  구현과 리뷰가 완료되었다.
  _workspace/01_code-implementer_summary.md 와
  _workspace/02_code-reviewer_review.md 를 읽고 최종 판정하라.
  
  .claude/agents/implementation-approver.md 를 읽고 원칙을 따르라.
  결과를 _workspace/03_implementation-approver_decision.md 에 저장하라.
  """
)
```

### Phase 5: 정리
1. 최종 결과 요약 (PASS/FAIL, 변경 파일 목록)
2. `_workspace/` 산출물 보존
3. FAIL 시: 재작업 필요 항목 목록 사용자에게 전달

## 에러 핸들링
| 상황 | 전략 |
|------|------|
| 리뷰 FAIL 루프 | 최대 2회 재작업. 2회 FAIL 시 사용자 에스컬레이션 |
| Codex CLI 불가 | 자체 리뷰로 대체, "Codex 미사용" 명시 |
| 테스트 실패 | code-implementer가 수정. 3회 실패 시 스펙 재확인 |
| 전략 파라미터 변경 감지 | 자동 중단 + 사용자 확인 요청 |

## 테스트 시나리오

### 정상 흐름
1. 사용자: "main.py의 _manage_existing_positions에서 placeholder를 실제 KI API 시세 조회로 교체해줘"
2. code-implementer: KI API rest_client로 현재가 조회 구현 + 테스트 → PASS
3. code-reviewer: Codex 리뷰 PASS, 체크리스트 전항 PASS
4. implementation-approver: PASS

### 에러 흐름
1. 사용자: "거래량 임계값을 3x에서 2x로 변경해줘"
2. code-implementer: 구현 시작
3. implementation-approver: 전략 파라미터 변경 감지 → 사용자 확인 요청
