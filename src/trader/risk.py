"""Risk rules checked every day, independent of the strategy and rebalancing.

Entries happen only on rebalancing days, but a held position that breaks
its trend is sold the next open instead of waiting up to a month. In the
backtest this cut max drawdown by about 4%p for about 1%p of CAGR.
"""

import pandas as pd

TREND = 200  # same window as the momentum entry filter


def trend_exits(closes: pd.DataFrame, tickers: pd.Index, window: int = TREND) -> list[str]:
    """Tickers whose last close is below their moving average.

    Args:
        closes: Close prices up to the latest known day, one column per ticker.
        tickers: Held tickers to check.
        window: Moving-average window in trading days.

    Returns:
        Tickers to sell.
    """
    last = closes.iloc[-1].loc[tickers]
    ma = closes.iloc[-window:].mean().loc[tickers]
    return list(last.index[last < ma])
