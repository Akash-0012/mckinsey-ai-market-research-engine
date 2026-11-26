"""Offline test for task-aware extraction source selection."""
import sys
import os
import types
import importlib.util
from unittest.mock import patch

# Keep this test runnable in a minimal environment without fetching pages.
if "trafilatura" not in sys.modules and importlib.util.find_spec("trafilatura") is None:
    sys.modules["trafilatura"] = types.SimpleNamespace(extract=lambda *a, **k: None, extract_metadata=lambda *a, **k: None)
if importlib.util.find_spec("groq") is None:
    class _GroqStub:
        def __init__(self, *args, **kwargs):
            pass
    sys.modules["groq"] = types.SimpleNamespace(
        Groq=_GroqStub,
        APIStatusError=Exception,
        APIConnectionError=Exception,
        APITimeoutError=Exception,
    )
    os.environ.setdefault("GROQ_API_KEY", "offline-test-key")

from agents.extract import extract_many, is_company_offer_claim, extract, _Claim, _Claims
from services.fetch import FetchedPage
from schemas import Plan, Task, Source


def test_competitor_task_gets_extra_distinct_sources():
    plan = Plan(
        research_objectives=["Market and competitor landscape"],
        industry="Artificial Intelligence",
        geography="India",
        timeframe="2025-2030",
        tasks=[
            Task(task_id="t1", task_name="Market size", search_queries=["market size"]),
            Task(task_id="t4", task_name="Competitor landscape", search_queries=["AI companies products"]),
        ],
    )
    sources = []
    for i in range(4):
        sources.append(Source(
            source_id=f"c{i}", url=f"https://publisher{i}.example/company{i}",
            title=f"Competitor source {i}", domain=f"publisher{i}.example",
            score=1.0-i*0.01, task_ids=["t4"], task_id="t4",
        ))
    for i in range(3):
        sources.append(Source(
            source_id=f"m{i}", url=f"https://market{i}.example/market{i}",
            title=f"Market source {i}", domain=f"market{i}.example",
            score=0.9-i*0.01, task_ids=["t1"], task_id="t1",
        ))
    with patch("agents.extract._safe_extract", side_effect=lambda source: [source.source_id]):
        result = extract_many(sources, per_task=2, workers=1, plan=plan)
    ids = set(result)
    assert {f"c{i}" for i in range(4)} <= ids
    assert len({f"m{i}" for i in range(3)} & ids) == 2


def test_company_offer_classifier_excludes_funding_and_laws():
    assert is_company_offer_claim(
        "CrossML is an AI product engineering company that delivers AI solutions.", "CrossML"
    )
    assert not is_company_offer_claim(
        "OpenAI raised multi-billion-dollar rounds during the same period.", "OpenAI"
    )
    assert not is_company_offer_claim(
        "Bhartiya Nyaya Sanhita, 2023 provides criminal-liability provisions applicable to malicious AI use.",
        "Bhartiya Nyaya Sanhita, 2023",
    )


def test_extractor_relabels_supported_company_offer_as_competitors():
    source = Source(
        source_id="s_test", url="https://crossml.example/about", title="CrossML",
        content="CrossML is an AI product engineering company that delivers AI solutions.",
        task_id="t1", task_ids=["t1"],
    )
    claim = _Claim(
        claim="CrossML is an AI product engineering company that delivers AI solutions.",
        entity="CrossML", topic="other",
        excerpt="CrossML is an AI product engineering company that delivers AI solutions.",
    )
    with patch("agents.extract.fetch_page", return_value=FetchedPage(text=source.content, pub_date=None)), \
         patch("agents.extract.ask_json", return_value=_Claims(claims=[claim])):
        result = extract(source)
    assert len(result) == 1
    assert result[0].topic == "competitors"
