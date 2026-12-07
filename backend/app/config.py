from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    database_url: str
    notes_enc_key: str
    jwt_secret: str
    jwt_algorithm: str
    session_idle_timeout_minutes: int
    login_max_attempts: int
    login_lockout_minutes: int
    smtp_host: str
    smtp_port: int
    smtp_from: str
    app_base_url: str


def load_settings() -> Settings:
    return Settings(
        database_url=os.environ.get(
            "DATABASE_URL",
            "postgresql://gorevakis_app:gorevakis_app_dev_2026@db:5432/gorevakis",
        ),
        notes_enc_key=os.environ.get(
            "NOTES_ENC_KEY",
            "ahsatech_dev_notes_key_2026_32bytes",
        ),
        jwt_secret=os.environ.get(
            "JWT_SECRET",
            "ahsatech_dev_jwt_secret_change_in_production_2026_64chars",
        ),
        jwt_algorithm="HS256",
        session_idle_timeout_minutes=int(os.environ.get("SESSION_IDLE_TIMEOUT_MINUTES", "30")),
        login_max_attempts=int(os.environ.get("LOGIN_MAX_ATTEMPTS", "5")),
        login_lockout_minutes=int(os.environ.get("LOGIN_LOCKOUT_MINUTES", "15")),
        smtp_host=os.environ.get("SMTP_HOST", "mailpit"),
        smtp_port=int(os.environ.get("SMTP_PORT", "1025")),
        smtp_from=os.environ.get("SMTP_FROM", "bildirim@ahsatech.local"),
        app_base_url=os.environ.get("APP_BASE_URL", "http://localhost:8080"),
    )


settings = load_settings()
