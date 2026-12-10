from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # Dev: SQLite. Prod: postgresql+asyncpg://user:pass@db:5432/xarajat
    database_url: str = "sqlite+aiosqlite:///./dev.db"
    jwt_secret: str = "change-me-in-production"
    bot_token: str = ""
    access_ttl_min: int = 60
    refresh_ttl_days: int = 90
    link_code_ttl_min: int = 10
    base_currency: str = "UZS"
    # Bulutda (Render) bot webhook rejimida ishlaydi: PUBLIC_URL = https://<nom>.onrender.com
    public_url: str = ""
    webhook_secret: str = ""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()
