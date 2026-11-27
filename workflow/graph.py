from uuid import uuid4
"""Native LangGraph research workflow with RetryPolicy, conditional routing, and checkpointing."""

from datetime import datetime
from pathlib import Path
from typing import Any, Optional, TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.types import RetryPolicy

from agents.aggregate import aggregate
from agents.extract import extract_many
from agents.planner import plan as create_plan
from agents.report import write_report
from agents.search import find_sources
from agents.validate import check_support, validate
from schemas import Evidence, Plan, Report, ReportSection, Source, Task, ValidatedEvidence
from services.pdf import make_pdf
from workflow.db import open_checkpointer, upsert_research_job
from workflow.utils import (
    get_evidence_counts,
    log_stage,
    model_to_dict,
    new_job_id,
    save_json,
)

MIN_ACCEPTED_FOR_FULL_RUN = 6

TRANSIENT_RETRY = RetryPolicy(
    initial_interval=2.0,
    backoff_factor=2.0,
    max_interval=20.0,
    max_attempts=3,
    jitter=True,
)


class ResearchState(TypedDict, total=False):
    job_id: str
    question: str
    geography: Optional[str]
    timeframe: Optional[str]
    industry: Optional[str]
    per_task: int
    extraction_workers: int
    support_workers: int
    refine_attempts: int
    plan: Optional[Plan]
    sources: list[Source]
    seen_urls: list[str]
    evidence: list[Evidence]
    validated: list[ValidatedEvidence]
    insights: dict[str, Any]
    report: Optional[Report]
    pdf_path: Optional[str]
    summary_path: Optional[str]
    stages: list[str]
    error: Optional[str]


def _append_stage(state: ResearchState, name: str) -> list[str]:
    return list(state.get("stages") or []) + [name]


def _to_sources(items: list[Any]) -> list[Source]:
    out: list[Source] = []
    for item in items or []:
        out.append(item if isinstance(item, Source) else Source.model_validate(item))
    return out


def _to_evidence(items: list[Any]) -> list[Evidence]:
    out: list[Evidence] = []
    for item in items or []:
        out.append(item if isinstance(item, Evidence) else Evidence.model_validate(item))
    return out


def _to_validated(items: list[Any]) -> list[ValidatedEvidence]:
    out: list[ValidatedEvidence] = []
    for item in items or []:
        out.append(
            item
            if isinstance(item, ValidatedEvidence)
            else ValidatedEvidence.model_validate(item)
        )
    return out


def planner_node(state: ResearchState) -> dict[str, Any]:
    log_stage("1. Research Planning")
    research_plan = create_plan(
        query=state["question"],
        geography=state.get("geography"),
        timeframe=state.get("timeframe"),
        industry=state.get("industry"),
    )
    if not research_plan or not getattr(research_plan, "tasks", None):
        raise RuntimeError("Planner returned a research plan without tasks.")
    print(f"Research tasks: {len(research_plan.tasks)}")
    return {
        "plan": research_plan,
        "refine_attempts": int(state.get("refine_attempts") or 0),
        "stages": _append_stage(state, "planner"),
    }


def search_node(state: ResearchState) -> dict[str, Any]:
    log_stage("2. Source Discovery")
    plan_obj = state["plan"]
    sources = _to_sources(find_sources(plan_obj))
    if not sources:
        raise RuntimeError("Search returned no usable sources. The pipeline cannot continue.")
    seen = list(dict.fromkeys(
        list(state.get("seen_urls") or []) + [s.url for s in sources if getattr(s, "url", None)]
    ))
    print(f"Sources discovered: {len(sources)}")
    return {
        "sources": sources,
        "seen_urls": seen,
        "stages": _append_stage(state, "search"),
    }


def extract_node(state: ResearchState) -> dict[str, Any]:
    log_stage("3. Evidence Extraction")
    per_task = int(state.get("per_task", 3))
    workers = int(state.get("extraction_workers", 4))
    evidence = _to_evidence(extract_many(state.get("sources") or [], per_task=per_task, workers=workers))
    if not evidence:
        raise RuntimeError("Extraction returned no evidence. The pipeline cannot produce a reliable report.")
    print(f"Evidence extracted: {len(evidence)}")
    return {
        "evidence": evidence,
        "stages": _append_stage(state, "extract"),
    }


def validate_node(state: ResearchState) -> dict[str, Any]:
    log_stage("4. Evidence Validation")
    validated = _to_validated(
        validate(
            state.get("evidence") or [],
            sources=state.get("sources") or [],
            plan=state.get("plan"),
            llm_check=False,
        )
    )
    print(f"Initially validated: {len(validated)}")
    return {
        "validated": validated,
        "stages": _append_stage(state, "validate"),
    }


def support_check_node(state: ResearchState) -> dict[str, Any]:
    log_stage("5. Semantic Support Verification")
    workers = int(state.get("support_workers", 3))
    validated = _to_validated(check_support(state.get("validated") or [], workers=workers))
    counts = get_evidence_counts(validated)
    print("\nFinal evidence status:")
    print(f"Accepted:     {counts['accepted']}")
    print(f"Needs review: {counts['needs_review']}")
    print(f"Rejected:     {counts['rejected']}")
    return {
        "validated": validated,
        "stages": _append_stage(state, "support_check"),
    }


def refine_search_node(state: ResearchState) -> dict[str, Any]:
    """Agentic recovery step: broaden search queries and merge new validated evidence."""
    log_stage("5b. Adaptive Query Refinement")
    attempts = int(state.get("refine_attempts") or 0) + 1
    base_plan: Plan = state["plan"]
    seen_urls = set(state.get("seen_urls") or [])

    refined_tasks: list[Task] = []
    for t in base_plan.tasks[:3]:
        q_base = " ".join(
            p for p in (
                state.get("question") or "",
                state.get("geography") or "",
                state.get("timeframe") or "",
                t.task_name or "",
            )
            if p
        ).strip()
        extra_queries = [f"{q_base} data report statistics", f"{q_base} market analysis overview"]
        refined_tasks.append(
            Task(
                task_id=f"{t.task_id}_r{attempts}",
                task_name=t.task_name,
                search_queries=extra_queries,
            )
        )

    followup_plan = Plan(
        research_objectives=list(base_plan.research_objectives or []),
        tasks=refined_tasks,
    )
    new_sources = [
        s for s in _to_sources(find_sources(followup_plan))
        if getattr(s, "url", None) not in seen_urls
    ]
    if not new_sources:
        return {
            "refine_attempts": attempts,
            "stages": _append_stage(state, "refine_search"),
        }

    for s in new_sources:
        seen_urls.add(s.url)

    new_ev = _to_evidence(
        extract_many(
            new_sources,
            per_task=max(1, int(state.get("per_task", 2))),
            workers=int(state.get("extraction_workers", 1)),
        )
    )
    new_val = _to_validated(
        validate(new_ev, sources=new_sources, plan=base_plan, llm_check=False)
    )
    if new_val:
        new_val = _to_validated(
            check_support(new_val, workers=int(state.get("support_workers", 1)))
        )

    merged_sources = list(state.get("sources") or []) + new_sources
    merged_evidence = list(state.get("evidence") or []) + new_ev

    existing_val = list(state.get("validated") or [])
    seen_claims = {v.claim.strip().lower() for v in existing_val if getattr(v, "claim", None)}
    for v in new_val:
        ck = (v.claim or "").strip().lower()
        if ck and ck not in seen_claims:
            existing_val.append(v)
            seen_claims.add(ck)

    return {
        "sources": merged_sources,
        "seen_urls": list(seen_urls),
        "evidence": merged_evidence,
        "validated": existing_val,
        "refine_attempts": attempts,
        "stages": _append_stage(state, "refine_search"),
    }


def _route_after_support(state: ResearchState) -> str:
    validated = state.get("validated") or []
    counts = get_evidence_counts(validated)
    attempts = int(state.get("refine_attempts") or 0)
    if counts["accepted"] < MIN_ACCEPTED_FOR_FULL_RUN and attempts < 1:
        return "refine_search"
    if counts["accepted"] == 0 and counts.get("needs_review", 0) == 0:
        return "report"
    return "aggregate"


def aggregate_node(state: ResearchState) -> dict[str, Any]:
    log_stage("6. Research Analysis and Aggregation")
    insights = aggregate(
        state.get("validated") or [],
        plan=state.get("plan"),
        sources=state.get("sources") or [],
        question=state.get("question", ""),
        job_id=state.get("job_id") or uuid4().hex[:12],
    )
    return {
        "insights": insights,
        "stages": _append_stage(state, "aggregate"),
    }


def report_node(state: ResearchState) -> dict[str, Any]:
    log_stage("7. Research Report Generation")
    validated = state.get("validated") or []
    counts = get_evidence_counts(validated)
    if counts["accepted"] == 0 and counts.get("needs_review", 0) == 0:
        rep = Report(
            job_id=state.get("job_id") or uuid4().hex[:12],
            sections=[
                ReportSection(
                    title="Executive Summary",
                    content=(
                        "AI-generated draft for consultant review. Not final client advice. "
                        "Not enough reliable evidence passed validation to write a full research brief."
                    ),
                    needs_review=True,
                )
            ],
            warnings=["Insufficient confirmed evidence after validation; full aggregation was skipped."],
        )
    else:
        rep = write_report(
            validated,
            plan=state.get("plan"),
            sources=state.get("sources") or [],
            question=state.get("question", ""),
            job_id=state.get("job_id") or uuid4().hex[:12],
            insights=state.get("insights") or {"warnings": []},
        )
    if not rep.sections:
        raise RuntimeError("Report generation returned no report sections.")
    return {
        "report": rep,
        "stages": _append_stage(state, "report"),
    }


def pdf_node(state: ResearchState) -> dict[str, Any]:
    log_stage("8. PDF Generation")
    rep: Report = state["report"]
    plan_obj = state.get("plan")
    pdf_path = make_pdf(
        rep,
        question=state.get("question", ""),
        out_dir="storage/reports",
        geography=getattr(plan_obj, "geography", None) or state.get("geography") or "",
        timeframe=getattr(plan_obj, "timeframe", None) or state.get("timeframe") or "",
        industry=getattr(plan_obj, "industry", None) or state.get("industry") or "",
    )
    if pdf_path:
        rep = rep.model_copy(update={"pdf_path": str(pdf_path)})
        print(f"PDF created: {pdf_path}")
    else:
        rep = rep.model_copy(
            update={
                "warnings": list(rep.warnings)
                + ["PDF generation did not return a file path. The report data is available as JSON."]
            }
        )
        print("[workflow] WARNING: PDF was not generated.")
    return {
        "report": rep,
        "pdf_path": str(pdf_path) if pdf_path else None,
        "stages": _append_stage(state, "pdf"),
    }


def persist_node(state: ResearchState) -> dict[str, Any]:
    log_stage("9. Persist Job Artifacts")
    job_id = state["job_id"]
    question = state.get("question", "")
    plan_obj = state.get("plan")
    validated = state.get("validated") or []
    sources = state.get("sources") or []
    evidence = state.get("evidence") or []
    rep: Report = state["report"]
    pdf_path = state.get("pdf_path")
    counts = get_evidence_counts(validated)

    job_dir = Path("storage") / "jobs" / job_id
    job_dir.mkdir(parents=True, exist_ok=True)
    plan_json_path = job_dir / "plan.json"
    evidence_json_path = job_dir / "validated_evidence.json"
    report_json_path = job_dir / "report.json"
    summary_path = job_dir / "run_summary.json"

    save_json(plan_json_path, model_to_dict(plan_obj))
    save_json(evidence_json_path, [model_to_dict(item) for item in validated])
    save_json(report_json_path, model_to_dict(rep))

    summary = {
        "job_id": job_id,
        "question": question,
        "created_at": datetime.now().isoformat(),
        "status": "completed",
        "statistics": {
            "tasks": len(getattr(plan_obj, "tasks", []) or []),
            "sources": len(sources),
            "extracted_evidence": len(evidence),
            "validated_evidence": len(validated),
            **counts,
        },
        "outputs": {
            "report_json": str(report_json_path),
            "validated_evidence": str(evidence_json_path),
            "plan_json": str(plan_json_path),
            "pdf": str(pdf_path) if pdf_path else None,
        },
        "warnings": list(rep.warnings),
    }
    save_json(summary_path, summary)

    upsert_research_job(
        job_id=job_id,
        question=question,
        status="completed",
        geography=getattr(plan_obj, "geography", None) or state.get("geography"),
        timeframe=getattr(plan_obj, "timeframe", None) or state.get("timeframe"),
        industry=getattr(plan_obj, "industry", None) or state.get("industry"),
        summary=summary,
        report=model_to_dict(rep),
    )

    print("\n" + "#" * 60)
    print("RESEARCH PIPELINE COMPLETED")
    print("#" * 60)
    print(f"Job ID: {job_id}")
    print(f"Sources: {len(sources)}")
    print(f"Evidence: {len(evidence)}")
    print(f"Accepted: {counts['accepted']}")
    print(f"Needs review: {counts['needs_review']}")
    print(f"Rejected: {counts['rejected']}")
    print(f"PDF: {pdf_path or 'Not generated'}")
    print(f"Report JSON: {report_json_path}")
    print(f"Run summary: {summary_path}")

    return {
        "summary_path": str(summary_path),
        "stages": _append_stage(state, "persist"),
    }


def build_graph(checkpointer: Optional[Any] = None):
    builder = StateGraph(ResearchState)
    builder.add_node("planner", planner_node, retry_policy=TRANSIENT_RETRY)
    builder.add_node("search", search_node, retry_policy=TRANSIENT_RETRY)
    builder.add_node("extract", extract_node, retry_policy=TRANSIENT_RETRY)
    builder.add_node("validate", validate_node)
    builder.add_node("support_check", support_check_node, retry_policy=TRANSIENT_RETRY)
    builder.add_node("refine_search", refine_search_node, retry_policy=TRANSIENT_RETRY)
    builder.add_node("aggregate", aggregate_node, retry_policy=TRANSIENT_RETRY)
    builder.add_node("report", report_node, retry_policy=TRANSIENT_RETRY)
    builder.add_node("pdf", pdf_node)
    builder.add_node("persist", persist_node)

    builder.add_edge(START, "planner")
    builder.add_edge("planner", "search")
    builder.add_edge("search", "extract")
    builder.add_edge("extract", "validate")
    builder.add_edge("validate", "support_check")
    builder.add_conditional_edges(
        "support_check",
        _route_after_support,
        {
            "refine_search": "aggregate",
            "aggregate": "aggregate",
            "report": "report",
        },
    )
    builder.add_edge("refine_search", "aggregate")
    builder.add_edge("aggregate", "report")
    builder.add_edge("report", "pdf")
    builder.add_edge("pdf", "persist")
    builder.add_edge("persist", END)

    return builder.compile(checkpointer=checkpointer)


def run_research_graph(
    question: str,
    geography: Optional[str] = None,
    timeframe: Optional[str] = None,
    industry: Optional[str] = None,
    per_task: int = 3,
    extraction_workers: int = 4,
    support_workers: int = 3,
    job_id: Optional[str] = None,
) -> dict[str, Any]:
    if not question or not question.strip():
        raise ValueError("Research question cannot be empty.")
    if per_task < 1:
        raise ValueError("per_task must be at least 1.")
    if extraction_workers < 1 or support_workers < 1:
        raise ValueError("Worker counts must be at least 1.")

    jid = job_id or new_job_id()
    print("\n" + "#" * 60)
    print("AI MARKET RESEARCH PIPELINE (LangGraph)")
    print("#" * 60)
    print(f"Job ID: {jid}")
    print(f"Question: {question}")

    upsert_research_job(
        job_id=jid,
        question=question,
        status="running",
        geography=geography,
        timeframe=timeframe,
        industry=industry,
    )

    initial_state: ResearchState = {
        "job_id": jid,
        "question": question,
        "geography": geography,
        "timeframe": timeframe,
        "industry": industry,
        "per_task": per_task,
        "extraction_workers": extraction_workers,
        "support_workers": support_workers,
        "refine_attempts": 0,
        "stages": [],
    }

    with open_checkpointer() as saver:
        graph = build_graph(checkpointer=saver)
        config = {"configurable": {"thread_id": jid}}
        final_state = graph.invoke(initial_state, config=config)

    return {
        "job_id": jid,
        "plan": final_state.get("plan"),
        "sources": final_state.get("sources") or [],
        "evidence": final_state.get("evidence") or [],
        "validated": final_state.get("validated") or [],
        "insights": final_state.get("insights") or {"warnings": []},
        "report": final_state.get("report"),
        "pdf_path": final_state.get("pdf_path"),
        "summary_path": final_state.get("summary_path"),
        "stages": final_state.get("stages") or [],
    }


