"""
Rate Limiting por IP - Banco de Ferro
"""
from slowapi import Limiter
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
from fastapi import Request
from fastapi.responses import JSONResponse

from app.config import get_settings

settings = get_settings()

# Limiter baseado no IP do cliente
limiter = Limiter(key_func=get_remote_address)


async def rate_limit_exceeded_handler(request: Request, exc: RateLimitExceeded):
    """Handler customizado para quando o rate limit é excedido."""
    return JSONResponse(
        status_code=429,
        content={
            "error": "rate_limit_exceeded",
            "message": "Muitas requisições. Por favor, aguarde um momento.",
            "detail": str(exc.detail)
        }
    )
