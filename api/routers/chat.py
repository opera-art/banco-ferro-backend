"""
Router de Chat - Orquestrador de Agentes com Google ADK
Banco de Ferro de Braavos
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Dict, Any, Optional
from datetime import datetime
import os

from database.connection import get_db
from schemas import MensagemRequest, MensagemResponse
from api.dependencies import get_optional_cliente

router = APIRouter()

# Flag para usar ADK ou fallback
USE_ADK = os.getenv("USE_ADK", "true").lower() == "true"


@router.post("/mensagem", response_model=MensagemResponse)
async def processar_mensagem(
    request: MensagemRequest,
    cliente: Optional[Dict[str, Any]] = Depends(get_optional_cliente),
    db: AsyncSession = Depends(get_db)
):
    """
    Processa mensagem usando Google ADK com Context Engineering.

    **Fluxo:**
    1. Detecta intenção da mensagem
    2. Roteia para agente apropriado
    3. Contexto é compartilhado entre agentes automaticamente
    4. Agentes podem transferir para outros agentes

    **Agentes Disponíveis:**
    - **Guardião do Portão** - Autenticação e saudações
    - **Mestre dos Cofres** - Consultas e expansões de cofre
    - **Cambista dos Mares** - Cotações e câmbio
    - **Oráculo de Braavos** - Avaliações especiais

    **Context Engineering:**
    - Estado persiste entre mensagens na sessão
    - Agentes leem dados escritos por agentes anteriores
    - `output_key` salva resposta automaticamente no estado
    """

    # Identificadores de sessão
    user_id = str(cliente["cliente_id"]) if cliente else "anonimo"
    session_id = request.contexto.get("session_id", f"session_{user_id}") if request.contexto else f"session_{user_id}"

    # Contexto inicial com dados do cliente
    contexto_inicial = {}
    if cliente:
        contexto_inicial.update({
            "user:cliente_id": cliente["cliente_id"],
            "user:nome": cliente.get("nome", "Visitante"),
            "user:selo": cliente.get("selo"),
            "autenticado": True
        })

    # Mescla com contexto da requisição
    if request.contexto:
        contexto_inicial.update(request.contexto)

    if USE_ADK:
        # ════════════════════════════════════════════════════════════
        # EXECUÇÃO COM GOOGLE ADK
        # ════════════════════════════════════════════════════════════
        try:
            from agents import orchestrator

            resultado = await orchestrator.processar(
                mensagem=request.mensagem,
                user_id=user_id,
                session_id=session_id,
                contexto_adicional=contexto_inicial
            )

            return MensagemResponse(
                resposta=resultado.resposta,
                agente=resultado.agente,
                acao=resultado.acao,
                dados={
                    "estado": resultado.estado_atualizado,
                    "proximo_agente": resultado.proximo_agente
                },
                timestamp=datetime.now()
            )

        except ImportError as e:
            # ADK não disponível, usa fallback
            import structlog
            logger = structlog.get_logger()
            logger.warning("adk_import_erro", erro=str(e))
        except Exception as e:
            # Log erro mas tenta fallback
            import structlog
            logger = structlog.get_logger()
            logger.warning("adk_erro_fallback", erro=str(e))

    # ════════════════════════════════════════════════════════════
    # FALLBACK - Orquestrador simples sem ADK
    # ════════════════════════════════════════════════════════════
    from agents import AgentOrchestrator

    orchestrator_fallback = AgentOrchestrator()
    resultado = await orchestrator_fallback.processar(
        request.mensagem,
        contexto_inicial
    )

    return MensagemResponse(
        resposta=resultado.resposta,
        agente=resultado.agente,
        acao=resultado.acao,
        dados=resultado.dados,
        timestamp=datetime.now()
    )


@router.post("/mensagem/adk", response_model=MensagemResponse)
async def processar_mensagem_adk(
    request: MensagemRequest,
    cliente: Optional[Dict[str, Any]] = Depends(get_optional_cliente)
):
    """
    Endpoint dedicado para processamento com Google ADK.

    Força uso do ADK mesmo se fallback estiver configurado.
    Útil para testes e desenvolvimento.
    """
    from agents import orchestrator

    user_id = str(cliente["cliente_id"]) if cliente else "anonimo"
    session_id = request.contexto.get("session_id", f"session_{user_id}") if request.contexto else f"session_{user_id}"

    contexto = {}
    if cliente:
        contexto.update({
            "user:cliente_id": cliente["cliente_id"],
            "user:nome": cliente.get("nome"),
            "autenticado": True
        })
    if request.contexto:
        contexto.update(request.contexto)

    resultado = await orchestrator.processar(
        mensagem=request.mensagem,
        user_id=user_id,
        session_id=session_id,
        contexto_adicional=contexto
    )

    return MensagemResponse(
        resposta=resultado.resposta,
        agente=resultado.agente,
        acao=resultado.acao,
        dados={
            "estado": resultado.estado_atualizado,
            "proximo_agente": resultado.proximo_agente,
            "usando_adk": True
        },
        timestamp=datetime.now()
    )


@router.get("/agentes")
async def listar_agentes():
    """
    Lista todos os agentes disponíveis e suas responsabilidades.
    """
    return {
        "agentes": [
            {
                "id": "guardiao",
                "nome": "Guardião do Portão",
                "descricao": "Autenticação, saudações e despedidas",
                "keywords": ["olá", "tchau", "valar morghulis"]
            },
            {
                "id": "mestre_cofres",
                "nome": "Mestre dos Cofres",
                "descricao": "Consultas de cofre, honra e expansões",
                "keywords": ["cofre", "saldo", "limite", "honra", "expandir"]
            },
            {
                "id": "cambista",
                "nome": "Cambista dos Mares",
                "descricao": "Cotações e câmbio de moedas",
                "keywords": ["câmbio", "dólar", "euro", "cotação"]
            },
            {
                "id": "oraculo",
                "nome": "Oráculo de Braavos",
                "descricao": "Avaliações especiais de crédito",
                "keywords": ["avaliar", "oráculo", "análise"]
            }
        ],
        "pipelines": [
            {
                "id": "expansao_pipeline",
                "nome": "Pipeline de Expansão",
                "descricao": "Mestre dos Cofres → Oráculo (se necessário)",
                "agentes": ["mestre_cofres", "oraculo"]
            }
        ],
        "context_engineering": {
            "session_state": "Estado persiste entre mensagens",
            "output_key": "Respostas são salvas automaticamente no estado",
            "state_delta": "Mudanças são propagadas via eventos",
            "prefixos": {
                "user:": "Persiste entre sessões do usuário",
                "temp:": "Descartado após cada turno",
                "(sem prefixo)": "Persiste na sessão atual"
            }
        }
    }


@router.get("/sessao/{session_id}")
async def obter_estado_sessao(
    session_id: str,
    cliente: Optional[Dict[str, Any]] = Depends(get_optional_cliente)
):
    """
    Obtém estado atual da sessão (debug/desenvolvimento).

    Mostra o Session State completo com todas as variáveis
    que os agentes estão usando para Context Engineering.
    """
    from agents import session_manager

    user_id = str(cliente["cliente_id"]) if cliente else "anonimo"

    session = await session_manager.obter_sessao(user_id, session_id)

    if not session:
        raise HTTPException(status_code=404, detail="Sessão não encontrada")

    return {
        "session_id": session.id,
        "user_id": session.user_id,
        "estado": dict(session.state),
        "context_engineering": {
            "descricao": "Estado compartilhado entre todos os agentes",
            "prefixos": {
                "user:*": "Dados persistentes do usuário",
                "temp:*": "Dados temporários (descartados após turno)",
                "outros": "Dados da sessão atual"
            }
        }
    }
