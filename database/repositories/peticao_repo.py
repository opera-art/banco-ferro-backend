"""
Petição Repository - Acesso a dados de petições de expansão
"""

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update
from typing import Optional, List
from datetime import datetime

from ..models import Peticao


class PeticaoRepository:
    """Repository para operações com petições"""

    def __init__(self, session: AsyncSession):
        self.session = session

    async def get_by_id(self, peticao_id: int) -> Optional[Peticao]:
        """Busca petição por ID"""
        result = await self.session.execute(
            select(Peticao).where(Peticao.id == peticao_id)
        )
        return result.scalar_one_or_none()

    async def get_by_cliente(
        self, cliente_id: int, status: Optional[str] = None
    ) -> List[Peticao]:
        """Busca petições de um cliente"""
        query = select(Peticao).where(Peticao.cliente_id == cliente_id)

        if status:
            query = query.where(Peticao.status == status)

        query = query.order_by(Peticao.criado_em.desc())

        result = await self.session.execute(query)
        return list(result.scalars().all())

    async def create(
        self,
        cliente_id: int,
        valor_solicitado: float,
        agente: str = "Mestre dos Cofres"
    ) -> Peticao:
        """Cria nova petição"""
        peticao = Peticao(
            cliente_id=cliente_id,
            valor_solicitado=valor_solicitado,
            agente_responsavel=agente
        )
        self.session.add(peticao)
        await self.session.commit()
        await self.session.refresh(peticao)
        return peticao

    async def aprovar(
        self,
        peticao_id: int,
        valor_aprovado: float,
        motivo: str = "Aprovado pelo Mestre dos Cofres"
    ) -> Optional[Peticao]:
        """Aprova uma petição"""
        await self.session.execute(
            update(Peticao)
            .where(Peticao.id == peticao_id)
            .values(
                status="aprovada",
                valor_aprovado=valor_aprovado,
                motivo=motivo,
                processado_em=datetime.utcnow()
            )
        )
        await self.session.commit()
        return await self.get_by_id(peticao_id)

    async def negar(
        self,
        peticao_id: int,
        motivo: str
    ) -> Optional[Peticao]:
        """Nega uma petição"""
        await self.session.execute(
            update(Peticao)
            .where(Peticao.id == peticao_id)
            .values(
                status="negada",
                motivo=motivo,
                processado_em=datetime.utcnow()
            )
        )
        await self.session.commit()
        return await self.get_by_id(peticao_id)

    async def encaminhar_avaliacao(
        self,
        peticao_id: int
    ) -> Optional[Peticao]:
        """Encaminha petição para avaliação do Oráculo"""
        await self.session.execute(
            update(Peticao)
            .where(Peticao.id == peticao_id)
            .values(
                status="avaliacao",
                agente_responsavel="Oráculo de Braavos"
            )
        )
        await self.session.commit()
        return await self.get_by_id(peticao_id)

    async def get_pendentes(self, limit: int = 50) -> List[Peticao]:
        """Lista petições pendentes"""
        result = await self.session.execute(
            select(Peticao)
            .where(Peticao.status == "pendente")
            .order_by(Peticao.criado_em)
            .limit(limit)
        )
        return list(result.scalars().all())
