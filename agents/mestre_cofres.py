"""
Mestre dos Cofres - Agente de Crédito
"""

from typing import Dict, Any
import re

from .base import BaseAgent, AgentResponse


class MestreCofresAgent(BaseAgent):
    """
    Mestre dos Cofres - Agente principal de crédito
    Responsável por consultas e expansões de cofre
    """

    def __init__(self):
        super().__init__(
            nome="Mestre dos Cofres",
            descricao="Responsável pela gestão de cofres e crédito"
        )

    async def processar(
        self,
        mensagem: str,
        contexto: Dict[str, Any]
    ) -> AgentResponse:
        """Processa mensagens de crédito"""

        valido, motivo = self.validar_entrada(mensagem)
        if not valido:
            return self.criar_resposta(
                "⚠️ O Mestre dos Cofres não compreende esta solicitação.",
                dados={"erro": motivo}
            )

        acao = contexto.get("acao", "geral")
        self._log_processamento(mensagem, acao)

        if acao == "cofre":
            return self._orientar_consulta_cofre()
        elif acao == "expansao":
            return self._iniciar_expansao()
        elif acao == "valor_expansao":
            return self._processar_valor(mensagem, contexto)
        elif acao == "honra":
            return self._orientar_consulta_honra()

        return self._menu_ajuda()

    def _orientar_consulta_cofre(self) -> AgentResponse:
        """Orienta sobre consulta de cofre"""
        return self.criar_resposta(
            "📜 Para consultar vosso cofre, utilize o endpoint `/credito/cofre` "
            "ou o botão **Consultar Cofre** na interface.\n\n"
            "*O Mestre dos Cofres aguarda vossa requisição autenticada.*",
            acao="consultar_cofre",
            dados={"endpoint": "/credito/cofre", "metodo": "GET"}
        )

    def _orientar_consulta_honra(self) -> AgentResponse:
        """Orienta sobre consulta de honra"""
        return self.criar_resposta(
            "⚔️ Para consultar vossa **Honra Mercantil**, utilize o endpoint `/credito/honra`.\n\n"
            "A Honra determina o limite máximo de vosso cofre no Banco de Ferro.",
            acao="consultar_honra",
            dados={"endpoint": "/credito/honra", "metodo": "GET"}
        )

    def _iniciar_expansao(self) -> AgentResponse:
        """Inicia processo de expansão"""
        return self.criar_resposta(
            "📜 **Petição de Expansão de Cofre**\n\n"
            "Entendo que desejais expandir vosso cofre.\n\n"
            "**Qual valor de cofre desejais?** *(em moedas de ouro)*",
            acao="aguardar_valor",
            dados={"proximo_estado": "valor_expansao"}
        )

    def _processar_valor(self, mensagem: str, contexto: Dict[str, Any]) -> AgentResponse:
        """Processa valor de expansão informado"""
        # Extrai números da mensagem
        numeros = re.findall(r'[\d.,]+', mensagem.replace('.', '').replace(',', ''))

        if not numeros:
            return self.criar_resposta(
                "📜 Não compreendi o valor. Por favor, informe em moedas de ouro.\n\n"
                "Exemplo: *5000* ou *10.000*",
                acao="aguardar_valor",
                dados={"proximo_estado": "valor_expansao"}
            )

        try:
            valor = float(numeros[0].replace(',', '.'))
        except ValueError:
            valor = 0

        if valor <= 0:
            return self.criar_resposta(
                "📜 O valor deve ser maior que zero moedas de ouro.",
                acao="aguardar_valor"
            )

        return self.criar_resposta(
            f"📜 **Petição Registrada**\n\n"
            f"Valor solicitado: **{valor:,.0f}** moedas de ouro.\n\n"
            f"Para confirmar a expansão, envie uma requisição POST para `/credito/expansao` "
            f"com o valor desejado.\n\n"
            f"*O Mestre dos Cofres avaliará vossa petição.*",
            acao="expansao_pendente",
            dados={
                "valor_solicitado": valor,
                "endpoint": "/credito/expansao",
                "metodo": "POST"
            }
        )

    def _menu_ajuda(self) -> AgentResponse:
        """Menu de ajuda"""
        return self.criar_resposta(
            "🏛️ **Serviços do Mestre dos Cofres**\n\n"
            "• **Consultar cofre** - Ver saldo disponível\n"
            "• **Expandir cofre** - Solicitar aumento de limite\n"
            "• **Consultar honra** - Ver sua pontuação\n\n"
            "*Como posso servi-lo?*",
            acao="menu",
            dados={}
        )
