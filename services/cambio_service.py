"""
Câmbio Service - Lógica de cotações e câmbio
Cambista dos Mares
"""

from typing import Dict, Any, List, Optional
from datetime import datetime
import structlog

logger = structlog.get_logger()


class CambioService:
    """Service de câmbio - Cambista dos Mares"""

    # Cotações das moedas (em produção, buscar de API real como BCB)
    COTACOES = {
        "USD": {
            "nome_tematico": "Dragão de Ouro",
            "nome_real": "Dólar Americano",
            "valor": 5.12
        },
        "EUR": {
            "nome_tematico": "Moeda de Pentos",
            "nome_real": "Euro",
            "valor": 5.45
        },
        "GBP": {
            "nome_tematico": "Coroa do Norte",
            "nome_real": "Libra Esterlina",
            "valor": 6.28
        },
        "JPY": {
            "nome_tematico": "Moeda de Yi Ti",
            "nome_real": "Iene Japonês",
            "valor": 0.034
        },
        "ARS": {
            "nome_tematico": "Peso das Ilhas de Verão",
            "nome_real": "Peso Argentino",
            "valor": 0.005
        },
        "CHF": {
            "nome_tematico": "Franco de Volantis",
            "nome_real": "Franco Suíço",
            "valor": 5.89
        },
        "CAD": {
            "nome_tematico": "Moeda do Muro",
            "nome_real": "Dólar Canadense",
            "valor": 3.78
        }
    }

    # Aliases para busca
    ALIASES = {
        "DOLAR": "USD",
        "DOLLAR": "USD",
        "EURO": "EUR",
        "LIBRA": "GBP",
        "POUND": "GBP",
        "IENE": "JPY",
        "YEN": "JPY",
        "PESO": "ARS",
        "FRANCO": "CHF"
    }

    def listar_moedas(self) -> List[Dict[str, str]]:
        """Lista todas as moedas disponíveis"""
        return [
            {
                "codigo": codigo,
                "nome_tematico": info["nome_tematico"],
                "nome_real": info["nome_real"]
            }
            for codigo, info in self.COTACOES.items()
        ]

    def consultar_cotacao(self, moeda: str) -> Dict[str, Any]:
        """Consulta cotação de uma moeda específica"""
        moeda_upper = moeda.upper().strip()

        # Resolve alias
        if moeda_upper in self.ALIASES:
            moeda_upper = self.ALIASES[moeda_upper]

        if moeda_upper not in self.COTACOES:
            logger.warning("moeda_nao_encontrada", moeda=moeda)
            return {
                "erro": True,
                "message": f"O Cambista não reconhece esta moeda. Moedas disponíveis: {', '.join(self.COTACOES.keys())}"
            }

        info = self.COTACOES[moeda_upper]

        logger.info("cotacao_consultada", moeda=moeda_upper, valor=info["valor"])

        return {
            "moeda": moeda_upper,
            "nome": info["nome_tematico"],
            "valor": info["valor"],
            "unidade": "moedas de prata",
            "timestamp": datetime.now(),
            "message": f"1 {info['nome_tematico']} ({moeda_upper}) = {info['valor']:.2f} moedas de prata. Valores sujeitos às marés do comércio."
        }

    def converter(
        self,
        moeda_origem: str,
        moeda_destino: str,
        valor: float
    ) -> Dict[str, Any]:
        """Converte valor entre moedas"""
        origem = moeda_origem.upper()
        destino = moeda_destino.upper()

        # Resolve aliases
        if origem in self.ALIASES:
            origem = self.ALIASES[origem]
        if destino in self.ALIASES:
            destino = self.ALIASES[destino]

        if origem not in self.COTACOES or destino not in self.COTACOES:
            return {"erro": True, "message": "Moeda não reconhecida"}

        # Converte via moedas de prata (moeda base)
        valor_prata = valor * self.COTACOES[origem]["valor"]
        valor_destino = valor_prata / self.COTACOES[destino]["valor"]

        return {
            "origem": {
                "moeda": origem,
                "nome": self.COTACOES[origem]["nome_tematico"],
                "valor": valor
            },
            "destino": {
                "moeda": destino,
                "nome": self.COTACOES[destino]["nome_tematico"],
                "valor": round(valor_destino, 2)
            },
            "taxa_utilizada": round(self.COTACOES[origem]["valor"] / self.COTACOES[destino]["valor"], 4),
            "message": f"{valor:.2f} {self.COTACOES[origem]['nome_tematico']} = {valor_destino:.2f} {self.COTACOES[destino]['nome_tematico']}"
        }

    def detectar_moeda(self, texto: str) -> Optional[str]:
        """Detecta moeda mencionada no texto"""
        texto_upper = texto.upper()

        # Verifica código direto
        for codigo in self.COTACOES.keys():
            if codigo in texto_upper:
                return codigo

        # Verifica aliases
        for alias, codigo in self.ALIASES.items():
            if alias in texto_upper:
                return codigo

        return None
