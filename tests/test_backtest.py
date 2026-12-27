import pandas as pd
import pytest

from trader import backtest

DAYS = pd.bdate_range("2024-01-01", periods=4)


@pytest.fixture(autouse=True)
def no_costs(monkeypatch):
    for name in ["FEE", "SELL_TAX", "SLIPPAGE"]:
        monkeypatch.setattr(backtest, name, 0.0)


def prices(a: list[float], b: list[float]) -> pd.DataFrame:
    return pd.DataFrame({"a": a, "b": b}, index=DAYS)


def always(ticker: str):
    return lambda closes: pd.Series({ticker: 1.0})


def test_buys_at_open_and_marks_at_close():
    opens = prices([10, 10, 10, 10], [10, 10, 10, 10])
    closes = prices([10, 10, 20, 20], [10, 10, 10, 10])
    r = backtest.run(always("a"), opens, closes, cash=1000, n=1)
    # day 1: buy floor(1000 * 0.99 / 10) = 99 shares at open 10
    assert r["positions"].tolist() == [1, 1, 1]
    assert r["equity"].tolist() == [1000, 1000 + 99 * 10, 1000 + 99 * 10]


def test_signal_sees_only_past_rows():
    seen = []

    def spy(closes: pd.DataFrame) -> pd.Series:
        seen.append(closes.index[-1])
        return pd.Series(dtype=float)

    opens = closes = prices([1, 1, 1, 1], [1, 1, 1, 1])
    backtest.run(spy, opens, closes)
    assert seen == list(DAYS[:-1])


def test_halted_ticker_not_traded_until_it_opens():
    opens = prices([0, 0, 10, 10], [10, 10, 10, 10])
    closes = prices([10, 10, 10, 10], [10, 10, 10, 10])
    r = backtest.run(always("a"), opens, closes, cash=1000, n=1)
    assert r["positions"].tolist() == [0, 1, 1]


def test_costs_reduce_equity(monkeypatch):
    monkeypatch.setattr(backtest, "FEE", 0.01)
    opens = closes = prices([10, 10, 10, 10], [10, 10, 10, 10])
    r = backtest.run(always("a"), opens, closes, cash=1000, n=1)
    assert r["equity"].iloc[0] == pytest.approx(1000 - 99 * 10 * 0.01)


def test_report():
    eq = pd.Series([100.0, 120.0, 90.0, 135.0], index=pd.date_range("2024-01-01", periods=4))
    rep = backtest.report(eq)
    assert rep["total_return"] == pytest.approx(0.35)
    assert rep["mdd"] == pytest.approx(-0.25)
