import json
import os
import random
import threading
import time

from dotenv import load_dotenv
from groq import Groq, APIStatusError, APIConnectionError, APITimeoutError

load_dotenv(override=True)

api_key = os.getenv("GROQ_API_KEY")
if not api_key:
    raise ValueError("GROQ_API_KEY is missing from .env")

client = Groq(api_key=api_key, timeout=90.0)

MODELS = [
    os.getenv("GROQ_MODEL"),
    "openai/gpt-oss-120b",
    "openai/gpt-oss-20b",
    "qwen/qwen3.8-27b",
]
MODELS = list(dict.fromkeys(m for m in MODELS if m))

# Track per-model rate-limit cooldowns so we fall back immediately instead of
# sleeping 65s on an exhausted model while other models are available.
_COOLDOWN_LOCK = threading.Lock()
_MODEL_COOLDOWN_UNTIL: dict[str, float] = {}
_SHORT_WAIT_LIMIT = 8.0


class GroqUnreachable(RuntimeError):
    """Groq API cannot be reached."""


# Keep the old name in case another file imports it.
GeminiUnreachable = GroqUnreachable


def _parse_retry_after(error) -> float | None:
    response = getattr(error, "response", None)
    headers = getattr(response, "headers", None) if response is not None else None
    if not headers:
        return None
    raw = headers.get("retry-after") or headers.get("Retry-After")
    if not raw:
        return None
    try:
        val = float(raw)
        return val if val > 0 else None
    except (TypeError, ValueError):
        return None


def _set_cooldown(model: str, seconds: float) -> None:
    with _COOLDOWN_LOCK:
        _MODEL_COOLDOWN_UNTIL[model] = max(
            _MODEL_COOLDOWN_UNTIL.get(model, 0.0),
            time.monotonic() + min(seconds, 180.0),
        )


def _cooldown_remaining(model: str) -> float:
    with _COOLDOWN_LOCK:
        return max(0.0, _MODEL_COOLDOWN_UNTIL.get(model, 0.0) - time.monotonic())


def ask_json(prompt, schema=None, attempts_per_model=1, temperature=None):
    """Ask Groq for JSON, validate it, and fall back immediately when a model is rate-limited."""

    system_prompt = "Return only one valid JSON object. Do not include markdown fences."
    if schema:
        schema_json = json.dumps(schema.model_json_schema(), ensure_ascii=False)
        system_prompt += "\nThe JSON must follow this schema:\n" + schema_json

    if not MODELS:
        raise RuntimeError("No Groq models were configured")

    last_error = None

    # Allow up to 2 full passes across the model list in case all models briefly cool down.
    for _pass in range(2):
        ready_models = [m for m in MODELS if _cooldown_remaining(m) <= 0]
        if not ready_models:
            soonest = min(_cooldown_remaining(m) for m in MODELS)
            wait_s = min(soonest + random.uniform(0.3, 1.0), 30.0)
            print(f"[llm] all models cooling down; waiting {wait_s:.1f}s")
            time.sleep(wait_s)
            ready_models = sorted(MODELS, key=_cooldown_remaining)

        for model in ready_models:
            for attempt in range(attempts_per_model):
                try:
                    kwargs = {
                        "model": model,
                        "messages": [
                            {"role": "system", "content": system_prompt},
                            {"role": "user", "content": prompt},
                        ],
                        "response_format": {"type": "json_object"},
                        "max_completion_tokens": 8192,
                    }
                    if temperature is not None:
                        kwargs["temperature"] = temperature

                    response = client.chat.completions.create(**kwargs)
                    content = response.choices[0].message.content
                    if not content:
                        raise ValueError("Model returned empty content")

                    data = json.loads(content)
                    result = schema.model_validate(data) if schema else data
                    print(f"[llm] used model: {model}")
                    return result

                except APIStatusError as e:
                    last_error = e
                    status = getattr(e, "status_code", 0)

                    if status == 429:
                        retry_after = _parse_retry_after(e)
                        if retry_after is not None and retry_after > _SHORT_WAIT_LIMIT:
                            _set_cooldown(model, retry_after)
                            print(f"[llm] {model} HTTP 429 (cooldown {retry_after:.0f}s); switching model")
                            break
                        if attempt + 1 < attempts_per_model:
                            delay = (retry_after or (2.0 * (attempt + 1))) + random.uniform(0.3, 1.0)
                            print(f"[llm] {model} HTTP 429; retrying in {delay:.1f}s")
                            time.sleep(min(delay, _SHORT_WAIT_LIMIT))
                            continue
                        _set_cooldown(model, 15.0)
                        break

                    if status in (408, 409, 500, 502, 503, 504):
                        if attempt + 1 < attempts_per_model:
                            time.sleep(2.0 * (attempt + 1) + random.uniform(0.2, 0.8))
                            continue
                        break

                    # Non-retryable error: try next model immediately.
                    break

                except (APIConnectionError, APITimeoutError) as e:
                    last_error = e
                    if attempt + 1 < attempts_per_model:
                        time.sleep(2.0 * (attempt + 1))

                except (ValueError, TypeError) as e:
                    last_error = e
                    time.sleep(0.5)

    if last_error:
        raise last_error

    raise RuntimeError("No Groq models were configured")


def check_groq():
    """Return (ok, message) for a quick Groq connection test."""
    try:
        result = ask_json(
            'Return exactly this JSON object: {"ok": true}',
            attempts_per_model=1,
        )
        if result.get("ok") is True:
            return True, "Groq is reachable."
        return False, "Groq responded, but the JSON was unexpected."
    except Exception as e:
        return False, f"Groq check failed: {type(e).__name__}."


# Keep the old function name if other project files call it.
check_gemini = check_groq