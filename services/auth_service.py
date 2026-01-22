"""
Auth Service - Lógica de autenticação
Guardião do Portão
"""

from typing import Optional, Dict, Any
from sqlalchemy.ext.asyncio import AsyncSession
import structlog

from database.repositories import ClienteRepository
from security import criar_token, verificar_token

logger = structlog.get_logger()


class AuthService:
    """Service de autenticação - Guardião do Portão"""

    def __init__(self, session: AsyncSession):
        self.session = session
        self.cliente_repo = ClienteRepository(session)

    async def verificar_selo(self, selo: str) -> Dict[str, Any]:
        """Verifica se selo existe no Livro de Selos"""
        existe = await self.cliente_repo.verificar_selo_existe(selo)

        selo_parcial = f"{selo[:4]}***{selo[-2:]}"

        if existe:
            logger.info("selo_verificado", selo_parcial=selo_parcial)
            return {
                "existe": True,
                "selo_parcial": selo_parcial,
                "message": f"Selo {selo_parcial} reconhecido pelo Banco de Ferro."
            }
        else:
            logger.warning("selo_nao_encontrado", selo_parcial=selo_parcial)
            return {
                "existe": False,
                "selo_parcial": selo_parcial,
                "message": "O Banco de Ferro não reconhece este selo."
            }

    async def autenticar(self, selo: str, lua_nascimento: str) -> Dict[str, Any]:
        """Autentica cliente com selo e lua de nascimento"""
        cliente = await self.cliente_repo.autenticar(selo, lua_nascimento)

        if not cliente:
            logger.warning("autenticacao_falhou", selo_parcial=f"{selo[:4]}***")
            return {
                "sucesso": False,
                "token": None,
                "nome": None,
                "message": "Selo ou lua de nascimento incorretos. O Banco não abre suas portas."
            }

        # Cria token JWT
        token = criar_token({
            "cliente_id": cliente.id,
            "selo": cliente.selo_pessoal,
            "nome": cliente.nome
        })

        logger.info("autenticacao_sucesso", cliente_id=cliente.id, nome=cliente.nome)

        return {
            "sucesso": True,
            "token": token,
            "nome": cliente.nome,
            "message": f"Bem-vindo ao Banco de Ferro, {cliente.nome}. As portas se abrem para vós."
        }

    async def validar_sessao(self, token: str) -> Optional[Dict[str, Any]]:
        """Valida token de sessão"""
        payload = verificar_token(token)

        if not payload:
            return None

        cliente_id = payload.get("cliente_id")
        if not cliente_id:
            return None

        cliente = await self.cliente_repo.get_by_id(cliente_id)
        if not cliente or not cliente.ativo:
            return None

        return {
            "cliente_id": cliente.id,
            "nome": cliente.nome,
            "selo": cliente.selo_pessoal,
            "honra": cliente.honra_mercantil,
            "cofre": cliente.cofre_disponivel
        }

    async def logout(self, token: str) -> Dict[str, Any]:
        """Encerra sessão do cliente"""
        payload = verificar_token(token)

        if payload:
            logger.info("logout", cliente_id=payload.get("cliente_id"))

        return {
            "sucesso": True,
            "message": "Valar Morghulis. O Banco de Ferro agradece vossa visita."
        }
