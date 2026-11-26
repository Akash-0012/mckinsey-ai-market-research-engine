"""Offline regression tests for PDF punctuation, market-size consistency,
and generic topic adaptation (EV, Cybersecurity, Climate/Air Quality, Healthcare).
Run with: pytest test_generic_topics.py
"""
from pathlib import Path
from unittest.mock import patch

from agents.aggregate import _is_company_offer_claim
from agents.report import write_report
from schemas import Plan, Source, Task, ValidatedEvidence
from services.pdf import _text, make_pdf


def _ev(eid, sid, claim, entity="SourceOrg", topic="growth", status="accepted", year=2025, conf=0.85):
    return ValidatedEvidence(
        evidence_id=eid,
        source_id=sid,
        claim=claim,
        entity=entity,
        topic=topic,
        excerpt=claim,
        excerpt_found=True,
        date="2025-05-01",
        data_year=year,
        status=status,
        reason="Passes all checks",
        confidence=conf,
        task_id="t1",
        task_ids=["t1"],
    )


def _src(sid, domain):
    return Source(source_id=sid, url=f"https://{domain}/article", title=domain, domain=domain, task_id="t1")


def test_pdf_unicode_punctuation_no_question_marks(tmp_path):
    sample = "application\u2011layer, AI\u2011specific, 920,000\u2011strong, 2025\u20132030, \u201cquoted\u201d, \u20b9500"
    cleaned = _text(sample)
    assert "?" not in cleaned
    assert "application-layer" in cleaned
    assert "AI-specific" in cleaned
    assert "920,000-strong" in cleaned
    assert "INR 500" in cleaned

    report = {
        "job_id": "test_unicode_pdf",
        "sections": [{"title": "Executive Summary", "content": sample, "needs_review": False}],
        "charts": [],
        "evidence_appendix": [],
        "warnings": [],
    }
    out = make_pdf(report, question="Unicode Test", out_dir=str(tmp_path), geography="Global", timeframe="2025-2030")
    assert out is not None and Path(out).exists()


def test_market_size_consistency_no_contradiction():
    plan = Plan(
        research_objectives=["Assess EV charging market"],
        tasks=[Task(task_id="t1", task_name="Market size", search_queries=["EV charging market size"])],
        industry="Electric Vehicles",
        geography="Europe",
        timeframe="2025-2030",
    )
    records = [
        _ev("e1", "s1", "The European EV charging market reached EUR 4.2 billion in 2025.", entity="IEA", topic="market size"),
        _ev("e2", "s2", "ChargePoint operates public EV charging stations across Europe.", entity="ChargePoint", topic="competitors"),
    ]
    sources = [_src("s1", "iea.org"), _src("s2", "chargepoint.com")]
    # Even when market_size_series is empty, citing e1 must NOT contradict Method and Limitations
    insights = {
        "key_findings": [{"text": "The European EV charging market reached EUR 4.2 billion in 2025.", "evidence_ids": ["e1"]}],
        "opportunities": [],
        "risks": [],
        "market_size_series": [],
        "competitor_table": [],
        "competitor_candidates": [{"company": "ChargePoint", "source_count": 1, "corroborated": False, "evidence_ids": ["e2"], "source_claims": [{"claim": records[1].claim, "evidence_id": "e2", "source_id": "s2"}]}],
        "charts": [],
        "quality": {},
    }
    with patch("agents.report._llm_sections", return_value=None), patch("agents.report._glossary_section", return_value=None):
        rep = write_report(records, plan=plan, sources=sources, question="EV charging adoption in Europe", insights=insights, generate_pdf=False)

    by_title = {s.title: s.content for s in rep.sections}
    assert "No market-size estimate was confirmed" not in by_title["Method and Limitations"]
    assert "Preliminary competitor leads" in by_title["Competitor Analysis"]
    assert "artificial intelligence" not in by_title["Executive Summary"].lower()
    assert "india" not in by_title["Executive Summary"].lower()


def test_industry_neutral_company_offer_detection():
    assert _is_company_offer_claim("ChargePoint operates EV charging stations across Europe.", "ChargePoint")
    assert _is_company_offer_claim("CrowdStrike provides endpoint cybersecurity software for enterprises.", "CrowdStrike")
    assert _is_company_offer_claim("Philips Healthcare develops diagnostic imaging systems for hospitals.", "Philips Healthcare")
    assert not _is_company_offer_claim("Sequoia Capital invested $50 million in startups.", "Sequoia Capital")
    assert not _is_company_offer_claim("Ministry of Health launched a national program.", "Ministry of Health")


def test_climate_non_commercial_topic_omits_competitors():
    plan = Plan(
        research_objectives=["Assess urban air quality trends"],
        tasks=[Task(task_id="t1", task_name="Air quality trends", search_queries=["urban PM2.5 trends"])],
        industry="Climate and Air Quality",
        geography="European Union",
        timeframe="2020-2025",
    )
    records = [
        _ev("e1", "s1", "Urban PM2.5 concentrations declined by 12% between 2020 and 2024.", entity="EEA", topic="growth"),
        _ev("e2", "s2", "Unverified blog claim about air filters.", entity="Blog", topic="other", status="needs_review", conf=0.45),
    ]
    sources = [_src("s1", "eea.europa.eu"), _src("s2", "exampleblog.com")]
    insights = {
        "key_findings": [{"text": "Urban PM2.5 concentrations declined by 12% between 2020 and 2024.", "evidence_ids": ["e1"]}],
        "opportunities": [],
        "risks": [],
        "market_size_series": [],
        "competitor_table": [],
        "competitor_candidates": [],
        "charts": [],
        "quality": {},
    }
    with patch("agents.report._llm_sections", return_value=None), patch("agents.report._glossary_section", return_value=None):
        rep = write_report(records, plan=plan, sources=sources, question="Climate change and urban air quality trends", insights=insights, generate_pdf=False)

    titles = [s.title for s in rep.sections]
    assert "Competitor Analysis" not in titles
    assert "Key Findings and Trends" in titles
    # needs_review item must not appear in Executive Summary
    exec_sum = next(s.content for s in rep.sections if s.title == "Executive Summary")
    assert "air filters" not in exec_sum.lower()
