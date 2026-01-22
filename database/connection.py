"""
Database Connection - Configuração de conexão com banco de dados
"""

from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import declarative_base
from typing import AsyncGenerator
import os
import sys

# Adiciona path para imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import settings

# Converte URL para async se necessário
database_url = settings.DATABASE_URL
if database_url.startswith("sqlite:"):
    database_url = database_url.replace("sqlite:", "sqlite+aiosqlite:")
elif database_url.startswith("postgresql:"):
    database_url = database_url.replace("postgresql:", "postgresql+asyncpg:")

# Engine
engine = create_async_engine(
    database_url,
    echo=settings.DEBUG,
    future=True
)

# Session Factory
SessionLocal = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False
)

# Base para models
Base = declarative_base()


async def init_db():
    """Inicializa banco de dados e cria tabelas"""
    from . import models  # Import models para registrar

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    # Seed inicial
    await seed_initial_data()


async def seed_initial_data():
    """Popula dados iniciais"""
    async with SessionLocal() as session:
        from .models import Cliente, TabelaHonra
        from sqlalchemy import select

        # Verifica se já tem dados
        result = await session.execute(select(Cliente).limit(1))
        if result.scalar():
            return  # Já tem dados

        # Clientes iniciais (Livro de Selos)
        clientes = [
            Cliente(
                selo_pessoal="12345678901",
                nome="Tycho Nestoris",
                lua_nascimento="1985-05-15",
                cofre_disponivel=5000,
                honra_mercantil=650
            ),
            Cliente(
                selo_pessoal="98765432100",
                nome="Noho Dimittis",
                lua_nascimento="1978-10-20",
                cofre_disponivel=8000,
                honra_mercantil=720
            ),
            Cliente(
                selo_pessoal="11122233344",
                nome="Matthar",
                lua_nascimento="1990-03-08",
                cofre_disponivel=3000,
                honra_mercantil=480
            ),
            Cliente(
                selo_pessoal="55566677788",
                nome="Bessaro Reyaan",
                lua_nascimento="1982-12-25",
                cofre_disponivel=10000,
                honra_mercantil=850
            ),
            Cliente(
                selo_pessoal="99988877766",
                nome="Tormo Fregar",
                lua_nascimento="1995-07-30",
                cofre_disponivel=2000,
                honra_mercantil=350
            ),
        ]

        # Tabela de Honra
        faixas_honra = [
            TabelaHonra(honra_min=0, honra_max=299, cofre_maximo=1000),
            TabelaHonra(honra_min=300, honra_max=499, cofre_maximo=3000),
            TabelaHonra(honra_min=500, honra_max=699, cofre_maximo=7000),
            TabelaHonra(honra_min=700, honra_max=849, cofre_maximo=15000),
            TabelaHonra(honra_min=850, honra_max=1000, cofre_maximo=30000),
        ]

        session.add_all(clientes)
        session.add_all(faixas_honra)
        await session.commit()
        print("✅ Dados iniciais inseridos no Livro de Selos")


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """Dependency para injetar sessão do banco"""
    async with SessionLocal() as session:
        try:
            yield session
        finally:
            await session.close()
