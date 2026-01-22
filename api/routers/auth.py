"""
Router de Autenticação - Guardião do Portão
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from database.connection import get_db
from schemas import (
    VerificarSeloRequest, VerificarSeloResponse,
    LoginRequest, LoginResponse
)
from services import AuthService

router = APIRouter()


@router.post("/verificar-selo", response_model=VerificarSeloResponse)
async def verificar_selo(
    request: VerificarSeloRequest,
    db: AsyncSession = Depends(get_db)
):
    """
    Verifica se um selo pessoal existe no Livro de Selos.

    **Agente:** Guardião do Portão

    - **selo**: Selo pessoal do cliente (CPF - 11 dígitos)
    """
    service = AuthService(db)
    resultado = await service.verificar_selo(request.selo)

    return VerificarSeloResponse(**resultado)


@router.post("/login", response_model=LoginResponse)
async def login(
    request: LoginRequest,
    db: AsyncSession = Depends(get_db)
):
    """
    Autentica cliente com selo e lua de nascimento.

    **Agente:** Guardião do Portão

    - **selo**: Selo pessoal do cliente
    - **lua_nascimento**: Data de nascimento (YYYY-MM-DD)

    Retorna token JWT para acesso aos demais endpoints.
    """
    service = AuthService(db)
    resultado = await service.autenticar(request.selo, request.lua_nascimento)

    if not resultado["sucesso"]:
        raise HTTPException(
            status_code=401,
            detail=resultado["message"]
        )

    return LoginResponse(**resultado)


@router.post("/logout")
async def logout(
    db: AsyncSession = Depends(get_db)
):
    """
    Encerra sessão do cliente.

    **Agente:** Guardião do Portão

    *Valar Morghulis*
    """
    return {
        "sucesso": True,
        "message": "⚔️ Valar Morghulis. O Banco de Ferro agradece vossa visita."
    }
