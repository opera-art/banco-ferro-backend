"""
Banco de Ferro de Braavos - Backend API
"Valar Morghulis"

Backend de segurança entre Frontend e ADK Agents.
Esconde todas as URLs e credenciais do frontend.
"""
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded

from app.config import get_settings
from app.routes import chat
from app.middleware.rate_limit import limiter, rate_limit_exceeded_handler

# Configuração de logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifecycle do app - startup e shutdown."""
    logger.info("=" * 60)
    logger.info("Banco de Ferro de Braavos - Backend iniciando...")
    logger.info(f"ADK Server: {settings.ADK_URL}")
    logger.info(f"Frontend CORS: {settings.ALLOWED_ORIGINS}")
    logger.info("=" * 60)
    yield
    logger.info("Backend encerrando...")


# Criação do app FastAPI
app = FastAPI(
    title="Banco de Ferro de Braavos - Backend",
    description="API de segurança entre Frontend e ADK Agents",
    version="1.0.0",
    lifespan=lifespan
)

# Rate Limiter
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, rate_limit_exceeded_handler)

# CORS - permite frontend acessar
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["*"],
    expose_headers=["*"]
)


# Rotas
app.include_router(chat.router)


@app.get("/")
async def root():
    """Rota raiz - info do serviço."""
    return {
        "service": "Banco de Ferro de Braavos - Backend",
        "version": "1.0.0",
        "motto": "Valar Morghulis",
        "status": "operational"
    }


@app.get("/health")
async def health():
    """Health check geral."""
    return {"status": "healthy"}


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """Handler global de exceções."""
    logger.error(f"Erro não tratado: {exc}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={
            "error": "internal_error",
            "message": "Erro interno do servidor"
        }
    )
