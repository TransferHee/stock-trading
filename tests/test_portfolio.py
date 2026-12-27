import pandas as pd
import pytest

from trader import portfolio


def test_target_weights_top_n_equal_rest_cash():
    scores = pd.Series([3.0, 2.0, 1.0], index=["a", "b", "c"])
    assert portfolio.target_weights(scores, n=2).to_dict() == {"a": 0.5, "b": 0.5}
    assert portfolio.target_weights(scores, n=10).sum() == pytest.approx(0.3)


def test_buy_from_cash_rounds_down():
    w = pd.Series({"a": 0.5, "b": 0.5})
    prices = pd.Series({"a": 300.0, "b": 70.0})
    d = portfolio.rebalance(w, pd.Series(dtype=float), prices, cash=1000)
    assert d.to_dict() == {"a": 1, "b": 7}


def test_exit_sells_all_and_sells_come_first():
    w = pd.Series({"b": 0.5})
    holdings = pd.Series({"a": 5})
    prices = pd.Series({"a": 100.0, "b": 100.0})
    d = portfolio.rebalance(w, holdings, prices, cash=500)
    assert list(d.items()) == [("a", -5), ("b", 4)]  # 0.5 * 1000 * 0.99 / 100


def test_small_resize_of_kept_position_is_skipped():
    w = pd.Series({"a": 0.5})
    prices = pd.Series({"a": 10.0})
    # equity 10_000 -> target 495 shares (1% cash buffer)
    # holding 490 -> change worth 50 < 2% of equity
    assert portfolio.rebalance(w, pd.Series({"a": 490}), prices, cash=5100).empty
    # holding 400 -> change worth 950 >= 2% of equity
    assert portfolio.rebalance(w, pd.Series({"a": 400}), prices, cash=6000).to_dict() == {"a": 95}
