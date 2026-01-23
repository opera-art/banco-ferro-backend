"""
ADK server proxy
All ADK calls go through here to hide urls and credentials from frontend.
"""
import httpx
import logging
from typing import AsyncGenerator
from urllib.parse import quote

from app.config import get_settings

settings = get_settings()
logger = logging.getLogger(__name__)


def sanitize_id(value: str) -> str:
    """URL encode ID to prevent path traversal."""
    if not value:
        return ""
    return quote(str(value), safe="")


class ADKProxy:
    """Async proxy for the ADK server."""

    def __init__(self):
        self.base_url = settings.ADK_URL
        self.app_name = settings.ADK_APP_NAME
        self.timeout = settings.ADK_TIMEOUT
        # granular timeout for streaming (llms can be slow between chunks)
        self.stream_timeout = httpx.Timeout(
            connect=10.0,
            read=300.0,
            write=10.0,
            pool=5.0
        )

    async def create_session(self, user_id: str) -> dict:
        """Create a new session in ADK."""
        url = f"{self.base_url}/apps/{self.app_name}/users/{sanitize_id(user_id)}/sessions"

        async with httpx.AsyncClient(timeout=self.timeout) as client:
            response = await client.post(url, json={})
            response.raise_for_status()
            return response.json()

    async def get_session(self, user_id: str, session_id: str) -> dict | None:
        """Get an existing session."""
        url = f"{self.base_url}/apps/{self.app_name}/users/{sanitize_id(user_id)}/sessions/{sanitize_id(session_id)}"

        async with httpx.AsyncClient(timeout=self.timeout) as client:
            response = await client.get(url)
            if response.status_code == 404:
                return None
            response.raise_for_status()
            return response.json()

    async def list_sessions(self, user_id: str) -> list[dict]:
        """List all sessions for a user."""
        url = f"{self.base_url}/apps/{self.app_name}/users/{sanitize_id(user_id)}/sessions"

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
        """Send message and return SSE stream response."""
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

        async with httpx.AsyncClient(timeout=self.stream_timeout) as client:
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
        """Send message without streaming (complete response)."""
        url = f"{self.base_url}/run"

        payload = {
            "app_name": self.app_name,
            "user_id": user_id,
            "session_id": session_id,
            "new_message": {
                "role": "user",
                "parts": [{"text": message}]
            }
        }

        async with httpx.AsyncClient(timeout=self.timeout) as client:
            response = await client.post(url, json=payload)
            response.raise_for_status()
            return response.json()


# singleton instance
adk_proxy = ADKProxy()
