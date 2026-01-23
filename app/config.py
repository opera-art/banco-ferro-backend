"""
Backend settings
"""
import json
from functools import lru_cache
from typing import Any

from pydantic import field_validator
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # adk server (internal, never exposed to frontend)
    ADK_URL: str = "https://banco-ferro-agents-218827662558.us-central1.run.app"
    # NOTA: Usar banco_ferro_agents (plural) - corresponde ao App.name no agent.py
    ADK_APP_NAME: str = "banco_ferro_agents"

    # cors - configurável via env var ALLOWED_ORIGINS (JSON array ou comma-separated)
    ALLOWED_ORIGINS: list[str] = [
        "https://banco-ferro-frontend-218827662558.us-central1.run.app",
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ]

    @field_validator("ALLOWED_ORIGINS", mode="before")
    @classmethod
    def parse_origins(cls, v: Any) -> list[str]:
        if isinstance(v, list):
            return v
        if isinstance(v, str):
            # Try JSON array first
            if v.startswith("["):
                return json.loads(v)
            # Fallback to comma-separated
            return [origin.strip() for origin in v.split(",") if origin.strip()]
        return v

    # rate limiting
    RATE_LIMIT_REQUESTS: int = 30
    RATE_LIMIT_PERIOD: int = 60  # seconds

    # server
    HOST: str = "0.0.0.0"
    PORT: int = 8080
    DEBUG: bool = False
    SECURE_COOKIES: bool = True  # set false for local dev

    # adk timeout
    ADK_TIMEOUT: int = 120  # seconds

    class Config:
        env_file = ".env"
        extra = "ignore"


@lru_cache()
def get_settings() -> Settings:
    return Settings()
