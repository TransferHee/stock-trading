import pandas as pd

from trader import risk


def test_trend_exits_only_held_tickers_below_moving_average():
    closes = pd.DataFrame({"up": [10, 11, 12], "down": [12, 11, 10], "other": [12, 11, 10]})
    assert risk.trend_exits(closes, pd.Index(["up", "down"])) == ["down"]


def test_trend_exits_nothing_held():
    closes = pd.DataFrame({"a": [12, 11, 10]})
    assert risk.trend_exits(closes, pd.Index([])) == []
