"""
Configurações do Backend - Banco de Ferro de Braavos
"""
import os
from functools import lru_cache
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # ADK Server (interno - nunca exposto ao frontend)
    ADK_URL: str = "http://127.0.0.1:8000"
    ADK_APP_NAME: str = "banco_ferro_agent"

    # Frontend URL para CORS
    FRONTEND_URL: str = "http://localhost:3000"
    ALLOWED_ORIGINS: list[str] = [
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://localhost:5173",  # Vite default
        "http://127.0.0.1:5173",
    ]

    # Rate Limiting
    RATE_LIMIT_REQUESTS: int = 30  # requests
    RATE_LIMIT_PERIOD: int = 60    # segundos

    # Server
    HOST: str = "0.0.0.0"
    PORT: int = 8080
    DEBUG: bool = True

    # Timeout para requests ao ADK
    ADK_TIMEOUT: int = 120  # segundos (streaming pode demorar)

    class Config:
        env_file = ".env"
        extra = "ignore"


@lru_cache()
def get_settings() -> Settings:
    return Settings()
