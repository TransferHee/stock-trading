"""Backtest: signal on yesterday's closes, trade at today's open.

Mirrors the live plan: signal on the previous close, order at the open on
the first trading day of each rebalancing period. On other days, held
positions that break their trend are sold (`risk.trend_exits`). A ticker
with no positive open that day (halted or not listed) is not traded; held
positions in it are carried as they are.

Usage:
    uv run python -m trader.backtest 005930 000660 ...   # tickers already collected
"""

import sys
from collections.abc import Callable
from pathlib import Path

import numpy as np
import pandas as pd

from trader.data.ohlcv import load_panel
from trader.decisions import COLUMNS, exit_decisions, rebalance_decisions
from trader.portfolio import N_POSITIONS, REBALANCE_FREQ, rebalance, target_weights
from trader.risk import trend_exits
from trader.strategies import momentum

FEE = 0.00015  # brokerage commission, each side
SELL_TAX = 0.002  # securities transaction tax on sells (check the current rate)
SLIPPAGE = 0.001  # price impact, each side
BENCHMARK = "069500"  # KODEX 200 ETF
DECISIONS_PATH = Path("data/decisions/backtest.parquet")


def run(
    score_fn: Callable[[pd.DataFrame], pd.Series],
    opens: pd.DataFrame,
    closes: pd.DataFrame,
    cash: float = 10_000_000,
    n: int = N_POSITIONS,
    start: str | None = None,
    freq: str = REBALANCE_FREQ,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Simulate periodic rebalancing, marking the portfolio every day.

    Args:
        score_fn: Strategy `score` function (see `trader.strategies`).
        opens: Open prices, indexed by date, one column per ticker.
        closes: Close prices, same shape as `opens`.
        cash: Starting cash.
        n: Number of positions.
        start: First trading date (YYYY-MM-DD); earlier rows are history only.
        freq: Rebalancing period as a pandas period alias ("D", "W", "M").

    Returns:
        Daily rows with equity, cash, positions and turnover (traded value / equity),
        and the decision log (see `trader.decisions`).
    """
    holdings = pd.Series(dtype=float)
    marks = closes.ffill()
    rows, log = {}, []
    last_period = None
    for i in range(1, len(closes)):
        day = closes.index[i]
        if start and day < pd.Timestamp(start):
            continue

        px = opens.iloc[i]
        ok = px > 0
        held = holdings[ok.reindex(holdings.index, fill_value=False)]
        if day.to_period(freq) != last_period:
            last_period = day.to_period(freq)
            scores = score_fn(closes.iloc[:i])
            weights = target_weights(scores, n)
            weights = weights[ok.reindex(weights.index, fill_value=False)]
            orders = rebalance(weights, held, px, cash)
            log += rebalance_decisions(day, scores, weights, holdings, orders, px)
        else:
            orders = -held[trend_exits(closes.iloc[:i], held.index)]
            log += exit_decisions(day, orders, px, "trend_exit")

        value = orders * px.loc[orders.index] * (1 + SLIPPAGE * np.sign(orders))
        cash -= value.sum() + value.abs().sum() * FEE - value[value < 0].sum() * SELL_TAX
        holdings = holdings.add(orders, fill_value=0)
        holdings = holdings[holdings != 0]
        traded = value.abs().sum()

        equity = cash + (holdings * marks.iloc[i].loc[holdings.index]).sum()
        rows[day] = (equity, cash, len(holdings), traded / equity)
    daily = pd.DataFrame.from_dict(
        rows, orient="index", columns=["equity", "cash", "positions", "turnover"]
    )
    return daily, pd.DataFrame(log, columns=COLUMNS)


def report(equity: pd.Series) -> dict[str, float]:
    """Performance summary of a value series.

    Args:
        equity: Portfolio (or benchmark) value indexed by date.

    Returns:
        total_return, cagr, mdd (max drawdown, negative) and sharpe (annualized, rf=0).
    """
    growth = equity.iloc[-1] / equity.iloc[0]
    years = (equity.index[-1] - equity.index[0]).days / 365.25
    r = equity.pct_change().dropna()
    return {
        "total_return": growth - 1,
        "cagr": growth ** (1 / years) - 1,
        "mdd": (equity / equity.cummax() - 1).min(),
        "sharpe": r.mean() / r.std() * np.sqrt(252),
    }


if __name__ == "__main__":
    tickers = sys.argv[1:]
    closes = load_panel(tickers)
    start = str((closes.index[0] + pd.DateOffset(years=1)).date())
    result, decisions = run(momentum.score, load_panel(tickers, "open"), closes, start=start)
    DECISIONS_PATH.parent.mkdir(parents=True, exist_ok=True)
    decisions.to_parquet(DECISIONS_PATH)
    bench = load_panel([BENCHMARK])[BENCHMARK].loc[result.index[0] :]

    for name, values in [("strategy", result["equity"]), (BENCHMARK, bench)]:
        print(name, {k: round(float(v), 3) for k, v in report(values).items()})
    print("avg positions", round(result["positions"].mean(), 1))
    print("annual turnover", round(result["turnover"].sum() / (len(result) / 252), 2))
    print(f"decisions -> {DECISIONS_PATH}")
    print(decisions.groupby(["action", "reason"]).size().to_string())
