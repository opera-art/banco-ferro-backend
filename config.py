"""
Configurações do Banco de Ferro de Braavos
"""

from pydantic_settings import BaseSettings
from typing import Optional
import os


class Settings(BaseSettings):
    """Configurações da aplicação"""

    # App
    APP_NAME: str = "Banco de Ferro de Braavos API"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = True

    # Server
    HOST: str = "0.0.0.0"
    PORT: int = 8000

    # Database
    DATABASE_URL: str = "sqlite:///./banco_ferro.db"
    # Para Supabase: postgresql://user:pass@host:5432/db

    # JWT
    JWT_SECRET: str = "valar-morghulis-secret-key-change-in-production"
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRATION_HOURS: int = 24

    # Google ADK
    GOOGLE_API_KEY: Optional[str] = None

    # OpenRouter (LLM Provider)
    OPENROUTER_API_KEY: Optional[str] = None
    OPENROUTER_BASE_URL: str = "https://openrouter.ai/api/v1"
    OPENROUTER_MODEL: str = "anthropic/claude-3.5-sonnet"  # ou "openai/gpt-4o", "meta-llama/llama-3.1-70b"

    # LLM Provider: "openrouter" ou "google"
    LLM_PROVIDER: str = "openrouter"

    # CORS
    CORS_ORIGINS: list = ["http://localhost:8501", "http://localhost:3000"]

    # Rate Limiting
    RATE_LIMIT_PER_MINUTE: int = 60

    class Config:
        env_file = ".env"
        case_sensitive = True


settings = Settings()
