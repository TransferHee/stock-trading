# CLAUDE.md

키움 REST API 기반 **규칙 + LLM 하이브리드** 국내주식 자동매매 에이전트. 하루 1회 리밸런싱(스윙/중장기).

## 파이프라인

```
데이터 수집 → 규칙 시그널(후보+점수) → LLM 검토(뉴스·공시) → 리스크 한도 → 리밸런싱 주문
```

- 규칙이 1차 후보 결정 (결정적, 백테스트 가능)
- LLM은 후보 필터링/가감점만, 근거를 로그로 남김
- `risk/`는 LLM이 우회할 수 없는 최종 관문
- 단계: 백테스트 → 모의투자 → 실거래 (GitHub 마일스톤 M0~M4, 이슈 단위로 작업)

## 구조

- `src/trader/config.py` — 설정 (`.env`), 거래 모드 `backtest | paper | live`
- `src/trader/{broker,data,strategy,llm,portfolio,risk,backtest}/`
- `tests/` — pytest
- `config/strategy.yaml` — 전략 파라미터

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

- API 키·계좌번호는 `.env`에만. 절대 커밋 금지 (`.env.example`만 커밋)
- 커밋 전 스테이징 파일에 시크릿이 없는지 확인
- 실거래는 `TRADING_MODE=live` + `LIVE_TRADING_CONFIRM=true` 둘 다 필요
