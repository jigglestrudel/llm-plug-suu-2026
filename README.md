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
To connect an OpenAI-compatible chat API, set these variables in `docker-compose.yml`
or in a local `.env` file:

```text
LLM_PROVIDER=openai_compatible
LLM_MODEL=<model-name>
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
