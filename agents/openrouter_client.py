"""
OpenRouter Client - Adapter para usar OpenRouter como LLM Provider
Banco de Ferro de Braavos

OpenRouter permite acesso a:
- Claude 3.5 Sonnet (anthropic/claude-3.5-sonnet)
- GPT-4o (openai/gpt-4o)
- Llama 3.1 70B (meta-llama/llama-3.1-70b-instruct)
- Mistral Large (mistralai/mistral-large)
- E muitos outros...
"""

import os
import json
from typing import Dict, Any, List, Optional, Callable
from dataclasses import dataclass, field
from datetime import datetime
import httpx
import asyncio

# Configuracoes
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY", "")
OPENROUTER_BASE_URL = os.getenv("OPENROUTER_BASE_URL", "https://openrouter.ai/api/v1")
DEFAULT_MODEL = os.getenv("OPENROUTER_MODEL", "anthropic/claude-3.5-sonnet")


@dataclass
class ToolDefinition:
    """Definicao de uma ferramenta/funcao"""
    name: str
    description: str
    parameters: Dict[str, Any]
    func: Callable


@dataclass
class AgentResponse:
    """Resposta do agente"""
    texto: str
    tool_calls: List[Dict[str, Any]] = field(default_factory=list)
    tool_results: List[Dict[str, Any]] = field(default_factory=list)
    dados: Dict[str, Any] = field(default_factory=dict)


class OpenRouterAgent:
    """
    Agente que usa OpenRouter como backend LLM.

    Substitui google.adk.agents.LlmAgent mantendo a mesma interface.
    """

    def __init__(
        self,
        name: str,
        instruction: str,
        tools: List[ToolDefinition] = None,
        model: str = None,
        output_key: str = None
    ):
        self.name = name
        self.instruction = instruction
        self.tools = tools or []
        self.model = model or DEFAULT_MODEL
        self.output_key = output_key
        self.conversation_history: List[Dict] = []

    def _build_tools_schema(self) -> List[Dict]:
        """Converte tools para formato OpenAI/OpenRouter"""
        if not self.tools:
            return []

        return [
            {
                "type": "function",
                "function": {
                    "name": tool.name,
                    "description": tool.description,
                    "parameters": tool.parameters
                }
            }
            for tool in self.tools
        ]

    def _format_instruction(self, contexto: Dict[str, Any]) -> str:
        """Formata instruction com variaveis de contexto"""
        instruction = self.instruction

        # Substitui placeholders {variavel} pelo valor do contexto
        for key, value in contexto.items():
            placeholder = "{" + key + "}"
            if placeholder in instruction:
                instruction = instruction.replace(placeholder, str(value))

        # Remove placeholders nao preenchidos (coloca "N/A")
        import re
        instruction = re.sub(r'\{[^}]+\}', 'N/A', instruction)

        return instruction

    async def _call_openrouter(
        self,
        messages: List[Dict],
        tools: List[Dict] = None
    ) -> Dict:
        """Faz chamada para OpenRouter API"""

        headers = {
            "Authorization": f"Bearer {OPENROUTER_API_KEY}",
            "Content-Type": "application/json",
            "HTTP-Referer": "https://banco-ferro-braavos.com",
            "X-Title": "Banco de Ferro de Braavos"
        }

        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": 0.7,
            "max_tokens": 2048
        }

        if tools:
            payload["tools"] = tools
            payload["tool_choice"] = "auto"

        async with httpx.AsyncClient(timeout=60.0) as client:
            response = await client.post(
                f"{OPENROUTER_BASE_URL}/chat/completions",
                headers=headers,
                json=payload
            )
            response.raise_for_status()
            return response.json()

    async def _execute_tool(self, tool_name: str, arguments: Dict) -> Any:
        """Executa uma ferramenta pelo nome"""
        for tool in self.tools:
            if tool.name == tool_name:
                # Verifica se eh async
                if asyncio.iscoroutinefunction(tool.func):
                    return await tool.func(**arguments)
                else:
                    return tool.func(**arguments)
        return {"erro": f"Ferramenta {tool_name} nao encontrada"}

    async def run(
        self,
        mensagem: str,
        contexto: Dict[str, Any] = None
    ) -> AgentResponse:
        """
        Executa o agente com uma mensagem.

        Args:
            mensagem: Mensagem do usuario
            contexto: Dados de contexto (substituem variaveis no prompt)

        Returns:
            AgentResponse com texto e dados
        """
        contexto = contexto or {}

        # Monta mensagens
        messages = [
            {
                "role": "system",
                "content": self._format_instruction(contexto)
            }
        ]

        # Adiciona historico
        messages.extend(self.conversation_history)

        # Adiciona mensagem atual
        messages.append({
            "role": "user",
            "content": mensagem
        })

        # Prepara tools
        tools_schema = self._build_tools_schema()

        # Chama OpenRouter
        response = await self._call_openrouter(messages, tools_schema if tools_schema else None)

        # Processa resposta
        choice = response["choices"][0]
        message = choice["message"]

        tool_calls = []
        tool_results = []

        # Verifica se tem tool calls
        if "tool_calls" in message and message["tool_calls"]:
            for tc in message["tool_calls"]:
                tool_name = tc["function"]["name"]
                arguments = json.loads(tc["function"]["arguments"])

                tool_calls.append({
                    "name": tool_name,
                    "arguments": arguments
                })

                # Executa a tool
                result = await self._execute_tool(tool_name, arguments)
                tool_results.append({
                    "tool": tool_name,
                    "result": result
                })

                # Adiciona resultado ao contexto
                messages.append({
                    "role": "assistant",
                    "content": None,
                    "tool_calls": [tc]
                })
                messages.append({
                    "role": "tool",
                    "tool_call_id": tc["id"],
                    "content": json.dumps(result, ensure_ascii=False)
                })

            # Faz nova chamada para gerar resposta final
            final_response = await self._call_openrouter(messages, None)
            final_text = final_response["choices"][0]["message"]["content"]
        else:
            final_text = message.get("content", "")

        # Salva no historico
        self.conversation_history.append({
            "role": "user",
            "content": mensagem
        })
        self.conversation_history.append({
            "role": "assistant",
            "content": final_text
        })

        # Monta dados de saida
        dados = {}
        if tool_results:
            for tr in tool_results:
                if isinstance(tr["result"], dict):
                    dados.update(tr["result"])

        return AgentResponse(
            texto=final_text or "Processado.",
            tool_calls=tool_calls,
            tool_results=tool_results,
            dados=dados
        )

    def reset_history(self):
        """Limpa historico de conversacao"""
        self.conversation_history = []


def create_tool(func: Callable) -> ToolDefinition:
    """
    Cria ToolDefinition a partir de uma funcao.
    Usa docstring e type hints para gerar schema.
    """
    import inspect

    # Nome e descricao
    name = func.__name__
    description = func.__doc__ or f"Executa {name}"

    # Extrai parametros
    sig = inspect.signature(func)
    properties = {}
    required = []

    for param_name, param in sig.parameters.items():
        param_type = "string"  # default

        if param.annotation != inspect.Parameter.empty:
            if param.annotation == int:
                param_type = "integer"
            elif param.annotation == float:
                param_type = "number"
            elif param.annotation == bool:
                param_type = "boolean"

        properties[param_name] = {
            "type": param_type,
            "description": f"Parametro {param_name}"
        }

        if param.default == inspect.Parameter.empty:
            required.append(param_name)

    return ToolDefinition(
        name=name,
        description=description.strip(),
        parameters={
            "type": "object",
            "properties": properties,
            "required": required
        },
        func=func
    )


# Alias para compatibilidade
FunctionTool = create_tool
