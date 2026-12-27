# CLAUDE.md

키움 REST API 기반 **규칙 + LLM 하이브리드** 국내주식 자동매매 에이전트. 매일 1회 실행, **매수·리밸런싱은 월 1회, 추세 이탈 매도는 매일**(중장기). 매일 리밸런싱은 거래 비용이 수익의 절반을 잠식해 폐기 (#22).

## 철학

1. **코드베이스를 건강하고 직관적으로 유지한다.** 처음 보는 사람이 파일 이름만 보고 무엇이 어디 있는지 알 수 있어야 한다.
2. **Simple is the best.** 불필요한 기능은 만들지 않고, 쓰이지 않게 된 것은 바로 지운다. 모든 부분을 간단·명료·직관적으로.
   - "나중에 필요할 것 같은" 모듈·설정·의존성·빈 패키지를 미리 만들지 않는다. 필요한 이슈에서 만든다.
   - 같은 일을 하는 방법은 하나만 둔다.
   - 새 기능을 넣을 때마다 지울 수 있는 것이 없는지 함께 본다.

## 설계 방향 (계획)

```
데이터 → 규칙 시그널(후보+점수) → LLM 리서치 에이전트(읽기 전용, 제외/가감점) → 포트폴리오 → 리스크 관문 → 주문
```

- 규칙이 1차 후보 결정 (결정적, 백테스트 가능). LLM은 정해진 폭 안의 필터/가감점만, 주문 도구 없음
- 리스크 관문은 LLM이 우회할 수 없는 최종 단계
- 단계: 백테스트 → 모의투자 → 실거래. GitHub 마일스톤 M0~M4, 이슈 단위로 작업

## 현재 구조

- `src/trader/data/ohlcv.py` — pykrx 수정주가 일봉 수집, 종목별 Parquet 증분 저장
- `src/trader/data/universe.py` — KOSPI200 월별 구성종목 스냅샷 (생존 편향 방지). ⚠️ KRX 스크래핑 차단으로 교체 예정 (#2)
- `src/trader/strategies/` — 갈아끼우는 규칙 전략. 전략 = `score(closes, **params) -> Series` 함수 하나를 가진 파일 하나
  - `momentum.py` — 200일선 위 종목의 변동성 조정 12-1 모멘텀
  - 새 전략은 파일 추가만. 클래스·레지스트리·설정 파일 없이 함수를 인자로 넘겨 선택, 변형은 `functools.partial`
- `src/trader/portfolio.py` — 상위 10종목 1/10 고정 비중(나머지 현금), 2% 밴드 리밸런싱 주문, 1% 현금 버퍼, 월 첫 거래일 리밸런싱(`REBALANCE_FREQ`)
- `src/trader/risk.py` — 매일 적용하는 리스크 규칙: 보유 종목이 200일선 아래로 떨어지면 다음 시가에 매도
- `src/trader/backtest.py` — 전일 종가 시그널 → 당일 시가 체결, 수수료·매도세·슬리피지 반영. `run(score_fn, opens, closes) -> (daily, decisions)`, `report(equity)`
- `src/trader/decisions.py` — 결정 기록: 리밸런싱 날 전 종목의 행동·사유·순위·점수, 그 외 날 추세 이탈 매도. 백테스트와 실전이 같은 형식 (자기개선 루프 M5의 입력)
- `tests/` — pytest (외부 API는 monkeypatch로 대체)
- 로컬 데이터는 `/data/` (git 제외)

## 명령어

```bash
uv sync                  # .venv 생성 + 의존성 설치 (uv.lock 기준)
uv run pytest -q         # 테스트
uv run black .           # 포맷
uv run ruff check .      # 린트
uv build                 # wheel/sdist 패키징 (dist/)
uv add <pkg>             # 런타임 의존성 추가
uv add --dev <pkg>       # 개발 의존성 추가
```

- 의존성은 `pyproject.toml` + `uv.lock`으로만 관리 (pip 직접 사용 금지, `uv.lock` 커밋)
- Python 3.12 (`.python-version`)

## 코딩 컨벤션 / 구현 원칙

- 코드·주석·커밋 메시지는 영어, 문서(CLAUDE.md, README)는 한국어
- 모든 함수에 타입 힌트, Google 스타일 docstring(Args/Returns/Raises)
- Conventional Commits (`feat:`, `fix:`, `docs:` ...). 커밋 전 black/ruff 통과
- 요청받은 기능만 최대한 단순하고 짧게. 불필요한 추상화·클래스·설정 레이어 금지
- 에러 핸들링·재시도·로깅은 꼭 필요한 것만. 1회성 코드는 공통 모듈로 빼지 않음 (중복 > 과도한 추상화)
- CLAUDE.md는 항상 150줄 이내로 유지

## 보안 (공개 레포)

- API 키·계정·계좌번호는 `.env`에만. 절대 커밋 금지 (`.env.example`만 커밋)
- 커밋 전 스테이징 파일에 시크릿이 없는지 확인
