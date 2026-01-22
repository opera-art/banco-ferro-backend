"""
Agents Layer - Agentes Inteligentes do Banco de Ferro
Google ADK SDK + OpenRouter LLM
"""

# ADK Setup
from .adk_setup import session_manager, ADKSessionManager

# ADK Agents
from .adk_agents import (
    guardiao_agent,
    mestre_cofres_agent,
    cambista_agent,
    oraculo_agent,
    create_expansao_pipeline,
    create_atendimento_pipeline,
    AGENTS_REGISTRY,
    get_agent
)

# ADK Orchestrator
from .adk_orchestrator import orchestrator, ADKOrchestrator, OrchestrationResult

# ADK Runner
from .adk_runner import agent_runner, ADKAgentRunner, AgentResponse

# Legacy agents (fallback se ADK nao disponivel)
from .base import BaseAgent
from .orchestrator import AgentOrchestrator
from .guardiao import GuardiaoAgent
from .mestre_cofres import MestreCofresAgent
from .cambista import CambistaAgent
from .oraculo import OraculoAgent

__all__ = [
    # ADK
    "session_manager",
    "ADKSessionManager",
    "orchestrator",
    "ADKOrchestrator",
    "OrchestrationResult",
    "agent_runner",
    "ADKAgentRunner",
    "AgentResponse",
    "AGENTS_REGISTRY",
    "get_agent",
    # ADK Agents
    "guardiao_agent",
    "mestre_cofres_agent",
    "cambista_agent",
    "oraculo_agent",
    "create_expansao_pipeline",
    "create_atendimento_pipeline",
    # Legacy
    "BaseAgent",
    "AgentOrchestrator",
    "GuardiaoAgent",
    "MestreCofresAgent",
    "CambistaAgent",
    "OraculoAgent"
]
