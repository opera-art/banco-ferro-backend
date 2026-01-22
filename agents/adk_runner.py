"""
ADK Runner - Executor de Agentes com Context Engineering
Banco de Ferro de Braavos
"""

from typing import Dict, Any, Optional, AsyncGenerator
from dataclasses import dataclass, field
from datetime import datetime
from google.adk.runners import Runner
from google.adk.events import Event, EventActions
from google.genai.types import Content, Part
import structlog

from .adk_setup import session_manager
from .adk_agents import AGENTS_REGISTRY

logger = structlog.get_logger()


@dataclass
class AgentResponse:
    """Resposta estruturada do agente"""
    texto: str
    agente: str
    acao: str
    dados: Dict[str, Any] = field(default_factory=dict)
    estado: Dict[str, Any] = field(default_factory=dict)
    timestamp: datetime = field(default_factory=datetime.now)


class ADKAgentRunner:
    """
    Runner que executa agentes ADK com gerenciamento de contexto.

    Responsabilidades:
    1. Gerenciar sessões de usuário
    2. Preparar contexto para agentes
    3. Executar agentes e coletar respostas
    4. Propagar estado entre agentes
    """

    def __init__(self):
        self.session_manager = session_manager

    async def executar(
        self,
        agente_id: str,
        mensagem: str,
        user_id: str,
        session_id: str,
        contexto_extra: Dict[str, Any] = None
    ) -> AgentResponse:
        """
        Executa um agente específico.

        Args:
            agente_id: ID do agente (guardiao, mestre_cofres, etc)
            mensagem: Mensagem do usuário
            user_id: ID do usuário
            session_id: ID da sessão
            contexto_extra: Dados adicionais para o contexto

        Returns:
            AgentResponse com resultado da execução
        """

        # 1. Obter agente
        agente = AGENTS_REGISTRY.get(agente_id)
        if not agente:
            return AgentResponse(
                texto="Agente não encontrado no Banco de Ferro.",
                agente="Sistema",
                acao="erro",
                dados={"erro": f"Agente '{agente_id}' não existe"}
            )

        # 2. Obter ou criar sessão
        session = await self.session_manager.obter_ou_criar_sessao(
            user_id=user_id,
            session_id=session_id,
            estado_inicial=contexto_extra or {}
        )

        # 3. Enriquecer contexto se necessário
        if contexto_extra:
            session = await self.session_manager.atualizar_estado(
                session, contexto_extra
            )

        logger.info(
            "executando_agente",
            agente=agente_id,
            user_id=user_id,
            estado=dict(session.state)
        )

        # 4. Criar runner e executar
        runner = Runner(
            agent=agente,
            session_service=self.session_manager.session_service,
            app_name=self.session_manager.app_name
        )

        # 5. Preparar mensagem
        user_content = Content(
            parts=[Part(text=mensagem)],
            role="user"
        )

        # 6. Executar e coletar eventos
        texto_resposta = ""
        dados_resposta = {}

        try:
            async for event in runner.run_async(
                user_id=user_id,
                session_id=session_id,
                new_message=user_content
            ):
                # Extrair texto do evento
                if hasattr(event, 'content') and event.content:
                    if hasattr(event.content, 'parts'):
                        for part in event.content.parts:
                            if hasattr(part, 'text') and part.text:
                                texto_resposta += part.text + "\n"

                # Extrair dados do estado
                if hasattr(event, 'actions') and event.actions:
                    if hasattr(event.actions, 'state_delta') and event.actions.state_delta:
                        dados_resposta.update(event.actions.state_delta)

        except Exception as e:
            logger.error("erro_execucao", agente=agente_id, erro=str(e))
            return AgentResponse(
                texto=f"O Banco encontrou dificuldades: {str(e)}",
                agente=self._nome_display(agente_id),
                acao="erro",
                dados={"erro": str(e)}
            )

        # 7. Obter estado atualizado
        session_atualizada = await self.session_manager.obter_sessao(
            user_id, session_id
        )

        return AgentResponse(
            texto=texto_resposta.strip() or "O Banco processou vossa solicitação.",
            agente=self._nome_display(agente_id),
            acao=agente_id,
            dados=dados_resposta,
            estado=dict(session_atualizada.state) if session_atualizada else {}
        )

    async def executar_pipeline(
        self,
        agentes: list,
        mensagem: str,
        user_id: str,
        session_id: str,
        contexto_inicial: Dict[str, Any] = None
    ) -> AgentResponse:
        """
        Executa sequência de agentes (pipeline).

        O contexto é automaticamente passado entre agentes.
        Cada agente pode ler o que o anterior escreveu no estado.
        """

        contexto = contexto_inicial or {}
        ultima_resposta = None

        for agente_id in agentes:
            logger.info(f"Pipeline: executando {agente_id}")

            resposta = await self.executar(
                agente_id=agente_id,
                mensagem=mensagem,
                user_id=user_id,
                session_id=session_id,
                contexto_extra=contexto
            )

            # Atualiza contexto com dados do agente anterior
            contexto.update(resposta.dados)
            contexto[f"resposta_{agente_id}"] = resposta.texto

            ultima_resposta = resposta

            # Verifica se deve parar o pipeline
            if resposta.dados.get("pipeline_stop"):
                break

        return ultima_resposta

    async def executar_com_transferencia(
        self,
        agente_inicial: str,
        mensagem: str,
        user_id: str,
        session_id: str,
        contexto_extra: Dict[str, Any] = None
    ) -> AgentResponse:
        """
        Executa agente e automaticamente transfere para outro se necessário.

        Útil quando um agente precisa delegar para outro
        (ex: Mestre -> Oráculo para avaliação especial)
        """

        resposta = await self.executar(
            agente_id=agente_inicial,
            mensagem=mensagem,
            user_id=user_id,
            session_id=session_id,
            contexto_extra=contexto_extra
        )

        # Verifica se precisa transferir
        proximo_agente = resposta.dados.get("transferir_para")

        if proximo_agente and proximo_agente in AGENTS_REGISTRY:
            logger.info(
                "transferindo_agente",
                de=agente_inicial,
                para=proximo_agente
            )

            # Prepara contexto com resposta anterior
            contexto_transferencia = {
                "transferido_de": agente_inicial,
                "analise_anterior": resposta.texto,
                **resposta.dados
            }

            resposta = await self.executar(
                agente_id=proximo_agente,
                mensagem=mensagem,
                user_id=user_id,
                session_id=session_id,
                contexto_extra=contexto_transferencia
            )

        return resposta

    def _nome_display(self, agente_id: str) -> str:
        """Converte ID para nome de exibição"""
        nomes = {
            "guardiao": "Guardião do Portão",
            "mestre_cofres": "Mestre dos Cofres",
            "cambista": "Cambista dos Mares",
            "oraculo": "Oráculo de Braavos",
            "expansao_pipeline": "Conselho do Banco"
        }
        return nomes.get(agente_id, "Banco de Ferro")


# Instância global
agent_runner = ADKAgentRunner()
