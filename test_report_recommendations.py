from agents.report import _recommendations_from_insights, _usable_recommendations
from schemas import ValidatedEvidence


def ev(eid, claim, source):
    return ValidatedEvidence(
        evidence_id=eid,
        claim=claim,
        entity="India",
        topic="growth",
        excerpt=claim,
        source_id=source,
        excerpt_found=True,
        status="accepted",
        reason="accepted",
        confidence=0.9,
        task_id="t1",
    )


def test_citation_only_recommendations_are_rejected():
    assert not _usable_recommendations(["[E1]", "(verify the current status) [E2]"])


def test_fallback_recommendations_are_actionable_and_cited():
    a = ev("a", "India's AI consulting services market is forecast to grow at a 30.2% CAGR.", "s1")
    b = ev("b", "India's AI workforce requires stronger skills development.", "s2")
    c = ev("c", "AI infrastructure capacity is expanding in India.", "s3")
    pool = [a, b, c]
    alias = {"a": "E1", "b": "E2", "c": "E3"}
    by_alias = {"E1": a, "E2": b, "E3": c}
    insights = {
        "opportunities": [{"text": a.claim, "evidence_ids": ["a"]}],
        "risks": [{"text": b.claim, "evidence_ids": ["b"]}],
        "key_findings": [{"text": c.claim, "evidence_ids": ["c"]}],
    }
    text = _recommendations_from_insights(insights, alias, by_alias, pool)
    assert "pilot" in text.lower()
    assert "review process" in text.lower()
    assert "[E1]" in text and "[E2]" in text and "[E3]" in text
