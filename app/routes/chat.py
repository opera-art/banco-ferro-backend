"""
Chat routes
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

# cookie config
SESSION_COOKIE = "bf_session"
USER_COOKIE = "bf_user"
COOKIE_MAX_AGE_YEAR = 60 * 60 * 24 * 365
COOKIE_MAX_AGE_WEEK = 60 * 60 * 24 * 7


class MessageRequest(BaseModel):
    """Message request body."""
    message: str = Field(..., min_length=1, max_length=4000)
    session_id: Optional[str] = None
    user_id: Optional[str] = None


class SessionResponse(BaseModel):
    """Session response body."""
    user_id: str
    session_id: str


def set_session_cookie(response: Response, session_id: str) -> None:
    """Set session cookie with standard config."""
    response.set_cookie(
        key=SESSION_COOKIE,
        value=session_id,
        max_age=COOKIE_MAX_AGE_WEEK,
        httponly=True,
        samesite="lax",
        secure=settings.SECURE_COOKIES
    )


def get_or_create_user_id(request: Request, response: Response) -> str:
    """Get or create a unique user id for the visitor."""
    user_id = request.cookies.get(USER_COOKIE)

    if not user_id:
        user_id = f"visitor_{uuid.uuid4().hex[:12]}"
        response.set_cookie(
            key=USER_COOKIE,
            value=user_id,
            max_age=COOKIE_MAX_AGE_YEAR,
            httponly=True,
            samesite="lax",
            secure=settings.SECURE_COOKIES
        )

    return user_id


@router.post("/session", response_model=SessionResponse)
@limiter.limit(f"{settings.RATE_LIMIT_REQUESTS}/minute")
async def create_session(request: Request, response: Response):
    """Create a new chat session."""
    user_id = get_or_create_user_id(request, response)

    try:
        session_data = await adk_proxy.create_session(user_id)
        session_id = session_data.get("id")

        if not session_id:
            logger.error("ADK returned session without ID")
            raise HTTPException(status_code=502, detail="Failed to create session")

        set_session_cookie(response, session_id)
        logger.info(f"New session created: user={user_id}, session={session_id}")

        return SessionResponse(user_id=user_id, session_id=session_id)

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to create session: {e}")
        raise HTTPException(status_code=500, detail="Failed to create session")


@router.get("/session", response_model=SessionResponse)
@limiter.limit(f"{settings.RATE_LIMIT_REQUESTS}/minute")
async def get_current_session(request: Request, response: Response):
    """Get current session or create a new one."""
    user_id = get_or_create_user_id(request, response)
    session_id = request.cookies.get(SESSION_COOKIE)

    # check if session exists
    if session_id:
        session = await adk_proxy.get_session(user_id, session_id)
        if session:
            return SessionResponse(user_id=user_id, session_id=session_id)

    # create new session
    try:
        session_data = await adk_proxy.create_session(user_id)
        session_id = session_data.get("id")

        if not session_id:
            logger.error("ADK returned session without ID")
            raise HTTPException(status_code=502, detail="Failed to create session")

        set_session_cookie(response, session_id)
        return SessionResponse(user_id=user_id, session_id=session_id)

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get or create session: {e}")
        raise HTTPException(status_code=500, detail="Failed to process session")


@router.post("/message")
@limiter.limit(f"{settings.RATE_LIMIT_REQUESTS}/minute")
async def send_message(
    request: Request,
    response: Response,
    body: MessageRequest
):
    """Send a message and get the complete response."""
    user_id = body.user_id or get_or_create_user_id(request, response)
    session_id = body.session_id or request.cookies.get(SESSION_COOKIE)

    if not session_id:
        raise HTTPException(status_code=400, detail="Session not found. Create a session first.")

    try:
        result = await adk_proxy.send_message(user_id, session_id, body.message)
        return result

    except Exception as e:
        logger.error(f"Failed to send message: {e}")
        raise HTTPException(status_code=500, detail="Failed to process message")


@router.post("/message/stream")
@limiter.limit(f"{settings.RATE_LIMIT_REQUESTS}/minute")
async def send_message_stream(
    request: Request,
    response: Response,
    body: MessageRequest
):
    """Send a message and get SSE stream response."""
    user_id = body.user_id or get_or_create_user_id(request, response)
    session_id = body.session_id or request.cookies.get(SESSION_COOKIE)

    if not session_id:
        raise HTTPException(status_code=400, detail="Session not found. Create a session first.")

    async def event_generator():
        try:
            async for event in adk_proxy.send_message_stream(user_id, session_id, body.message):
                yield event
        except Exception as e:
            logger.error(f"Stream error: {e}")
            yield f'data: {{"error": "Failed to process message"}}\n\n'

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no"
        }
    )


@router.get("/sessions")
@limiter.limit(f"{settings.RATE_LIMIT_REQUESTS}/minute")
async def list_sessions(request: Request, response: Response):
    """List all sessions for the current user."""
    user_id = get_or_create_user_id(request, response)

    try:
        sessions = await adk_proxy.list_sessions(user_id)
        return {"sessions": sessions}

    except Exception as e:
        logger.error(f"Failed to list sessions: {e}")
        raise HTTPException(status_code=500, detail="Failed to list sessions")


@router.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "ok", "service": "chat"}
