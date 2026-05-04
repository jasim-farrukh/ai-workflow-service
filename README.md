# AI workflow service

Small **FastAPI** service with one primary capability: **LLM-backed text processing** (summarize, professional rewrite, bullet extraction). The codebase follows **routes → services → schemas** so HTTP concerns stay thin, business logic stays testable, and request/response shapes stay explicit.

## Quick start

```bash
cd ai-workflow-service
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

- **Docs:** http://127.0.0.1:8000/docs  
- **Health:** `GET /health`  
- **Main API:** `POST /api/v1/text/process`

### Example request (mock provider, no API key)

```bash
curl -s http://127.0.0.1:8000/api/v1/text/process \
  -H 'Content-Type: application/json' \
  -d '{"text":"We will ship the dashboard Tuesday. QA signs off Monday.","task":"summarize"}' | jq
```

With `OPENAI_API_KEY` set in `.env`, the same endpoint calls **OpenAI Chat Completions**; without a key, responses come from a **deterministic mock** so local development and CI stay simple.

## Layout

| Layer | Role |
|--------|------|
| `app/api/v1/routes/` | HTTP adapters: parse/validate via Pydantic, call services, return models |
| `app/services/` | Orchestration + LLM integration (`TextProcessingService`, provider implementations) |
| `app/schemas/` | Shared request/response contracts and enums |
| `app/core/` | Settings, shared exceptions |

Validation lives in **schemas** (field constraints, `TextTask` enum, strip-empty guard). **Routes** stay declarative. **Services** own prompts and provider choice.

## Design decisions

1. **Provider abstraction** — `LLMProvider` keeps OpenAI HTTP details out of the route and makes it trivial to add Anthropic, Azure, or an internal gateway later. `build_llm_provider()` picks mock vs OpenAI from settings so deploys can differ by environment without code forks.

2. **Explicit errors** — `AppError` subclasses carry a stable `error_code` for clients and logs. `LLMProviderError` maps to **502**, misconfiguration to **503**, validation issues use FastAPI’s default shape under **422** with a consistent `error_code` field added in the handler.

3. **Dependency injection** — `get_text_processing_service` wires settings into the service. That keeps tests able to inject a fake provider without touching routes.

4. **Single responsibility per module** — Prompt wording for each `TextTask` lives next to the provider layer (`_task_prompt`), not in the route, so prompt iteration does not churn HTTP code.

## How this would scale in production

- **Traffic & latency** — Move LLM calls behind a queue (Celery, ARQ, SQS + workers) for long documents; return `202` + job id for async jobs. Add **timeouts**, **retries with backoff**, and **circuit breakers** around the HTTP client.

- **Provider layer** — Pool or reuse `httpx.AsyncClient`, support streaming responses to the client, and add **structured outputs** (JSON schema / tool calls) when downstream systems need machine-parseable results.

- **Observability** — Structured logging with `request_id`, metrics on latency and token usage, traces around provider calls (OpenTelemetry).

- **Safety & cost** — Rate limits per tenant, max tokens, content policy hooks, and **idempotency keys** for paid retries.

- **Configuration** — Secrets from a manager (Vault, AWS Secrets Manager), not flat `.env` in containers; feature flags for model/version per tenant.

- **Deployment** — Horizontally scale stateless API replicas; keep **sticky sessions** unnecessary. Use readiness checks that verify dependency health without calling the LLM on every probe.

## Running tests (optional sanity check)

```bash
pip install httpx  # already in requirements.txt
python -c "
import asyncio
from app.services.text_processing import TextProcessingService
from app.schemas.text import TextTask
from app.core.config import Settings

async def main():
    s = TextProcessingService(settings=Settings(openai_api_key=None))
    out, p = await s.process('Hello world. Second sentence.', TextTask.SUMMARIZE)
    assert p == 'mock' and 'mock summarize' in out
    print('ok', p, out[:80])

asyncio.run(main())
"
```

## License

Use and modify freely for your own projects.
# ai-workflow-service
