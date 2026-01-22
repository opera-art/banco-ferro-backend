"""
Middlewares - Processamento de requisições
"""

from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.types import ASGIApp
import time
import structlog
import uuid

logger = structlog.get_logger()


class LoggingMiddleware(BaseHTTPMiddleware):
    """Middleware para logging de requisições"""

    def __init__(self, app: ASGIApp):
        super().__init__(app)

    async def dispatch(self, request: Request, call_next) -> Response:
        # Gera ID único para a requisição
        request_id = str(uuid.uuid4())[:8]

        # Marca início
        start_time = time.time()

        # Log da requisição
        logger.info(
            "request_started",
            request_id=request_id,
            method=request.method,
            path=request.url.path,
            client=request.client.host if request.client else "unknown"
        )

        # Processa requisição
        try:
            response = await call_next(request)

            # Calcula tempo de processamento
            process_time = time.time() - start_time

            # Log da resposta
            logger.info(
                "request_completed",
                request_id=request_id,
                status_code=response.status_code,
                process_time_ms=round(process_time * 1000, 2)
            )

            # Adiciona headers úteis
            response.headers["X-Request-ID"] = request_id
            response.headers["X-Process-Time"] = str(round(process_time * 1000, 2))

            return response

        except Exception as e:
            process_time = time.time() - start_time

            logger.error(
                "request_failed",
                request_id=request_id,
                error=str(e),
                process_time_ms=round(process_time * 1000, 2)
            )
            raise


class RateLimitMiddleware(BaseHTTPMiddleware):
    """Middleware para rate limiting (básico)"""

    def __init__(self, app: ASGIApp, requests_per_minute: int = 60):
        super().__init__(app)
        self.requests_per_minute = requests_per_minute
        self.requests: dict = {}  # Em produção, usar Redis

    async def dispatch(self, request: Request, call_next) -> Response:
        client_ip = request.client.host if request.client else "unknown"
        current_time = time.time()

        # Limpa requisições antigas (> 1 minuto)
        self.requests = {
            ip: times for ip, times in self.requests.items()
            if any(t > current_time - 60 for t in times)
        }

        # Conta requisições do cliente
        if client_ip not in self.requests:
            self.requests[client_ip] = []

        # Remove timestamps antigos
        self.requests[client_ip] = [
            t for t in self.requests[client_ip]
            if t > current_time - 60
        ]

        # Verifica limite
        if len(self.requests[client_ip]) >= self.requests_per_minute:
            logger.warning("rate_limit_exceeded", client=client_ip)
            return Response(
                content='{"erro": "Muitas requisições. Aguarde um momento."}',
                status_code=429,
                media_type="application/json"
            )

        # Registra requisição
        self.requests[client_ip].append(current_time)

        return await call_next(request)
