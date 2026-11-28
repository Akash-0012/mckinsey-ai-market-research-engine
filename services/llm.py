import json
import os
from dotenv import load_dotenv
from google import genai

load_dotenv(override=True)


class GeminiUnreachable(RuntimeError):
    pass


def _make_client():
    key = os.getenv("GEMINI_API_KEY")
    if not key:
        raise ValueError("GEMINI_API_KEY is missing from .env")
    try:
        return genai.Client(api_key=key, http_options={"timeout": 20000})
    except Exception:
        return genai.Client(api_key=key)


client = _make_client()

_ALL_MODELS = [
    os.getenv("GEMINI_MODEL"),
    "gemini-3.1-flash-lite",
    "gemini-3.5-flash-lite",
    "gemini-3.6-flash",
]
MODELS = list(dict.fromkeys([m.strip() for m in _ALL_MODELS if m and m.strip()]))


def ask_json(prompt, schema=None, attempts_per_model=1, temperature=None):
    if not MODELS:
        raise RuntimeError("No Gemini models were configured")
    cfg = {"response_mime_type": "application/json"}
    if schema is not None:
        cfg["response_schema"] = schema
    if temperature is not None:
        cfg["temperature"] = temperature

    tries = max(1, int(attempts_per_model or 1))
    last_err = None
    for model in MODELS[:4]:
        for _ in range(tries):
            try:
                resp = client.models.generate_content(
                    model=model,
                    contents=prompt,
                    config=cfg,
                )
                raw = getattr(resp, "text", None)
                if not raw:
                    raise ValueError("Empty response")
                return schema.model_validate_json(raw) if schema is not None else json.loads(raw)
            except Exception as exc:
                last_err = exc
                continue

    if last_err:
        raise last_err
    raise RuntimeError("No Gemini models were configured")


def check_gemini():
    try:
        res = ask_json("Return JSON: {\"ok\": true}")
        if isinstance(res, dict) and res.get("ok") is True:
            return True, "Gemini is reachable."
        return False, "Gemini responded with unexpected JSON."
    except Exception as exc:
        return False, f"Gemini check failed: {type(exc).__name__}."
