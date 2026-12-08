from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    """Runtime configuration. Secrets come from the environment, never from the frontend."""

    environment: str = "development"
    app_name: str = "AI-Powered Placement Readiness Analyzer"
    api_v1_prefix: str = "/api/v1"
    database_url: str
    backend_cors_origins: str = "http://localhost:3000"
    jwt_secret: str
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 60
    gemini_api_key: str = ""
    gemini_fast_model: str = "gemini-3.5-flash-lite"
    gemini_text_model: str = "gemini-3.5-flash"
    gemini_live_model: str = "gemini-3.8-live"
    max_upload_mb: int = 8

    model_config = SettingsConfigDict(
        env_file=(ROOT_DIR / ".env", ROOT_DIR / "backend" / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def cors_origins(self) -> list[str]:
        return [origin.strip() for origin in self.backend_cors_origins.split(",") if origin.strip()]


settings = Settings()
