from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Auction Scout API"
    database_url: str = "sqlite+aiosqlite:///./auction_scout.db"
    allowed_origins: str = "http://localhost:5173,http://localhost:5174,http://localhost:5175,http://localhost:5176,http://localhost:5177,http://localhost:5178,http://localhost:5179,http://127.0.0.1:5173,http://127.0.0.1:5174,http://127.0.0.1:5175,http://127.0.0.1:5176,http://127.0.0.1:5177,http://localhost:3000,https://auction-scout.vercel.app"

    jwt_secret_key: str = "your-secret-key-change-in-production"
    jwt_algorithm: str = "HS256"
    jwt_expiration_hours: int = 24

    default_currency: str = "CAD"
    usd_to_cad_rate: float = 1.36
    fx_rate_source: str = "static-config"
    default_tax_rate: float = 0.12
    default_shipping_estimate: float = 40.0
    target_margin_pct: float = 0.30
    valuation_expected_resale_costs: float = 35.0
    valuation_risk_allowance: float = 25.0

    enable_llm_query_builder: bool = True
    enable_auto_image_recheck: bool = True
    auto_image_recheck_confidence_threshold: float = 0.45
    enable_ocr_clues: bool = True
    ocr_timeout_seconds: float = 12.0
    ocr_cache_ttl_seconds: int = 900
    ocr_cache_max_entries: int = 512
    tesseract_cmd: str | None = None
    enable_ebay_sold_prices: bool = False
    serpapi_api_key: str | None = None
    bing_search_api_key: str | None = None
    crawlora_api_key: str | None = None
    ebay_browse_base_url: str = "https://api.ebay.com/buy/browse/v1/item_summary/search"
    ebay_access_token: str | None = None
    ebay_marketplace_id: str = "EBAY_CA"
    ebay_app_id: str | None = None
    ebay_cert_id: str | None = None
    ebay_deletion_verification_token: str | None = None
    search_result_cache_ttl_days: int = 7
    enable_search_result_cache: bool = True
    retry_max_attempts: int = 3
    retry_base_delay_seconds: float = 1.0

    model_config = SettingsConfigDict(env_file=(".env", Path(__file__).resolve().parent.parent / ".env"), extra="ignore")


settings = Settings()
