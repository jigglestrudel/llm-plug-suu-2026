# llm-plug-suu-2026

LLM plugin project for the Environment of Services Implementation course, Summer 2026, AGH University.

The project runs a local observability demo composed of:

- `llm-chatbot` - FastAPI chatbot service exposing `/chat`, `/models` and `/metrics`,
- `frontend` - Vue/Vite web UI served by nginx,
- `prometheus` - metrics collector scraping the chatbot every 5 seconds,
- `grafana` - Grafana OSS with the Grafana LLM App plugin and a provisioned Prometheus datasource,
- `load-generator` - optional profile that continuously sends requests to the chatbot.

## Prerequisites

- Docker with Docker Compose v2,
- PowerShell or another shell capable of running Docker commands,
- an LLM API key only when using a real provider. The default `mock` provider does not require external credentials.

## Environment configuration

Configure the environment before starting Docker Compose. Docker Compose reads
`.env` and shell environment variables when containers are created; changing
them after `docker compose up` does not update already running containers.

Create local environment configuration:

```powershell
Copy-Item .env.example .env
```

Edit `.env` and choose the provider you want to run. The default `mock`
provider works without API keys.

All configurable values are listed in `.env.example`. Do not commit real API
keys.

Core ports and images:

```text
PROMETHEUS_IMAGE=prom/prometheus:v2.54.1
PROMETHEUS_HOST_PORT=9090
CHATBOT_HOST_PORT=8000
FRONTEND_HOST_PORT=8080
FRONTEND_CHATBOT_API_URL=http://localhost:8000
```

Chatbot LLM configuration:

```text
LLM_PROVIDER=mock
LLM_MODEL=mock-observability-bot
LLM_MAX_TOKENS=512
LLM_SYSTEM_PROMPT=You are a short practical observability assistant. Answer in Polish.
```

Supported `LLM_PROVIDER` values:

- `mock` - local deterministic mock, no API key required,
- `openai` - uses `OPENAI_API_URL` and `OPENAI_API_KEY`,
- `anthropic` - uses `ANTHROPIC_API_URL`, `ANTHROPIC_API_KEY` and `ANTHROPIC_VERSION`,
- `gemini` - uses `GEMINI_API_URL` and `GEMINI_API_KEY`,
- `openai_compatible` - uses generic `LLM_API_URL` and `LLM_API_KEY`.

Example Anthropic configuration:

```text
LLM_PROVIDER=anthropic
LLM_MODEL=claude-3-5-haiku-latest
ANTHROPIC_API_KEY=<anthropic-api-key>
ANTHROPIC_API_URL=https://api.anthropic.com/v1/messages
ANTHROPIC_VERSION=2023-06-01
```

Example OpenAI-compatible configuration:

```text
LLM_PROVIDER=openai_compatible
LLM_MODEL=<model-name>
LLM_API_URL=<chat-completions-compatible-endpoint>
LLM_API_KEY=<api-key>
```

Grafana LLM App configuration:

```text
GF_INSTALL_PLUGINS=grafana-llm-app
GF_LLM_PLUGIN_PROVIDER=openai
GF_LLM_PLUGIN_OPENAI_API_KEY=<openai-or-azure-openai-key>
GF_LLM_PLUGIN_OPENAI_URL=https://api.openai.com/v1
GF_PLUGINS_ENABLE_ALPHA=grafana-llm-app
GF_LIVE_ENABLED=false
GF_PLUGINS_EX_FEATURES_ENABLED=false
```

For Azure OpenAI, set `GF_LLM_PLUGIN_OPENAI_URL` to the Azure endpoint used by
the plugin and provide the matching API key.

Load generator configuration:

```text
CHATBOT_URL=http://llm-chatbot:8000/chat
LOAD_INTERVAL_SECONDS=30
LOAD_REQUEST_TIMEOUT_SECONDS=45
LOAD_PROMPT_MODE=random_text
LOAD_RANDOM_TEXT_MIN_WORDS=80
LOAD_RANDOM_TEXT_MAX_WORDS=180
LOAD_RANDOM_TEXT_TOPICS=observability|cloud monitoring|incident response
```

Use static prompts instead:

```text
LOAD_PROMPT_MODE=static_prompts
LOAD_PROMPTS=Prompt one|Prompt two|Prompt three
```

You can also set values only for the current PowerShell session instead of
writing secrets to `.env`:

```powershell
$env:LLM_PROVIDER="anthropic"
$env:LLM_MODEL="claude-3-5-haiku-latest"
$env:LLM_MAX_TOKENS="256"
$env:ANTHROPIC_API_KEY="<anthropic-api-key>"
$env:LOAD_INTERVAL_SECONDS="60"
```

## Quick start

After configuring `.env` or shell variables, start the main stack:

```powershell
docker compose up -d --build
```

If you changed environment values after containers were already running,
recreate the containers:

```powershell
docker compose up -d --build --force-recreate
```

Open the services:

- Chatbot API: `http://localhost:8000`
- Chatbot metrics: `http://localhost:8000/metrics`
- Frontend UI: `http://localhost:8080`
- Prometheus: `http://localhost:9090`
- Grafana: `http://localhost:3000`

Stop the stack:

```powershell
docker compose down
```

Remove Grafana volumes as well:

```powershell
docker compose down -v
```

## Run with generated traffic

The load generator is disabled by default and is attached to the `load` profile. Start the full demo with generated chatbot traffic:

```powershell
docker compose --profile load up -d --build
```

The generator sends a request to `http://llm-chatbot:8000/chat` every `LOAD_INTERVAL_SECONDS` seconds. Stop only the generator:

```powershell
docker compose --profile load stop load-generator
```

Recreate the full demo from a clean state:

```powershell
docker compose --profile load down -v
docker compose --profile load up -d --build --force-recreate
```

## Grafana LLM Plug

The Grafana LLM Plug should be automatically installed and turned on. If you don't see options to use the functionalitites provided by the plugin go to `Settings > Plugins > LLM` and configure your endpoint. 

## Test the chatbot

Send a test request:

```powershell
Invoke-RestMethod `
  -Uri http://localhost:8000/chat `
  -Method Post `
  -ContentType "application/json" `
  -Body '{"message":"Jak Prometheus obserwuje chatbota LLM?"}'
```

Check active chatbot configuration:

```powershell
Invoke-RestMethod http://localhost:8000/ | ConvertTo-Json
docker compose exec -T llm-chatbot printenv LLM_PROVIDER LLM_MODEL
```

## Architecture notes

Prometheus reads its scrape configuration from `./prometheus/prometheus.yml`, mounted read-only into the container. Grafana provisions Prometheus as the default datasource from `./grafana/provisioning/datasources/datasource.yml` and stores persistent data in the `grafana-storage` Docker volume. The optional `grafana-plugins` volume keeps installed plugins between runs.

The detailed architecture diagram is stored in `docs/images/detailedArch.png`. The project report in `docs/report.md` references it in the detailed architecture section.

## Useful PromQL queries

```promql
llm_chat_requests_total
rate(llm_chat_requests_total[1m])
histogram_quantile(0.95, rate(llm_chat_latency_seconds_bucket[5m]))
llm_chat_errors_total
llm_chat_prompt_tokens_total
llm_chat_completion_tokens_total
llm_chat_inflight_requests
```
