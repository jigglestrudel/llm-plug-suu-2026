# llm-plug-suu-2026
LLM plugin project for Environment of Services Implementation course Summer 2026 AGH University

## Prometheus module

The Prometheus module contains:

- a Prometheus server running on port `9090`,
- an LLM chatbot service running on port `8000`,
- a `/chat` endpoint for chatbot requests,
- a `/metrics` endpoint scraped by Prometheus every 5 seconds.

Run the module:

```powershell
docker compose up --build
```

All configurable values are listed in `.env.example`. For local setup, copy it
to `.env` and edit values there:

```powershell
Copy-Item .env.example .env
```

Useful URLs:

- Prometheus UI: `http://localhost:9090`
- Chatbot health/info: `http://localhost:8000`
- Chatbot metrics endpoint: `http://localhost:8000/metrics`

Send a test chatbot request:

```powershell
Invoke-RestMethod `
  -Uri http://localhost:8000/chat `
  -Method Post `
  -ContentType "application/json" `
  -Body '{"message":"Jak Prometheus obserwuje chatbota LLM?"}'
```

By default the chatbot runs with `LLM_PROVIDER=mock`, so no API key is required.
To connect Claude through the Anthropic API, configure the local `.env` file:

```text
LLM_PROVIDER=anthropic
LLM_MODEL=claude-sonnet-4-5
LLM_MAX_TOKENS=512
LLM_SYSTEM_PROMPT=You are a short practical observability assistant. Answer in Polish.
ANTHROPIC_API_KEY=<anthropic-api-key>
ANTHROPIC_API_URL=https://api.anthropic.com/v1/messages
ANTHROPIC_VERSION=2023-06-01
```

Alternatively, configure everything directly in the current PowerShell session
without storing the API key in `.env`:

```powershell
$env:PROMETHEUS_IMAGE="prom/prometheus:v2.54.1"
$env:PROMETHEUS_HOST_PORT="9090"
$env:CHATBOT_HOST_PORT="8000"

$env:LLM_PROVIDER="anthropic"
$env:LLM_MODEL="claude-3-5-haiku-latest"
$env:LLM_MAX_TOKENS="256"
$env:LLM_SYSTEM_PROMPT="You are a short practical observability assistant. Answer in Polish."

$env:ANTHROPIC_API_URL="https://api.anthropic.com/v1/messages"
$env:ANTHROPIC_API_KEY="<anthropic-api-key>"
$env:ANTHROPIC_VERSION="2023-06-01"

$env:CHATBOT_URL="http://llm-chatbot:8000/chat"
$env:LOAD_INTERVAL_SECONDS="30"
$env:LOAD_REQUEST_TIMEOUT_SECONDS="45"

$env:LOAD_PROMPT_MODE="random_text"
$env:LOAD_RANDOM_TEXT_MIN_WORDS="30"
$env:LOAD_RANDOM_TEXT_MAX_WORDS="80"
$env:LOAD_RANDOM_TEXT_TOPICS="observability|cloud monitoring|incident response|Grafana dashboard|Prometheus metrics"
$env:LOAD_RANDOM_TEXT_PROMPT_TEMPLATE="Wygeneruj losowy tekst po polsku na temat '{topic}'. Tekst ma miec okolo {word_count} slow. Nie dodawaj list punktowanych ani metakomentarza."
```

Start the full demo with the load generator:

```powershell
docker compose --profile load down -v
docker compose --profile load up -d --build --force-recreate
```

Verify that Claude is active:

```powershell
Invoke-RestMethod http://localhost:8000/ | ConvertTo-Json
docker compose exec -T llm-chatbot printenv LLM_PROVIDER LLM_MODEL
```

Start only Prometheus and the chatbot:

```powershell
docker compose up -d --build
```

To continuously generate chatbot traffic for Prometheus, start the optional
load generator profile:

```powershell
docker compose --profile load up -d --build
```

The generator sends one `/chat` request every `LOAD_INTERVAL_SECONDS` seconds.
When `LLM_PROVIDER=anthropic`, these requests use real Claude API tokens. Set a
higher interval in `.env` to reduce token usage:

```text
LOAD_INTERVAL_SECONDS=60
```

By default, the generator asks the chatbot to generate random Polish text with
a randomized word count:

```text
LOAD_PROMPT_MODE=random_text
LOAD_RANDOM_TEXT_MIN_WORDS=80
LOAD_RANDOM_TEXT_MAX_WORDS=180
LOAD_RANDOM_TEXT_TOPICS=observability|cloud monitoring|incident response
```

For fixed prompts instead, set `LOAD_PROMPT_MODE=static_prompts`. Generator
prompts are configured in `.env` as a pipe-separated list:

```text
LOAD_PROMPT_MODE=static_prompts
LOAD_PROMPTS=Prompt one|Prompt two|Prompt three
```

Stop the continuous generator:

```powershell
docker compose --profile load stop load-generator
```

To connect an OpenAI-compatible chat API instead, set these variables in
`docker-compose.yml` or in a local `.env` file:

```text
LLM_PROVIDER=openai_compatible
LLM_MODEL=<model-name>
LLM_MAX_TOKENS=512
LLM_API_URL=<chat-completions-compatible-endpoint>
LLM_API_KEY=<api-key>
```

Example PromQL queries:

```promql
llm_chat_requests_total
rate(llm_chat_requests_total[1m])
histogram_quantile(0.95, rate(llm_chat_latency_seconds_bucket[5m]))
llm_chat_errors_total
llm_chat_prompt_tokens_total
llm_chat_completion_tokens_total
llm_chat_inflight_requests
```
