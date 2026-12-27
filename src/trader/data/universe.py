"""Point-in-time KOSPI200 constituents to avoid survivorship bias.

Constituents are snapshotted on the first trading day of each month.
KOSPI200 is reviewed semiannually (June and December), so a monthly
snapshot lags a review by at most one month.

KRX blocks anonymous requests after a few calls, so set KRX_ID and KRX_PW
(a data.krx.co.kr account) in .env; pykrx logs in with them automatically.

Usage:
    uv run python -m trader.data.universe
"""

from datetime import date
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv
from pykrx import stock

from trader.data.ohlcv import fetch_ohlcv

load_dotenv()

KOSPI200 = "1028"
CALENDAR_TICKER = "005930"  # Samsung Electronics: trades every KRX session
DEFAULT_START = date(2015, 1, 1)
DEFAULT_PATH = Path("data/universe/kospi200.parquet")


def update_universe(
    path: Path = DEFAULT_PATH, end: date | None = None, start: date = DEFAULT_START
) -> pd.DataFrame:
    """Add missing monthly constituent snapshots and save them.

    Args:
        path: Parquet file holding the snapshot history.
        end: Last date to consider. Defaults to today.
        start: First date for an empty history.

    Returns:
        Full history with columns date (snapshot trading day) and ticker.

    Raises:
        RuntimeError: If KRX returns no constituents (usually blocked without login).
            Snapshots fetched before the failure are saved first.
    """
    end = end or date.today()
    old = pd.read_parquet(path) if path.exists() else pd.DataFrame(columns=["date", "ticker"])
    done = set(pd.to_datetime(old["date"]).dt.to_period("M"))

    days = fetch_ohlcv(CALENDAR_TICKER, start, end).index
    firsts = days.to_series().groupby(days.to_period("M")).min()

    rows, failed = [], None
    for month, day in firsts.items():
        if month in done:
            continue
        tickers = stock.get_index_portfolio_deposit_file(KOSPI200, day.strftime("%Y%m%d"))
        if not tickers:
            failed = day.date()
            break
        rows += [(day, t) for t in tickers]

    new = pd.DataFrame(rows, columns=["date", "ticker"])
    frames = [d for d in (old, new) if not d.empty]
    df = pd.concat(frames) if frames else new
    df = df.sort_values(["date", "ticker"], ignore_index=True)
    df["date"] = pd.to_datetime(df["date"])
    path.parent.mkdir(parents=True, exist_ok=True)
    df.to_parquet(path)
    if failed:
        raise RuntimeError(f"No KOSPI200 constituents for {failed}; set KRX_ID/KRX_PW.")
    return df


def members_on(history: pd.DataFrame, on: date) -> list[str]:
    """Constituents in effect on a date, using the latest snapshot not after it.

    Args:
        history: Output of `update_universe`.
        on: Reference date.

    Returns:
        Tickers from the latest snapshot on or before `on`; empty if none.
    """
    past = history[history["date"] <= pd.Timestamp(on)]
    if past.empty:
        return []
    return past[past["date"] == past["date"].max()]["ticker"].tolist()


if __name__ == "__main__":
    hist = update_universe()
    n_snap, n_tick = hist["date"].nunique(), hist["ticker"].nunique()
    print(f"{n_snap} snapshots, {n_tick} unique tickers, last {hist['date'].max().date()}")
