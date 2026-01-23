# Banco de Ferro de Braavos - Backend API

Backend API que serve como proxy de seguranca entre o frontend Streamlit e os agentes ADK (Agent Development Kit).

## Arquitetura

```
Frontend (Streamlit) --> Backend (FastAPI) --> Agents (ADK) --> MCP Server
```

O backend atua como camada de seguranca, implementando:
- Rate limiting para proteger contra abusos
- CORS configuravel
- Validacao de sessoes
- Proxy seguro para os agentes

## Stack

- **FastAPI** - Framework web async
- **Uvicorn** - ASGI server
- **httpx** - Cliente HTTP async
- **SlowAPI** - Rate limiting
- **Pydantic** - Validacao de dados

## Estrutura

```
banco-ferro-backend/
├── app/
│   ├── __init__.py
│   ├── main.py          # Aplicacao FastAPI
│   ├── config.py        # Configuracoes
│   ├── routes/
│   │   ├── __init__.py
│   │   └── chat.py      # Rotas de chat
│   ├── services/
│   │   ├── __init__.py
│   │   └── agent_client.py  # Cliente para ADK
│   └── middleware/
│       ├── __init__.py
│       └── rate_limit.py    # Rate limiting
├── requirements.txt
├── Dockerfile
└── .env.example
```

## Configuracao

### Variaveis de Ambiente

```env
# ADK Agents URL
ADK_AGENTS_URL=http://localhost:8000

# CORS Origins (separados por virgula)
CORS_ORIGINS=http://localhost:8501

# Rate Limiting
RATE_LIMIT=30/minute

# Debug Mode
DEBUG=false
```

## Execucao Local

```bash
# Instalar dependencias
pip install -r requirements.txt

# Copiar e configurar .env
cp .env.example .env

# Executar
uvicorn app.main:app --reload --port 8001
```

## Deploy no Google Cloud Run

```bash
gcloud run deploy banco-ferro-backend \
  --source . \
  --region us-central1 \
  --allow-unauthenticated \
  --set-env-vars "ADK_AGENTS_URL=https://banco-ferro-agents-xxx.run.app"
```

## Endpoints

### POST /chat
Envia mensagem para os agentes.

**Request:**
```json
{
  "message": "Quero consultar meu limite",
  "user_id": "user123",
  "session_id": "session456"
}
```

**Response:**
```json
{
  "response": "Resposta do agente...",
  "agent": "credit_agent",
  "events": [...]
}
```

### GET /health
Health check do servico.

## Repositorios Relacionados

- [banco-ferro-frontend](https://github.com/opera-art/banco-ferro-frontend) - Interface Streamlit
- [banco-ferro-mcp](https://github.com/opera-art/banco-ferro-mcp) - MCP Server com tools
- [banco-ferro-agents](https://github.com/opera-art/banco-ferro-agents) - Agentes ADK

## Licenca

MIT
