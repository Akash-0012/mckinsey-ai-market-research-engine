"""Shared workflow helpers for LangGraph stages and artifact persistence."""

import json
import uuid
from datetime import datetime
from pathlib import Path


def new_job_id() -> str:
    return (
        "job_"
        + datetime.now().strftime("%Y%m%d_%H%M%S")
        + "_"
        + uuid.uuid4().hex[:8]
    )


def log_stage(name: str) -> None:
    print("\n" + "=" * 60)
    print(f"STAGE: {name}")
    print("=" * 60)


def run_stage(name: str, function, *args, **kwargs):
    """Run one stage and report errors with the stage name."""
    log_stage(name)
    try:
        result = function(*args, **kwargs)
        print(f"[workflow] {name} completed")
        return result
    except Exception as exc:
        print(f"[workflow] ERROR in {name}: {type(exc).__name__}: {exc}")
        raise RuntimeError(f"Research pipeline stopped during: {name}") from exc


def save_json(path: Path, data) -> None:
    """Save JSON using UTF-8."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as file:
        json.dump(data, file, indent=2, ensure_ascii=False, default=str)


def model_to_dict(value):
    """Convert a Pydantic model to a JSON-compatible dictionary."""
    if hasattr(value, "model_dump"):
        return value.model_dump(mode="json")
    return value


def get_evidence_counts(validated: list) -> dict:
    counts = {"accepted": 0, "needs_review": 0, "rejected": 0}
    for item in validated or []:
        status = item.get("status") if isinstance(item, dict) else getattr(item, "status", None)
        if status in counts:
            counts[status] += 1
    return counts
