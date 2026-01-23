"""
Proxy para o ADK Server - Banco de Ferro
Todas as chamadas ao ADK passam por aqui para esconder URLs/credenciais do frontend.
"""
import httpx
import json
import logging
from typing import AsyncGenerator

from app.config import get_settings

settings = get_settings()
logger = logging.getLogger(__name__)


class ADKProxy:
    """Proxy assíncrono para o ADK Server."""

    def __init__(self):
        self.base_url = settings.ADK_URL
        self.app_name = settings.ADK_APP_NAME
        self.timeout = settings.ADK_TIMEOUT

    async def create_session(self, user_id: str) -> dict:
        """Cria uma nova sessão no ADK."""
        url = f"{self.base_url}/apps/{self.app_name}/users/{user_id}/sessions"

        async with httpx.AsyncClient(timeout=self.timeout) as client:
            response = await client.post(url, json={})
            response.raise_for_status()
            return response.json()

    async def get_session(self, user_id: str, session_id: str) -> dict | None:
        """Obtém uma sessão existente."""
        url = f"{self.base_url}/apps/{self.app_name}/users/{user_id}/sessions/{session_id}"

        async with httpx.AsyncClient(timeout=self.timeout) as client:
            try:
                response = await client.get(url)
                if response.status_code == 404:
                    return None
                response.raise_for_status()
                return response.json()
            except httpx.HTTPStatusError as e:
                if e.response.status_code == 404:
                    return None
                raise

    async def list_sessions(self, user_id: str) -> list[dict]:
        """Lista todas as sessões de um usuário."""
        url = f"{self.base_url}/apps/{self.app_name}/users/{user_id}/sessions"

        async with httpx.AsyncClient(timeout=self.timeout) as client:
            response = await client.get(url)
            response.raise_for_status()
            return response.json()

    async def send_message_stream(
        self,
        user_id: str,
        session_id: str,
        message: str
    ) -> AsyncGenerator[str, None]:
        """
        Envia mensagem e retorna stream SSE de resposta.
        O ADK retorna eventos SSE que são repassados ao frontend.
        """
        url = f"{self.base_url}/run_sse"

        payload = {
            "app_name": self.app_name,
            "user_id": user_id,
            "session_id": session_id,
            "new_message": {
                "role": "user",
                "parts": [{"text": message}]
            },
            "streaming": True
        }

        async with httpx.AsyncClient(timeout=None) as client:
            async with client.stream(
                "POST",
                url,
                json=payload,
                headers={"Accept": "text/event-stream"}
            ) as response:
                response.raise_for_status()

                async for line in response.aiter_lines():
                    if line:
                        yield line + "\n"

    async def send_message(
        self,
        user_id: str,
        session_id: str,
        message: str
    ) -> dict:
        """Envia mensagem sem streaming (resposta completa)."""
        url = f"{self.base_url}/run"

        payload = {
            "app_name": self.app_name,
            "user_id": user_id,
            "session_id": session_id,
            "new_message": {
                "role": "user",
                "parts": [{"text": message}]
            },
            "streaming": False
        }

        async with httpx.AsyncClient(timeout=self.timeout) as client:
            response = await client.post(url, json=payload)
            response.raise_for_status()
            return response.json()


# Instância singleton
adk_proxy = ADKProxy()
