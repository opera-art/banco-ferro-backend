"""
JWT Handler - Gerenciamento de tokens JWT
"""

from datetime import datetime, timedelta
from typing import Optional, Dict, Any
from jose import jwt, JWTError
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import settings


class JWTHandler:
    """Gerenciador de tokens JWT"""

    def __init__(self):
        self.secret = settings.JWT_SECRET
        self.algorithm = settings.JWT_ALGORITHM
        self.expiration_hours = settings.JWT_EXPIRATION_HOURS

    def criar_token(self, dados: Dict[str, Any]) -> str:
        """Cria um novo token JWT"""
        payload = dados.copy()
        expira = datetime.utcnow() + timedelta(hours=self.expiration_hours)
        payload.update({
            "exp": expira,
            "iat": datetime.utcnow(),
            "type": "access"
        })
        return jwt.encode(payload, self.secret, algorithm=self.algorithm)

    def verificar_token(self, token: str) -> Optional[Dict[str, Any]]:
        """Verifica e decodifica um token JWT"""
        try:
            payload = jwt.decode(token, self.secret, algorithms=[self.algorithm])
            return payload
        except JWTError:
            return None

    def extrair_cliente_id(self, token: str) -> Optional[int]:
        """Extrai ID do cliente do token"""
        payload = self.verificar_token(token)
        if payload:
            return payload.get("cliente_id")
        return None

    def token_expirado(self, token: str) -> bool:
        """Verifica se token está expirado"""
        payload = self.verificar_token(token)
        if not payload:
            return True

        exp = payload.get("exp")
        if exp:
            return datetime.utcnow() > datetime.fromtimestamp(exp)
        return True


# Instância global
_jwt_handler = JWTHandler()


def criar_token(dados: Dict[str, Any]) -> str:
    """Helper para criar token"""
    return _jwt_handler.criar_token(dados)


def verificar_token(token: str) -> Optional[Dict[str, Any]]:
    """Helper para verificar token"""
    return _jwt_handler.verificar_token(token)
