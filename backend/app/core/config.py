from functools import lru_cache
from pathlib import Path
from typing import List
from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


BASE_DIR = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(BASE_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_NAME: str = "Smart Farmer Market Linkage & Price Prediction System"
    APP_ENV: str = "development"
    DEBUG: bool = True
    TIMEZONE: str = "Asia/Kolkata"
    CURRENCY: str = "INR"
    PRICE_UNIT: str = "INR/quintal"
    API_V1_PREFIX: str = "/api/v1"

    DATABASE_URL: str = "postgresql+psycopg://postgres:postgres@localhost:5432/smartfarmer_db"

    SECRET_KEY: str = "dev-secret-key-please-change-in-production-min-32-chars"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173"

    DATA_GOV_API_KEY: str = ""
    DATA_GOV_RESOURCE_ID: str = "9ef84268-d588-465a-a308-a864a43d0070"
    CEDA_API_KEY: str = ""
    ULIP_API_TOKEN: str = ""
    ULIP_CWC_API_URL: str = "https://www.goulip.in/ulip/v1.0.0/CWC/01"
    MARKET_SYNC_INTERVAL_HOURS: int = 12
    MARKET_SYNC_DEFAULT_STATE: str = "Karnataka"

    WEATHER_PROVIDER: str = "open_meteo"
    OPENWEATHERMAP_API_KEY: str = ""

    SMTP_ENABLED: bool = False
    SMTP_HOST: str = ""
    SMTP_PORT: int = 587
    SMTP_USER: str = ""
    SMTP_PASSWORD: str = ""
    SMTP_FROM_EMAIL: str = "noreply@smartfarmer.local"

    UPLOAD_DIR: str = "uploads"
    MAX_UPLOAD_SIZE_MB: int = 10

    @property
    def cors_origins_list(self) -> List[str]:
        return [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]

    @property
    def upload_path(self) -> Path:
        backend_dir = Path(__file__).resolve().parents[2]
        p = backend_dir / self.UPLOAD_DIR
        p.mkdir(parents=True, exist_ok=True)
        return p

    @model_validator(mode="after")
    def _validate_production_secrets(self) -> "Settings":
        if self.APP_ENV.lower() == "production":
            key = self.SECRET_KEY.strip()
            if len(key) < 32 or key.startswith("dev-secret-key") or key.startswith("change-this"):
                raise ValueError("In production (APP_ENV=production), SECRET_KEY must be replaced with a random >=32-char secret.")
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()
