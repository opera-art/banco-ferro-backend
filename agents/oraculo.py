"""
Oráculo de Braavos - Agente de Avaliação Especial
"""

from typing import Dict, Any
import random

from .base import BaseAgent, AgentResponse


class OraculoAgent(BaseAgent):
    """
    Oráculo de Braavos - Agente de avaliação especial
    Responsável por análises quando limite excede a honra
    """

    def __init__(self):
        super().__init__(
            nome="Oráculo de Braavos",
            descricao="Responsável por avaliações especiais e análise de risco"
        )

    async def processar(
        self,
        mensagem: str,
        contexto: Dict[str, Any]
    ) -> AgentResponse:
        """Processa solicitações de avaliação"""

        valido, motivo = self.validar_entrada(mensagem)
        if not valido:
            return self.criar_resposta(
                "🔮 O Oráculo não pode ler estas palavras.",
                dados={"erro": motivo}
            )

        acao = contexto.get("acao", "explicar")
        self._log_processamento(mensagem, acao)

        if acao == "avaliacao":
            return self._iniciar_avaliacao(contexto)
        elif acao == "coletar_dados":
            return self._coletar_dados(mensagem, contexto)

        return self._explicar_processo()

    def _explicar_processo(self) -> AgentResponse:
        """Explica o processo de avaliação"""
        return self.criar_resposta(
            "🔮 **Oráculo de Braavos**\n\n"
            "O Oráculo vê além da honra mercantil atual.\n"
            "Através de uma avaliação especial, podemos considerar:\n\n"
            "• 📊 Histórico de pagamentos\n"
            "• 💼 Estabilidade de renda\n"
            "• 🏠 Patrimônio declarado\n"
            "• 📈 Potencial de crescimento\n\n"
            "*Desejais iniciar a Avaliação do Oráculo?*",
            acao="aguardar_confirmacao",
            dados={"proximo_estado": "iniciar_avaliacao"}
        )

    def _iniciar_avaliacao(self, contexto: Dict[str, Any]) -> AgentResponse:
        """Inicia processo de avaliação"""
        valor = contexto.get("valor_solicitado", 0)

        return self.criar_resposta(
            f"🔮 **Avaliação Iniciada**\n\n"
            f"O Oráculo analisará vossa petição"
            f"{f' de **{valor:,.0f}** moedas de ouro' if valor else ''}.\n\n"
            f"**Primeira pergunta:**\n"
            f"Qual vossa ocupação principal?",
            acao="coletar_dados",
            dados={
                "etapa": "ocupacao",
                "valor_solicitado": valor,
                "proximo_estado": "avaliacao_dados"
            }
        )

    def _coletar_dados(self, mensagem: str, contexto: Dict[str, Any]) -> AgentResponse:
        """Coleta dados para avaliação"""
        etapa = contexto.get("etapa", "ocupacao")
        dados_coletados = contexto.get("dados_coletados", {})

        if etapa == "ocupacao":
            dados_coletados["ocupacao"] = mensagem
            return self.criar_resposta(
                "🔮 Registrado.\n\n"
                "**Há quantas luas exerceis esta atividade?**\n"
                "*(tempo em meses ou anos)*",
                acao="coletar_dados",
                dados={
                    "etapa": "tempo",
                    "dados_coletados": dados_coletados,
                    "proximo_estado": "avaliacao_dados"
                }
            )

        elif etapa == "tempo":
            dados_coletados["tempo_atividade"] = mensagem
            return self.criar_resposta(
                "🔮 Compreendido.\n\n"
                "**Qual vossa renda mensal aproximada?**\n"
                "*(em moedas de ouro)*",
                acao="coletar_dados",
                dados={
                    "etapa": "renda",
                    "dados_coletados": dados_coletados,
                    "proximo_estado": "avaliacao_dados"
                }
            )

        elif etapa == "renda":
            dados_coletados["renda"] = mensagem
            return self._emitir_resultado(contexto, dados_coletados)

        return self._explicar_processo()

    def _emitir_resultado(
        self,
        contexto: Dict[str, Any],
        dados: Dict[str, Any]
    ) -> AgentResponse:
        """Emite resultado da avaliação"""
        valor_solicitado = contexto.get("valor_solicitado", 5000)

        # Simulação de análise (em produção, usar modelo de ML)
        aprovado = random.random() > 0.25  # 75% aprovação
        percentual = random.uniform(0.7, 1.0) if aprovado else random.uniform(0.5, 0.7)
        valor_aprovado = int(valor_solicitado * percentual)

        if aprovado and percentual >= 0.95:
            return self.criar_resposta(
                f"🔮 **Visão do Oráculo - FAVORÁVEL**\n\n"
                f"✅ O Oráculo vê um futuro próspero!\n\n"
                f"Vossa petição de **{valor_solicitado:,.0f}** moedas "
                f"foi **APROVADA INTEGRALMENTE**.\n\n"
                f"*O Banco de Ferro confia em vós.*",
                acao="aprovado",
                dados={
                    "aprovado": True,
                    "valor_aprovado": valor_solicitado,
                    "dados_analise": dados
                }
            )
        elif aprovado:
            return self.criar_resposta(
                f"🔮 **Visão do Oráculo - PARCIALMENTE FAVORÁVEL**\n\n"
                f"⚠️ O Oráculo vê potencial, mas com ressalvas.\n\n"
                f"Valor solicitado: **{valor_solicitado:,.0f}** moedas\n"
                f"Valor aprovado: **{valor_aprovado:,.0f}** moedas\n\n"
                f"*Construa mais honra e o Banco aumentará vosso cofre.*",
                acao="aprovado_parcial",
                dados={
                    "aprovado": True,
                    "valor_aprovado": valor_aprovado,
                    "parcial": True
                }
            )
        else:
            return self.criar_resposta(
                f"🔮 **Visão do Oráculo - DESFAVORÁVEL**\n\n"
                f"❌ O Oráculo não vê condições favoráveis neste momento.\n\n"
                f"Sugerimos que fortaleçais vossa honra mercantil "
                f"antes de uma nova petição.\n\n"
                f"*O Banco de Ferro estará aqui quando estiverdes pronto.*",
                acao="negado",
                dados={
                    "aprovado": False,
                    "valor_solicitado": valor_solicitado
                }
            )
