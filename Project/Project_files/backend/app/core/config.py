"""Application configuration loaded from environment variables."""
from __future__ import annotations

import os
import secrets
from functools import lru_cache
from pathlib import Path
from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Environment-driven application settings."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    app_name: str = "Campus Network Management System"
    app_version: str = "1.0.0"
    environment: str = "development"
    debug: bool = False

    database_url: str = "sqlite:///./data/cnms.db"

    # If SECRET_KEY is not provided in env, generate an ephemeral key for dev/testing
    # rather than embedding a hardcoded production secret.
    secret_key: str = ""
    token_expire_minutes: int = 480

    default_admin_username: str = "admin"
    default_admin_password: str = "CampusAdmin@2027"
    default_admin_email: str = "admin@campus.edu"
    default_admin_full_name: str = "Campus Network Administrator"

    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173,http://localhost:8080"

    authorized_monitor_cidrs: str = (
        "127.0.0.0/8,"
        "192.168.10.0/24,"
        "192.168.20.0/24,"
        "192.168.30.0/24,"
        "192.168.40.0/24,"
        "192.168.50.0/24,"
        "192.168.99.0/24"
    )

    monitor_timeout_seconds: float = 1.5
    monitor_ping_count: int = 2
    monitor_interval_seconds: int = 300
    enable_background_monitor: bool = False

    latency_warning_ms: float = 50.0
    latency_critical_ms: float = 120.0
    packet_loss_warning_pct: float = 5.0
    packet_loss_critical_pct: float = 20.0

    seed_demo_data: bool = True

    def model_post_init(self, __context: object) -> None:
        if not self.secret_key:
            # Persist a local dev secret in data/.secret_key when running locally so restarts keep sessions valid.
            if self.environment.lower() == "production":
                raise ValueError("SECRET_KEY environment variable must be set in production.")
            key_path = Path("./data/.dev_secret_key")
            env_key = os.getenv("SECRET_KEY")
            if env_key:
                self.secret_key = env_key
            elif key_path.exists():
                self.secret_key = key_path.read_text(encoding="utf-8").strip()
            else:
                generated = secrets.token_urlsafe(48)
                try:
                    key_path.parent.mkdir(parents=True, exist_ok=True)
                    key_path.write_text(generated, encoding="utf-8")
                except OSError:
                    pass
                self.secret_key = generated

    @property
    def cors_origin_list(self) -> List[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def authorized_cidr_list(self) -> List[str]:
        return [c.strip() for c in self.authorized_monitor_cidrs.split(",") if c.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
