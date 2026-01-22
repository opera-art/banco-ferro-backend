"""
Repositories - Acesso a dados do Banco de Ferro
"""

from .cliente_repo import ClienteRepository
from .peticao_repo import PeticaoRepository
from .transacao_repo import TransacaoRepository

__all__ = [
    "ClienteRepository",
    "PeticaoRepository",
    "TransacaoRepository"
]
