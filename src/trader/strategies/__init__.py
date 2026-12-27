"""Swappable rule-based strategies.

A strategy is a module with one function:

    score(closes: pd.DataFrame, **params) -> pd.Series

- closes: adjusted close prices, indexed by date, one column per ticker.
- returns: scores of eligible tickers as of the last row, highest first.
  Omit tickers that should not be held.
- Use only the rows given; the backtest passes `closes.loc[:day]`.
- Parameters are keyword arguments with defaults, so variants are
  `functools.partial(momentum.score, lookback=126)`.

To add a strategy, create a new file here with a `score` function.
"""
