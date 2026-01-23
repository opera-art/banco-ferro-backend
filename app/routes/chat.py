"""
Rotas de Chat - Banco de Ferro de Braavos
"""
import uuid
import logging
from typing import Optional

from fastapi import APIRouter, Request, Response, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from app.services.adk_proxy import adk_proxy
from app.middleware.rate_limit import limiter
from app.config import get_settings

settings = get_settings()
logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/chat", tags=["chat"])

# Cookie name para session tracking
SESSION_COOKIE = "bf_session"
USER_COOKIE = "bf_user"


class MessageRequest(BaseModel):
    """Request para enviar mensagem."""
    message: str = Field(..., min_length=1, max_length=4000)
    session_id: Optional[str] = None


class SessionResponse(BaseModel):
    """Response com dados da sessão."""
    user_id: str
    session_id: str


def get_or_create_user_id(request: Request, response: Response) -> str:
    """Obtém ou cria um user_id único para o visitante."""
    user_id = request.cookies.get(USER_COOKIE)

    if not user_id:
        user_id = f"visitor_{uuid.uuid4().hex[:12]}"
        response.set_cookie(
            key=USER_COOKIE,
            value=user_id,
            max_age=60 * 60 * 24 * 365,  # 1 ano
            httponly=True,
            samesite="lax"
        )

    return user_id


@router.post("/session", response_model=SessionResponse)
@limiter.limit(f"{settings.RATE_LIMIT_REQUESTS}/minute")
async def create_session(request: Request, response: Response):
    """
    Cria uma nova sessão de chat.
    Um user_id é gerado automaticamente para visitantes.
    """
    user_id = get_or_create_user_id(request, response)

    try:
        session_data = await adk_proxy.create_session(user_id)
        session_id = session_data.get("id")

        # Salva session_id no cookie
        response.set_cookie(
            key=SESSION_COOKIE,
            value=session_id,
            max_age=60 * 60 * 24 * 7,  # 7 dias
            httponly=True,
            samesite="lax"
        )

        logger.info(f"Nova sessão criada: user={user_id}, session={session_id}")

        return SessionResponse(user_id=user_id, session_id=session_id)

    except Exception as e:
        logger.error(f"Erro ao criar sessão: {e}")
        raise HTTPException(status_code=500, detail="Erro ao criar sessão")


@router.get("/session", response_model=SessionResponse)
@limiter.limit(f"{settings.RATE_LIMIT_REQUESTS}/minute")
async def get_current_session(request: Request, response: Response):
    """
    Obtém a sessão atual ou cria uma nova.
    """
    user_id = get_or_create_user_id(request, response)
    session_id = request.cookies.get(SESSION_COOKIE)

    # Verifica se sessão existe
    if session_id:
        session = await adk_proxy.get_session(user_id, session_id)
        if session:
            return SessionResponse(user_id=user_id, session_id=session_id)

    # Cria nova sessão se não existe
    try:
        session_data = await adk_proxy.create_session(user_id)
        session_id = session_data.get("id")

        response.set_cookie(
            key=SESSION_COOKIE,
            value=session_id,
            max_age=60 * 60 * 24 * 7,
            httponly=True,
            samesite="lax"
        )

        return SessionResponse(user_id=user_id, session_id=session_id)

    except Exception as e:
        logger.error(f"Erro ao obter/criar sessão: {e}")
        raise HTTPException(status_code=500, detail="Erro ao processar sessão")


@router.post("/message")
@limiter.limit(f"{settings.RATE_LIMIT_REQUESTS}/minute")
async def send_message(
    request: Request,
    response: Response,
    body: MessageRequest
):
    """
    Envia uma mensagem e retorna a resposta completa (sem streaming).
    """
    user_id = get_or_create_user_id(request, response)
    session_id = body.session_id or request.cookies.get(SESSION_COOKIE)

    if not session_id:
        raise HTTPException(status_code=400, detail="Sessão não encontrada. Crie uma sessão primeiro.")

    try:
        result = await adk_proxy.send_message(user_id, session_id, body.message)
        return result

    except Exception as e:
        logger.error(f"Erro ao enviar mensagem: {e}")
        raise HTTPException(status_code=500, detail="Erro ao processar mensagem")


@router.post("/message/stream")
@limiter.limit(f"{settings.RATE_LIMIT_REQUESTS}/minute")
async def send_message_stream(
    request: Request,
    response: Response,
    body: MessageRequest
):
    """
    Envia uma mensagem e retorna stream SSE com a resposta.
    Ideal para respostas em tempo real no frontend.
    """
    user_id = get_or_create_user_id(request, response)
    session_id = body.session_id or request.cookies.get(SESSION_COOKIE)

    if not session_id:
        raise HTTPException(status_code=400, detail="Sessão não encontrada. Crie uma sessão primeiro.")

    async def event_generator():
        try:
            async for event in adk_proxy.send_message_stream(user_id, session_id, body.message):
                yield event
        except Exception as e:
            logger.error(f"Erro no stream: {e}")
            yield f"data: {{'error': 'Erro ao processar mensagem'}}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no"  # Desabilita buffering no nginx
        }
    )


@router.get("/sessions")
@limiter.limit(f"{settings.RATE_LIMIT_REQUESTS}/minute")
async def list_sessions(request: Request, response: Response):
    """
    Lista todas as sessões do usuário atual.
    """
    user_id = get_or_create_user_id(request, response)

    try:
        sessions = await adk_proxy.list_sessions(user_id)
        return {"sessions": sessions}

    except Exception as e:
        logger.error(f"Erro ao listar sessões: {e}")
        raise HTTPException(status_code=500, detail="Erro ao listar sessões")


@router.get("/health")
async def health_check():
    """Health check do serviço de chat."""
    return {"status": "ok", "service": "chat"}
