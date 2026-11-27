from datetime import date
from typing import Optional

from dotenv import load_dotenv
from services.llm import ask_json

from schemas import Plan

load_dotenv(override=True)


def _check_plan(p: Plan) -> None:
    if not p.research_objectives or not p.tasks:
        raise ValueError("plan has no objectives or tasks")
    ids = [t.task_id for t in p.tasks]
    if len(ids) != len(set(ids)):
        raise ValueError("duplicate task_id values")
    for t in p.tasks:
        if not t.search_queries:
            raise ValueError(f"task {t.task_id} has no search queries")


def plan(
    query: str,
    geography: Optional[str] = None,
    timeframe: Optional[str] = None,
    industry: Optional[str] = None,
) -> Plan:
    context = []
    if industry:
        context.append(f"- Industry / Domain: {industry}")
    if geography:
        context.append(f"- Geography: {geography}")
    if timeframe:
        context.append(f"- Timeframe: {timeframe}")
    context_text = "\n".join(context) if context else "- none given"

    prompt = f"""
You are the Planner Agent of an Evidence-Based Research Engine.
Today's date is {date.today().isoformat()}. Prefer the most recent data
and do not use outdated years in search queries.

Analyze the research question and create:
1. Research objectives (2-5)
2. Research tasks (4-6), each with a unique task_id like "t1", "t2".
   Adapt the tasks to the actual subject:
   - For commercial or market topics: cover market size, demand/adoption,
     regulation/policy, competition, technology/infrastructure, and risks.
     Include a dedicated competitor task only when the question involves
     a commercial market.
   - For environmental, climate, public-health, or policy topics: cover
     measured trends, causes/drivers, impacts, policies/interventions,
     regional findings, and evidence gaps. Do NOT force market size or
     competitor tasks when they do not fit the question.
3. For each task:
   - 3-4 specific web search queries
   - 3 research questions the task must answer
   - expected_evidence: name the kind of source that would answer it
     (e.g. industry reports, regulatory documents, scientific assessments, company filings)
   - priority: high, medium or low
4. industry, geography and timeframe. Use the given context if present,
   otherwise take them from the question. If no timeframe is given, use
   a forward-looking window of about 5 years from today's date.
5. assumptions: list anything the question did not specify and you had to assume.

Make sure every research objective is covered by at least one task.

When a competitor/competitive-landscape task is included, make its queries
specifically seek commercial organizations in the researched domain, their
named products or services, target customers, and actual use cases. Include
queries that find company-owned product pages, credible industry profiles,
and independent reporting. Do not use funding-only or investor-list queries
as the main competitor evidence. Prefer multiple independent publisher domains
so company claims can be cross-checked.

Important: your knowledge may be out of date. In search queries, do not name
specific government schemes, laws, companies, products or statistics unless
they appear in the research question or the context below. Describe them
generically instead (for example "national renewable energy subsidy scheme"
or "leading commercial providers"), so the search finds the current names.

Do not perform any searches or answer the question yourself.

Given context:
{context_text}

Research Question:
{query}
"""

    result = ask_json(
        prompt,
        schema=Plan,
        attempts_per_model=2,
    )
    if len(result.tasks) > 3:
        result = result.model_copy(update={"tasks": result.tasks[:3]})
    for t in result.tasks:
        if len(t.search_queries) > 2:
            t.search_queries = t.search_queries[:2]
    _check_plan(result)
    return result

