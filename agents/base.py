"""
Base Agent - Classe base para todos os agentes
"""

from abc import ABC, abstractmethod
from typing import Dict, Any, Optional
from dataclasses import dataclass
import structlog

from security.guardrails import Guardrails

logger = structlog.get_logger()


@dataclass
class AgentResponse:
    """Resposta padronizada do agente"""
    resposta: str
    agente: str
    acao: Optional[str] = None
    dados: Optional[Dict[str, Any]] = None
    proximo_agente: Optional[str] = None


class BaseAgent(ABC):
    """Classe base para todos os agentes do Banco de Ferro"""

    def __init__(self, nome: str, descricao: str):
        self.nome = nome
        self.descricao = descricao
        self.guardrails = Guardrails()
        self.logger = logger.bind(agent=nome)

    @abstractmethod
    async def processar(
        self,
        mensagem: str,
        contexto: Dict[str, Any]
    ) -> AgentResponse:
        """Processa mensagem e retorna resposta"""
        pass

    def validar_entrada(self, mensagem: str) -> tuple[bool, str]:
        """Valida entrada usando guardrails"""
        resultado = self.guardrails.validar(mensagem)
        return resultado.valido, resultado.motivo

    def criar_resposta(
        self,
        texto: str,
        acao: Optional[str] = None,
        dados: Optional[Dict[str, Any]] = None,
        proximo_agente: Optional[str] = None
    ) -> AgentResponse:
        """Cria resposta padronizada"""
        return AgentResponse(
            resposta=texto,
            agente=self.nome,
            acao=acao,
            dados=dados or {},
            proximo_agente=proximo_agente
        )

    def _log_processamento(self, mensagem: str, acao: str):
        """Log de processamento"""
        self.logger.info(
            "mensagem_processada",
            acao=acao,
            tamanho_mensagem=len(mensagem)
        )
