import numpy as np
import pandas as pd

from trader import strategy

DAYS = 300


def series(daily_return: float, noise: float = 0.0) -> np.ndarray:
    """Prices with constant drift plus deterministic alternating +/- noise."""
    r = daily_return + noise * np.resize([1.0, -1.0], DAYS)
    return 100 * np.cumprod(1 + r)


def frame(**cols: np.ndarray) -> pd.DataFrame:
    return pd.DataFrame(cols, index=pd.bdate_range("2024-01-01", periods=DAYS))


def test_uptrend_scores_downtrend_excluded():
    s = strategy.score(frame(up=series(0.002, 0.01), down=series(-0.002, 0.01)))
    assert list(s.index) == ["up"]


def test_lower_volatility_ranks_higher():
    s = strategy.score(frame(calm=series(0.002, 0.005), wild=series(0.002, 0.03)))
    assert list(s.index) == ["calm", "wild"]


def test_short_history_and_delisted_excluded():
    young = series(0.002, 0.01)
    young[:100] = np.nan
    gone = series(0.002, 0.01)
    gone[-1] = np.nan
    s = strategy.score(frame(ok=series(0.002, 0.01), young=young, gone=gone))
    assert list(s.index) == ["ok"]


def test_not_enough_rows_returns_empty():
    assert strategy.score(frame(a=series(0.002)).iloc[:200]).empty
