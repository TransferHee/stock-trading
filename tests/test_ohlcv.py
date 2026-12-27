from datetime import date

import pandas as pd
import pytest

from trader.data import ohlcv


def krx_frame(closes: dict[str, int]) -> pd.DataFrame:
    """Build a frame shaped like pykrx get_market_ohlcv output."""
    idx = pd.DatetimeIndex(list(closes), name="날짜")
    c = list(closes.values())
    return pd.DataFrame(
        {"시가": c, "고가": c, "저가": c, "종가": c, "거래량": 100, "등락률": 0.0}, index=idx
    )


@pytest.fixture
def market(monkeypatch):
    """Fake KRX: serves `market.prices` filtered by date range, records calls."""

    class Market:
        prices: dict[str, int] = {}
        calls: list[tuple[str, str]] = []

    def fake(start: str, end: str, ticker: str) -> pd.DataFrame:
        Market.calls.append((start, end))
        df = krx_frame(Market.prices)
        return df.loc[pd.Timestamp(start) : pd.Timestamp(end)]

    monkeypatch.setattr(ohlcv.stock, "get_market_ohlcv", fake)
    return Market


def test_fetch_renames_columns(market):
    market.prices = {"2024-12-02": 100}
    df = ohlcv.fetch_ohlcv("005930", date(2024, 12, 1), date(2024, 12, 3))
    assert list(df.columns) == ["open", "high", "low", "close", "volume"]
    assert df.index.name == "date"


def test_initial_then_incremental(market, tmp_path):
    market.prices = {"2024-12-02": 100, "2024-12-03": 101}
    ohlcv.update_ohlcv("005930", tmp_path, end=date(2024, 12, 3))

    market.prices["2024-12-04"] = 102
    market.calls.clear()
    df = ohlcv.update_ohlcv("005930", tmp_path, end=date(2024, 12, 4))

    assert market.calls == [("20241203", "20241204")]
    assert df["close"].tolist() == [100, 101, 102]
    assert ohlcv.load_ohlcv("005930", tmp_path).equals(df)


def test_readjusted_prices_trigger_full_refetch(market, tmp_path):
    market.prices = {"2024-12-02": 100, "2024-12-03": 101}
    ohlcv.update_ohlcv("005930", tmp_path, end=date(2024, 12, 3))

    market.prices = {"2024-12-02": 50, "2024-12-03": 50, "2024-12-04": 51}  # 2:1 split
    df = ohlcv.update_ohlcv("005930", tmp_path, end=date(2024, 12, 4))

    assert df["close"].tolist() == [50, 50, 51]


def test_no_new_trading_days(market, tmp_path):
    market.prices = {"2024-12-06": 100}
    ohlcv.update_ohlcv("005930", tmp_path, end=date(2024, 12, 6))
    df = ohlcv.update_ohlcv("005930", tmp_path, end=date(2024, 12, 8))  # weekend
    assert df["close"].tolist() == [100]


def test_empty_response_keeps_stored_data(market, tmp_path):
    market.prices = {"2024-12-02": 100}
    ohlcv.update_ohlcv("005930", tmp_path, end=date(2024, 12, 2))
    market.prices = {}
    with pytest.raises(RuntimeError):
        ohlcv.update_ohlcv("005930", tmp_path, end=date(2024, 12, 3))
    assert ohlcv.load_ohlcv("005930", tmp_path)["close"].tolist() == [100]
