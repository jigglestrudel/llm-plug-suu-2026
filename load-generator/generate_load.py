import os
import random
import time

import requests


CHATBOT_URL = os.getenv("CHATBOT_URL", "http://llm-chatbot:8000/chat")
LOAD_INTERVAL_SECONDS = float(os.getenv("LOAD_INTERVAL_SECONDS", "30"))
LOAD_REQUEST_TIMEOUT_SECONDS = float(os.getenv("LOAD_REQUEST_TIMEOUT_SECONDS", "45"))
LOAD_PROMPT_MODE = os.getenv("LOAD_PROMPT_MODE", "random_text")
LOAD_PROMPTS = os.getenv(
    "LOAD_PROMPTS",
    "Jakie metryki Prometheusa sa najwazniejsze dla obserwowalnosci LLM?",
)
PROMPTS = [prompt.strip() for prompt in LOAD_PROMPTS.split("|") if prompt.strip()]
LOAD_RANDOM_TEXT_MIN_WORDS = int(os.getenv("LOAD_RANDOM_TEXT_MIN_WORDS", "80"))
LOAD_RANDOM_TEXT_MAX_WORDS = int(os.getenv("LOAD_RANDOM_TEXT_MAX_WORDS", "180"))
LOAD_RANDOM_TEXT_TOPICS = os.getenv(
    "LOAD_RANDOM_TEXT_TOPICS",
    "observability|cloud monitoring|incident response",
)
RANDOM_TEXT_TOPICS = [
    topic.strip() for topic in LOAD_RANDOM_TEXT_TOPICS.split("|") if topic.strip()
]
LOAD_RANDOM_TEXT_PROMPT_TEMPLATE = os.getenv(
    "LOAD_RANDOM_TEXT_PROMPT_TEMPLATE",
    (
        "Wygeneruj losowy tekst po polsku na temat '{topic}'. "
        "Tekst ma miec okolo {word_count} slow. "
        "Nie dodawaj list punktowanych ani metakomentarza."
    ),
)


def build_random_text_prompt() -> str:
    min_words = min(LOAD_RANDOM_TEXT_MIN_WORDS, LOAD_RANDOM_TEXT_MAX_WORDS)
    max_words = max(LOAD_RANDOM_TEXT_MIN_WORDS, LOAD_RANDOM_TEXT_MAX_WORDS)
    word_count = random.randint(min_words, max_words)
    topic = random.choice(RANDOM_TEXT_TOPICS)

    return LOAD_RANDOM_TEXT_PROMPT_TEMPLATE.format(
        topic=topic,
        word_count=word_count,
    )


def build_prompt() -> str:
    if LOAD_PROMPT_MODE == "random_text":
        return build_random_text_prompt()

    return random.choice(PROMPTS)


def send_prompt(prompt: str) -> None:
    response = requests.post(
        CHATBOT_URL,
        json={"message": prompt},
        timeout=LOAD_REQUEST_TIMEOUT_SECONDS,
    )
    response.raise_for_status()
    data = response.json()
    answer = data.get("answer", "")
    usage = data.get("usage", {})

    print(
        {
            "prompt": prompt,
            "provider": data.get("provider"),
            "model": data.get("model"),
            "prompt_tokens": usage.get("prompt_tokens"),
            "completion_tokens": usage.get("completion_tokens"),
            "answer_preview": answer[:120],
        },
        flush=True,
    )


def main() -> None:
    print(
        {
            "status": "started",
            "chatbot_url": CHATBOT_URL,
            "interval_seconds": LOAD_INTERVAL_SECONDS,
            "prompt_mode": LOAD_PROMPT_MODE,
        },
        flush=True,
    )

    while True:
        prompt = build_prompt()
        try:
            send_prompt(prompt)
        except Exception as exc:
            print(
                {
                    "status": "error",
                    "error_type": exc.__class__.__name__,
                    "error": str(exc),
                },
                flush=True,
            )

        time.sleep(LOAD_INTERVAL_SECONDS)


if __name__ == "__main__":
    main()
