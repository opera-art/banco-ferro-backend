"""
Response Schemas - DTOs de saída
"""

from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime


class VerificarSeloResponse(BaseModel):
    """Response da verificação de selo"""
    existe: bool
    selo_parcial: str = Field(..., description="Selo mascarado para exibição")
    message: str


class LoginResponse(BaseModel):
    """Response de autenticação"""
    sucesso: bool
    token: Optional[str] = None
    nome: Optional[str] = None
    message: str


class CofreResponse(BaseModel):
    """Response de consulta de cofre"""
    cofre_disponivel: float
    honra_mercantil: int
    limite_maximo: float
    message: str


class HonraResponse(BaseModel):
    """Response de consulta de honra"""
    honra: int
    classificacao: str
    limite_cofre: float
    message: str


class ExpansaoResponse(BaseModel):
    """Response de solicitação de expansão"""
    aprovado: bool
    valor_atual: float
    valor_solicitado: float
    valor_aprovado: Optional[float] = None
    motivo: str
    requer_avaliacao: bool = False
    peticao_id: Optional[int] = None


class MoedaInfo(BaseModel):
    """Informações de uma moeda"""
    codigo: str
    nome_tematico: str
    nome_real: str


class ListaMoedasResponse(BaseModel):
    """Response com lista de moedas"""
    moedas: List[MoedaInfo]


class CotacaoResponse(BaseModel):
    """Response de cotação de moeda"""
    moeda: str
    nome: str
    valor: float
    unidade: str = "moedas de prata"
    timestamp: datetime
    message: str


class MensagemResponse(BaseModel):
    """Response de mensagem do chat"""
    resposta: str
    agente: str
    acao: Optional[str] = None
    dados: Optional[Dict[str, Any]] = None
    timestamp: datetime = Field(default_factory=datetime.now)


class ClienteResponse(BaseModel):
    """Response com dados do cliente"""
    id: int
    nome: str
    selo_parcial: str
    cofre_disponivel: float
    honra_mercantil: int
    classificacao_honra: str

    class Config:
        from_attributes = True


class TransacaoResponse(BaseModel):
    """Response de transação"""
    id: int
    tipo: str
    descricao: str
    valor: Optional[float]
    agente: str
    criado_em: datetime

    class Config:
        from_attributes = True


class ErrorResponse(BaseModel):
    """Response de erro padrão"""
    erro: str
    codigo: str
    detalhes: Optional[Dict[str, Any]] = None
