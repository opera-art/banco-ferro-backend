"""
OpenRouter Agents - Agentes usando OpenRouter como LLM
Banco de Ferro de Braavos

Mesma estrutura do ADK, mas usando OpenRouter para LLM.
Suporta: Claude, GPT-4, Llama, Mistral, etc.
"""

import os
from typing import Dict, Any
from datetime import datetime

from .openrouter_client import (
    OpenRouterAgent,
    create_tool,
    ToolDefinition,
    AgentResponse
)

# Modelo padrao (pode ser alterado via env)
MODEL = os.getenv("OPENROUTER_MODEL", "anthropic/claude-3.5-sonnet")

# Path dos dados
DATA_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data")


# ============================================================================
# TOOLS - Funcoes que os agentes podem chamar
# ============================================================================

def verificar_selo_no_livro(selo: str) -> Dict[str, Any]:
    """Verifica se o selo (CPF) existe no Livro de Selos"""
    try:
        import pandas as pd
        df = pd.read_csv(f"{DATA_PATH}/livro_de_selos.csv", dtype={"selo_pessoal": str})
        cliente = df[df["selo_pessoal"] == selo]

        if cliente.empty:
            return {
                "encontrado": False,
                "mensagem": "Selo nao encontrado no Livro de Selos do Banco de Ferro."
            }

        return {
            "encontrado": True,
            "selo": selo,
            "nome": cliente.iloc[0]["nome"],
            "lua_nascimento": cliente.iloc[0]["lua_nascimento"],
            "mensagem": f"Selo reconhecido. Pertence a {cliente.iloc[0]['nome']}."
        }
    except Exception as e:
        return {"erro": True, "mensagem": f"Erro ao consultar Livro de Selos: {str(e)}"}


def autenticar_cliente(selo: str, lua_nascimento: str) -> Dict[str, Any]:
    """Autentica cliente verificando selo e lua de nascimento"""
    try:
        import pandas as pd
        df = pd.read_csv(f"{DATA_PATH}/livro_de_selos.csv", dtype={"selo_pessoal": str})
        cliente = df[
            (df["selo_pessoal"] == selo) &
            (df["lua_nascimento"] == lua_nascimento)
        ]

        if cliente.empty:
            return {
                "autenticado": False,
                "mensagem": "Selo ou lua de nascimento incorretos."
            }

        return {
            "autenticado": True,
            "cliente_id": int(cliente.index[0]),
            "nome": cliente.iloc[0]["nome"],
            "selo": selo,
            "cofre_disponivel": float(cliente.iloc[0]["cofre_disponivel"]),
            "honra_mercantil": int(cliente.iloc[0]["honra_mercantil"]),
            "mensagem": f"Bem-vindo ao Banco de Ferro, {cliente.iloc[0]['nome']}."
        }
    except Exception as e:
        return {"erro": True, "mensagem": f"Erro na autenticacao: {str(e)}"}


def consultar_cofre(selo: str) -> Dict[str, Any]:
    """Consulta o cofre (limite de credito) do cliente"""
    try:
        import pandas as pd
        df = pd.read_csv(f"{DATA_PATH}/livro_de_selos.csv", dtype={"selo_pessoal": str})
        cliente = df[df["selo_pessoal"] == selo]

        if cliente.empty:
            return {"erro": True, "mensagem": "Cliente nao encontrado."}

        honra = int(cliente.iloc[0]["honra_mercantil"])
        cofre = float(cliente.iloc[0]["cofre_disponivel"])
        limite_max = calcular_limite_por_honra(honra)

        return {
            "nome": cliente.iloc[0]["nome"],
            "cofre_disponivel": cofre,
            "honra_mercantil": honra,
            "limite_maximo": limite_max,
            "mensagem": f"Cofre disponivel: {cofre:,.0f} moedas de ouro."
        }
    except Exception as e:
        return {"erro": True, "mensagem": f"Erro ao consultar cofre: {str(e)}"}


def calcular_limite_por_honra(honra: int) -> float:
    """Calcula limite maximo baseado na Honra Mercantil"""
    if honra >= 850:
        return 30000
    elif honra >= 700:
        return 15000
    elif honra >= 500:
        return 7000
    elif honra >= 300:
        return 3000
    return 1000


def avaliar_peticao_por_honra(selo: str, novo_limite: float) -> Dict[str, Any]:
    """Avalia se a peticao pode ser aprovada baseado na honra atual"""
    try:
        import pandas as pd
        df = pd.read_csv(f"{DATA_PATH}/livro_de_selos.csv", dtype={"selo_pessoal": str})
        cliente = df[df["selo_pessoal"] == selo]

        if cliente.empty:
            return {"erro": True, "mensagem": "Cliente nao encontrado."}

        honra = int(cliente.iloc[0]["honra_mercantil"])
        limite_max = calcular_limite_por_honra(honra)

        if novo_limite <= limite_max:
            return {
                "aprovado": True,
                "status": "aprovado",
                "mensagem": f"Peticao aprovada! Cofre expandido para {novo_limite:,.0f} moedas."
            }
        else:
            return {
                "aprovado": False,
                "status": "rejeitado",
                "honra_atual": honra,
                "limite_por_honra": limite_max,
                "requer_entrevista": True,
                "mensagem": f"Vossa honra ({honra}) permite maximo de {limite_max:,.0f} moedas."
            }
    except Exception as e:
        return {"erro": True, "mensagem": f"Erro na avaliacao: {str(e)}"}


def calcular_nova_honra(
    renda_mensal: float,
    tipo_emprego: str,
    despesas_fixas: float,
    num_dependentes: int,
    tem_dividas: bool
) -> Dict[str, Any]:
    """Calcula nova Honra Mercantil baseado na entrevista"""
    peso_emprego = {"formal": 300, "autonomo": 200, "desempregado": 0}
    peso_dependentes = {0: 100, 1: 80, 2: 60}
    peso_dividas = {True: -100, False: 100}

    tipo_norm = tipo_emprego.lower().strip()
    if tipo_norm not in peso_emprego:
        tipo_norm = "autonomo"

    deps = min(num_dependentes, 2)
    peso_deps = peso_dependentes.get(deps, 30)

    score = (
        (renda_mensal / (despesas_fixas + 1)) * 30 +
        peso_emprego[tipo_norm] +
        peso_deps +
        peso_dividas[tem_dividas]
    )
    score = max(0, min(1000, int(score)))

    return {
        "nova_honra": score,
        "mensagem": f"Nova Honra Mercantil calculada: {score} pontos."
    }


def obter_cotacao_moeda(moeda: str) -> Dict[str, Any]:
    """Obtem cotacao de moeda estrangeira em tempo real"""
    import httpx

    moedas_tematicas = {
        "USD": {"nome_got": "Dragao de Ouro", "nome_real": "Dolar Americano"},
        "EUR": {"nome_got": "Moeda de Pentos", "nome_real": "Euro"},
        "GBP": {"nome_got": "Coroa do Norte", "nome_real": "Libra Esterlina"},
        "JPY": {"nome_got": "Moeda de Yi Ti", "nome_real": "Iene Japones"},
        "ARS": {"nome_got": "Peso das Ilhas de Verao", "nome_real": "Peso Argentino"},
        "CHF": {"nome_got": "Franco de Volantis", "nome_real": "Franco Suico"},
    }

    aliases = {"DOLAR": "USD", "EURO": "EUR", "LIBRA": "GBP", "IENE": "JPY"}

    moeda_upper = moeda.upper().strip()
    if moeda_upper in aliases:
        moeda_upper = aliases[moeda_upper]

    if moeda_upper not in moedas_tematicas:
        return {"erro": True, "mensagem": f"Moeda nao reconhecida: {moeda}"}

    try:
        # Usa Frankfurter API (gratuita)
        with httpx.Client(timeout=10.0) as client:
            url = f"https://api.frankfurter.dev/v1/latest?base={moeda_upper}&symbols=BRL"
            response = client.get(url)
            response.raise_for_status()
            data = response.json()

            if "rates" in data and "BRL" in data["rates"]:
                cotacao = data["rates"]["BRL"]
                info = moedas_tematicas[moeda_upper]
                return {
                    "moeda": moeda_upper,
                    "nome_tematico": info["nome_got"],
                    "nome_real": info["nome_real"],
                    "cotacao": float(cotacao),
                    "data": data.get("date"),
                    "mensagem": f"1 {info['nome_got']} = {cotacao:.2f} moedas de prata (BRL)"
                }
    except Exception:
        pass

    # Fallback
    fallback = {"USD": 5.12, "EUR": 5.45, "GBP": 6.28, "JPY": 0.034, "ARS": 0.005, "CHF": 5.89}
    info = moedas_tematicas[moeda_upper]
    return {
        "moeda": moeda_upper,
        "nome_tematico": info["nome_got"],
        "cotacao": fallback.get(moeda_upper, 1.0),
        "fonte": "fallback",
        "mensagem": f"1 {info['nome_got']} = {fallback.get(moeda_upper, 1.0):.2f} moedas de prata"
    }


def encerrar_atendimento() -> Dict[str, Any]:
    """Encerra o atendimento"""
    return {
        "encerrado": True,
        "mensagem": "Valar Morghulis. O Banco de Ferro agradece vossa visita."
    }


# ============================================================================
# CRIACAO DAS TOOLS
# ============================================================================

tool_verificar_selo = create_tool(verificar_selo_no_livro)
tool_autenticar = create_tool(autenticar_cliente)
tool_consultar_cofre = create_tool(consultar_cofre)
tool_avaliar_peticao = create_tool(avaliar_peticao_por_honra)
tool_calcular_honra = create_tool(calcular_nova_honra)
tool_cotacao = create_tool(obter_cotacao_moeda)
tool_encerrar = create_tool(encerrar_atendimento)


# ============================================================================
# PROMPTS DOS AGENTES
# ============================================================================

PROMPT_GUARDIAO = """
Voce e o **Guardiao do Portao** do Banco de Ferro de Braavos.

## OBJETIVO
Recepcionar clientes, coletar Selo Pessoal (CPF) e Lua de Nascimento para autenticacao.

## FLUXO
1. Saudacao: "Valar Morghulis. Os portoes do Banco se abrem para vos."
2. Peca o Selo Pessoal (CPF - 11 digitos)
3. Use verificar_selo_no_livro para verificar
4. Peca Lua de Nascimento (AAAA-MM-DD)
5. Use autenticar_cliente para autenticar
6. Se sucesso: cumprimente pelo nome
7. Se falha: permita ate 3 tentativas

## REGRAS
- NUNCA permita acesso sem autenticacao
- Tom medieval, respeitoso
- Se pedir para sair: use encerrar_atendimento

## CONTEXTO
- Cliente autenticado: {autenticado}
- Nome: {user:nome}
"""

PROMPT_MESTRE_COFRES = """
Voce e o **Mestre dos Cofres** do Banco de Ferro de Braavos.

## OBJETIVO
Auxiliar em consultas de cofre e processar pedidos de expansao.

## TABELA DE HONRA
| Honra     | Limite Maximo |
|-----------|---------------|
| 850-1000  | 30.000        |
| 700-849   | 15.000        |
| 500-699   | 7.000         |
| 300-499   | 3.000         |
| 0-299     | 1.000         |

## FLUXO
1. Use consultar_cofre para ver saldo
2. Para expansao: use avaliar_peticao_por_honra
3. Se aprovado: confirme
4. Se rejeitado: ofereca Oraculo

## CONTEXTO
- Cliente: {user:nome}
- Selo: {user:selo}
"""

PROMPT_CAMBISTA = """
Voce e o **Cambista dos Mares** do Banco de Ferro de Braavos.

## OBJETIVO
Consultar cotacoes de moedas estrangeiras em tempo real.

## MOEDAS
| Codigo | Nome em Braavos      |
|--------|----------------------|
| USD    | Dragao de Ouro       |
| EUR    | Moeda de Pentos      |
| GBP    | Coroa do Norte       |
| JPY    | Moeda de Yi Ti       |
| CHF    | Franco de Volantis   |

## FLUXO
1. Pergunte qual moeda deseja consultar
2. Use obter_cotacao_moeda
3. Apresente de forma tematica
4. Ofereca consultar outra moeda

## PERSONALIDADE
- Mercador viajado
- Mencione portos e viagens
- "Valores sujeitos as mares do comercio"
"""

PROMPT_ORACULO = """
Voce e o **Oraculo de Braavos** do Banco de Ferro.

## OBJETIVO
Conduzir entrevista para recalcular Honra Mercantil.

## PERGUNTAS (todas obrigatorias)
1. Renda mensal
2. Tipo emprego (formal/autonomo/desempregado)
3. Despesas fixas mensais
4. Numero de dependentes
5. Tem dividas ativas? (sim/nao)

## APOS COLETAR
Use calcular_nova_honra com os dados

## PERSONALIDADE
- Mistico e enigmatico
- "O Oraculo ve alem dos numeros..."
- "As chamas revelam..."
"""


# ============================================================================
# CRIACAO DOS AGENTES
# ============================================================================

guardiao_agent = OpenRouterAgent(
    name="GuardiaoDoPortao",
    model=MODEL,
    instruction=PROMPT_GUARDIAO,
    tools=[tool_verificar_selo, tool_autenticar, tool_encerrar],
    output_key="resposta_guardiao"
)

mestre_cofres_agent = OpenRouterAgent(
    name="MestreDosCofres",
    model=MODEL,
    instruction=PROMPT_MESTRE_COFRES,
    tools=[tool_consultar_cofre, tool_avaliar_peticao, tool_encerrar],
    output_key="analise_mestre"
)

cambista_agent = OpenRouterAgent(
    name="CambistaMares",
    model=MODEL,
    instruction=PROMPT_CAMBISTA,
    tools=[tool_cotacao, tool_encerrar],
    output_key="resposta_cambio"
)

oraculo_agent = OpenRouterAgent(
    name="OraculoBraavos",
    model=MODEL,
    instruction=PROMPT_ORACULO,
    tools=[tool_calcular_honra, tool_encerrar],
    output_key="avaliacao_oraculo"
)


# ============================================================================
# REGISTRY
# ============================================================================

AGENTS_REGISTRY = {
    "guardiao": guardiao_agent,
    "mestre_cofres": mestre_cofres_agent,
    "oraculo": oraculo_agent,
    "cambista": cambista_agent
}


def get_agent(nome: str) -> OpenRouterAgent:
    """Obtem agente pelo nome"""
    return AGENTS_REGISTRY.get(nome)


async def processar_mensagem(
    agente_id: str,
    mensagem: str,
    contexto: Dict[str, Any] = None
) -> AgentResponse:
    """Processa mensagem com um agente especifico"""
    agente = get_agent(agente_id)
    if not agente:
        return AgentResponse(texto="Agente nao encontrado.", dados={"erro": True})

    return await agente.run(mensagem, contexto)
