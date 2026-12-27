# CLAUDE.md

키움 REST API 기반 **규칙 + LLM 하이브리드** 국내주식 자동매매 에이전트.
매일 1회 실행, **매수·리밸런싱은 월 1회, 추세 이탈 매도는 매일**(중장기).
장기 목표는 매일 결정을 돌아보며 검증된 개선만 반영하는 **자기개선 루프(RSI)**.

## 작업 시작·종료 시

- 시작: [docs/status.md](docs/status.md)에서 현재 상태·블로커 확인, [docs/todo.md](docs/todo.md)에서 다음 작업 확인
- 종료: status / done / todo 갱신, 결정을 바꿨으면 [docs/decisions.md](docs/decisions.md)에 추가
- 작업은 GitHub 이슈 단위. 커밋에 `Closes #n` 또는 `Refs #n`

## 철학

1. **코드베이스를 건강하고 직관적으로 유지한다.** 파일 이름만 보고 무엇이 어디 있는지 알 수 있어야 한다.
2. **Simple is the best.** 불필요한 기능은 만들지 않고, 쓰이지 않게 된 것은 바로 지운다.
   - "나중에 필요할 것 같은" 모듈·설정·의존성·빈 패키지를 미리 만들지 않는다. 필요한 이슈에서 만든다.
   - 같은 일을 하는 방법은 하나만 둔다.
   - 새 기능을 넣을 때마다 지울 수 있는 것이 없는지 함께 본다.
3. **분석은 매일, 변경은 검증을 통과했을 때만.** 하루 결과로 전략을 고치지 않는다.
   LLM은 제안만 하고 실전 전략·파라미터를 직접 바꾸지 않는다.

## 파이프라인

```
일봉 → 전략 점수 → [LLM 리서치 에이전트: 제외/±20%, 계획] → 목표 비중 → [리스크 관문, 계획] → 주문
                                                        ↘ 결정 기록 → 4분면 리뷰 → 교훈 → 관문 → 개선
```

## 현재 구조

- `src/trader/data/ohlcv.py` — pykrx 수정주가 일봉 수집, 종목별 Parquet 증분 저장, `load_panel()`
- `src/trader/data/universe.py` — KOSPI200 월별 스냅샷. ⚠️ KRX 스크래핑이라 교체 예정 (#2)
- `src/trader/strategies/` — 갈아끼우는 전략. 전략 = `score(closes, **params) -> Series` 함수 하나를 가진 파일 하나
  - `momentum.py` — 200일선 위 종목의 변동성 조정 12-1 모멘텀
  - 새 전략은 파일 추가만. 클래스·레지스트리·설정 없이 함수를 인자로 넘김, 변형은 `functools.partial`
- `src/trader/portfolio.py` — 상위 10종목 1/10 고정 비중(나머지 현금), 2% 밴드, 1% 현금 버퍼, `REBALANCE_FREQ = "M"`
- `src/trader/risk.py` — 매일 리스크 규칙: 200일선 아래 마감한 보유 종목은 다음 시가 매도
- `src/trader/backtest.py` — 전일 종가 시그널 → 당일 시가 체결, 비용 반영. `run() -> (daily, decisions)`, `report()`
- `src/trader/decisions.py` — 결정 기록 (행동·사유·순위·점수). 백테스트와 실전이 같은 형식
- `tests/` — pytest (외부 API는 monkeypatch)
- `docs/` — 상태·한 일·할 일·결정 기록
- 로컬 데이터는 `/data/` (git 제외)

## 명령어

```bash
uv sync                  # .venv 생성 + 의존성 설치 (uv.lock 기준)
uv run pytest -q         # 테스트
uv run black .           # 포맷
uv run ruff check .      # 린트
uv build                 # wheel/sdist 패키징 (dist/)
uv add <pkg>             # 런타임 의존성 추가 (개발용은 --dev)
uv run python -m trader.data.ohlcv <종목...>   # 일봉 수집
uv run python -m trader.backtest <종목...>     # 백테스트 + 결정 기록 저장
```

- 의존성은 `pyproject.toml` + `uv.lock`으로만 관리 (pip 직접 사용 금지, `uv.lock` 커밋)
- Python 3.12 (`.python-version`)

## 코딩 컨벤션 / 구현 원칙

- 코드·주석·커밋 메시지는 영어, 문서(CLAUDE.md, README, docs/)는 한국어
- 모든 함수에 타입 힌트, Google 스타일 docstring(Args/Returns/Raises)
- Conventional Commits (`feat:`, `fix:`, `docs:` ...). 커밋 전 black/ruff 통과
- 요청받은 기능만 최대한 단순하고 짧게. 불필요한 추상화·클래스·설정 레이어 금지
- 에러 핸들링·재시도·로깅은 꼭 필요한 것만. 1회성 코드는 공통 모듈로 빼지 않음 (중복 > 과도한 추상화)
- 전략 비교 실험 코드는 레포에 넣지 않음. 채택한 것만 반영

## 문서 규칙

- **모든 문서는 150줄 이내** (CLAUDE.md, README, docs/ 전부). 넘으면 주제별로 분할하고 링크로 연결
- 문서는 실제로 있는 코드만 "현재"로 설명하고, 나머지는 "계획"으로 구분

## 데이터 소스 규칙

- **자동화 수집이 허용된 공식 경로만** 사용 (KRX는 크롤링 금지 → IP 차단 이력 있음)
- 대량 조회 전 호출 한도 확인, 요청 간 간격 두기

## 보안 (공개 레포)

- API 키·계정·계좌번호는 `.env`에만. 절대 커밋 금지 (`.env.example`만 커밋, 실제로 쓰는 키만 추가)
- 커밋 전 스테이징 파일에 시크릿이 없는지 확인
- LLM 에이전트 도구는 키·계좌 정보에 접근 불가하게 설계
