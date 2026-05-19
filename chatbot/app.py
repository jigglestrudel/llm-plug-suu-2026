import os
import time
from typing import Any

import requests
from flask import Flask, Response, jsonify, request
from prometheus_client import Counter, Gauge, Histogram, generate_latest


app = Flask(__name__)

LLM_PROVIDER = os.getenv("LLM_PROVIDER", "mock")
LLM_MODEL = os.getenv("LLM_MODEL", "mock-observability-bot")
LLM_API_URL = os.getenv("LLM_API_URL", "")
LLM_API_KEY = os.getenv("LLM_API_KEY", "")
LLM_MAX_TOKENS = int(os.getenv("LLM_MAX_TOKENS", "512"))
LLM_SYSTEM_PROMPT = os.getenv(
    "LLM_SYSTEM_PROMPT",
    "You are a short, practical observability assistant. Answer in Polish.",
)
ANTHROPIC_API_URL = os.getenv(
    "ANTHROPIC_API_URL", "https://api.anthropic.com/v1/messages"
)
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "")
ANTHROPIC_VERSION = os.getenv("ANTHROPIC_VERSION", "2023-06-01")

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


def estimate_tokens(text: str) -> int:
    return max(1, len(text.split()))


def mock_chat(message: str) -> dict[str, Any]:
    answer = (
        "To pytanie zostalo obsluzone przez mock LLM. "
        "Prometheus zbiera metryki liczby zapytan, opoznienia, bledow i tokenow "
        "z endpointu /metrics tej uslugi."
    )

    if "prometheus" in message.lower():
        answer = (
            "Prometheus scrapuje endpoint /metrics chatbota. "
            "Najwazniejsze metryki to llm_chat_requests_total, "
            "llm_chat_latency_seconds, llm_chat_errors_total oraz liczniki tokenow."
        )

    prompt_tokens = estimate_tokens(message)
    completion_tokens = estimate_tokens(answer)

    return {
        "answer": answer,
        "prompt_tokens": prompt_tokens,
        "completion_tokens": completion_tokens,
    }


def openai_compatible_chat(message: str) -> dict[str, Any]:
    if not LLM_API_URL:
        raise RuntimeError("LLM_API_URL is required for openai_compatible provider")

    headers = {"Content-Type": "application/json"}
    if LLM_API_KEY:
        headers["Authorization"] = f"Bearer {LLM_API_KEY}"

    payload = {
        "model": LLM_MODEL,
        "max_tokens": LLM_MAX_TOKENS,
        "messages": [
            {
                "role": "system",
                "content": LLM_SYSTEM_PROMPT,
            },
            {"role": "user", "content": message},
        ],
    }

    response = requests.post(
        LLM_API_URL,
        headers=headers,
        json=payload,
        timeout=30,
    )
    response.raise_for_status()
    data = response.json()

    answer = data["choices"][0]["message"]["content"]
    usage = data.get("usage", {})

    return {
        "answer": answer,
        "prompt_tokens": usage.get("prompt_tokens", estimate_tokens(message)),
        "completion_tokens": usage.get("completion_tokens", estimate_tokens(answer)),
    }


def anthropic_chat(message: str) -> dict[str, Any]:
    if not ANTHROPIC_API_KEY:
        raise RuntimeError("ANTHROPIC_API_KEY is required for anthropic provider")

    payload = {
        "model": LLM_MODEL,
        "max_tokens": LLM_MAX_TOKENS,
        "system": LLM_SYSTEM_PROMPT,
        "messages": [
            {
                "role": "user",
                "content": message,
            }
        ],
    }
    headers = {
        "Content-Type": "application/json",
        "x-api-key": ANTHROPIC_API_KEY,
        "anthropic-version": ANTHROPIC_VERSION,
    }

    response = requests.post(
        ANTHROPIC_API_URL,
        headers=headers,
        json=payload,
        timeout=30,
    )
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


def call_llm(message: str) -> dict[str, Any]:
    if LLM_PROVIDER == "anthropic":
        return anthropic_chat(message)

    if LLM_PROVIDER == "openai_compatible":
        return openai_compatible_chat(message)

    return mock_chat(message)


@app.route("/", methods=["GET"])
def index():
    HTTP_REQUESTS_TOTAL.labels(endpoint="/", method="GET", status="success").inc()
    return jsonify(
        {
            "service": "llm-plug-chatbot",
            "chat": "/chat",
            "metrics": "/metrics",
            "provider": LLM_PROVIDER,
            "model": LLM_MODEL,
            "status": "running",
        }
    )


@app.route("/chat", methods=["POST"])
def chat():
    started = time.perf_counter()
    LLM_INFLIGHT_REQUESTS.labels(provider=LLM_PROVIDER, model=LLM_MODEL).inc()
    LLM_LAST_REQUEST_TIMESTAMP.labels(provider=LLM_PROVIDER, model=LLM_MODEL).set(time.time())

    try:
        payload = request.get_json(force=True)
        message = str(payload.get("message", "")).strip()
        if not message:
            HTTP_REQUESTS_TOTAL.labels(
                endpoint="/chat", method="POST", status="bad_request"
            ).inc()
            LLM_REQUESTS_TOTAL.labels(
                provider=LLM_PROVIDER, model=LLM_MODEL, status="bad_request"
            ).inc()
            return jsonify({"error": "message is required"}), 400

        result = call_llm(message)
        elapsed = time.perf_counter() - started

        LLM_REQUESTS_TOTAL.labels(
            provider=LLM_PROVIDER, model=LLM_MODEL, status="success"
        ).inc()
        LLM_LATENCY_SECONDS.labels(
            provider=LLM_PROVIDER, model=LLM_MODEL, status="success"
        ).observe(elapsed)
        LLM_PROMPT_TOKENS_TOTAL.labels(
            provider=LLM_PROVIDER, model=LLM_MODEL
        ).inc(result["prompt_tokens"])
        LLM_COMPLETION_TOKENS_TOTAL.labels(
            provider=LLM_PROVIDER, model=LLM_MODEL
        ).inc(result["completion_tokens"])
        HTTP_REQUESTS_TOTAL.labels(
            endpoint="/chat", method="POST", status="success"
        ).inc()

        return jsonify(
            {
                "answer": result["answer"],
                "provider": LLM_PROVIDER,
                "model": LLM_MODEL,
                "usage": {
                    "prompt_tokens": result["prompt_tokens"],
                    "completion_tokens": result["completion_tokens"],
                },
            }
        )
    except Exception as exc:
        elapsed = time.perf_counter() - started
        error_type = exc.__class__.__name__

        LLM_REQUESTS_TOTAL.labels(
            provider=LLM_PROVIDER, model=LLM_MODEL, status="error"
        ).inc()
        LLM_ERRORS_TOTAL.labels(
            provider=LLM_PROVIDER, model=LLM_MODEL, error_type=error_type
        ).inc()
        LLM_LATENCY_SECONDS.labels(
            provider=LLM_PROVIDER, model=LLM_MODEL, status="error"
        ).observe(elapsed)
        HTTP_REQUESTS_TOTAL.labels(
            endpoint="/chat", method="POST", status="error"
        ).inc()

        return jsonify({"error": str(exc), "error_type": error_type}), 500
    finally:
        LLM_INFLIGHT_REQUESTS.labels(provider=LLM_PROVIDER, model=LLM_MODEL).dec()


@app.route("/metrics", methods=["GET"])
def metrics():
    HTTP_REQUESTS_TOTAL.labels(endpoint="/metrics", method="GET", status="success").inc()
    return Response(generate_latest(), mimetype="text/plain; version=0.0.4")


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8000)
