"""Rule-based signal: trend-filtered, volatility-adjusted 12-1 momentum.

Scores use only the rows they are given; the backtest passes
`closes.loc[:day]`, so no future data can leak in.
"""

import pandas as pd

LOOKBACK = 252  # ~12 months of trading days
SKIP = 21  # skip the latest ~1 month (short-term reversal)
TREND = 200  # moving-average window for the trend filter
VOL_WINDOW = 60  # daily-return window for volatility


def score(closes: pd.DataFrame) -> pd.Series:
    """Score tickers as of the last row of `closes`.

    score = (12-1 month return) / (60-day daily-return volatility), kept only
    for tickers trading above their 200-day moving average.

    Args:
        closes: Adjusted close prices, indexed by date, one column per ticker.

    Returns:
        Scores of eligible tickers, highest first. Tickers with too little
        history, no price on the last row, or below the trend line are omitted.
    """
    if len(closes) <= LOOKBACK:
        return pd.Series(dtype=float)

    last = closes.iloc[-1]
    momentum = closes.iloc[-1 - SKIP] / closes.iloc[-1 - LOOKBACK] - 1
    vol = closes.pct_change(fill_method=None).iloc[-VOL_WINDOW:].std()
    uptrend = last > closes.iloc[-TREND:].mean()

    s = (momentum / vol)[uptrend & momentum.notna() & (vol > 0)]
    return s.sort_values(ascending=False)
