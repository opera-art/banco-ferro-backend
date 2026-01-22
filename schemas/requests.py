"""
Request Schemas - DTOs de entrada
"""

from pydantic import BaseModel, Field, field_validator
from typing import Optional, Dict, Any
import re


class VerificarSeloRequest(BaseModel):
    """Request para verificar se selo existe"""
    selo: str = Field(..., min_length=11, max_length=11, description="Selo pessoal (CPF)")

    @field_validator('selo')
    @classmethod
    def validar_selo(cls, v: str) -> str:
        # Remove caracteres não numéricos
        selo_limpo = re.sub(r'\D', '', v)
        if len(selo_limpo) != 11:
            raise ValueError('Selo deve conter 11 dígitos')
        return selo_limpo


class LoginRequest(BaseModel):
    """Request de autenticação"""
    selo: str = Field(..., min_length=11, max_length=11, description="Selo pessoal")
    lua_nascimento: str = Field(..., description="Data de nascimento (YYYY-MM-DD)")

    @field_validator('selo')
    @classmethod
    def validar_selo(cls, v: str) -> str:
        selo_limpo = re.sub(r'\D', '', v)
        if len(selo_limpo) != 11:
            raise ValueError('Selo deve conter 11 dígitos')
        return selo_limpo

    @field_validator('lua_nascimento')
    @classmethod
    def validar_data(cls, v: str) -> str:
        # Aceita múltiplos formatos
        formatos = [
            r'^\d{4}-\d{2}-\d{2}$',  # YYYY-MM-DD
            r'^\d{2}/\d{2}/\d{4}$',  # DD/MM/YYYY
        ]
        if not any(re.match(fmt, v) for fmt in formatos):
            raise ValueError('Data deve estar no formato YYYY-MM-DD ou DD/MM/YYYY')
        return v


class ExpansaoRequest(BaseModel):
    """Request de expansão de cofre"""
    valor_solicitado: float = Field(..., gt=0, description="Valor solicitado em moedas de ouro")
    motivo: Optional[str] = Field(None, max_length=500, description="Motivo da solicitação")


class MensagemRequest(BaseModel):
    """Request de mensagem para o chat"""
    mensagem: str = Field(..., min_length=1, max_length=1000, description="Mensagem do usuário")
    contexto: Optional[Dict[str, Any]] = Field(default_factory=dict, description="Contexto da conversa")

    @field_validator('mensagem')
    @classmethod
    def limpar_mensagem(cls, v: str) -> str:
        return v.strip()


class AvaliacaoRequest(BaseModel):
    """Request para avaliação do Oráculo"""
    peticao_id: int = Field(..., description="ID da petição a avaliar")
    dados_adicionais: Optional[Dict[str, Any]] = Field(
        default_factory=dict,
        description="Dados adicionais para avaliação"
    )
