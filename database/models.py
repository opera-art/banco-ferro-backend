"""
Database Models - Modelos ORM do Banco de Ferro
"""

from sqlalchemy import Column, Integer, String, Float, DateTime, Boolean, ForeignKey, Text
from sqlalchemy.orm import relationship
from datetime import datetime

from .connection import Base


class Cliente(Base):
    """Modelo de Cliente - Livro de Selos"""
    __tablename__ = "clientes"

    id = Column(Integer, primary_key=True, index=True)
    selo_pessoal = Column(String(11), unique=True, index=True, nullable=False)
    nome = Column(String(100), nullable=False)
    lua_nascimento = Column(String(10), nullable=False)  # YYYY-MM-DD
    cofre_disponivel = Column(Float, default=0)
    honra_mercantil = Column(Integer, default=300)
    ativo = Column(Boolean, default=True)
    criado_em = Column(DateTime, default=datetime.utcnow)
    atualizado_em = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relacionamentos
    peticoes = relationship("Peticao", back_populates="cliente")
    transacoes = relationship("Transacao", back_populates="cliente")
    sessoes = relationship("Sessao", back_populates="cliente")

    def __repr__(self):
        return f"<Cliente {self.nome} (Honra: {self.honra_mercantil})>"


class Sessao(Base):
    """Modelo de Sessão - Controle de tokens"""
    __tablename__ = "sessoes"

    id = Column(Integer, primary_key=True, index=True)
    cliente_id = Column(Integer, ForeignKey("clientes.id"), nullable=False)
    token = Column(String(500), unique=True, nullable=False)
    ativo = Column(Boolean, default=True)
    criado_em = Column(DateTime, default=datetime.utcnow)
    expira_em = Column(DateTime, nullable=False)

    # Relacionamentos
    cliente = relationship("Cliente", back_populates="sessoes")


class Peticao(Base):
    """Modelo de Petição - Solicitações de expansão de cofre"""
    __tablename__ = "peticoes"

    id = Column(Integer, primary_key=True, index=True)
    cliente_id = Column(Integer, ForeignKey("clientes.id"), nullable=False)
    valor_solicitado = Column(Float, nullable=False)
    valor_aprovado = Column(Float, nullable=True)
    status = Column(String(20), default="pendente")  # pendente, aprovada, negada, avaliacao
    motivo = Column(Text, nullable=True)
    agente_responsavel = Column(String(50), nullable=True)
    criado_em = Column(DateTime, default=datetime.utcnow)
    processado_em = Column(DateTime, nullable=True)

    # Relacionamentos
    cliente = relationship("Cliente", back_populates="peticoes")

    def __repr__(self):
        return f"<Peticao {self.id} - {self.status}>"


class Transacao(Base):
    """Modelo de Transação - Histórico de operações"""
    __tablename__ = "transacoes"

    id = Column(Integer, primary_key=True, index=True)
    cliente_id = Column(Integer, ForeignKey("clientes.id"), nullable=False)
    tipo = Column(String(30), nullable=False)  # consulta_cofre, expansao, cambio, etc
    descricao = Column(Text, nullable=True)
    valor = Column(Float, nullable=True)
    agente = Column(String(50), nullable=True)
    criado_em = Column(DateTime, default=datetime.utcnow)

    # Relacionamentos
    cliente = relationship("Cliente", back_populates="transacoes")


class TabelaHonra(Base):
    """Modelo de Tabela de Honra - Faixas de limite por honra"""
    __tablename__ = "tabela_honra"

    id = Column(Integer, primary_key=True, index=True)
    honra_min = Column(Integer, nullable=False)
    honra_max = Column(Integer, nullable=False)
    cofre_maximo = Column(Float, nullable=False)

    def __repr__(self):
        return f"<TabelaHonra {self.honra_min}-{self.honra_max}: {self.cofre_maximo}>"


class Cotacao(Base):
    """Modelo de Cotação - Histórico de cotações de câmbio"""
    __tablename__ = "cotacoes"

    id = Column(Integer, primary_key=True, index=True)
    moeda = Column(String(3), nullable=False)
    nome_tematico = Column(String(50), nullable=False)
    nome_real = Column(String(50), nullable=False)
    valor = Column(Float, nullable=False)
    atualizado_em = Column(DateTime, default=datetime.utcnow)
