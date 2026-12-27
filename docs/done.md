# 한 일

> 이슈 번호는 GitHub `TransferHee/stock-trading` 기준. 최신이 위.

## M5 자기개선 루프 (RSI)

- **#23 결정 기록** (`decisions.py`)
  - 리밸런싱 날: 상장·보유 전 종목을 buy / sell / resize / hold / skip + 사유·순위·점수로 기록
  - 그 외 날: 추세 이탈 매도(trend_exit) 기록
  - 건너뛴 종목도 기록 → 4분면 "놓친 이득" 분석의 입력
  - 백테스트 `run()`이 `(daily, decisions)` 반환. 30종목 10년 = 4,170건
- 마일스톤·이슈 생성(#23~#27), #20 #21을 이 마일스톤으로 이동·재정의

## M3 모의투자 (일부)

- **#18 중 매일 추세 이탈 매도** (`risk.py`)
  - 보유 종목이 200일선 아래 마감 → 다음 시가 매도. 월 1회 대비 MDD -43.5% → -39.0%, CAGR -0.6%p
  - 장중 손절·일일 손실 한도는 미구현 (모의투자 단계에서 필요성 재판단)

## M1 데이터 + 백테스트

- **#22 회전율 축소**: 매일 → **월 1회 리밸런싱** (CAGR 6.2% → 12.6%, 회전율 28x → 5x)
  - 보유 버퍼는 리밸런싱 날짜별로 효과가 들쭉날쭉해 미채택
- **#5 백테스트** (`backtest.py`)
  - 전일 종가 시그널 → 당일 시가 체결, 수수료 0.015%·매도세 0.20%·슬리피지 0.1%
  - 거래정지(시가 0) 종목 미거래, 벤치마크 KODEX 200, `report()`: 총수익·CAGR·MDD·Sharpe
- **#4 포트폴리오** (`portfolio.py`)
  - 상위 10종목 1/10 고정 비중(후보 부족 시 현금), 보유 종목은 2% 밴드 밖일 때만 조정
  - 1% 현금 버퍼, 매도 먼저
- **#3 규칙 시그널** (`strategies/momentum.py`)
  - 200일선 위 종목의 (12-1 모멘텀 ÷ 60일 변동성)
  - 갈아끼우는 구조: 전략 = `score(closes, **params)` 함수 하나, 변형은 `functools.partial`
- **#1 일봉 수집** (`data/ohlcv.py`)
  - pykrx 수정주가(네이버 출처), 종목별 Parquet 증분 저장
  - 과거 가격 재조정(분할 등) 감지 시 전체 재수집, 빈 응답이면 저장 데이터 보존
  - `load_panel()`로 종목×날짜 표 생성, CLI 요청 간 1초 대기
- **#2 유니버스 (미완)**: KOSPI200 월별 스냅샷 코드 작성 → KRX 차단으로 실데이터 미수집

## M0 세팅

- GitHub 공개 레포, 마일스톤 M0~M5, 이슈 기반 관리
- uv + `.venv`, Python 3.12, `uv.lock`, `uv build` 패키징
- GitHub Actions CI: black · ruff(Google docstring) · pytest
- 레포 전용 커밋 이메일을 GitHub noreply로 설정 (개인 이메일 비노출)
- `.env`는 git 제외, `.env.example`만 커밋

## 정리·리팩터링

- 단순화: 안 쓰던 `config.py`, 빈 패키지 6개, 의존성 4개(httpx·pydantic·pydantic-settings·pyyaml) 삭제
- 런타임 의존성: pandas(<3), pykrx(≥1.2.10), pyarrow, python-dotenv
- 실거래 안전장치(`LIVE_TRADING_CONFIRM`)는 삭제 후 #10에서 재도입하도록 기록
