"""
API Layer - Endpoints do Banco de Ferro
"""

from . import routers
from .dependencies import get_current_cliente
from .middlewares import LoggingMiddleware

__all__ = [
    "routers",
    "get_current_cliente",
    "LoggingMiddleware"
]
