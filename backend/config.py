from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    # Polymarket credentials (optional - uses demo mode if not set)
    polymarket_private_key: Optional[str] = None
    polymarket_api_key: Optional[str] = None
    polymarket_api_secret: Optional[str] = None
    polymarket_api_passphrase: Optional[str] = None

    # Trading settings
    live_trading: bool = False
    max_position_size: float = 50.0      # USDC per trade
    min_profit_threshold: float = 0.015  # 1.5% minimum profit after fees
    fee_rate: float = 0.01               # 1% estimated fee per leg

    # Bot scan intervals (seconds)
    yes_no_scan_interval: float = 5.0
    multi_outcome_scan_interval: float = 8.0
    cross_market_scan_interval: float = 10.0
    market_maker_scan_interval: float = 3.0

    # Server
    host: str = "0.0.0.0"
    port: int = 8000
    demo_mode: bool = True

    class Config:
        env_file = ".env"


settings = Settings()
