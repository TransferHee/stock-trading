from datetime import date

import pandas as pd
import pytest

from trader.data import universe

TRADING_DAYS = ["2024-01-02", "2024-01-03", "2024-02-01", "2024-02-02", "2024-03-04"]


@pytest.fixture
def krx(monkeypatch):
    """Fake KRX with fixed trading days; records constituent snapshot calls."""
    calls = []

    def fetch(ticker: str, start: date, end: date) -> pd.DataFrame:
        idx = pd.DatetimeIndex(TRADING_DAYS)
        return pd.DataFrame(index=idx[(idx >= pd.Timestamp(start)) & (idx <= pd.Timestamp(end))])

    def members(code: str, day: str) -> list[str]:
        calls.append(day)
        return ["000001", "000002"] if day < "20240300" else ["000001", "000003"]

    monkeypatch.setattr(universe, "fetch_ohlcv", fetch)
    monkeypatch.setattr(universe.stock, "get_index_portfolio_deposit_file", members)
    return calls


def test_snapshots_first_trading_day_and_incremental(krx, tmp_path):
    path = tmp_path / "u.parquet"
    universe.update_universe(path, end=date(2024, 2, 15), start=date(2024, 1, 1))
    assert krx == ["20240102", "20240201"]

    krx.clear()
    df = universe.update_universe(path, end=date(2024, 3, 15), start=date(2024, 1, 1))
    assert krx == ["20240304"]
    assert df["date"].nunique() == 3


def test_blocked_midway_saves_progress_then_raises(krx, monkeypatch, tmp_path):
    path = tmp_path / "u.parquet"
    monkeypatch.setattr(
        universe.stock,
        "get_index_portfolio_deposit_file",
        lambda c, d: ["000001"] if d == "20240102" else [],
    )
    with pytest.raises(RuntimeError):
        universe.update_universe(path, end=date(2024, 3, 15), start=date(2024, 1, 1))
    assert pd.read_parquet(path)["date"].nunique() == 1


def test_members_on_uses_latest_snapshot_not_after_date():
    hist = pd.DataFrame(
        {
            "date": pd.to_datetime(["2024-01-02", "2024-01-02", "2024-03-04", "2024-03-04"]),
            "ticker": ["000001", "000002", "000001", "000003"],
        }
    )
    assert universe.members_on(hist, date(2024, 1, 1)) == []
    assert universe.members_on(hist, date(2024, 3, 3)) == ["000001", "000002"]
    assert universe.members_on(hist, date(2024, 3, 4)) == ["000001", "000003"]
