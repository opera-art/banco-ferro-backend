"""
Guardião do Portão - Agente de Autenticação
"""

from typing import Dict, Any
import random

from .base import BaseAgent, AgentResponse


class GuardiaoAgent(BaseAgent):
    """
    Guardião do Portão - Primeiro contato
    Responsável por autenticação e encerramento
    """

    SAUDACOES = [
        "⚔️ Valar Morghulis. Quem busca os serviços do Banco de Ferro?",
        "🏛️ Os portões do Banco se abrem apenas para aqueles que provam sua identidade.",
        "📜 O Banco de Ferro guarda os segredos de todos. Apresentai vosso selo."
    ]

    def __init__(self):
        super().__init__(
            nome="Guardião do Portão",
            descricao="Responsável pela autenticação e segurança do acesso"
        )

    async def processar(
        self,
        mensagem: str,
        contexto: Dict[str, Any]
    ) -> AgentResponse:
        """Processa mensagens de autenticação"""

        # Valida entrada
        valido, motivo = self.validar_entrada(mensagem)
        if not valido:
            return self.criar_resposta(
                "⚠️ O Guardião não reconhece estas palavras. Falai claramente.",
                acao="erro_validacao",
                dados={"motivo": motivo}
            )

        acao = contexto.get("acao", "saudacao")
        self._log_processamento(mensagem, acao)

        if acao == "saudacao":
            return self._saudar()
        elif acao == "encerrar":
            return self._despedir()
        elif acao == "verificar_selo":
            return self._solicitar_selo()
        elif acao == "verificar_lua":
            return self._solicitar_lua(contexto)

        return self._saudar()

    def _saudar(self) -> AgentResponse:
        """Saudação inicial"""
        return self.criar_resposta(
            random.choice(self.SAUDACOES),
            acao="saudacao",
            dados={"proximo_estado": "verificar_selo"}
        )

    def _solicitar_selo(self) -> AgentResponse:
        """Solicita selo pessoal"""
        return self.criar_resposta(
            "📜 Por favor, informe vosso **Selo Pessoal** (CPF) para que possamos verificar vossa identidade.",
            acao="aguardar_selo",
            dados={"proximo_estado": "verificar_lua"}
        )

    def _solicitar_lua(self, contexto: Dict[str, Any]) -> AgentResponse:
        """Solicita lua de nascimento"""
        selo = contexto.get("selo", "****")
        return self.criar_resposta(
            f"✅ Selo reconhecido.\n\n"
            f"Agora, informai vossa **Lua de Nascimento** (data de nascimento).",
            acao="aguardar_lua",
            dados={"selo": selo, "proximo_estado": "autenticar"}
        )

    def _despedir(self) -> AgentResponse:
        """Despedida"""
        return self.criar_resposta(
            "⚔️ **Valar Morghulis.**\n\n"
            "O Banco de Ferro agradece vossa visita.\n\n"
            "*Que os Sete lhe protejam. O Banco terá o que lhe é devido.*",
            acao="logout",
            dados={"encerrar_sessao": True}
        )
