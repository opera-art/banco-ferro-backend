"""
Cliente Service - Lógica de gestão de clientes
"""

from typing import Dict, Any, List, Optional
from sqlalchemy.ext.asyncio import AsyncSession
import structlog

from database.repositories import ClienteRepository, TransacaoRepository

logger = structlog.get_logger()


class ClienteService:
    """Service de gestão de clientes"""

    def __init__(self, session: AsyncSession):
        self.session = session
        self.cliente_repo = ClienteRepository(session)
        self.transacao_repo = TransacaoRepository(session)

    async def obter_perfil(self, cliente_id: int) -> Dict[str, Any]:
        """Obtém perfil completo do cliente"""
        cliente = await self.cliente_repo.get_by_id(cliente_id)

        if not cliente:
            return {"erro": "Cliente não encontrado"}

        classificacao = self._classificar_honra(cliente.honra_mercantil)

        return {
            "id": cliente.id,
            "nome": cliente.nome,
            "selo_parcial": f"{cliente.selo_pessoal[:4]}***{cliente.selo_pessoal[-2:]}",
            "cofre_disponivel": cliente.cofre_disponivel,
            "honra_mercantil": cliente.honra_mercantil,
            "classificacao_honra": classificacao,
            "membro_desde": cliente.criado_em.strftime("%Y-%m-%d") if cliente.criado_em else None
        }

    async def obter_historico(
        self,
        cliente_id: int,
        tipo: Optional[str] = None,
        limit: int = 20
    ) -> List[Dict[str, Any]]:
        """Obtém histórico de transações do cliente"""
        transacoes = await self.transacao_repo.get_by_cliente(
            cliente_id=cliente_id,
            tipo=tipo,
            limit=limit
        )

        return [
            {
                "id": t.id,
                "tipo": t.tipo,
                "descricao": t.descricao,
                "valor": t.valor,
                "agente": t.agente,
                "data": t.criado_em.strftime("%Y-%m-%d %H:%M") if t.criado_em else None
            }
            for t in transacoes
        ]

    async def obter_ranking(self, limit: int = 10) -> List[Dict[str, Any]]:
        """Obtém ranking de clientes por honra"""
        clientes = await self.cliente_repo.get_ranking_honra(limit)

        return [
            {
                "posicao": idx + 1,
                "nome": c.nome,
                "honra": c.honra_mercantil,
                "classificacao": self._classificar_honra(c.honra_mercantil)
            }
            for idx, c in enumerate(clientes)
        ]

    async def atualizar_honra(
        self,
        cliente_id: int,
        delta: int,
        motivo: str
    ) -> Dict[str, Any]:
        """Atualiza honra do cliente"""
        cliente = await self.cliente_repo.get_by_id(cliente_id)

        if not cliente:
            return {"erro": "Cliente não encontrado"}

        nova_honra = max(0, min(1000, cliente.honra_mercantil + delta))

        await self.cliente_repo.update_honra(cliente_id, nova_honra)

        # Registra transação
        await self.transacao_repo.registrar(
            cliente_id=cliente_id,
            tipo="atualizacao_honra",
            descricao=f"Honra {'aumentada' if delta > 0 else 'reduzida'}: {motivo}",
            agente="Sistema",
            valor=float(delta)
        )

        logger.info(
            "honra_atualizada",
            cliente_id=cliente_id,
            delta=delta,
            nova_honra=nova_honra
        )

        return {
            "honra_anterior": cliente.honra_mercantil,
            "honra_atual": nova_honra,
            "delta": delta,
            "classificacao": self._classificar_honra(nova_honra)
        }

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
