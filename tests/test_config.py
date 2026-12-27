import pytest

from trader.config import Settings, TradingMode


def test_default_is_paper():
    s = Settings(_env_file=None)
    assert s.trading_mode is TradingMode.PAPER
    assert s.kiwoom_base_url == "https://mockapi.kiwoom.com"


def test_live_requires_confirm():
    with pytest.raises(ValueError):
        Settings(_env_file=None, trading_mode="live")


def test_live_with_confirm():
    s = Settings(_env_file=None, trading_mode="live", live_trading_confirm=True)
    assert s.kiwoom_base_url == "https://api.kiwoom.com"


def test_backtest_has_no_broker():
    s = Settings(_env_file=None, trading_mode="backtest")
    assert s.kiwoom_base_url is None
