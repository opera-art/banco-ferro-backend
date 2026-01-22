"""
Router de Crédito - Mestre dos Cofres
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Dict, Any

from database.connection import get_db
from schemas import CofreResponse, HonraResponse, ExpansaoRequest, ExpansaoResponse
from services import CreditoService
from api.dependencies import get_current_cliente

router = APIRouter()


@router.get("/cofre", response_model=CofreResponse)
async def consultar_cofre(
    cliente: Dict[str, Any] = Depends(get_current_cliente),
    db: AsyncSession = Depends(get_db)
):
    """
    Consulta o cofre disponível do cliente.

    **Agente:** Mestre dos Cofres

    Requer autenticação via token JWT.
    """
    service = CreditoService(db)
    resultado = await service.consultar_cofre(cliente["cliente_id"])

    if "erro" in resultado:
        raise HTTPException(status_code=404, detail=resultado["erro"])

    return CofreResponse(**resultado)


@router.get("/honra", response_model=HonraResponse)
async def consultar_honra(
    cliente: Dict[str, Any] = Depends(get_current_cliente),
    db: AsyncSession = Depends(get_db)
):
    """
    Consulta a honra mercantil do cliente.

    **Agente:** Mestre dos Cofres

    A Honra Mercantil determina o limite máximo de cofre.

    Classificações:
    - **Lendária** (850+): Até 30.000 moedas
    - **Excelente** (700-849): Até 15.000 moedas
    - **Boa** (500-699): Até 7.000 moedas
    - **Regular** (300-499): Até 3.000 moedas
    - **Baixa** (0-299): Até 1.000 moedas
    """
    service = CreditoService(db)
    resultado = await service.consultar_honra(cliente["cliente_id"])

    if "erro" in resultado:
        raise HTTPException(status_code=404, detail=resultado["erro"])

    return HonraResponse(**resultado)


@router.post("/expansao", response_model=ExpansaoResponse)
async def solicitar_expansao(
    request: ExpansaoRequest,
    cliente: Dict[str, Any] = Depends(get_current_cliente),
    db: AsyncSession = Depends(get_db)
):
    """
    Solicita expansão do cofre.

    **Agente:** Mestre dos Cofres

    - Se o valor estiver dentro do limite de honra: aprovação automática
    - Se exceder o limite: encaminhado para Avaliação do Oráculo

    **Parâmetros:**
    - **valor_solicitado**: Novo limite desejado (em moedas de ouro)
    - **motivo**: Motivo da solicitação (opcional)
    """
    service = CreditoService(db)
    resultado = await service.solicitar_expansao(
        cliente_id=cliente["cliente_id"],
        valor_solicitado=request.valor_solicitado,
        motivo=request.motivo
    )

    if "erro" in resultado:
        raise HTTPException(status_code=400, detail=resultado["erro"])

    return ExpansaoResponse(**resultado)
