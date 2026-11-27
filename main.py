from pathlib import Path
from typing import Optional
import json
import os

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel

load_dotenv()

from workflow.db import _connect_pg8000, ensure_postgres_schema, get_postgres_url
from workflow.graph import run_research_graph
from workflow.utils import model_to_dict

app = FastAPI(title="McKinsey AI Market Research & Strategy Engine")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class ResearchJobRequest(BaseModel):
    question: str
    geography: Optional[str] = None
    timeframe: Optional[str] = None
    industry: Optional[str] = None
    per_task: int = 1
    extraction_workers: int = 1
    support_workers: int = 1


class FeedbackRequest(BaseModel):
    job_id: str
    approved: bool
    comments: Optional[str] = ""


@app.on_event("startup")
def on_startup():
    ensure_postgres_schema()


@app.get("/")
def health_check():
    return {
        "status": "online",
        "engine": "langgraph",
        "postgres_configured": bool(get_postgres_url()),
        "message": "AI Market Research API is running",
    }


@app.post("/api/research-jobs")
def create_and_run_job(req: ResearchJobRequest):
    try:
        result = run_research_graph(
            question=req.question,
            geography=req.geography,
            timeframe=req.timeframe,
            industry=req.industry,
            per_task=req.per_task,
            extraction_workers=req.extraction_workers,
            support_workers=req.support_workers,
        )
        return {
            "job_id": result["job_id"],
            "status": result.get("status", "completed"),
            "plan": model_to_dict(result.get("plan")),
            "report": model_to_dict(result.get("report")),
            "summary": model_to_dict(result.get("summary")),
            "pdf_path": str(result["pdf_path"]) if result.get("pdf_path") else None,
        }
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@app.get("/api/research-jobs")
def list_jobs():
    pg_url = get_postgres_url()
    if pg_url:
        try:
            ensure_postgres_schema(pg_url)
            conn = _connect_pg8000(pg_url)
            try:
                cur = conn.cursor()
                cur.execute(
                    """
                    SELECT job_id, question, geography, timeframe, industry, status, summary_json, updated_at
                    FROM research_jobs
                    ORDER BY updated_at DESC
                    LIMIT 50
                    """
                )
                rows = cur.fetchall()
                jobs = []
                for r in rows:
                    summary_data = r[6]
                    if isinstance(summary_data, str):
                        summary_data = json.loads(summary_data)
                    item = dict(summary_data) if isinstance(summary_data, dict) else {}
                    item.setdefault("job_id", r[0])
                    item.setdefault("question", r[1])
                    item.setdefault("geography", r[2])
                    item.setdefault("timeframe", r[3])
                    item.setdefault("industry", r[4])
                    item["status"] = r[5]
                    item["updated_at"] = r[7].isoformat() if hasattr(r[7], "isoformat") else str(r[7])
                    jobs.append(item)
                return {"jobs": jobs}
            finally:
                conn.close()
        except Exception:
            pass

    jobs_dir = Path("storage") / "jobs"
    if not jobs_dir.exists():
        return {"jobs": []}

    jobs = []
    for summary_file in sorted(jobs_dir.glob("*/run_summary.json"), reverse=True):
        with summary_file.open("r", encoding="utf-8") as f:
            jobs.append(json.load(f))
    return {"jobs": jobs}


@app.get("/api/research-jobs/{job_id}")
@app.get("/api/reports/{job_id}")
def get_job_report(job_id: str):
    job_dir = Path("storage") / "jobs" / job_id

    def read_json_if_exists(filename: str):
        path = job_dir / filename
        if path.exists():
            with path.open("r", encoding="utf-8") as f:
                return json.load(f)
        return None

    summary = read_json_if_exists("run_summary.json")
    plan = read_json_if_exists("plan.json")
    validated_evidence = read_json_if_exists("validated_evidence.json")
    report = read_json_if_exists("report.json")

    if not any([summary, plan, validated_evidence, report]) and get_postgres_url():
        try:
            conn = _connect_pg8000(get_postgres_url())
            try:
                cur = conn.cursor()
                cur.execute(
                    "SELECT summary_json, report_json FROM research_jobs WHERE job_id = %s",
                    (job_id,),
                )
                row = cur.fetchone()
                if row:
                    summary = json.loads(row[0]) if isinstance(row[0], str) else row[0]
                    report = json.loads(row[1]) if isinstance(row[1], str) else row[1]
            finally:
                conn.close()
        except Exception:
            pass

    if not any([summary, plan, validated_evidence, report]):
        raise HTTPException(status_code=404, detail="Job ID not found")

    return {
        "job_id": job_id,
        "status": "completed",
        "summary": summary,
        "plan": plan,
        "validated_evidence": validated_evidence,
        "report": report,
    }


@app.get("/api/reports/{job_id}/pdf")
def download_pdf(job_id: str):
    pdf_file = Path("storage") / "reports" / f"{job_id}.pdf"
    if not pdf_file.exists():
        raise HTTPException(status_code=404, detail="PDF file not found")
    return FileResponse(path=pdf_file, filename=f"{job_id}_strategy_brief.pdf", media_type="application/pdf")


@app.post("/api/feedback")
def submit_feedback(req: FeedbackRequest):
    pg_url = get_postgres_url()
    if pg_url:
        try:
            ensure_postgres_schema(pg_url)
            conn = _connect_pg8000(pg_url)
            try:
                cur = conn.cursor()
                cur.execute(
                    """
                    INSERT INTO research_feedback (job_id, approved, comments)
                    VALUES (%s, %s, %s)
                    """,
                    (req.job_id, req.approved, req.comments or ""),
                )
                conn.commit()
            finally:
                conn.close()
        except Exception as exc:
            raise HTTPException(status_code=500, detail=f"Feedback DB error: {exc}")

    job_dir = Path("storage") / "jobs" / req.job_id
    if job_dir.exists():
        feedback_path = job_dir / "feedback.json"
        with feedback_path.open("w", encoding="utf-8") as f:
            json.dump(req.model_dump(), f, indent=2)

    return {"status": "saved", "job_id": req.job_id}
