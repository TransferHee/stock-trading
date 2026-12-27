"""Daily OHLCV collection via pykrx with per-ticker Parquet storage.

Usage:
    uv run python -m trader.data.ohlcv 005930 000660
"""

import sys
import time
from datetime import date
from pathlib import Path

import pandas as pd
from pykrx import stock

COLUMNS = {"시가": "open", "고가": "high", "저가": "low", "종가": "close", "거래량": "volume"}
DEFAULT_START = date(2015, 1, 1)
DEFAULT_DATA_DIR = Path("data/ohlcv")


def fetch_ohlcv(ticker: str, start: date, end: date) -> pd.DataFrame:
    """Fetch split-adjusted daily OHLCV from KRX.

    Args:
        ticker: 6-digit KRX ticker, e.g. "005930".
        start: First date (inclusive).
        end: Last date (inclusive).

    Returns:
        DataFrame indexed by date with columns open, high, low, close, volume.
        Empty if there are no trading days in the range.
    """
    df = stock.get_market_ohlcv(start.strftime("%Y%m%d"), end.strftime("%Y%m%d"), ticker)
    df = df.rename(columns=COLUMNS)[list(COLUMNS.values())]
    df.index.name = "date"
    return df


def load_ohlcv(ticker: str, data_dir: Path = DEFAULT_DATA_DIR) -> pd.DataFrame:
    """Load stored OHLCV for a ticker.

    Args:
        ticker: 6-digit KRX ticker.
        data_dir: Directory holding `{ticker}.parquet` files.

    Returns:
        Stored OHLCV DataFrame.

    Raises:
        FileNotFoundError: If the ticker has not been collected yet.
    """
    return pd.read_parquet(data_dir / f"{ticker}.parquet")


def load_panel(
    tickers: list[str], field: str = "close", data_dir: Path = DEFAULT_DATA_DIR
) -> pd.DataFrame:
    """Load one stored OHLCV field for several tickers side by side.

    Args:
        tickers: 6-digit KRX tickers.
        field: Column to load: open, high, low, close or volume.
        data_dir: Directory holding `{ticker}.parquet` files.

    Returns:
        Values indexed by date, one column per ticker (NaN where a ticker
        was not listed).

    Raises:
        FileNotFoundError: If a ticker has not been collected yet.
    """
    return pd.DataFrame({t: load_ohlcv(t, data_dir)[field] for t in tickers})


def update_ohlcv(
    ticker: str,
    data_dir: Path = DEFAULT_DATA_DIR,
    end: date | None = None,
    start: date = DEFAULT_START,
) -> pd.DataFrame:
    """Incrementally update stored OHLCV for a ticker and save it.

    Re-fetches from the last stored date. If that day's close changed
    (prices were re-adjusted after a split/merge, or the stored bar was
    intraday), the full history is re-downloaded.

    Args:
        ticker: 6-digit KRX ticker.
        data_dir: Directory holding `{ticker}.parquet` files.
        end: Last date to fetch (inclusive). Defaults to today.
        start: First date for a full download.

    Returns:
        The full stored OHLCV after the update.

    Raises:
        RuntimeError: If the source returns nothing for a ticker that has
            stored data; the stored file is left untouched.
    """
    end = end or date.today()
    path = data_dir / f"{ticker}.parquet"
    old = pd.read_parquet(path) if path.exists() else pd.DataFrame()

    if old.empty:
        df = fetch_ohlcv(ticker, start, end)
    else:
        last = old.index[-1]
        new = fetch_ohlcv(ticker, last.date(), end)
        if last not in new.index or new.loc[last, "close"] != old.loc[last, "close"]:
            df = fetch_ohlcv(ticker, start, end)
        else:
            df = pd.concat([old.iloc[:-1], new])

    if df.empty and not old.empty:
        raise RuntimeError(f"Empty response for {ticker}; kept stored data.")
    path.parent.mkdir(parents=True, exist_ok=True)
    df.to_parquet(path)
    return df


if __name__ == "__main__":
    for t in sys.argv[1:]:
        rows = update_ohlcv(t)
        time.sleep(1)  # be gentle with the data source
        print(f"{t}: {len(rows)} rows, last {rows.index[-1].date() if len(rows) else '-'}")
