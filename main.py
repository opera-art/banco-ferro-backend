"""
Banco de Ferro de Braavos - API Principal
Entry point da aplicação FastAPI
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
import uvicorn

from config import settings
from api.routers import auth, credito, cambio, chat
from api.middlewares import LoggingMiddleware
from database.connection import init_db


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Gerencia ciclo de vida da aplicação"""
    # Startup
    print("🏛️ Iniciando o Banco de Ferro de Braavos...")
    await init_db()
    print("✅ Banco de dados inicializado")
    yield
    # Shutdown
    print("🚪 Fechando os portões do Banco...")


app = FastAPI(
    title=settings.APP_NAME,
    description="""
    ## API de Agentes Inteligentes para Serviços Bancários

    *"O Banco de Ferro sempre recebe o que lhe é devido"*

    ### Agentes Disponíveis:
    - **Guardião do Portão** - Autenticação e segurança
    - **Mestre dos Cofres** - Gestão de crédito e cofres
    - **Cambista dos Mares** - Cotações e câmbio
    - **Oráculo de Braavos** - Avaliações especiais
    """,
    version=settings.APP_VERSION,
    lifespan=lifespan
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Custom Middlewares
app.add_middleware(LoggingMiddleware)

# Routers
app.include_router(auth.router, prefix="/auth", tags=["🔐 Autenticação"])
app.include_router(credito.router, prefix="/credito", tags=["💰 Crédito"])
app.include_router(cambio.router, prefix="/cambio", tags=["💱 Câmbio"])
app.include_router(chat.router, prefix="/chat", tags=["💬 Chat"])


@app.get("/", tags=["🏛️ Banco"])
async def root():
    """Saudação do Banco de Ferro"""
    return {
        "message": "Valar Morghulis. Bem-vindo ao Banco de Ferro de Braavos.",
        "version": settings.APP_VERSION,
        "docs": "/docs"
    }


@app.get("/health", tags=["🏛️ Banco"])
async def health_check():
    """Verifica saúde da API"""
    return {
        "status": "healthy",
        "message": "O Banco de Ferro permanece de pé."
    }


if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.DEBUG
    )
