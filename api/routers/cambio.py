"""
Router de Câmbio - Cambista dos Mares
"""

from fastapi import APIRouter, HTTPException
from datetime import datetime

from schemas import ListaMoedasResponse, MoedaInfo, CotacaoResponse
from services import CambioService

router = APIRouter()

# Instância do service (não precisa de DB)
cambio_service = CambioService()


@router.get("/moedas", response_model=ListaMoedasResponse)
async def listar_moedas():
    """
    Lista todas as moedas disponíveis para câmbio.

    **Agente:** Cambista dos Mares

    Não requer autenticação.
    """
    moedas = cambio_service.listar_moedas()

    return ListaMoedasResponse(
        moedas=[MoedaInfo(**m) for m in moedas]
    )


@router.get("/cotacao/{moeda}", response_model=CotacaoResponse)
async def consultar_cotacao(moeda: str):
    """
    Consulta cotação de uma moeda específica.

    **Agente:** Cambista dos Mares

    **Parâmetros:**
    - **moeda**: Código da moeda (USD, EUR, GBP, etc.) ou nome (dolar, euro, libra)

    Moedas disponíveis:
    - **USD** - Dragão de Ouro (Dólar Americano)
    - **EUR** - Moeda de Pentos (Euro)
    - **GBP** - Coroa do Norte (Libra Esterlina)
    - **JPY** - Moeda de Yi Ti (Iene)
    - **ARS** - Peso das Ilhas de Verão (Peso Argentino)
    """
    resultado = cambio_service.consultar_cotacao(moeda)

    if resultado.get("erro"):
        raise HTTPException(
            status_code=404,
            detail=resultado["message"]
        )

    return CotacaoResponse(
        moeda=resultado["moeda"],
        nome=resultado["nome"],
        valor=resultado["valor"],
        unidade=resultado["unidade"],
        timestamp=resultado["timestamp"],
        message=resultado["message"]
    )


@router.get("/converter/{origem}/{destino}/{valor}")
async def converter_moedas(origem: str, destino: str, valor: float):
    """
    Converte valor entre duas moedas.

    **Agente:** Cambista dos Mares

    **Parâmetros:**
    - **origem**: Moeda de origem
    - **destino**: Moeda de destino
    - **valor**: Valor a converter

    Exemplo: `/cambio/converter/USD/EUR/100`
    """
    if valor <= 0:
        raise HTTPException(
            status_code=400,
            detail="O valor deve ser maior que zero."
        )

    resultado = cambio_service.converter(origem, destino, valor)

    if resultado.get("erro"):
        raise HTTPException(
            status_code=404,
            detail=resultado["message"]
        )

    return resultado
