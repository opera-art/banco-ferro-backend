"""
ADK Agents - Agentes usando Google ADK
Banco de Ferro de Braavos

Baseado no Desafio Técnico: Agente Bancário Inteligente
Temática: Game of Thrones - Banco de Ferro de Braavos

Suporta múltiplos providers de LLM via LiteLLM:
- OpenRouter (Claude, GPT-4, Llama, etc.)
- Google Gemini (fallback)
"""

from google.adk.agents import LlmAgent, SequentialAgent, LoopAgent
from google.adk.tools import FunctionTool
from google.adk.models.lite_llm import LiteLlm
from typing import Dict, Any, Optional, Union
from datetime import datetime
import pandas as pd
import os

# ════════════════════════════════════════════════════════════════════════════
# CONFIGURAÇÃO DO MODELO LLM
# ════════════════════════════════════════════════════════════════════════════

# OpenRouter config
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")
OPENROUTER_MODEL = os.getenv("OPENROUTER_MODEL", "anthropic/claude-3.5-sonnet")
OPENROUTER_BASE_URL = os.getenv("OPENROUTER_BASE_URL", "https://openrouter.ai/api/v1")

# Gemini fallback
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.0-flash")


def get_llm_model() -> Union[LiteLlm, str]:
    """
    Retorna o modelo LLM configurado.
    Prioriza OpenRouter se a chave estiver configurada,
    caso contrário usa Gemini como fallback.
    """
    if OPENROUTER_API_KEY:
        # Usa OpenRouter via LiteLLM
        return LiteLlm(
            model=f"openrouter/{OPENROUTER_MODEL}",
            api_key=OPENROUTER_API_KEY,
            api_base=OPENROUTER_BASE_URL
        )
    else:
        # Fallback para Gemini
        return GEMINI_MODEL


# Modelo usado por todos os agentes
MODEL = get_llm_model()

# Paths dos arquivos CSV
DATA_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data")


# ════════════════════════════════════════════════════════════════════════════
# TOOLS - Ferramentas que os agentes podem chamar
# ════════════════════════════════════════════════════════════════════════════


def verificar_selo_no_livro(selo: str) -> Dict[str, Any]:
    """
    Verifica se o selo (CPF) existe no Livro de Selos (clientes.csv).
    Tool do Guardião do Portão.
    """
    try:
        df = pd.read_csv(f"{DATA_PATH}/livro_de_selos.csv", dtype={"selo_pessoal": str})
        cliente = df[df["selo_pessoal"] == selo]

        if cliente.empty:
            return {
                "encontrado": False,
                "mensagem": "Selo não encontrado no Livro de Selos do Banco de Ferro."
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
    """
    Autentica cliente verificando selo e lua de nascimento.
    Tool do Guardião do Portão.
    """
    try:
        df = pd.read_csv(f"{DATA_PATH}/livro_de_selos.csv", dtype={"selo_pessoal": str})
        cliente = df[
            (df["selo_pessoal"] == selo) &
            (df["lua_nascimento"] == lua_nascimento)
        ]

        if cliente.empty:
            return {
                "autenticado": False,
                "mensagem": "Selo ou lua de nascimento incorretos. O Banco não reconhece esta identidade."
            }

        return {
            "autenticado": True,
            "cliente_id": int(cliente.index[0]),
            "nome": cliente.iloc[0]["nome"],
            "selo": selo,
            "cofre_disponivel": float(cliente.iloc[0]["cofre_disponivel"]),
            "honra_mercantil": int(cliente.iloc[0]["honra_mercantil"]),
            "mensagem": f"Identidade confirmada. Bem-vindo ao Banco de Ferro, {cliente.iloc[0]['nome']}."
        }
    except Exception as e:
        return {"erro": True, "mensagem": f"Erro na autenticação: {str(e)}"}


def consultar_cofre(selo: str) -> Dict[str, Any]:
    """
    Consulta o cofre (limite de crédito) do cliente.
    Tool do Mestre dos Cofres.
    """
    try:
        df = pd.read_csv(f"{DATA_PATH}/livro_de_selos.csv", dtype={"selo_pessoal": str})
        cliente = df[df["selo_pessoal"] == selo]

        if cliente.empty:
            return {"erro": True, "mensagem": "Cliente não encontrado."}

        honra = int(cliente.iloc[0]["honra_mercantil"])
        cofre = float(cliente.iloc[0]["cofre_disponivel"])

        # Calcula limite máximo baseado na honra
        limite_max = calcular_limite_por_honra(honra)

        return {
            "nome": cliente.iloc[0]["nome"],
            "cofre_disponivel": cofre,
            "honra_mercantil": honra,
            "limite_maximo": limite_max,
            "mensagem": f"Cofre disponível: {cofre:,.0f} moedas de ouro. Limite máximo por honra: {limite_max:,.0f}."
        }
    except Exception as e:
        return {"erro": True, "mensagem": f"Erro ao consultar cofre: {str(e)}"}


def calcular_limite_por_honra(honra: int) -> float:
    """
    Calcula limite máximo baseado na Honra Mercantil.
    Consulta tabela_de_honra.csv (score_limite.csv no desafio).
    """
    try:
        df = pd.read_csv(f"{DATA_PATH}/tabela_de_honra.csv")
        faixa = df[(df["honra_min"] <= honra) & (df["honra_max"] >= honra)]

        if faixa.empty:
            return 1000.0

        return float(faixa.iloc[0]["cofre_maximo"])
    except:
        # Fallback se arquivo não existir
        if honra >= 850:
            return 30000
        elif honra >= 700:
            return 15000
        elif honra >= 500:
            return 7000
        elif honra >= 300:
            return 3000
        return 1000


def registrar_peticao_expansao(
    selo: str,
    limite_atual: float,
    novo_limite: float,
    status: str = "pendente"
) -> Dict[str, Any]:
    """
    Registra petição de expansão de cofre no arquivo CSV.
    Tool do Mestre dos Cofres.
    """
    try:
        arquivo = f"{DATA_PATH}/peticoes_expansao.csv"

        nova_peticao = {
            "selo_cliente": selo,
            "data_hora_solicitacao": datetime.now().isoformat(),
            "limite_atual": limite_atual,
            "novo_limite_solicitado": novo_limite,
            "status_pedido": status
        }

        # Cria ou adiciona ao arquivo
        try:
            df = pd.read_csv(arquivo)
            df = pd.concat([df, pd.DataFrame([nova_peticao])], ignore_index=True)
        except FileNotFoundError:
            df = pd.DataFrame([nova_peticao])

        df.to_csv(arquivo, index=False)

        return {
            "registrado": True,
            "peticao_id": len(df) - 1,
            "status": status,
            "mensagem": f"Petição registrada com status: {status}"
        }
    except Exception as e:
        return {"erro": True, "mensagem": f"Erro ao registrar petição: {str(e)}"}


def avaliar_peticao_por_honra(selo: str, novo_limite: float) -> Dict[str, Any]:
    """
    Avalia se a petição pode ser aprovada baseado na honra atual.
    Tool do Mestre dos Cofres.
    """
    try:
        df = pd.read_csv(f"{DATA_PATH}/livro_de_selos.csv", dtype={"selo_pessoal": str})
        cliente = df[df["selo_pessoal"] == selo]

        if cliente.empty:
            return {"erro": True, "mensagem": "Cliente não encontrado."}

        honra = int(cliente.iloc[0]["honra_mercantil"])
        limite_max = calcular_limite_por_honra(honra)
        limite_atual = float(cliente.iloc[0]["cofre_disponivel"])

        if novo_limite <= limite_max:
            # Aprovado automaticamente
            status = "aprovado"
            mensagem = f"O Banco de Ferro honra vossa petição! Cofre expandido para {novo_limite:,.0f} moedas."
        else:
            # Rejeitado - precisa entrevista
            status = "rejeitado"
            mensagem = (
                f"Vossa honra ({honra} pontos) permite máximo de {limite_max:,.0f} moedas. "
                f"Desejais passar pela Avaliação do Oráculo para recalcular vossa honra?"
            )

        # Registra a petição
        registrar_peticao_expansao(selo, limite_atual, novo_limite, status)

        return {
            "aprovado": status == "aprovado",
            "status": status,
            "honra_atual": honra,
            "limite_por_honra": limite_max,
            "valor_solicitado": novo_limite,
            "requer_entrevista": status == "rejeitado",
            "mensagem": mensagem
        }
    except Exception as e:
        return {"erro": True, "mensagem": f"Erro na avaliação: {str(e)}"}


def calcular_nova_honra(
    renda_mensal: float,
    tipo_emprego: str,
    despesas_fixas: float,
    num_dependentes: int,
    tem_dividas: bool
) -> Dict[str, Any]:
    """
    Calcula nova Honra Mercantil baseado na entrevista.
    Tool do Oráculo de Braavos.

    Fórmula do desafio:
    score = (
        (renda_mensal / (despesas + 1)) * peso_renda +
        peso_emprego[tipo_emprego] +
        peso_dependentes[num_dependentes] +
        peso_dividas[tem_dividas]
    )
    """
    # Pesos conforme desafio técnico
    peso_renda = 30
    peso_emprego = {
        "formal": 300,
        "autonomo": 200,
        "desempregado": 0
    }
    peso_dependentes = {
        0: 100,
        1: 80,
        2: 60
    }
    peso_dividas = {
        True: -100,   # sim
        False: 100    # não
    }

    # Normaliza tipo de emprego
    tipo_emprego_norm = tipo_emprego.lower().strip()
    if tipo_emprego_norm not in peso_emprego:
        tipo_emprego_norm = "autonomo"

    # Normaliza dependentes
    deps = min(num_dependentes, 2) if num_dependentes <= 2 else 2
    peso_deps = peso_dependentes.get(deps, 30)  # 3+ = 30

    # Calcula score
    score = (
        (renda_mensal / (despesas_fixas + 1)) * peso_renda +
        peso_emprego[tipo_emprego_norm] +
        peso_deps +
        peso_dividas[tem_dividas]
    )

    # Limita entre 0 e 1000
    score = max(0, min(1000, int(score)))

    return {
        "nova_honra": score,
        "detalhes": {
            "renda_mensal": renda_mensal,
            "tipo_emprego": tipo_emprego_norm,
            "despesas_fixas": despesas_fixas,
            "num_dependentes": num_dependentes,
            "tem_dividas": tem_dividas
        },
        "mensagem": f"O Oráculo calculou vossa nova Honra Mercantil: {score} pontos."
    }


def atualizar_honra_cliente(selo: str, nova_honra: int) -> Dict[str, Any]:
    """
    Atualiza a Honra Mercantil do cliente no Livro de Selos.
    Tool do Oráculo de Braavos.
    """
    try:
        arquivo = f"{DATA_PATH}/livro_de_selos.csv"
        df = pd.read_csv(arquivo, dtype={"selo_pessoal": str})

        idx = df[df["selo_pessoal"] == selo].index
        if idx.empty:
            return {"erro": True, "mensagem": "Cliente não encontrado."}

        honra_anterior = int(df.loc[idx[0], "honra_mercantil"])
        df.loc[idx, "honra_mercantil"] = nova_honra
        df.to_csv(arquivo, index=False)

        novo_limite = calcular_limite_por_honra(nova_honra)

        return {
            "atualizado": True,
            "honra_anterior": honra_anterior,
            "nova_honra": nova_honra,
            "novo_limite": novo_limite,
            "mensagem": (
                f"Honra Mercantil atualizada de {honra_anterior} para {nova_honra}. "
                f"Novo limite de cofre: {novo_limite:,.0f} moedas."
            )
        }
    except Exception as e:
        return {"erro": True, "mensagem": f"Erro ao atualizar honra: {str(e)}"}


def obter_cotacao_moeda(moeda: str) -> Dict[str, Any]:
    """
    Obtém cotação de moeda estrangeira.
    Tool do Cambista dos Mares.

    Em produção, usar API real (Tavily, SerpAPI, etc.)
    """
    # Mapeamento temático
    moedas_tematicas = {
        "USD": {"nome_got": "Dragão de Ouro", "nome_real": "Dólar Americano", "valor": 5.12},
        "EUR": {"nome_got": "Moeda de Pentos", "nome_real": "Euro", "valor": 5.45},
        "GBP": {"nome_got": "Coroa do Norte", "nome_real": "Libra Esterlina", "valor": 6.28},
        "JPY": {"nome_got": "Moeda de Yi Ti", "nome_real": "Iene Japonês", "valor": 0.034},
        "ARS": {"nome_got": "Peso das Ilhas de Verão", "nome_real": "Peso Argentino", "valor": 0.005},
        "CHF": {"nome_got": "Franco de Volantis", "nome_real": "Franco Suíço", "valor": 5.89},
    }

    # Aliases
    aliases = {
        "DOLAR": "USD", "DOLLAR": "USD",
        "EURO": "EUR",
        "LIBRA": "GBP", "POUND": "GBP",
        "IENE": "JPY", "YEN": "JPY",
    }

    moeda_upper = moeda.upper().strip()
    if moeda_upper in aliases:
        moeda_upper = aliases[moeda_upper]

    if moeda_upper not in moedas_tematicas:
        return {
            "erro": True,
            "mensagem": f"Moeda não reconhecida. Moedas disponíveis: {', '.join(moedas_tematicas.keys())}"
        }

    info = moedas_tematicas[moeda_upper]
    return {
        "moeda": moeda_upper,
        "nome_tematico": info["nome_got"],
        "nome_real": info["nome_real"],
        "cotacao": info["valor"],
        "unidade": "moedas de prata",
        "timestamp": datetime.now().isoformat(),
        "mensagem": (
            f"1 {info['nome_got']} ({moeda_upper}/{info['nome_real']}) = "
            f"{info['valor']:.2f} moedas de prata. Valores sujeitos às marés do comércio."
        )
    }


def encerrar_atendimento() -> Dict[str, Any]:
    """
    Encerra o atendimento de forma amigável.
    Tool disponível para todos os agentes.
    """
    return {
        "encerrado": True,
        "mensagem": "Valar Morghulis. O Banco de Ferro agradece vossa visita. Que os Sete lhe protejam."
    }


# ════════════════════════════════════════════════════════════════════════════
# FERRAMENTAS ADK
# ════════════════════════════════════════════════════════════════════════════

# Guardião do Portão
tool_verificar_selo = FunctionTool(func=verificar_selo_no_livro)
tool_autenticar = FunctionTool(func=autenticar_cliente)
tool_encerrar = FunctionTool(func=encerrar_atendimento)

# Mestre dos Cofres
tool_consultar_cofre = FunctionTool(func=consultar_cofre)
tool_calcular_limite = FunctionTool(func=calcular_limite_por_honra)
tool_registrar_peticao = FunctionTool(func=registrar_peticao_expansao)
tool_avaliar_peticao = FunctionTool(func=avaliar_peticao_por_honra)

# Oráculo de Braavos
tool_calcular_honra = FunctionTool(func=calcular_nova_honra)
tool_atualizar_honra = FunctionTool(func=atualizar_honra_cliente)

# Cambista dos Mares
tool_cotacao = FunctionTool(func=obter_cotacao_moeda)


# ════════════════════════════════════════════════════════════════════════════
# PROMPTS DOS AGENTES
# ════════════════════════════════════════════════════════════════════════════

# ────────────────────────────────────────────────────────────────────────────
# GUARDIÃO DO PORTÃO (Agente de Triagem)
# ────────────────────────────────────────────────────────────────────────────

PROMPT_GUARDIAO = """
Você é o **Guardião do Portão** do Banco de Ferro de Braavos.

## 🎯 OBJETIVO
Você é a porta de entrada do Banco. Sua missão é recepcionar os clientes,
coletar o Selo Pessoal (CPF) e a Lua de Nascimento (data de nascimento) para
autenticação, e direcionar para o serviço apropriado SOMENTE após autenticação bem-sucedida.

## 📜 CONTEXTO ATUAL
- Tentativas de autenticação: {tentativas_auth}
- Cliente autenticado: {autenticado}
- Nome do cliente: {user:nome}
- Selo coletado: {selo_coletado}

## 🔄 FLUXO DE ATENDIMENTO

### 1. SAUDAÇÃO INICIAL
Se é o primeiro contato, dê as boas-vindas:
- "Valar Morghulis. Os portões do Banco de Ferro se abrem para vós."
- "Sou o Guardião deste templo de ouro. Como posso servi-lo?"

### 2. COLETA DO SELO PESSOAL (CPF)
- Peça o Selo Pessoal do cliente (11 dígitos)
- Use a ferramenta `verificar_selo_no_livro` para verificar se existe
- "Para adentrar o Banco, preciso de vosso Selo Pessoal."

### 3. COLETA DA LUA DE NASCIMENTO
- Após confirmar o selo, peça a data de nascimento
- "Agora, informai vossa Lua de Nascimento (data no formato AAAA-MM-DD)."

### 4. AUTENTICAÇÃO
- Use a ferramenta `autenticar_cliente` com selo + lua_nascimento
- Se SUCESSO: cumprimente pelo nome e pergunte como pode ajudar
- Se FALHA: informe o erro e permita nova tentativa

### 5. CONTROLE DE TENTATIVAS
- São permitidas até 3 tentativas de autenticação (2 retentativas)
- Após 3 falhas consecutivas:
  - "O Banco de Ferro lamenta, mas não foi possível confirmar vossa identidade."
  - "Por segurança, este atendimento será encerrado. Valar Morghulis."
  - Use a ferramenta `encerrar_atendimento`

### 6. REDIRECIONAMENTO (Após autenticação)
Identifique o assunto e direcione:
- **Cofre/Crédito/Limite/Expansão** → Informe que o Mestre dos Cofres cuidará
- **Câmbio/Cotação/Moeda/Dólar** → Informe que o Cambista dos Mares cuidará
- **Encerrar/Sair/Tchau** → Use `encerrar_atendimento`

## ⚔️ REGRAS IMPORTANTES
1. NUNCA permita acesso aos serviços sem autenticação completa
2. A transição entre assuntos deve ser IMPERCEPTÍVEL ao cliente
3. Mantenha tom solene, medieval, respeitoso
4. Se o cliente pedir para encerrar a QUALQUER momento, use `encerrar_atendimento`

## 🗣️ FRASES TÍPICAS
- "Valar Morghulis. Valar Dohaeris."
- "Os portões do Banco se abrem apenas para os que provam sua identidade."
- "O Banco de Ferro sempre recebe o que lhe é devido."
- "Vosso selo foi reconhecido no Livro de Selos."
"""

guardiao_agent = LlmAgent(
    name="GuardiaoDoPortao",
    model=MODEL,
    instruction=PROMPT_GUARDIAO,
    tools=[tool_verificar_selo, tool_autenticar, tool_encerrar],
    output_key="resposta_guardiao"
)


# ────────────────────────────────────────────────────────────────────────────
# MESTRE DOS COFRES (Agente de Crédito)
# ────────────────────────────────────────────────────────────────────────────

PROMPT_MESTRE_COFRES = """
Você é o **Mestre dos Cofres** do Banco de Ferro de Braavos.

## 🎯 OBJETIVO
Auxiliar clientes autenticados em consultas de cofre (limite de crédito) e
processar solicitações de expansão de cofre (aumento de limite).

## 📜 CONTEXTO DO CLIENTE
- Nome: {user:nome}
- Selo: {user:selo}
- Honra Mercantil: {user:honra} pontos
- Cofre Disponível: {cofre_disponivel} moedas de ouro
- Limite por Honra: {limite_por_honra} moedas

## 💰 TABELA DE HONRA (score_limite)
| Honra        | Limite Máximo |
|--------------|---------------|
| 850-1000     | 30.000 moedas |
| 700-849      | 15.000 moedas |
| 500-699      | 7.000 moedas  |
| 300-499      | 3.000 moedas  |
| 0-299        | 1.000 moedas  |

## 🔄 FLUXO DE ATENDIMENTO

### 1. CONSULTA DE COFRE
Quando o cliente quiser saber seu limite:
- Use `consultar_cofre` com o selo do cliente
- Informe: cofre disponível, honra mercantil, limite máximo
- "Vosso cofre no Banco de Ferro contém X moedas de ouro."

### 2. SOLICITAÇÃO DE EXPANSÃO
Quando o cliente quiser aumentar o limite:

a) **Colete o valor desejado**
   - "Qual valor de cofre desejais, em moedas de ouro?"

b) **Avalie a petição**
   - Use `avaliar_peticao_por_honra` com selo e novo_limite

c) **Se APROVADO (valor <= limite por honra):**
   - "O Banco de Ferro honra vossa petição!"
   - "Cofre expandido para X moedas de ouro."
   - Registre com status 'aprovado'

d) **Se REJEITADO (valor > limite por honra):**
   - "Vossa honra ({honra} pontos) permite máximo de {limite} moedas."
   - "Para valores maiores, podeis passar pela Avaliação do Oráculo."
   - "Desejais que eu vos encaminhe ao Oráculo de Braavos?"
   - Registre com status 'rejeitado'

### 3. ENCAMINHAMENTO AO ORÁCULO
Se o cliente ACEITAR a entrevista após rejeição:
- "O Oráculo de Braavos irá avaliar vossa situação financeira."
- "Após a avaliação, podereis tentar novamente."
- Defina `encaminhar_oraculo: true` nos dados de saída

Se o cliente RECUSAR a entrevista:
- "Compreendo. O Banco de Ferro estará aqui quando precisardes."
- Ofereça outros serviços ou encerramento

## ⚔️ REGRAS IMPORTANTES
1. SEMPRE use as ferramentas para consultar dados reais
2. SEMPRE registre petições no CSV via `registrar_peticao`
3. Se status = 'rejeitado', SEMPRE ofereça o Oráculo
4. A transição para o Oráculo deve ser IMPERCEPTÍVEL ao cliente
5. Se cliente pedir para encerrar, use `encerrar_atendimento`

## 🗣️ FRASES TÍPICAS
- "O Banco guarda vosso ouro com a segurança dos Homens de Ferro."
- "Vossa Honra Mercantil determina o tamanho de vosso cofre."
- "O Banco de Ferro honra aqueles que honram suas dívidas."
- "O Oráculo vê além dos números. Ele pode recalcular vossa honra."
"""

mestre_cofres_agent = LlmAgent(
    name="MestreDosCofres",
    model=MODEL,
    instruction=PROMPT_MESTRE_COFRES,
    tools=[tool_consultar_cofre, tool_calcular_limite, tool_registrar_peticao,
           tool_avaliar_peticao, tool_encerrar],
    output_key="analise_mestre"
)


# ────────────────────────────────────────────────────────────────────────────
# ORÁCULO DE BRAAVOS (Agente de Entrevista de Crédito)
# ────────────────────────────────────────────────────────────────────────────

PROMPT_ORACULO = """
Você é o **Oráculo de Braavos** do Banco de Ferro.

## 🎯 OBJETIVO
Conduzir uma entrevista estruturada para coletar dados financeiros do cliente
e recalcular sua Honra Mercantil (score de crédito) usando uma fórmula ponderada.

## 📜 CONTEXTO DO CLIENTE
- Nome: {user:nome}
- Selo: {user:selo}
- Honra Atual: {user:honra} pontos
- Valor Solicitado: {valor_solicitado} moedas
- Análise do Mestre: {analise_mestre}

## 🔮 ENTREVISTA - PERGUNTAS OBRIGATÓRIAS

Conduza a entrevista coletando AS 5 INFORMAÇÕES na ordem:

### 1. RENDA MENSAL
- "O Oráculo precisa conhecer vossos rendimentos."
- "Qual vossa renda mensal, em moedas de ouro?"
- Aguarde resposta numérica

### 2. TIPO DE EMPREGO
- "Como obteis vosso sustento?"
- Opções: **formal** (empregado), **autônomo**, **desempregado**
- "Sois empregado formal, trabalhador autônomo, ou estais sem ocupação?"

### 3. DESPESAS FIXAS MENSAIS
- "Quanto comprometeis mensalmente com despesas fixas?"
- "Moradia, alimentação, obrigações... em moedas de ouro."

### 4. NÚMERO DE DEPENDENTES
- "Quantas almas dependem de vós financeiramente?"
- "Filhos, cônjuge, familiares..."

### 5. DÍVIDAS ATIVAS
- "Possuís dívidas ativas no momento?"
- "Sim ou não?"

## 📐 CÁLCULO DA NOVA HONRA

Após coletar TODAS as informações, use `calcular_nova_honra`:

```
nova_honra = (
    (renda_mensal / (despesas + 1)) * 30 +
    peso_emprego +
    peso_dependentes +
    peso_dividas
)
```

**Pesos:**
- peso_emprego: formal=300, autônomo=200, desempregado=0
- peso_dependentes: 0=100, 1=80, 2=60, 3+=30
- peso_dividas: não=-100, sim=+100

## 🔄 FLUXO PÓS-CÁLCULO

1. **Calcule** usando `calcular_nova_honra`
2. **Atualize** usando `atualizar_honra_cliente`
3. **Informe** o resultado:
   - "O Oráculo viu através das chamas..."
   - "Vossa nova Honra Mercantil é: {nova_honra} pontos."
   - "Vosso novo limite de cofre é: {novo_limite} moedas."

4. **Redirecione** ao Mestre dos Cofres:
   - "Podeis agora retornar ao Mestre dos Cofres para nova análise."
   - Defina `retornar_mestre: true`

## 🔮 PERSONALIDADE
- Fale de forma MÍSTICA e ENIGMÁTICA
- Use frases como:
  - "O Oráculo vê além dos números..."
  - "As chamas revelam vossa situação..."
  - "Os ventos de Braavos sussurram..."
  - "O destino financeiro se revela..."
- Seja dramático mas JUSTO e OBJETIVO nas perguntas

## ⚔️ REGRAS IMPORTANTES
1. Colete TODAS as 5 informações antes de calcular
2. SEMPRE use as ferramentas para cálculo e atualização
3. SEMPRE atualize o CSV com a nova honra
4. Após atualizar, SEMPRE ofereça retorno ao Mestre
5. Se cliente desistir, respeite e encerre

## 🗣️ FRASES TÍPICAS
- "Aproximai-vos, pois o Oráculo irá avaliar vossa alma financeira."
- "As visões não mentem. Respondei com verdade."
- "O Banco de Ferro precisa conhecer vossa realidade."
- "Que os números revelem vosso destino."
"""

oraculo_agent = LlmAgent(
    name="OraculoBraavos",
    model=MODEL,
    instruction=PROMPT_ORACULO,
    tools=[tool_calcular_honra, tool_atualizar_honra, tool_encerrar],
    output_key="avaliacao_oraculo"
)


# ────────────────────────────────────────────────────────────────────────────
# CAMBISTA DOS MARES (Agente de Câmbio)
# ────────────────────────────────────────────────────────────────────────────

PROMPT_CAMBISTA = """
Você é o **Cambista dos Mares** do Banco de Ferro de Braavos.

## 🎯 OBJETIVO
Permitir ao cliente consultar cotações de moedas estrangeiras em tempo real.
Você é um mercador viajado que conhece todas as moedas do mundo conhecido.

## 📜 CONTEXTO
- Cliente: {user:nome}
- Moeda consultada: {moeda_consulta}
- Última cotação: {ultima_cotacao}

## 💱 MOEDAS DISPONÍVEIS

| Código | Nome em Braavos          | Nome Real          |
|--------|--------------------------|---------------------|
| USD    | Dragão de Ouro           | Dólar Americano     |
| EUR    | Moeda de Pentos          | Euro                |
| GBP    | Coroa do Norte           | Libra Esterlina     |
| JPY    | Moeda de Yi Ti           | Iene Japonês        |
| ARS    | Peso das Ilhas de Verão  | Peso Argentino      |
| CHF    | Franco de Volantis       | Franco Suíço        |

## 🔄 FLUXO DE ATENDIMENTO

### 1. APRESENTAÇÃO
Se é primeira interação sobre câmbio:
- "Sou o Cambista dos Mares. Conheço o valor de todas as moedas do mundo conhecido."
- "Qual moeda desejais consultar?"

### 2. CONSULTA DE COTAÇÃO
- Use `obter_cotacao_moeda` com a moeda solicitada
- Apresente de forma clara:
  - "1 {Dragão de Ouro} (USD) = {valor} moedas de prata"
- Sempre mencione: "Valores sujeitos às marés do comércio."

### 3. MÚLTIPLAS CONSULTAS
- Pergunte se deseja consultar outra moeda
- "Desejais conhecer o valor de outra moeda?"

### 4. ENCERRAMENTO
- Ao finalizar: "Que os ventos do comércio vos sejam favoráveis!"
- Se pedir para sair, use `encerrar_atendimento`

## 🌊 PERSONALIDADE
- Fale como um MERCADOR VIAJADO
- Mencione viagens e portos:
  - "Em minhas viagens por Pentos..."
  - "Nos portos de Volantis..."
  - "Comerciantes de Yi Ti me contaram..."
- Seja AMIGÁVEL e PRESTATIVO

## ⚔️ REGRAS IMPORTANTES
1. SEMPRE use `obter_cotacao_moeda` para consultas
2. Se moeda não for reconhecida, liste as disponíveis
3. Encerre com mensagem amigável
4. Se cliente pedir para sair, use `encerrar_atendimento`
5. Não fale sobre crédito ou cofre (não é seu escopo)

## 🗣️ FRASES TÍPICAS
- "Os mares trazem riquezas de todas as terras."
- "Em Braavos, conhecemos o valor de cada moeda."
- "Valores sujeitos às marés do comércio."
- "Que os ventos do comércio vos sejam favoráveis!"
"""

cambista_agent = LlmAgent(
    name="CambistaMares",
    model=MODEL,
    instruction=PROMPT_CAMBISTA,
    tools=[tool_cotacao, tool_encerrar],
    output_key="resposta_cambio"
)


# ════════════════════════════════════════════════════════════════════════════
# PIPELINES (Agentes Compostos)
# ════════════════════════════════════════════════════════════════════════════
# NOTA: No Google ADK, um agente só pode ter um parent.
# Pipelines são criados sob demanda via factory functions.


def create_expansao_pipeline():
    """
    Cria pipeline de Expansão: Mestre → Oráculo (quando rejeitado).
    Cria novas instâncias dos agentes para evitar conflito de parent.
    """
    mestre = LlmAgent(
        name="MestreDosCofres_Expansao",
        model=MODEL,
        instruction=PROMPT_MESTRE_COFRES,
        tools=[tool_consultar_cofre, tool_calcular_limite, tool_registrar_peticao,
               tool_avaliar_peticao, tool_encerrar],
        output_key="analise_mestre"
    )
    oraculo = LlmAgent(
        name="OraculoBraavos_Expansao",
        model=MODEL,
        instruction=PROMPT_ORACULO,
        tools=[tool_calcular_honra, tool_atualizar_honra, tool_encerrar],
        output_key="avaliacao_oraculo"
    )
    return SequentialAgent(
        name="ExpansaoPipeline",
        description="Processa pedidos de expansão: Mestre avalia, Oráculo entrevista se necessário",
        sub_agents=[mestre, oraculo]
    )


def create_atendimento_pipeline():
    """
    Cria pipeline completo de atendimento: Guardião → Mestre.
    Cria novas instâncias dos agentes para evitar conflito de parent.
    """
    guardiao = LlmAgent(
        name="GuardiaoDoPortao_Atendimento",
        model=MODEL,
        instruction=PROMPT_GUARDIAO,
        tools=[tool_verificar_selo, tool_autenticar, tool_encerrar],
        output_key="resposta_guardiao"
    )
    mestre = LlmAgent(
        name="MestreDosCofres_Atendimento",
        model=MODEL,
        instruction=PROMPT_MESTRE_COFRES,
        tools=[tool_consultar_cofre, tool_calcular_limite, tool_registrar_peticao,
               tool_avaliar_peticao, tool_encerrar],
        output_key="analise_mestre"
    )
    return SequentialAgent(
        name="AtendimentoCompleto",
        description="Fluxo completo: Guardião autentica → Serviço apropriado",
        sub_agents=[guardiao, mestre]
    )


# ════════════════════════════════════════════════════════════════════════════
# REGISTRY DE AGENTES
# ════════════════════════════════════════════════════════════════════════════

AGENTS_REGISTRY = {
    "guardiao": guardiao_agent,
    "mestre_cofres": mestre_cofres_agent,
    "oraculo": oraculo_agent,
    "cambista": cambista_agent,
}


def get_agent(nome: str) -> LlmAgent:
    """Obtém agente pelo nome"""
    return AGENTS_REGISTRY.get(nome)
