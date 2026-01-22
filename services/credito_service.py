"""
Crédito Service - Lógica de crédito e cofres
Mestre dos Cofres
"""

from typing import Dict, Any, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
import structlog

from database.repositories import ClienteRepository, PeticaoRepository, TransacaoRepository
from database.models import TabelaHonra

logger = structlog.get_logger()


class CreditoService:
    """Service de crédito - Mestre dos Cofres"""

    def __init__(self, session: AsyncSession):
        self.session = session
        self.cliente_repo = ClienteRepository(session)
        self.peticao_repo = PeticaoRepository(session)
        self.transacao_repo = TransacaoRepository(session)

    async def consultar_cofre(self, cliente_id: int) -> Dict[str, Any]:
        """Consulta cofre do cliente"""
        cliente = await self.cliente_repo.get_by_id(cliente_id)

        if not cliente:
            return {"erro": "Cliente não encontrado"}

        limite_max = await self._obter_limite_por_honra(cliente.honra_mercantil)

        # Registra transação
        await self.transacao_repo.registrar(
            cliente_id=cliente_id,
            tipo="consulta_cofre",
            descricao="Consulta de cofre disponível",
            agente="Mestre dos Cofres"
        )

        logger.info(
            "cofre_consultado",
            cliente_id=cliente_id,
            cofre=cliente.cofre_disponivel
        )

        return {
            "cofre_disponivel": cliente.cofre_disponivel,
            "honra_mercantil": cliente.honra_mercantil,
            "limite_maximo": limite_max,
            "message": f"Vosso cofre no Banco de Ferro contém {cliente.cofre_disponivel:,.0f} moedas de ouro."
        }

    async def consultar_honra(self, cliente_id: int) -> Dict[str, Any]:
        """Consulta honra mercantil do cliente"""
        cliente = await self.cliente_repo.get_by_id(cliente_id)

        if not cliente:
            return {"erro": "Cliente não encontrado"}

        classificacao = self._classificar_honra(cliente.honra_mercantil)
        limite = await self._obter_limite_por_honra(cliente.honra_mercantil)

        return {
            "honra": cliente.honra_mercantil,
            "classificacao": classificacao,
            "limite_cofre": limite,
            "message": f"Vossa Honra Mercantil é {classificacao} ({cliente.honra_mercantil} pontos)."
        }

    async def solicitar_expansao(
        self,
        cliente_id: int,
        valor_solicitado: float,
        motivo: Optional[str] = None
    ) -> Dict[str, Any]:
        """Processa solicitação de expansão de cofre"""
        cliente = await self.cliente_repo.get_by_id(cliente_id)

        if not cliente:
            return {"erro": "Cliente não encontrado"}

        limite_max = await self._obter_limite_por_honra(cliente.honra_mercantil)

        # Cria petição
        peticao = await self.peticao_repo.create(
            cliente_id=cliente_id,
            valor_solicitado=valor_solicitado,
            agente="Mestre dos Cofres"
        )

        # Verifica se está dentro do limite
        if valor_solicitado <= limite_max:
            # Aprova automaticamente
            await self.peticao_repo.aprovar(
                peticao_id=peticao.id,
                valor_aprovado=valor_solicitado,
                motivo="Aprovado pelo Mestre dos Cofres - Dentro do limite de honra"
            )

            # Atualiza cofre do cliente
            await self.cliente_repo.update_cofre(cliente_id, valor_solicitado)

            # Registra transação
            await self.transacao_repo.registrar(
                cliente_id=cliente_id,
                tipo="expansao_aprovada",
                descricao=f"Expansão de cofre aprovada: {valor_solicitado:,.0f} moedas",
                agente="Mestre dos Cofres",
                valor=valor_solicitado
            )

            logger.info(
                "expansao_aprovada",
                cliente_id=cliente_id,
                valor=valor_solicitado
            )

            return {
                "aprovado": True,
                "valor_atual": cliente.cofre_disponivel,
                "valor_solicitado": valor_solicitado,
                "valor_aprovado": valor_solicitado,
                "motivo": f"O Banco de Ferro honra vossa petição! Cofre expandido para {valor_solicitado:,.0f} moedas.",
                "requer_avaliacao": False,
                "peticao_id": peticao.id
            }
        else:
            # Encaminha para avaliação
            await self.peticao_repo.encaminhar_avaliacao(peticao.id)

            logger.info(
                "expansao_encaminhada_avaliacao",
                cliente_id=cliente_id,
                valor=valor_solicitado,
                limite=limite_max
            )

            return {
                "aprovado": False,
                "valor_atual": cliente.cofre_disponivel,
                "valor_solicitado": valor_solicitado,
                "valor_aprovado": None,
                "motivo": f"Vossa honra ({cliente.honra_mercantil} pontos) permite cofre máximo de {limite_max:,.0f} moedas. Desejais passar por uma Avaliação do Oráculo?",
                "requer_avaliacao": True,
                "peticao_id": peticao.id
            }

    async def _obter_limite_por_honra(self, honra: int) -> float:
        """Obtém limite máximo baseado na honra"""
        result = await self.session.execute(
            select(TabelaHonra)
            .where(TabelaHonra.honra_min <= honra)
            .where(TabelaHonra.honra_max >= honra)
        )
        faixa = result.scalar_one_or_none()

        if faixa:
            return faixa.cofre_maximo

        # Fallback
        return 1000.0

    def _classificar_honra(self, honra: int) -> str:
        """Classifica honra em categoria"""
        if honra >= 850:
            return "Lendária"
        elif honra >= 700:
            return "Excelente"
        elif honra >= 500:
            return "Boa"
        elif honra >= 300:
            return "Regular"
        return "Baixa"
