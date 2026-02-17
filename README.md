# A2A LangChain Multi-Agent Demo

Runnable Python monorepo showing an A2A-style multi-agent system:
- `concierge` orchestrator service
- `policy_agent` specialist
- `research_agent` specialist
- `planner_agent` specialist

All services are FastAPI apps with:
- `GET /health`
- `GET /.well-known/agent-card.json`
- `POST /a2a/message`

Concierge additionally exposes:
- `POST /chat`
- `GET /threads/{thread_id}`

## Features

- Shared A2A schema (`version: 0.1-demo`) via Pydantic
- A2A HTTP fan-out from concierge to specialists using `httpx` + `asyncio.gather`
- LangChain-based reasoning in all agents
- OpenAI-compatible LLM config via env vars (`OPENAI_BASE_URL`, `OPENAI_API_KEY`, `OPENAI_MODEL`)
- Deterministic fallback `FakeLLM` mode when env vars are missing
- Dockerfiles for each service + `docker-compose.yml`
- Integration test for end-to-end orchestration behavior

## Run Locally with Docker

```bash
docker compose up --build
```

After startup, call concierge:

```bash
curl -X POST http://localhost:8000/chat \
  -H "Content-Type: application/json" \
  -d '{"text":"Plan a safe launch strategy for a new internal assistant"}'
```

## Run with LM Studio (OpenAI-compatible)

Set environment variables before running:

```bash
export OPENAI_BASE_URL=http://host.docker.internal:1234/v1
export OPENAI_API_KEY=dummy
export OPENAI_MODEL=<your-lm-studio-model-id>
```

Then start services:

```bash
docker compose up --build
```

If variables are missing, services automatically use deterministic `FakeLLM` responses.

## Development Commands

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e .[dev]
pytest
ruff check .
black .
```

## Agent Stack Compatibility

Each service exposes an Agent Card at:
- `/.well-known/agent-card.json`

This allows Agent Stack-style deployment/discovery by service URL or Docker image. The card includes:
- `agent_id`, `name`, `description`
- endpoint (`/a2a/message`)
- capability metadata and simple input/output schemas

## Ports

- `concierge`: `8000`
- `policy_agent`: `8001`
- `research_agent`: `8002`
- `planner_agent`: `8003`
