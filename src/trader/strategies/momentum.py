"""Trend-filtered, volatility-adjusted 12-1 momentum."""

import pandas as pd


def score(
    closes: pd.DataFrame,
    lookback: int = 252,
    skip: int = 21,
    trend: int = 200,
    vol_window: int = 60,
) -> pd.Series:
    """Score tickers as of the last row of `closes`.

    score = (return from `lookback` to `skip` days ago) / (daily-return
    volatility over `vol_window`), kept only for tickers above their
    `trend`-day moving average.

    Args:
        closes: Adjusted close prices, indexed by date, one column per ticker.
        lookback: Momentum start, in trading days ago (~12 months).
        skip: Momentum end, in trading days ago; skips short-term reversal (~1 month).
        trend: Moving-average window for the trend filter.
        vol_window: Daily-return window for volatility.

    Returns:
        Scores of eligible tickers, highest first. Tickers with too little
        history, no price on the last row, or below the trend line are omitted.
    """
    if len(closes) <= lookback:
        return pd.Series(dtype=float)

    last = closes.iloc[-1]
    momentum = closes.iloc[-1 - skip] / closes.iloc[-1 - lookback] - 1
    vol = closes.pct_change(fill_method=None).iloc[-vol_window:].std()
    uptrend = last > closes.iloc[-trend:].mean()

    s = (momentum / vol)[uptrend & momentum.notna() & (vol > 0)]
    return s.sort_values(ascending=False)
