import pandas as pd

from trader import decisions

DAY = pd.Timestamp("2024-01-02")


def classify(**kw) -> dict[str, tuple[str, str]]:
    d = pd.DataFrame(decisions.rebalance_decisions(DAY, **kw), columns=decisions.COLUMNS)
    return {t: (a, r) for t, a, r in d[["ticker", "action", "reason"]].values}


def test_rebalance_reasons():
    got = classify(
        scores=pd.Series({"buy": 5.0, "keep": 4.0, "grow": 3.0, "pricey": 2.0, "low": 1.0}),
        weights=pd.Series(0.25, index=["buy", "keep", "grow", "pricey"]),
        holdings=pd.Series({"keep": 10, "grow": 5, "out": 7, "halted": 3}),
        orders=pd.Series({"buy": 4, "grow": 2, "out": -7}),
        prices=pd.Series(
            {
                "buy": 10.0,
                "keep": 10.0,
                "grow": 10.0,
                "pricey": 1e9,
                "low": 10.0,
                "out": 10.0,
                "halted": 0.0,
                "flat": 10.0,
                "stopped": 0.0,
                "unlisted": None,
            }
        ),
    )
    assert got == {
        "buy": ("buy", "selected"),
        "keep": ("hold", "selected"),
        "grow": ("resize", "rebalance"),
        "pricey": ("skip", "unaffordable"),
        "low": ("skip", "not_top_n"),
        "out": ("sell", "dropped"),
        "halted": ("hold", "untradeable"),
        "flat": ("skip", "filtered"),
        "stopped": ("skip", "untradeable"),
    }


def test_exit_decisions():
    rows = decisions.exit_decisions(DAY, pd.Series({"a": -3}), pd.Series({"a": 9.0}), "trend_exit")
    assert rows == [(DAY, "a", "sell", "trend_exit", None, None, -3, 9.0)]
