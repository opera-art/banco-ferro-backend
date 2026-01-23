"""
Banco de Ferro Backend API
Security proxy between frontend and ADK agents.
"""
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from slowapi.errors import RateLimitExceeded

from app.config import get_settings
from app.routes import chat
from app.middleware.rate_limit import limiter, rate_limit_exceeded_handler

# logging config
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """App lifecycle, startup and shutdown."""
    logger.info("=" * 60)
    logger.info("Banco de Ferro Backend starting...")
    logger.info(f"Debug mode: {settings.DEBUG}")
    logger.info("=" * 60)
    yield
    logger.info("Backend shutting down...")


app = FastAPI(
    title="Banco de Ferro Backend",
    description="Security proxy between frontend and ADK agents",
    version="1.0.0",
    lifespan=lifespan
)

# rate limiter
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, rate_limit_exceeded_handler)

# cors
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Content-Type", "Accept", "Authorization"],
    expose_headers=["Content-Type", "X-Request-ID"]
)


# security headers middleware
@app.middleware("http")
async def add_security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["X-XSS-Protection"] = "1; mode=block"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    return response

# routes
app.include_router(chat.router)


@app.get("/")
async def root():
    """Root endpoint with service info."""
    return {
        "service": "Banco de Ferro Backend",
        "version": "1.0.0",
        "status": "operational"
    }


@app.get("/health")
async def health():
    """Health check endpoint."""
    return {"status": "healthy"}


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """Global exception handler."""
    logger.error(f"Unhandled error: {type(exc).__name__}")
    return JSONResponse(
        status_code=500,
        content={
            "error": "internal_error",
            "message": "Internal server error"
        }
    )
