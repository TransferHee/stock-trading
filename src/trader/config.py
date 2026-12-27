"""Runtime settings loaded from .env or environment variables."""

from enum import StrEnum

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class TradingMode(StrEnum):
    """Where orders go: nowhere (backtest), Kiwoom mock server, or real account."""

    BACKTEST = "backtest"
    PAPER = "paper"
    LIVE = "live"


KIWOOM_BASE_URLS = {
    TradingMode.PAPER: "https://mockapi.kiwoom.com",
    TradingMode.LIVE: "https://api.kiwoom.com",
}


class Settings(BaseSettings):
    """Application settings."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    trading_mode: TradingMode = TradingMode.PAPER
    live_trading_confirm: bool = False

    kiwoom_app_key: str = ""
    kiwoom_secret_key: str = ""
    kiwoom_account_no: str = ""

    anthropic_api_key: str = ""
    dart_api_key: str = ""

    @model_validator(mode="after")
    def _guard_live(self) -> "Settings":
        """Refuse live mode unless explicitly confirmed.

        Returns:
            The validated settings.

        Raises:
            ValueError: If live mode is set without LIVE_TRADING_CONFIRM=true.
        """
        if self.trading_mode is TradingMode.LIVE and not self.live_trading_confirm:
            raise ValueError("TRADING_MODE=live requires LIVE_TRADING_CONFIRM=true.")
        return self

    @property
    def kiwoom_base_url(self) -> str | None:
        """Kiwoom API base URL for the current mode.

        Returns:
            The base URL, or None in backtest mode (no broker connection).
        """
        return KIWOOM_BASE_URLS.get(self.trading_mode)
