"""환경 설정. 값은 .env 또는 환경변수에서 읽는다."""

from enum import StrEnum

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class TradingMode(StrEnum):
    BACKTEST = "backtest"
    PAPER = "paper"
    LIVE = "live"


KIWOOM_BASE_URLS = {
    TradingMode.PAPER: "https://mockapi.kiwoom.com",
    TradingMode.LIVE: "https://api.kiwoom.com",
}


class Settings(BaseSettings):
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
        if self.trading_mode is TradingMode.LIVE and not self.live_trading_confirm:
            raise ValueError(
                "TRADING_MODE=live 는 LIVE_TRADING_CONFIRM=true 를 함께 설정해야 합니다."
            )
        return self

    @property
    def kiwoom_base_url(self) -> str | None:
        """백테스트 모드에서는 브로커에 접속하지 않으므로 None."""
        return KIWOOM_BASE_URLS.get(self.trading_mode)
