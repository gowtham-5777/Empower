from functools import lru_cache
from urllib.parse import urlsplit
from pathlib import Path
from typing import Literal

from pydantic import Field, SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=ROOT / ".env", env_ignore_empty=True, extra="ignore"
    )
    environment: Literal["development", "test", "production"] = "development"
    database_url: str = "sqlite:///./empower.db"
    direct_database_url: str | None = None
    cron_secret: str | None = None
    cron_secret_key: str | None = None  # Legacy scheduler configuration
    jwt_secret_key: SecretStr
    jwt_algorithm: Literal["HS256"] = "HS256"
    access_token_expire_minutes: int = Field(default=120, ge=1, le=1440)
    frontend_url: str = "http://localhost:5173"
    razorpay_key_id: str = ""
    razorpay_key_secret: SecretStr = SecretStr("")
    upload_dir: Path = ROOT / "uploads"
    storage_backend: Literal["db", "local", "cloudinary"] = "db"
    cloudinary_cloud_name: str = ""
    cloudinary_api_key: str = ""
    cloudinary_api_secret: SecretStr = SecretStr("")
    kyc_provider: Literal["sandbox", "cashfree", "setu"] = "sandbox"
    allow_portfolio_demo_seed: bool = False
    demo_password: SecretStr = SecretStr("EmpowerDemo!2026")

    @model_validator(mode="after")
    def validate_settings(self):
        secret = self.jwt_secret_key.get_secret_value()
        if len(secret) < 32 or secret.startswith("replace_with"):
            raise ValueError(
                "JWT_SECRET_KEY must contain at least 32 random characters"
            )
        origin = urlsplit(self.frontend_url)
        if (
            origin.scheme not in {"http", "https"}
            or not origin.hostname
            or "*" in self.frontend_url
            or origin.username is not None
            or origin.path not in ("", "/")
            or origin.query
            or origin.fragment
        ):
            raise ValueError("FRONTEND_URL must be an explicit origin")
        if (
            self.razorpay_key_id and not self.razorpay_key_id.startswith("rzp_test_")
        ) or self.razorpay_key_secret.get_secret_value().strip().startswith(
            "rzp_live_"
        ):
            raise ValueError("Only Razorpay test keys are supported")
        if self.environment == "production":
            if not self.database_url.startswith("postgresql"):
                raise ValueError("Production requires PostgreSQL")
            if not self.frontend_url.startswith("https://"):
                raise ValueError("Production FRONTEND_URL must use HTTPS")
        self.frontend_url = self.frontend_url.rstrip("/")
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()
