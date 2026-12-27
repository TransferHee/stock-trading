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
    r, _ = backtest.run(always("a"), opens, closes, cash=1000, n=1, freq="D")
    # day 1: buy floor(1000 * 0.99 / 10) = 99 shares at open 10
    assert r["positions"].tolist() == [1, 1, 1]
    assert r["equity"].tolist() == [1000, 1000 + 99 * 10, 1000 + 99 * 10]


def test_signal_sees_only_past_rows():
    seen = []

    def spy(closes: pd.DataFrame) -> pd.Series:
        seen.append(closes.index[-1])
        return pd.Series(dtype=float)

    opens = closes = prices([1, 1, 1, 1], [1, 1, 1, 1])
    backtest.run(spy, opens, closes, freq="D")
    assert seen == list(DAYS[:-1])


def test_halted_ticker_not_traded_until_it_opens():
    opens = prices([0, 0, 10, 10], [10, 10, 10, 10])
    closes = prices([10, 10, 10, 10], [10, 10, 10, 10])
    r, _ = backtest.run(always("a"), opens, closes, cash=1000, n=1, freq="D")
    assert r["positions"].tolist() == [0, 1, 1]


def test_costs_reduce_equity(monkeypatch):
    monkeypatch.setattr(backtest, "FEE", 0.01)
    opens = closes = prices([10, 10, 10, 10], [10, 10, 10, 10])
    r, _ = backtest.run(always("a"), opens, closes, cash=1000, n=1)
    assert r["equity"].iloc[0] == pytest.approx(1000 - 99 * 10 * 0.01)


def test_monthly_trades_only_on_first_trading_day_of_month():
    days = pd.bdate_range("2024-01-29", periods=6)  # Jan 29 .. Feb 5
    flat = pd.DataFrame({"a": 10.0, "b": 10.0}, index=days)

    def flips_after_first_day(closes: pd.DataFrame) -> pd.Series:
        return pd.Series({"a" if len(closes) == 1 else "b": 1.0})

    r, _ = backtest.run(flips_after_first_day, flat, flat, cash=1000, n=1)
    # signal says b from Jan 31, but the switch waits for Feb 1
    assert (r["turnover"] > 0).tolist() == [True, False, True, False, False]


def test_trend_break_sells_mid_month_without_waiting():
    days = pd.bdate_range("2024-01-01", periods=5)
    opens = pd.DataFrame({"a": 10.0}, index=days)
    closes = pd.DataFrame({"a": [10.0, 10.0, 4.0, 4.0, 4.0]}, index=days)
    r, _ = backtest.run(always("a"), opens, closes, cash=1000, n=1)
    # bought Jan 2; Jan 3 close falls below its average -> sold at Jan 4 open
    assert r["positions"].tolist() == [1, 1, 0, 0]


def test_decisions_logged_for_rebalance_and_trend_exit():
    days = pd.bdate_range("2024-01-01", periods=5)
    opens = pd.DataFrame({"a": 10.0, "b": 10.0}, index=days)
    closes = pd.DataFrame({"a": [10.0, 10.0, 4.0, 4.0, 4.0], "b": 10.0}, index=days)
    _, d = backtest.run(always("a"), opens, closes, cash=1000, n=1)
    rows = d[["date", "ticker", "action", "reason"]].values.tolist()
    assert rows == [
        [days[1], "a", "buy", "selected"],
        [days[1], "b", "skip", "filtered"],
        [days[3], "a", "sell", "trend_exit"],
    ]


def test_report():
    eq = pd.Series([100.0, 120.0, 90.0, 135.0], index=pd.date_range("2024-01-01", periods=4))
    rep = backtest.report(eq)
    assert rep["total_return"] == pytest.approx(0.35)
    assert rep["mdd"] == pytest.approx(-0.25)
