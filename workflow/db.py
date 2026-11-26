"""PostgreSQL + LangGraph checkpointer and job-record persistence."""

import json
import os
import ssl
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional
from urllib.parse import parse_qs, unquote, urlparse

from langgraph.checkpoint.memory import InMemorySaver

try:
    from langgraph.checkpoint.sqlite import SqliteSaver
except Exception:  # pragma: no cover
    SqliteSaver = None  # type: ignore

try:
    from langgraph.checkpoint.postgres import PostgresSaver
    from psycopg.rows import dict_row
    from psycopg_pool import ConnectionPool
except Exception:  # pragma: no cover
    PostgresSaver = None  # type: ignore
    dict_row = None  # type: ignore
    ConnectionPool = None  # type: ignore

try:
    import pg8000.dbapi
except Exception:  # pragma: no cover
    pg8000 = None  # type: ignore


def get_postgres_url() -> Optional[str]:
    for key in ("POSTGRES_URL", "DATABASE_URL", "SUPABASE_DB_URL"):
        val = (os.environ.get(key) or "").strip()
        if val:
            return val
    return None


def _connect_pg8000(db_url: str):
    if pg8000 is None:
        raise RuntimeError("pg8000 is not installed")
    parsed = urlparse(db_url)
    qs = parse_qs(parsed.query)
    ssl_mode = (qs.get("sslmode", ["prefer"])[0] or "prefer").lower()
    ssl_ctx = ssl.create_default_context() if ssl_mode in ("require", "verify-ca", "verify-full") else None
    timeout = float(qs.get("connect_timeout", ["10"])[0])
    return pg8000.dbapi.connect(
        user=unquote(parsed.username or ""),
        password=unquote(parsed.password or ""),
        host=parsed.hostname or "localhost",
        port=parsed.port or 5432,
        database=(parsed.path or "/postgres").lstrip("/") or "postgres",
        ssl_context=ssl_ctx,
        timeout=timeout,
    )


_PG_POOL = None
_PSYCOPG_USABLE: Optional[bool] = None


def _can_use_psycopg() -> bool:
    global _PSYCOPG_USABLE
    if _PSYCOPG_USABLE is not None:
        return _PSYCOPG_USABLE
    if ConnectionPool is None or dict_row is None:
        _PSYCOPG_USABLE = False
        return False
    try:
        import psycopg  # noqa: F401
        _PSYCOPG_USABLE = True
    except Exception:
        _PSYCOPG_USABLE = False
    return _PSYCOPG_USABLE


def _get_pg_pool(db_url: str):
    global _PG_POOL
    if not _can_use_psycopg():
        return None
    if _PG_POOL is None:
        _PG_POOL = ConnectionPool(
            conninfo=db_url,
            min_size=1,
            max_size=5,
            open=True,
            kwargs={"autocommit": True, "row_factory": dict_row},
        )
    return _PG_POOL


_DDL_SQL = """
CREATE TABLE IF NOT EXISTS research_jobs (
    job_id TEXT PRIMARY KEY,
    question TEXT NOT NULL,
    geography TEXT,
    timeframe TEXT,
    industry TEXT,
    status TEXT NOT NULL DEFAULT 'running',
    summary_json JSONB,
    report_json JSONB,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE TABLE IF NOT EXISTS research_feedback (
    id BIGSERIAL PRIMARY KEY,
    job_id TEXT NOT NULL,
    approved BOOLEAN NOT NULL,
    comments TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
"""


def ensure_postgres_schema(db_url: Optional[str] = None) -> bool:
    """Create research job & feedback tables if POSTGRES_URL / DATABASE_URL is configured."""
    url = db_url or get_postgres_url()
    if not url:
        return False

    if _can_use_psycopg():
        pool = _get_pg_pool(url)
        if pool is not None:
            try:
                with pool.connection() as conn:
                    with conn.cursor() as cur:
                        cur.execute(_DDL_SQL)
                return True
            except Exception as exc:
                print(f"[postgres] psycopg schema setup failed, trying pg8000: {type(exc).__name__}: {exc}")

    try:
        conn = _connect_pg8000(url)
        try:
            cur = conn.cursor()
            for stmt in [s.strip() for s in _DDL_SQL.strip().split(";") if s.strip()]:
                cur.execute(stmt)
            conn.commit()
        finally:
            conn.close()
        return True
    except Exception as exc:
        print(f"[postgres] schema setup skipped/failed: {type(exc).__name__}: {exc}")
        return False


def upsert_research_job(
    job_id: str,
    question: str,
    status: str = "running",
    geography: Optional[str] = None,
    timeframe: Optional[str] = None,
    industry: Optional[str] = None,
    summary: Optional[dict] = None,
    report: Optional[dict] = None,
) -> None:
    url = get_postgres_url()
    if not url:
        return
    if not ensure_postgres_schema(url):
        return

    now = datetime.now(timezone.utc)
    summary_str = json.dumps(summary, ensure_ascii=False, default=str) if summary is not None else None
    report_str = json.dumps(report, ensure_ascii=False, default=str) if report is not None else None
    sql = """
        INSERT INTO research_jobs (
            job_id, question, geography, timeframe, industry,
            status, summary_json, report_json, updated_at
        )
        VALUES (%s, %s, %s, %s, %s, %s, %s::jsonb, %s::jsonb, %s)
        ON CONFLICT (job_id) DO UPDATE SET
            status = EXCLUDED.status,
            summary_json = COALESCE(EXCLUDED.summary_json, research_jobs.summary_json),
            report_json = COALESCE(EXCLUDED.report_json, research_jobs.report_json),
            updated_at = EXCLUDED.updated_at;
    """
    params = (job_id, question, geography, timeframe, industry, status, summary_str, report_str, now)

    if _can_use_psycopg():
        pool = _get_pg_pool(url)
        if pool is not None:
            try:
                with pool.connection() as conn:
                    with conn.cursor() as cur:
                        cur.execute(sql, params)
                return
            except Exception as exc:
                print(f"[postgres] psycopg upsert warning, trying pg8000: {type(exc).__name__}: {exc}")

    try:
        conn = _connect_pg8000(url)
        try:
            cur = conn.cursor()
            cur.execute(sql, params)
            conn.commit()
        finally:
            conn.close()
    except Exception as exc:
        print(f"[postgres] upsert_research_job warning: {type(exc).__name__}: {exc}")


@contextmanager
def open_checkpointer(sqlite_path: str = "storage/checkpoints.sqlite"):
    """Yield a LangGraph checkpointer backed by Postgres (if psycopg works), SQLite, or memory."""
    pg_url = get_postgres_url()
    if pg_url and PostgresSaver is not None and _can_use_psycopg():
        try:
            ensure_postgres_schema(pg_url)
            pool = _get_pg_pool(pg_url)
            if pool is not None:
                saver = PostgresSaver(pool)
                saver.setup()
                yield saver
                return
            with PostgresSaver.from_conn_string(pg_url) as saver:
                saver.setup()
                yield saver
                return
        except Exception as exc:
            print(f"[postgres] checkpointer unavailable, falling back: {type(exc).__name__}: {exc}")

    if sqlite_path and SqliteSaver is not None:
        try:
            Path(sqlite_path).parent.mkdir(parents=True, exist_ok=True)
            with SqliteSaver.from_conn_string(sqlite_path) as saver:
                yield saver
                return
        except Exception:
            pass

    yield InMemorySaver()
