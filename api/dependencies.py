"""
Dependencies - Injeção de dependências para routers
"""

from fastapi import Depends, HTTPException, Header
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Optional, Dict, Any

from database.connection import get_db
from security import verificar_token


async def get_current_cliente(
    authorization: Optional[str] = Header(None),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """
    Dependency para obter cliente autenticado.
    Extrai e valida token JWT do header Authorization.
    """
    if not authorization:
        raise HTTPException(
            status_code=401,
            detail="Token não fornecido. Faça login primeiro.",
            headers={"WWW-Authenticate": "Bearer"}
        )

    # Remove "Bearer " se presente
    token = authorization.replace("Bearer ", "").strip()

    if not token:
        raise HTTPException(
            status_code=401,
            detail="Token inválido.",
            headers={"WWW-Authenticate": "Bearer"}
        )

    # Verifica token
    payload = verificar_token(token)

    if not payload:
        raise HTTPException(
            status_code=401,
            detail="Sessão expirada. Faça login novamente.",
            headers={"WWW-Authenticate": "Bearer"}
        )

    cliente_id = payload.get("cliente_id")
    if not cliente_id:
        raise HTTPException(
            status_code=401,
            detail="Token malformado."
        )

    # Retorna dados do cliente do token
    return {
        "cliente_id": cliente_id,
        "nome": payload.get("nome"),
        "selo": payload.get("selo")
    }


async def get_optional_cliente(
    authorization: Optional[str] = Header(None)
) -> Optional[Dict[str, Any]]:
    """
    Dependency para obter cliente opcionalmente.
    Retorna None se não autenticado (sem erro).
    """
    if not authorization:
        return None

    token = authorization.replace("Bearer ", "").strip()
    if not token:
        return None

    payload = verificar_token(token)
    if not payload:
        return None

    return {
        "cliente_id": payload.get("cliente_id"),
        "nome": payload.get("nome"),
        "selo": payload.get("selo")
    }
