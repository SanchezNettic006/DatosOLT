from __future__ import annotations
import os
from dataclasses import dataclass
from dotenv import load_dotenv

load_dotenv()

@dataclass(frozen=True)
class Settings:
    smartolt_base_url: str
    smartolt_api_key: str
    smartolt_api_key_header: str
    smartolt_timeout_seconds: int

    db_host: str
    db_port: int
    db_name: str
    db_user: str
    db_password: str

    @property
    def db_dsn(self) -> str:
        return (
            f"host={self.db_host} "
            f"port={self.db_port} "
            f"dbname={self.db_name} "
            f"user={self.db_user} "
            f"password={self.db_password}"
        )


def _env(name: str, default: str | None = None) -> str:
    value = os.getenv(name, default)
    if value is None or value == "":
        raise ValueError(f"Falta variable de entorno: {name}")
    return value


def get_settings() -> Settings:
    return Settings(
        smartolt_base_url=_env("SMARTOLT_BASE_URL").rstrip("/"),
        smartolt_api_key=_env("SMARTOLT_API_KEY"),
        smartolt_api_key_header=_env("SMARTOLT_API_KEY_HEADER", "X-Token"),
        smartolt_timeout_seconds=int(_env("SMARTOLT_TIMEOUT_SECONDS", "30")),
        db_host=_env("DB_HOST"),
        db_port=int(_env("DB_PORT", "5432")),
        db_name=_env("DB_NAME"),
        db_user=_env("DB_USER"),
        db_password=_env("DB_PASSWORD"),
    )
