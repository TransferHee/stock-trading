"""Decision log: what was considered each day, what was done, and why.

One row per ticker per decision. Skipped tickers are logged too, because
the review (issue #24) needs the roads not taken to find missed gains.
The backtest and the live runner write the same format: functions return
row tuples in `COLUMNS` order; callers build one DataFrame at the end.

Actions and reasons:
    buy     selected      newly bought
    sell    dropped       sold on a rebalancing day (no longer selected)
    sell    trend_exit    sold between rebalances, closed below its trend line
    resize  rebalance     kept position resized toward its target
    hold    selected      kept, already at target
    hold    untradeable   kept because it could not trade that day
    skip    not_top_n     scored but ranked below the cutoff
    skip    filtered      not scored by the strategy (e.g. below trend line)
    skip    unaffordable  selected but one share costs more than its budget
    skip    untradeable   could not trade that day (e.g. halted)
"""

import pandas as pd

COLUMNS = ["date", "ticker", "action", "reason", "rank", "score", "shares", "price"]


def rebalance_decisions(
    day: pd.Timestamp,
    scores: pd.Series,
    weights: pd.Series,
    holdings: pd.Series,
    orders: pd.Series,
    prices: pd.Series,
) -> list[tuple]:
    """Classify every listed or held ticker on a rebalancing day.

    Args:
        day: Decision date.
        scores: Strategy scores, highest first.
        weights: Target weights actually used (tradeable selections only).
        holdings: Shares held before trading.
        orders: Share changes sent (negative = sell).
        prices: Execution prices; NaN = not listed, 0 = not tradeable.

    Returns:
        Decision rows in `COLUMNS` order; `shares` is the number of shares traded.
    """
    rank = pd.Series(range(1, len(scores) + 1), index=scores.index)
    rows = []
    for t in prices.dropna().index.union(holdings.index):
        held, delta = holdings.get(t, 0), orders.get(t, 0)
        if delta > 0 and held == 0:
            action, reason = "buy", "selected"
        elif delta < 0 and held + delta == 0:
            action, reason = "sell", "dropped"
        elif delta != 0:
            action, reason = "resize", "rebalance"
        elif held:
            action, reason = "hold", "selected" if t in weights.index else "untradeable"
        elif not prices.get(t, 0) > 0:
            action, reason = "skip", "untradeable"
        elif t in weights.index:
            action, reason = "skip", "unaffordable"
        elif t in rank.index:
            action, reason = "skip", "not_top_n"
        else:
            action, reason = "skip", "filtered"
        rows.append((day, t, action, reason, rank.get(t), scores.get(t), delta, prices.get(t)))
    return rows


def exit_decisions(
    day: pd.Timestamp, orders: pd.Series, prices: pd.Series, reason: str
) -> list[tuple]:
    """Log risk-rule sells made between rebalances.

    Args:
        day: Decision date.
        orders: Share changes sent (all negative).
        prices: Execution prices.
        reason: Rule that triggered the sells, e.g. "trend_exit".

    Returns:
        Decision rows in `COLUMNS` order.
    """
    return [(day, t, "sell", reason, None, None, n, prices[t]) for t, n in orders.items()]
