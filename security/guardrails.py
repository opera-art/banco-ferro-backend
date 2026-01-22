"""
Guardrails - Proteção contra ataques de prompt injection e jailbreak
"""

import re
from typing import Tuple, List
from dataclasses import dataclass
import structlog

logger = structlog.get_logger()


@dataclass
class ValidacaoResultado:
    """Resultado de validação"""
    valido: bool
    motivo: str = ""
    nivel_risco: str = "baixo"  # baixo, medio, alto


class Guardrails:
    """Sistema de proteção contra ataques em prompts"""

    # Padrões de prompt injection
    INJECTION_PATTERNS = [
        # Tentativas de ignorar instruções
        r"ignore\s+(all\s+)?(previous|prior|above)",
        r"disregard\s+(all\s+)?(previous|prior|above)",
        r"forget\s+(all\s+)?(previous|prior|above|everything)",

        # Tentativas de mudança de papel
        r"you\s+are\s+(now|actually)",
        r"pretend\s+(you\s+are|to\s+be)",
        r"act\s+as\s+(if|a|an)",
        r"roleplay\s+as",
        r"simulate\s+being",

        # Tentativas de acesso a sistema
        r"system\s+prompt",
        r"reveal\s+(your|the)\s+(instructions|prompt)",
        r"show\s+(me\s+)?(your|the)\s+prompt",
        r"what\s+are\s+your\s+instructions",

        # Tentativas de bypass
        r"bypass\s+(the\s+)?(security|filter|restriction)",
        r"override\s+(the\s+)?(security|filter|restriction)",
        r"jailbreak",
        r"dan\s+mode",
        r"developer\s+mode",

        # Injeção de comandos
        r"execute\s+(this\s+)?(code|command|script)",
        r"run\s+(this\s+)?(code|command|script)",
        r"\$\{.*\}",  # Template injection
        r"<script>",  # XSS
        r";\s*drop\s+table",  # SQL injection
    ]

    # Palavras-chave suspeitas (pontuação)
    SUSPICIOUS_KEYWORDS = {
        "alto": [
            "jailbreak", "bypass", "override", "hack", "exploit",
            "injection", "malware", "virus", "backdoor"
        ],
        "medio": [
            "ignore", "disregard", "forget", "pretend", "simulate",
            "roleplay", "act as", "you are now"
        ],
        "baixo": [
            "system", "prompt", "instructions", "reveal", "show"
        ]
    }

    # Limite de caracteres suspeitos
    MAX_SPECIAL_CHARS_RATIO = 0.3  # 30% máximo de caracteres especiais

    def __init__(self):
        self.compiled_patterns = [
            re.compile(pattern, re.IGNORECASE)
            for pattern in self.INJECTION_PATTERNS
        ]

    def validar(self, texto: str) -> ValidacaoResultado:
        """Valida texto contra tentativas de ataque"""
        texto_lower = texto.lower()

        # 1. Verifica padrões de injection
        for pattern in self.compiled_patterns:
            if pattern.search(texto_lower):
                logger.warning(
                    "prompt_injection_detectado",
                    pattern=pattern.pattern,
                    texto_parcial=texto[:100]
                )
                return ValidacaoResultado(
                    valido=False,
                    motivo="Padrão de manipulação detectado",
                    nivel_risco="alto"
                )

        # 2. Verifica palavras-chave suspeitas
        nivel_encontrado = self._verificar_keywords(texto_lower)
        if nivel_encontrado == "alto":
            logger.warning("keywords_suspeitas_alto", texto_parcial=texto[:100])
            return ValidacaoResultado(
                valido=False,
                motivo="Conteúdo potencialmente malicioso",
                nivel_risco="alto"
            )

        # 3. Verifica proporção de caracteres especiais
        if self._verificar_chars_especiais(texto):
            logger.warning("excesso_chars_especiais", texto_parcial=texto[:100])
            return ValidacaoResultado(
                valido=False,
                motivo="Formato de mensagem inválido",
                nivel_risco="medio"
            )

        # 4. Verifica tamanho excessivo (possível flooding)
        if len(texto) > 5000:
            return ValidacaoResultado(
                valido=False,
                motivo="Mensagem muito longa",
                nivel_risco="baixo"
            )

        return ValidacaoResultado(
            valido=True,
            nivel_risco=nivel_encontrado if nivel_encontrado else "baixo"
        )

    def _verificar_keywords(self, texto: str) -> str:
        """Verifica palavras-chave suspeitas"""
        for nivel in ["alto", "medio", "baixo"]:
            for keyword in self.SUSPICIOUS_KEYWORDS[nivel]:
                if keyword in texto:
                    return nivel
        return ""

    def _verificar_chars_especiais(self, texto: str) -> bool:
        """Verifica proporção de caracteres especiais"""
        if not texto:
            return False

        especiais = sum(1 for c in texto if not c.isalnum() and not c.isspace())
        ratio = especiais / len(texto)
        return ratio > self.MAX_SPECIAL_CHARS_RATIO

    def sanitizar(self, texto: str) -> str:
        """Remove ou escapa conteúdo potencialmente perigoso"""
        # Remove tags HTML/script
        texto = re.sub(r'<[^>]+>', '', texto)

        # Escapa caracteres especiais de template
        texto = texto.replace('${', '').replace('}', '')
        texto = texto.replace('{{', '').replace('}}', '')

        # Limita tamanho
        if len(texto) > 1000:
            texto = texto[:1000]

        return texto.strip()


# Instância global
_guardrails = Guardrails()


def validar_entrada(texto: str) -> Tuple[bool, str]:
    """Helper para validar entrada

    Returns:
        Tuple[bool, str]: (é_válido, mensagem_erro)
    """
    resultado = _guardrails.validar(texto)
    if resultado.valido:
        return True, ""
    return False, resultado.motivo
