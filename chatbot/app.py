import os
import time
from typing import Any

import httpx
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from prometheus_client import Counter, Gauge, Histogram, generate_latest
from pydantic import BaseModel
from starlette.responses import PlainTextResponse

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

DEFAULT_PROVIDER = os.getenv("LLM_PROVIDER", "mock")
DEFAULT_MODEL = os.getenv("LLM_MODEL", "mock-observability-bot")
LLM_MAX_TOKENS = int(os.getenv("LLM_MAX_TOKENS", "512"))
LLM_SYSTEM_PROMPT = os.getenv(
    "LLM_SYSTEM_PROMPT",
    "You are a short, practical observability assistant. Answer in Polish.",
)

ANTHROPIC_API_URL = os.getenv("ANTHROPIC_API_URL", "https://api.anthropic.com/v1/messages")
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "")
ANTHROPIC_VERSION = os.getenv("ANTHROPIC_VERSION", "2023-06-01")

OPENAI_API_URL = os.getenv("OPENAI_API_URL", "https://api.openai.com/v1/chat/completions")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")

GEMINI_API_URL = os.getenv("GEMINI_API_URL", "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")

HTTP_REQUESTS_TOTAL = Counter(
    "chatbot_http_requests_total",
    "Total HTTP requests handled by the chatbot service.",
    ["endpoint", "method", "status"],
)
LLM_REQUESTS_TOTAL = Counter(
    "llm_chat_requests_total",
    "Total LLM chat requests.",
    ["provider", "model", "status"],
)
LLM_ERRORS_TOTAL = Counter(
    "llm_chat_errors_total",
    "Total LLM chat errors.",
    ["provider", "model", "error_type"],
)
LLM_LATENCY_SECONDS = Histogram(
    "llm_chat_latency_seconds",
    "LLM chat request latency in seconds.",
    ["provider", "model", "status"],
    buckets=(0.05, 0.1, 0.25, 0.5, 1, 2.5, 5, 10, 30),
)
LLM_PROMPT_TOKENS_TOTAL = Counter(
    "llm_chat_prompt_tokens_total",
    "Estimated or provider-reported prompt tokens.",
    ["provider", "model"],
)
LLM_COMPLETION_TOKENS_TOTAL = Counter(
    "llm_chat_completion_tokens_total",
    "Estimated or provider-reported completion tokens.",
    ["provider", "model"],
)
LLM_INFLIGHT_REQUESTS = Gauge(
    "llm_chat_inflight_requests",
    "Current number of in-flight LLM chat requests.",
    ["provider", "model"],
)
LLM_LAST_REQUEST_TIMESTAMP = Gauge(
    "llm_chat_last_request_timestamp_seconds",
    "Unix timestamp of the last LLM chat request.",
    ["provider", "model"],
)

class ChatRequest(BaseModel):
    message: str
    provider: str | None = None
    model: str | None = None

def estimate_tokens(text: str) -> int:
    return max(1, len(text.split()))

def mock_chat(message: str, model: str) -> dict[str, Any]:
    answer = (
        f"To pytanie zostalo obsluzone przez mock LLM (model: {model}). "
        "Prometheus zbiera metryki liczby zapytan, opoznienia, bledow i tokenow "
        "z endpointu /metrics tej uslugi."
    )
    if "prometheus" in message.lower():
        answer = (
            "Prometheus scrapuje endpoint /metrics chatbota. "
            "Najwazniejsze metryki to llm_chat_requests_total, "
            "llm_chat_latency_seconds, llm_chat_errors_total oraz liczniki tokenow."
        )
    return {
        "answer": answer,
        "prompt_tokens": estimate_tokens(message),
        "completion_tokens": estimate_tokens(answer),
    }

def openai_compatible_chat(message: str, model: str, url: str, key: str) -> dict[str, Any]:
    if not url:
        raise RuntimeError("API URL is required for openai_compatible provider")

    headers = {"Content-Type": "application/json"}
    if key:
        headers["Authorization"] = f"Bearer {key}"

    payload = {
        "model": model,
        "max_tokens": LLM_MAX_TOKENS,
        "messages": [
            {"role": "system", "content": LLM_SYSTEM_PROMPT},
            {"role": "user", "content": message},
        ],
    }

    with httpx.Client() as client:
        response = client.post(url, headers=headers, json=payload, timeout=30)
        response.raise_for_status()
        data = response.json()

    answer = data["choices"][0]["message"]["content"]
    usage = data.get("usage", {})
    return {
        "answer": answer,
        "prompt_tokens": usage.get("prompt_tokens", estimate_tokens(message)),
        "completion_tokens": usage.get("completion_tokens", estimate_tokens(answer)),
    }

def anthropic_chat(message: str, model: str) -> dict[str, Any]:
    if not ANTHROPIC_API_KEY:
        raise RuntimeError("ANTHROPIC_API_KEY is required for anthropic provider")

    payload = {
        "model": model,
        "max_tokens": LLM_MAX_TOKENS,
        "system": LLM_SYSTEM_PROMPT,
        "messages": [{"role": "user", "content": message}],
    }
    headers = {
        "Content-Type": "application/json",
        "x-api-key": ANTHROPIC_API_KEY,
        "anthropic-version": ANTHROPIC_VERSION,
    }

    with httpx.Client() as client:
        response = client.post(ANTHROPIC_API_URL, headers=headers, json=payload, timeout=30)
        response.raise_for_status()
        data = response.json()

    text_parts = [
        block.get("text", "")
        for block in data.get("content", [])
        if block.get("type") == "text"
    ]
    answer = "\n".join(part for part in text_parts if part).strip()
    usage = data.get("usage", {})
    return {
        "answer": answer,
        "prompt_tokens": usage.get("input_tokens", estimate_tokens(message)),
        "completion_tokens": usage.get("output_tokens", estimate_tokens(answer)),
    }

def call_llm(message: str, provider: str, model: str) -> dict[str, Any]:
    if provider == "anthropic":
        return anthropic_chat(message, model)
    if provider == "openai":
        return openai_compatible_chat(message, model, OPENAI_API_URL, OPENAI_API_KEY)
    if provider == "gemini":
        return openai_compatible_chat(message, model, GEMINI_API_URL, GEMINI_API_KEY)
    if provider == "openai_compatible":
        old_url = os.getenv("LLM_API_URL", "")
        old_key = os.getenv("LLM_API_KEY", "")
        return openai_compatible_chat(message, model, old_url, old_key)
    
    return mock_chat(message, model)

@app.get("/")
def index():
    HTTP_REQUESTS_TOTAL.labels(endpoint="/", method="GET", status="success").inc()
    return {
        "service": "llm-plug-chatbot",
        "chat": "/chat",
        "metrics": "/metrics",
        "models": "/models",
        "default_provider": DEFAULT_PROVIDER,
        "default_model": DEFAULT_MODEL,
        "status": "running",
    }

@app.get("/models")
def list_models():
    HTTP_REQUESTS_TOTAL.labels(endpoint="/models", method="GET", status="success").inc()
    return {
        "providers": [
            {
                "id": "mock",
                "name": "Mock Provider (Lokalny)",
                "models": ["mock-observability-bot", "mock-advanced-bot"],
                "configured": True
            },
            {
                "id": "openai",
                "name": "OpenAI",
                "models": ["gpt-4o", "gpt-4o-mini", "gpt-3.5-turbo"],
                "configured": bool(OPENAI_API_KEY)
            },
            {
                "id": "anthropic",
                "name": "Anthropic Claude",
                "models": ["claude-3-5-sonnet-latest", "claude-3-5-haiku-latest"],
                "configured": bool(ANTHROPIC_API_KEY)
            },
            {
                "id": "gemini",
                "name": "Google Gemini",
                "models": ["gemini-2.5-flash-lite", "gemini-3.1-flash-lite", "gemini-2.5-flash"],
                "configured": bool(GEMINI_API_KEY)
            }
        ]
    }

@app.post("/chat")
def chat(body: ChatRequest):
    started = time.perf_counter()
    
    provider = body.provider or DEFAULT_PROVIDER
    model = body.model or DEFAULT_MODEL

    LLM_INFLIGHT_REQUESTS.labels(provider=provider, model=model).inc()
    LLM_LAST_REQUEST_TIMESTAMP.labels(provider=provider, model=model).set(time.time())

    try:
        message = body.message.strip()
        if not message:
            HTTP_REQUESTS_TOTAL.labels(endpoint="/chat", method="POST", status="bad_request").inc()
            LLM_REQUESTS_TOTAL.labels(provider=provider, model=model, status="bad_request").inc()
            return {"error": "message is required"}

        if message == "FORCE_ERROR_TEST":
            raise ValueError("Symulowany błąd wygenerowany z panelu testowego UI")

        result = call_llm(message, provider, model)
        elapsed = time.perf_counter() - started

        LLM_REQUESTS_TOTAL.labels(provider=provider, model=model, status="success").inc()
        LLM_LATENCY_SECONDS.labels(provider=provider, model=model, status="success").observe(elapsed)
        LLM_PROMPT_TOKENS_TOTAL.labels(provider=provider, model=model).inc(result["prompt_tokens"])
        LLM_COMPLETION_TOKENS_TOTAL.labels(provider=provider, model=model).inc(result["completion_tokens"])
        HTTP_REQUESTS_TOTAL.labels(endpoint="/chat", method="POST", status="success").inc()

        return {
            "answer": result["answer"],
            "provider": provider,
            "model": model,
            "usage": {
                "prompt_tokens": result["prompt_tokens"],
                "completion_tokens": result["completion_tokens"],
            },
        }
    except Exception as exc:
        elapsed = time.perf_counter() - started
        error_type = exc.__class__.__name__

        LLM_REQUESTS_TOTAL.labels(provider=provider, model=model, status="error").inc()
        LLM_ERRORS_TOTAL.labels(provider=provider, model=model, error_type=error_type).inc()
        LLM_LATENCY_SECONDS.labels(provider=provider, model=model, status="error").observe(elapsed)
        HTTP_REQUESTS_TOTAL.labels(endpoint="/chat", method="POST", status="error").inc()

        return {"error": str(exc), "error_type": error_type}
    finally:
        LLM_INFLIGHT_REQUESTS.labels(provider=provider, model=model).dec()

@app.get("/metrics")
def metrics():
    HTTP_REQUESTS_TOTAL.labels(endpoint="/metrics", method="GET", status="success").inc()
    return PlainTextResponse(generate_latest(), media_type="text/plain; version=0.0.4")