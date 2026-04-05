# Code Reviewer Report — Korean Day Trader System
**날짜**: 2026-04-05
**리뷰어**: code-reviewer (Opus)
**종합 판정**: **FAIL**

---

## 리뷰 대상 파일
1. `src/strategies/ha_seunghoon_intraday.py` — 전략 엔진
2. `src/core/execution_engine.py` — 주문 실행
3. `src/api/korea_investment/rest_client.py` — KI REST API
4. `src/api/korea_investment/auth_manager.py` — 인증 관리
5. `src/risk/intraday_risk.py` — 리스크 관리
6. `src/signals/volume_analyzer.py` — 거래량 분석
7. `main.py` — 메인 오케스트레이터

---

## Critical (즉시 수정 필요 — 시스템 실행 불가)

### C-1. 깨진 import — execution_engine.py:18
```python
from ..api.ki_client import KoreaInvestmentClient, OrderType, OrderSide, OrderResult
```
**문제**: `src/api/ki_client.py`는 삭제됨 (git status에서 `D src/api/ki_client.py` 확인). 실제 클라이언트는 `src/api/korea_investment/rest_client.py`에 존재.
**추가**: `OrderResult` 클래스는 rest_client.py에 정의되어 있지 않음.
**수정**: import 경로를 `..api.korea_investment.rest_client`로 변경. `OrderResult`는 별도 정의 필요.

### C-2. Placeholder 수량 — execution_engine.py:267
```python
quantity = 100  # Placeholder - would be calculated based on available capital
```
**문제**: `_create_day_trading_order()`에서 수량을 하드코딩. 실제 자금 기반 계산 없이 항상 100주 주문.
**영향**: 포지션 사이징 규칙(10%) 무시. 고가주 100주면 계좌 초과, 저가주 100주면 과소 투자.
**수정**: `_calculate_order_quantity()` 메서드가 이미 존재하므로 이를 호출하도록 변경.

### C-3. Placeholder 시세 — execution_engine.py:504
```python
estimated_price = 50000  # Placeholder - get from real-time feed
```
**문제**: 시장가 주문 시 수량 계산에 하드코딩된 5만원 사용. 실제 종목 가격과 무관.
**영향**: 12.5만원 주식이면 수량 2.5배 과다, 8천원 주식이면 수량 6배 과소.
**수정**: KI API `get_current_price()`로 실시간 시세 조회 후 계산.

### C-4. Placeholder 현재가 — main.py:294, 328
```python
current_price = entry_price * 1.01  # Placeholder
```
**문제**: `_manage_existing_positions()`와 `_close_position()`에서 현재가를 항상 진입가+1%로 계산.
**영향**: 손절/익절이 절대 작동하지 않음. 항상 +1% 수익으로 기록됨.
**수정**: KI API로 실시간 현재가 조회. API 실패 시 마지막 알려진 가격으로 폴백.

---

## High (빠른 수정 필요 — 로직 오류/안전성)

### H-1. 메서드명 불일치 — execution_engine.py:454 vs rest_client.py:259
```python
# execution_engine.py가 호출하는 메서드:
result = await self.ki_client.place_order(symbol=..., side=..., quantity=..., price=..., order_type=...)

# rest_client.py에 실제 존재하는 메서드:
async def create_order(self, symbol, side, quantity, order_type, price)
```
**문제**: `place_order()` 메서드가 rest_client에 없음. 파라미터 순서도 다름.
**수정**: `place_order` → `create_order`로 변경, 파라미터 매핑 수정.

### H-2. 손절 부호 오류 — ha_seunghoon_intraday.py:374, 482
```python
# morning_breakout (line 374):
stop_loss = entry_price * (1 + self.settings.STOP_LOSS_PCT / 100)

# closing_momentum (line 482):
stop_loss = entry_price * (1 + self.settings.STOP_LOSS_PCT / 100)
```
**문제**: `STOP_LOSS_PCT`가 음수(예: -1.5)라면 정상 동작하지만, 양수(예: 1.5)라면 손절가가 진입가 위로 설정됨.
**확인 필요**: `daytrading_settings.STOP_LOSS_PCT`의 부호 확인. 양수면 `(1 - PCT/100)`으로 수정 필요.
**참고**: midday_bounce (line 434)는 `(1 - 0.015)` 하드코딩으로 올바름 → 일관성 없음.

### H-3. asyncio import 누락 — auth_manager.py:49
```python
async def close(self):
    ...
    await asyncio.sleep(0.1)  # asyncio가 import 되지 않음
```
**문제**: 파일 상단에 `import asyncio`가 없어 `close()` 호출 시 `NameError` 발생.
**수정**: `import asyncio` 추가.

### H-4. 브로커 취소 미구현 — execution_engine.py:707
```python
success = True  # Placeholder
```
**문제**: `cancel_order()`에서 실제 KI API 취소 호출 없이 항상 성공 반환.
**영향**: 미체결 주문 취소가 실제로 이루어지지 않음 → 장후 미체결 잔존 위험.

---

## Medium (개선 권장)

### M-1. API 자격증명 직접 전달 — rest_client.py:34
```python
def __init__(self, app_key: str, app_secret: str, account_no: str, is_paper: bool = True):
```
**문제**: 생성자에서 app_key, app_secret을 직접 받음. 호출부에서 하드코딩 위험.
**권장**: 환경변수 또는 config 파일에서 자동 로딩.

### M-2. 최대 동시 포지션 가드 누락 — execution_engine.py
**문제**: risk_manager에 `max_positions` 가드가 있지만, execution_engine의 `_pre_execution_checks()`에는 포지션 수 체크가 없음. risk_manager 체크는 `_submit_to_broker()`에서만 호출됨 → 큐에 과다 주문이 쌓일 수 있음.
**권장**: `_pre_execution_checks()`에 활성 포지션 수 체크 추가.

### M-3. 거래세/수수료 미반영
**문제**: P&L 계산 어디에서도 매매 수수료(0.015%)와 거래세(매도 0.23%)가 반영되지 않음.
**영향**: 실제 수익률보다 약 0.26%p 과대 계측. 단타에서는 유의미한 차이.
**권장**: P&L 계산 시 수수료 차감 로직 추가.

### M-4. 계좌번호 하드코딩 위험 — rest_client.py
**문제**: `account_no`를 생성자에서 받아 사용. CLAUDE.md에 `50144967-01`이 노출됨.
**권장**: config 파일에서 로딩, git에 포함되지 않도록 `.gitignore` 확인.

### M-5. volume_analyzer.py:232-239 하드코딩된 종목 분류
```python
large_cap_codes = ['005930', '000660', '035420', '051910', '068270']
mid_cap_codes = ['006400', '035720', '096770', '207940']
```
**문제**: 시가총액 분류가 하드코딩. 실제 시가총액 데이터를 조회하지 않음.
**권장**: KI API 또는 캐시된 시가총액 데이터로 동적 분류.

### M-6. execution_engine.py:119 — KoreaInvestmentClient 생성자 인자 누락
```python
self.ki_client = KoreaInvestmentClient()
```
**문제**: rest_client.py의 `__init__`은 `app_key, app_secret, account_no`를 필수로 요구. 인자 없이 호출하면 TypeError.
**수정**: config에서 인자를 읽어서 전달하도록 변경.

---

## 체크리스트 결과

| 항목 | 결과 | 비고 |
|------|------|------|
| dry_run=True 기본값 | N/A | dry_run 패턴 미사용. paper/live는 is_paper 플래그로 분리 (rest_client.py:42-44) |
| KIS API 응답 None/timeout 처리 | **CONDITIONAL** | rest_client은 예외 raise. execution_engine은 None 체크 있으나 placeholder 다수 |
| 종가 기준 신호 vs 진입 시점 정합성 | **PASS** | 실시간 데이터 기반 신호, 즉시 진입 구조 |
| 최대 포지션 수 가드 | **CONDITIONAL** | risk_manager에 있으나 execution_engine 사전체크에 누락 (M-2) |
| 거래세/수수료 반영 | **FAIL** | 전혀 반영 없음 (M-3) |
| 계좌번호 하드코딩 | **CONDITIONAL** | 생성자 인자로 받으나 CLAUDE.md에 노출 (M-4) |

---

## 수정 우선순위

1. **C-1** (깨진 import) → 시스템 기동 자체가 불가
2. **M-6** (생성자 인자 누락) → C-1과 함께 수정
3. **H-1** (메서드명 불일치) → 주문 실행 불가
4. **H-3** (asyncio import) → 인증 종료 시 crash
5. **C-2, C-3** (Placeholder 수량/시세) → 주문 수량 계산 불가
6. **C-4** (Placeholder 현재가) → 포지션 관리 불가
7. **H-2** (손절 부호) → 설정값 확인 후 수정
8. **H-4** (취소 미구현) → 장후 정리에 필요
9. **M-1~M-5** → 차후 개선

---

*리뷰 완료. 새 컨텍스트에서 수정 작업 시 이 리포트를 `_workspace/code-reviewer_report.md`에서 읽고 우선순위 순서대로 진행할 것.*
