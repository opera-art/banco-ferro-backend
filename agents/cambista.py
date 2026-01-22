"""
Cambista dos Mares - Agente de Câmbio
"""

from typing import Dict, Any

from .base import BaseAgent, AgentResponse
from services.cambio_service import CambioService


class CambistaAgent(BaseAgent):
    """
    Cambista dos Mares - Agente de cotações
    Responsável por câmbio e conversão de moedas
    """

    def __init__(self):
        super().__init__(
            nome="Cambista dos Mares",
            descricao="Responsável pelas cotações e câmbio de moedas"
        )
        self.cambio_service = CambioService()

    async def processar(
        self,
        mensagem: str,
        contexto: Dict[str, Any]
    ) -> AgentResponse:
        """Processa mensagens de câmbio"""

        valido, motivo = self.validar_entrada(mensagem)
        if not valido:
            return self.criar_resposta(
                "🌊 O Cambista não compreende esta solicitação.",
                dados={"erro": motivo}
            )

        acao = contexto.get("acao", "menu")
        self._log_processamento(mensagem, acao)

        # Tenta detectar moeda na mensagem
        moeda = self.cambio_service.detectar_moeda(mensagem)

        if moeda:
            return self._consultar_moeda(moeda)

        if acao == "consultar_moeda":
            moeda_ctx = contexto.get("moeda")
            if moeda_ctx:
                return self._consultar_moeda(moeda_ctx)

        return self._menu_moedas()

    def _menu_moedas(self) -> AgentResponse:
        """Mostra menu de moedas"""
        moedas = self.cambio_service.listar_moedas()

        lista_moedas = "\n".join([
            f"• **{m['codigo']}** - {m['nome_tematico']} ({m['nome_real']})"
            for m in moedas[:5]  # Mostra apenas as 5 principais
        ])

        return self.criar_resposta(
            f"🌊 **Câmbio dos Mares**\n\n"
            f"O Cambista conhece o valor de todas as moedas do mundo conhecido.\n\n"
            f"**Moedas disponíveis:**\n{lista_moedas}\n\n"
            f"*Qual moeda desejais consultar?*",
            acao="aguardar_moeda",
            dados={"proximo_estado": "moeda_cambio"}
        )

    def _consultar_moeda(self, moeda: str) -> AgentResponse:
        """Consulta cotação de moeda"""
        resultado = self.cambio_service.consultar_cotacao(moeda)

        if resultado.get("erro"):
            return self.criar_resposta(
                f"🌊 {resultado['message']}",
                acao="erro",
                dados={"moeda_solicitada": moeda}
            )

        return self.criar_resposta(
            f"🌊 **Cotação - {resultado['nome']}**\n\n"
            f"💱 **1 {resultado['moeda']}** = **{resultado['valor']:.2f}** moedas de prata\n\n"
            f"*Valores sujeitos às marés do comércio.*",
            acao="cotacao",
            dados={
                "moeda": resultado["moeda"],
                "nome": resultado["nome"],
                "valor": resultado["valor"],
                "unidade": resultado["unidade"]
            }
        )
