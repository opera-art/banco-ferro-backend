"""
Transação Repository - Acesso a dados de transações/histórico
"""

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from typing import Optional, List
from datetime import datetime, timedelta

from ..models import Transacao


class TransacaoRepository:
    """Repository para operações com transações"""

    def __init__(self, session: AsyncSession):
        self.session = session

    async def get_by_id(self, transacao_id: int) -> Optional[Transacao]:
        """Busca transação por ID"""
        result = await self.session.execute(
            select(Transacao).where(Transacao.id == transacao_id)
        )
        return result.scalar_one_or_none()

    async def get_by_cliente(
        self,
        cliente_id: int,
        tipo: Optional[str] = None,
        limit: int = 50
    ) -> List[Transacao]:
        """Busca transações de um cliente"""
        query = select(Transacao).where(Transacao.cliente_id == cliente_id)

        if tipo:
            query = query.where(Transacao.tipo == tipo)

        query = query.order_by(Transacao.criado_em.desc()).limit(limit)

        result = await self.session.execute(query)
        return list(result.scalars().all())

    async def registrar(
        self,
        cliente_id: int,
        tipo: str,
        descricao: str,
        agente: str,
        valor: Optional[float] = None
    ) -> Transacao:
        """Registra nova transação"""
        transacao = Transacao(
            cliente_id=cliente_id,
            tipo=tipo,
            descricao=descricao,
            valor=valor,
            agente=agente
        )
        self.session.add(transacao)
        await self.session.commit()
        await self.session.refresh(transacao)
        return transacao

    async def get_historico_recente(
        self,
        cliente_id: int,
        dias: int = 30
    ) -> List[Transacao]:
        """Busca histórico recente do cliente"""
        data_limite = datetime.utcnow() - timedelta(days=dias)

        result = await self.session.execute(
            select(Transacao)
            .where(
                Transacao.cliente_id == cliente_id,
                Transacao.criado_em >= data_limite
            )
            .order_by(Transacao.criado_em.desc())
        )
        return list(result.scalars().all())

    async def contar_por_tipo(self, cliente_id: int) -> dict:
        """Conta transações por tipo para um cliente"""
        result = await self.session.execute(
            select(Transacao.tipo, func.count(Transacao.id))
            .where(Transacao.cliente_id == cliente_id)
            .group_by(Transacao.tipo)
        )

        return {tipo: count for tipo, count in result.all()}

    async def get_ultimas_consultas_cofre(
        self,
        cliente_id: int,
        limit: int = 5
    ) -> List[Transacao]:
        """Busca últimas consultas de cofre"""
        return await self.get_by_cliente(
            cliente_id=cliente_id,
            tipo="consulta_cofre",
            limit=limit
        )
