"""
ADK Orchestrator - Orquestrador de Agentes com Context Engineering
Banco de Ferro de Braavos
"""

import re
from typing import Dict, Any, Optional
from dataclasses import dataclass
from google.adk.runners import Runner
from google.adk.agents import LlmAgent
from google.genai.types import Content, Part
import structlog

from .adk_setup import session_manager
from .adk_agents import (
    guardiao_agent,
    mestre_cofres_agent,
    cambista_agent,
    oraculo_agent,
    expansao_pipeline,
    AGENTS_REGISTRY
)

logger = structlog.get_logger()


@dataclass
class OrchestrationResult:
    """Resultado da orquestração"""
    resposta: str
    agente: str
    acao: str
    estado_atualizado: Dict[str, Any]
    proximo_agente: Optional[str] = None


class ADKOrchestrator:
    """
    Orquestrador principal que:
    1. Detecta intenção da mensagem
    2. Roteia para agente correto
    3. Gerencia contexto entre agentes
    4. Executa pipelines multi-agente
    """

    # Keywords para roteamento
    INTENT_KEYWORDS = {
        "saudacao": ["olá", "ola", "oi", "bom dia", "boa tarde", "boa noite", "hello"],
        "despedida": ["tchau", "adeus", "encerrar", "sair", "valar morghulis", "logout"],
        "cofre": ["cofre", "saldo", "quanto tenho", "meu dinheiro", "meu ouro"],
        "expansao": ["expandir", "aumentar", "aumento", "limite", "mais credito", "quero mais"],
        "cambio": ["câmbio", "cambio", "dolar", "dólar", "euro", "libra", "cotação", "cotacao", "moeda"],
        "honra": ["honra", "score", "pontuação", "reputação", "minha honra"],
        "ajuda": ["ajuda", "help", "menu", "opções", "o que pode fazer"]
    }

    # Mapeamento intenção -> agente
    INTENT_TO_AGENT = {
        "saudacao": "guardiao",
        "despedida": "guardiao",
        "cofre": "mestre_cofres",
        "expansao": "expansao_pipeline",  # Pipeline completo
        "cambio": "cambista",
        "honra": "mestre_cofres",
        "ajuda": "guardiao"
    }

    def __init__(self):
        self.runners: Dict[str, Runner] = {}

    async def processar(
        self,
        mensagem: str,
        user_id: str,
        session_id: str,
        contexto_adicional: Dict[str, Any] = None
    ) -> OrchestrationResult:
        """
        Processa mensagem e orquestra agentes.

        1. Obtém/cria sessão
        2. Detecta intenção
        3. Prepara contexto
        4. Executa agente
        5. Atualiza estado
        6. Retorna resultado
        """

        # 1. Obter ou criar sessão
        session = await session_manager.obter_ou_criar_sessao(
            user_id=user_id,
            session_id=session_id,
            estado_inicial=contexto_adicional or {}
        )

        logger.info(
            "sessao_obtida",
            user_id=user_id,
            session_id=session_id,
            estado_atual=dict(session.state)
        )

        # 2. Detectar intenção
        intencao = self._detectar_intencao(mensagem)
        agente_id = self.INTENT_TO_AGENT.get(intencao, "mestre_cofres")

        logger.info(
            "intencao_detectada",
            mensagem=mensagem[:50],
            intencao=intencao,
            agente=agente_id
        )

        # 3. Preparar contexto (enriquecer estado)
        estado_enriquecido = await self._preparar_contexto(
            session=session,
            mensagem=mensagem,
            intencao=intencao
        )

        # Atualizar sessão com contexto enriquecido
        session = await session_manager.atualizar_estado(session, estado_enriquecido)

        # 4. Obter agente
        agente = AGENTS_REGISTRY.get(agente_id)

        if not agente:
            return OrchestrationResult(
                resposta="O Banco não compreende vossa solicitação.",
                agente="Sistema",
                acao="erro",
                estado_atualizado=dict(session.state)
            )

        # 5. Executar agente
        try:
            resultado = await self._executar_agente(
                agente=agente,
                session=session,
                mensagem=mensagem
            )
        except Exception as e:
            logger.error("erro_execucao_agente", erro=str(e))
            resultado = f"O Banco encontrou dificuldades. Erro: {str(e)}"

        # 6. Extrair resposta e atualizar estado
        resposta_texto = self._extrair_resposta(resultado)

        # Atualizar estado com resultado
        estado_final = {
            "ultima_mensagem": mensagem,
            "ultimo_agente": agente_id,
            "ultima_intencao": intencao,
            f"resposta_{agente_id}": resposta_texto[:500]  # Limita tamanho
        }

        session = await session_manager.atualizar_estado(session, estado_final)

        return OrchestrationResult(
            resposta=resposta_texto,
            agente=self._nome_agente_display(agente_id),
            acao=intencao,
            estado_atualizado=dict(session.state),
            proximo_agente=self._determinar_proximo_agente(intencao, session.state)
        )

    def _detectar_intencao(self, mensagem: str) -> str:
        """Detecta intenção baseada em keywords"""
        texto = mensagem.lower()

        for intencao, keywords in self.INTENT_KEYWORDS.items():
            if any(kw in texto for kw in keywords):
                return intencao

        # Detecta valores numéricos (possível expansão)
        if re.search(r'\d{3,}', texto):  # 3+ dígitos = valor monetário
            return "expansao"

        return "geral"

    async def _preparar_contexto(
        self,
        session,
        mensagem: str,
        intencao: str
    ) -> Dict[str, Any]:
        """Prepara e enriquece contexto para o agente"""

        contexto = {
            "mensagem_atual": mensagem,
            "intencao_detectada": intencao,
        }

        # Enriquecimentos específicos por intenção
        if intencao == "expansao":
            # Extrai valor da mensagem
            numeros = re.findall(r'[\d.]+', mensagem.replace('.', ''))
            if numeros:
                try:
                    contexto["valor_solicitado"] = float(numeros[0])
                except ValueError:
                    pass

            # Calcula limite se tiver honra
            honra = session.state.get("user:honra", 300)
            contexto["limite_por_honra"] = self._calcular_limite(honra)

        elif intencao == "cambio":
            # Detecta moeda mencionada
            moedas = ["usd", "eur", "gbp", "dolar", "euro", "libra"]
            for moeda in moedas:
                if moeda in mensagem.lower():
                    contexto["moeda_consulta"] = moeda.upper()
                    break

        return contexto

    def _calcular_limite(self, honra: int) -> float:
        """Calcula limite por honra"""
        if honra >= 850:
            return 30000
        elif honra >= 700:
            return 15000
        elif honra >= 500:
            return 7000
        elif honra >= 300:
            return 3000
        return 1000

    async def _executar_agente(
        self,
        agente,
        session,
        mensagem: str
    ) -> Any:
        """Executa agente com Runner"""

        # Criar runner para o agente
        runner = Runner(
            agent=agente,
            session_service=session_manager.session_service,
            app_name=session_manager.app_name
        )

        # Criar conteúdo da mensagem
        user_content = Content(
            parts=[Part(text=mensagem)],
            role="user"
        )

        # Executar e coletar eventos
        eventos = []
        async for event in runner.run_async(
            user_id=session.user_id,
            session_id=session.id,
            new_message=user_content
        ):
            eventos.append(event)
            logger.debug("evento_agente", evento=str(event)[:100])

        return eventos

    def _extrair_resposta(self, eventos) -> str:
        """Extrai texto da resposta dos eventos"""
        if not eventos:
            return "O Banco aguarda vossa solicitação."

        # Pega último evento com conteúdo
        for evento in reversed(eventos):
            if hasattr(evento, 'content') and evento.content:
                if hasattr(evento.content, 'parts'):
                    partes = [
                        p.text for p in evento.content.parts
                        if hasattr(p, 'text') and p.text
                    ]
                    if partes:
                        return "\n".join(partes)

        return "O Banco processou vossa solicitação."

    def _nome_agente_display(self, agente_id: str) -> str:
        """Converte ID para nome de exibição"""
        nomes = {
            "guardiao": "Guardião do Portão",
            "mestre_cofres": "Mestre dos Cofres",
            "cambista": "Cambista dos Mares",
            "oraculo": "Oráculo de Braavos",
            "expansao_pipeline": "Mestre dos Cofres"
        }
        return nomes.get(agente_id, "Banco de Ferro")

    def _determinar_proximo_agente(
        self,
        intencao: str,
        estado: Dict[str, Any]
    ) -> Optional[str]:
        """Determina se precisa transferir para outro agente"""

        # Se expansão foi negada pelo Mestre, vai para Oráculo
        if intencao == "expansao":
            if estado.get("requer_avaliacao"):
                return "oraculo"

        return None


# Instância global
orchestrator = ADKOrchestrator()
