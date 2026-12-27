"""Target weights and rebalancing orders.

Each of the top N candidates gets a fixed 1/N weight; fewer candidates
leave the rest in cash, which de-risks automatically in weak markets.
Rebalancing happens once a month: daily rebalancing churned ~28x a year
and costs ate about half the return (see issue #22).
"""

import numpy as np
import pandas as pd

N_POSITIONS = 10
REBALANCE_FREQ = "M"  # pandas period: rebalance on the first trading day of each month
BAND = 0.02  # skip resizing a kept position when the change is under 2% of equity
CASH_BUFFER = 0.01  # keep 1% of equity in cash for fees and slippage


def target_weights(scores: pd.Series, n: int = N_POSITIONS) -> pd.Series:
    """Equal 1/n weight for the top-n scored tickers.

    Args:
        scores: Ticker scores, highest first (output of a strategy's `score`).
        n: Number of positions.

    Returns:
        Weight per selected ticker; sums to less than 1 if fewer than n candidates.
    """
    return pd.Series(1 / n, index=scores.index[:n])


def rebalance(weights: pd.Series, holdings: pd.Series, prices: pd.Series, cash: float) -> pd.Series:
    """Share changes needed to move from current holdings to target weights.

    Targets are sized on equity minus `CASH_BUFFER`. Entries and exits always
    trade. A kept position is resized only when the change is worth at least
    `BAND` of total equity.

    Args:
        weights: Target weight per ticker.
        holdings: Current shares per ticker.
        prices: Latest price for every ticker in `weights` and `holdings`.
        cash: Available cash.

    Returns:
        Non-zero share changes (negative = sell), sells first.
    """
    equity = cash + (holdings * prices.loc[holdings.index]).sum()
    tickers = weights.index.union(holdings.index)
    budget = weights.reindex(tickers, fill_value=0) * equity * (1 - CASH_BUFFER)
    target = np.floor(budget / prices.loc[tickers])
    current = holdings.reindex(tickers, fill_value=0)
    delta = (target - current).astype(int)

    kept = (target > 0) & (current > 0)
    small = (delta * prices.loc[tickers]).abs() < BAND * equity
    delta[kept & small] = 0
    return delta[delta != 0].sort_values()
