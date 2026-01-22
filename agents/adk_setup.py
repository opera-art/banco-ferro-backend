"""
ADK Setup - Configuração do Google Agent Development Kit
Banco de Ferro de Braavos
"""

import os
from typing import Optional
from google.adk.sessions import InMemorySessionService, DatabaseSessionService
from google.adk.runners import Runner
from google.adk.agents import Agent
import google.genai as genai

# Configuração do Gemini
GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY")

if GOOGLE_API_KEY:
    genai.configure(api_key=GOOGLE_API_KEY)


class ADKSessionManager:
    """Gerenciador de sessões do ADK"""

    _instance: Optional["ADKSessionManager"] = None

    def __init__(self):
        # Em produção, usar DatabaseSessionService com PostgreSQL
        self.session_service = InMemorySessionService()
        self.app_name = "banco_ferro_braavos"

    @classmethod
    def get_instance(cls) -> "ADKSessionManager":
        """Singleton para gerenciar sessões"""
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    async def criar_sessao(
        self,
        user_id: str,
        session_id: str,
        estado_inicial: dict = None
    ):
        """Cria nova sessão com estado inicial"""
        estado = estado_inicial or {}

        # Estado padrão
        estado.setdefault("autenticado", False)
        estado.setdefault("agente_atual", "guardiao")

        session = await self.session_service.create_session(
            app_name=self.app_name,
            user_id=user_id,
            session_id=session_id,
            state=estado
        )

        return session

    async def obter_sessao(self, user_id: str, session_id: str):
        """Obtém sessão existente"""
        return await self.session_service.get_session(
            app_name=self.app_name,
            user_id=user_id,
            session_id=session_id
        )

    async def obter_ou_criar_sessao(
        self,
        user_id: str,
        session_id: str,
        estado_inicial: dict = None
    ):
        """Obtém sessão existente ou cria nova"""
        session = await self.obter_sessao(user_id, session_id)

        if session is None:
            session = await self.criar_sessao(user_id, session_id, estado_inicial)

        return session

    async def atualizar_estado(
        self,
        session,
        state_delta: dict
    ):
        """Atualiza estado da sessão"""
        from google.adk.events import Event, EventActions
        from datetime import datetime

        event = Event(
            invocation_id=f"update_{datetime.now().timestamp()}",
            author="system",
            actions=EventActions(state_delta=state_delta)
        )

        await self.session_service.append_event(session, event)

        return await self.obter_sessao(
            session.user_id,
            session.id
        )


# Instância global
session_manager = ADKSessionManager.get_instance()
