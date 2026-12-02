import secrets
from functools import cache
from pathlib import Path
from typing import Annotated

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=PROJECT_ROOT / ".env", extra="ignore")

    api_key: Annotated[SecretStr, Field(min_length=16)] | None = None
    api_url: str = "http://localhost:8000/api/scan"
    admin_username: str = ""
    admin_password: SecretStr = SecretStr("")
    secret_key: SecretStr = SecretStr("")
    database_path: Path = PROJECT_ROOT / "statiegeld.db"

    @field_validator("secret_key", mode="after")
    @classmethod
    def _random_secret_key_fallback(cls, value: SecretStr) -> SecretStr:
        # A random key only logs admins out on restart, which is fine with a single worker.
        return value if value.get_secret_value() else SecretStr(secrets.token_hex(32))

    def require_api_key(self) -> str:
        if self.api_key is None:
            raise RuntimeError("API_KEY is not set; configure it in the environment or .env")
        return self.api_key.get_secret_value()

    @property
    def admin_auth_enabled(self) -> bool:
        return bool(self.admin_username and self.admin_password.get_secret_value())


@cache
def get_settings() -> Settings:
    return Settings()
