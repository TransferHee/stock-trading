# stock-trading

키움 REST API 기반 **규칙 + LLM 하이브리드** 국내주식 자동매매 에이전트입니다.
매일 1회 실행하고, 매수·리밸런싱은 거래 비용을 고려해 월 1회, 추세 이탈 매도는 매일 합니다.
장기적으로는 매일 결정을 돌아보며 검증된 개선만 반영하는 **자기개선 루프(RSI)**를 목표로 합니다.

> ⚠️ 개인 학습/연구용 프로젝트입니다. 투자 손실에 대한 책임은 사용자에게 있습니다.

## 파이프라인

```
일봉 수집 → 전략 점수 → LLM 리서치 에이전트(계획) → 목표 비중 → 리스크 관문 → 주문
                                                          ↘ 결정 기록 → 리뷰 → 검증된 개선
```

- **규칙**이 1차 후보를 결정 (결정적, 백테스트 가능)
- **LLM**은 읽기 전용 도구로 조사해 후보 제외·가감점만, 주문 권한 없음 (계획)
- **리스크 관문**은 LLM이 우회할 수 없는 최종 단계
- **자기개선**: 분석은 매일, 변경은 백테스트·섀도 운용·사람 승인을 통과했을 때만

## 현재 구현

| 파일 | 역할 |
|---|---|
| `src/trader/data/ohlcv.py` | 수정주가 일봉 수집, 종목별 Parquet 증분 저장 |
| `src/trader/data/universe.py` | KOSPI200 월별 구성종목 스냅샷 (교체 예정 #2) |
| `src/trader/strategies/` | 갈아끼우는 규칙 전략 (`score(closes) -> 점수` 함수 하나 = 전략 하나) |
| `src/trader/strategies/momentum.py` | 200일선 위 종목의 변동성 조정 12-1 모멘텀 |
| `src/trader/portfolio.py` | 상위 10종목 1/10 고정 비중(나머지 현금), 2% 밴드, 월 1회 리밸런싱 |
| `src/trader/risk.py` | 매일 리스크 규칙: 보유 종목이 200일선 아래로 떨어지면 다음 시가에 매도 |
| `src/trader/backtest.py` | 백테스트(전일 종가 시그널 → 당일 시가 체결, 비용 반영)와 성과 리포트 |
| `src/trader/decisions.py` | 결정 기록: 무엇을 고려했고, 무엇을 했고, 왜 했는지 (자기개선 루프의 입력) |

## 문서

- [현재 상태](docs/status.md) — 진행 상황, 최신 백테스트, 블로커
- [한 일](docs/done.md) · [할 일](docs/todo.md) · [주요 결정과 근거](docs/decisions.md)

## 로드맵

1. **M0** 프로젝트 세팅 / CI ✅
2. **M1** 데이터 수집 + 규칙 전략 + 백테스트 (유니버스 #2 남음)
3. **M2** LLM 리서치 에이전트 (DART, 뉴스, 재무)
4. **M3** 키움 모의투자 연동 + 일일 스케줄
5. **M4** 소액 실거래
6. **M5** 자기개선 루프 (RSI)

## 시작하기

[uv](https://docs.astral.sh/uv/)가 필요합니다 (`brew install uv`).

```bash
uv sync                # .venv 생성 + 의존성 설치
cp .env.example .env   # 접속 정보 입력
uv run pytest

uv run python -m trader.data.ohlcv 005930 000660 069500   # 일봉 수집 (069500 = 벤치마크)
uv run python -m trader.backtest 005930 000660            # 백테스트 + 결정 기록 저장
```
