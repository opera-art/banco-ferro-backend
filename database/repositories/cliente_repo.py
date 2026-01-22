"""
Cliente Repository - Acesso a dados de clientes
"""

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update
from sqlalchemy.orm import selectinload
from typing import Optional, List
from datetime import datetime

from ..models import Cliente


class ClienteRepository:
    """Repository para operações com clientes"""

    def __init__(self, session: AsyncSession):
        self.session = session

    async def get_by_id(self, cliente_id: int) -> Optional[Cliente]:
        """Busca cliente por ID"""
        result = await self.session.execute(
            select(Cliente).where(Cliente.id == cliente_id)
        )
        return result.scalar_one_or_none()

    async def get_by_selo(self, selo: str) -> Optional[Cliente]:
        """Busca cliente por selo pessoal"""
        result = await self.session.execute(
            select(Cliente).where(Cliente.selo_pessoal == selo)
        )
        return result.scalar_one_or_none()

    async def verificar_selo_existe(self, selo: str) -> bool:
        """Verifica se selo existe no sistema"""
        result = await self.session.execute(
            select(Cliente.id).where(Cliente.selo_pessoal == selo)
        )
        return result.scalar_one_or_none() is not None

    async def autenticar(self, selo: str, lua_nascimento: str) -> Optional[Cliente]:
        """Autentica cliente por selo e lua de nascimento"""
        result = await self.session.execute(
            select(Cliente).where(
                Cliente.selo_pessoal == selo,
                Cliente.lua_nascimento == lua_nascimento,
                Cliente.ativo == True
            )
        )
        return result.scalar_one_or_none()

    async def get_all(self, skip: int = 0, limit: int = 100) -> List[Cliente]:
        """Lista todos os clientes"""
        result = await self.session.execute(
            select(Cliente)
            .where(Cliente.ativo == True)
            .offset(skip)
            .limit(limit)
            .order_by(Cliente.honra_mercantil.desc())
        )
        return list(result.scalars().all())

    async def create(self, cliente_data: dict) -> Cliente:
        """Cria novo cliente"""
        cliente = Cliente(**cliente_data)
        self.session.add(cliente)
        await self.session.commit()
        await self.session.refresh(cliente)
        return cliente

    async def update_cofre(self, cliente_id: int, novo_cofre: float) -> Optional[Cliente]:
        """Atualiza cofre do cliente"""
        await self.session.execute(
            update(Cliente)
            .where(Cliente.id == cliente_id)
            .values(cofre_disponivel=novo_cofre, atualizado_em=datetime.utcnow())
        )
        await self.session.commit()
        return await self.get_by_id(cliente_id)

    async def update_honra(self, cliente_id: int, nova_honra: int) -> Optional[Cliente]:
        """Atualiza honra mercantil do cliente"""
        await self.session.execute(
            update(Cliente)
            .where(Cliente.id == cliente_id)
            .values(honra_mercantil=nova_honra, atualizado_em=datetime.utcnow())
        )
        await self.session.commit()
        return await self.get_by_id(cliente_id)

    async def get_ranking_honra(self, limit: int = 10) -> List[Cliente]:
        """Retorna ranking de clientes por honra"""
        result = await self.session.execute(
            select(Cliente)
            .where(Cliente.ativo == True)
            .order_by(Cliente.honra_mercantil.desc())
            .limit(limit)
        )
        return list(result.scalars().all())
