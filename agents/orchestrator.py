"""
Agent Orchestrator - Orquestrador de Agentes
Direciona mensagens para o agente correto
"""

from typing import Dict, Any, Optional
import re
import structlog

from .base import BaseAgent, AgentResponse
from .guardiao import GuardiaoAgent
from .mestre_cofres import MestreCofresAgent
from .cambista import CambistaAgent
from .oraculo import OraculoAgent

logger = structlog.get_logger()


class AgentOrchestrator:
    """Orquestrador central de agentes"""

    # Palavras-chave para roteamento
    KEYWORDS = {
        "guardiao": {
            "encerrar": ["encerrar", "sair", "tchau", "adeus", "valar morghulis", "logout"],
            "saudacao": ["olá", "ola", "oi", "bom dia", "boa tarde", "boa noite"]
        },
        "mestre_cofres": {
            "cofre": ["cofre", "saldo", "limite", "quanto", "dinheiro", "ouro", "credito"],
            "expansao": ["expandir", "aumentar", "aumento", "mais", "subir", "elevar", "pedir"],
            "honra": ["honra", "score", "pontos", "pontuação", "reputação"]
        },
        "cambista": {
            "cambio": ["câmbio", "cambio", "dolar", "dólar", "euro", "libra", "moeda", "cotação", "cotacao", "converter"]
        },
        "oraculo": {
            "avaliacao": ["avaliar", "avaliação", "avaliacao", "oráculo", "oraculo", "análise", "analise"]
        }
    }

    def __init__(self):
        self.agentes: Dict[str, BaseAgent] = {
            "guardiao": GuardiaoAgent(),
            "mestre_cofres": MestreCofresAgent(),
            "cambista": CambistaAgent(),
            "oraculo": OraculoAgent()
        }
        self.agente_padrao = "mestre_cofres"

    async def processar(
        self,
        mensagem: str,
        contexto: Optional[Dict[str, Any]] = None
    ) -> AgentResponse:
        """Processa mensagem e direciona para agente apropriado"""
        contexto = contexto or {}

        # Detecta intenção
        agente_id, acao = self._detectar_intencao(mensagem, contexto)

        # Atualiza contexto
        contexto["acao"] = acao

        # Obtém agente
        agente = self.agentes.get(agente_id, self.agentes[self.agente_padrao])

        logger.info(
            "roteamento",
            agente=agente_id,
            acao=acao,
            mensagem_preview=mensagem[:50]
        )

        # Processa com o agente
        resposta = await agente.processar(mensagem, contexto)

        # Verifica se precisa transferir para outro agente
        if resposta.proximo_agente and resposta.proximo_agente in self.agentes:
            proximo = self.agentes[resposta.proximo_agente]
            contexto["transferido_de"] = agente_id
            resposta = await proximo.processar(mensagem, contexto)

        return resposta

    def _detectar_intencao(
        self,
        mensagem: str,
        contexto: Dict[str, Any]
    ) -> tuple[str, str]:
        """Detecta intenção da mensagem"""
        texto = mensagem.lower()

        # Verifica contexto de estado anterior
        estado_anterior = contexto.get("proximo_estado")
        if estado_anterior:
            return self._resolver_estado(estado_anterior)

        # Verifica keywords por agente
        for agente_id, acoes in self.KEYWORDS.items():
            for acao, keywords in acoes.items():
                if any(k in texto for k in keywords):
                    return agente_id, acao

        # Detecta valores numéricos (possível expansão)
        if re.search(r'\d+', texto):
            return "mestre_cofres", "valor_expansao"

        # Padrão
        return self.agente_padrao, "geral"

    def _resolver_estado(self, estado: str) -> tuple[str, str]:
        """Resolve estado para agente e ação"""
        mapeamento = {
            "verificar_selo": ("guardiao", "verificar_selo"),
            "verificar_lua": ("guardiao", "verificar_lua"),
            "valor_expansao": ("mestre_cofres", "valor_expansao"),
            "moeda_cambio": ("cambista", "consultar_moeda"),
            "avaliacao_dados": ("oraculo", "coletar_dados")
        }
        return mapeamento.get(estado, (self.agente_padrao, "geral"))

    def listar_agentes(self) -> Dict[str, str]:
        """Lista agentes disponíveis"""
        return {
            nome: agente.descricao
            for nome, agente in self.agentes.items()
        }
