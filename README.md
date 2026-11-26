# McKinsey AI Market Research Engine

An agentic market research and executive brief generation system powered by **LangGraph**, **FastAPI**, **Groq LLMs**, **Neon PostgreSQL**, and an **Express.js** frontend proxy.

## 1. Business Problem & Product Goal
Manual market research requires gathering web sources, verifying claims against excerpts, separating confirmed evidence from statements needing review, and compiling an executive brief. This application automates that workflow end-to-end with citations, structured sections, PDF export, and database persistence.

## 2. System Architecture & 9-Stage AI Workflow
- **Frontend (`Frontend/server.js`, `Frontend/public/`, `Frontend/app/api/research/route.js`):** Serves the UI and proxies requests to the FastAPI backend.
- **Backend (`main.py`, `schemas.py`):** Exposes FastAPI endpoints for running research jobs, checking results, and downloading PDFs.
- **LangGraph Pipeline (`langgraph_runner.py`, `workflow/`, `agents/`, `services/`):**
  1. Research Planning
  2. Source Discovery
  3. Evidence Extraction
  4. Evidence Validation
  5. Semantic Support Verification
  6. Research Analysis and Aggregation
  7. Research Report Generation
  8. PDF Generation (`services/pdf.py`)
  9. Artifact Persistence (`workflow/db.py`, `storage/`)

## 3. Tools, Data Sources & Environment Variables
- **LLM Provider:** Groq (`openai/gpt-oss-120b`, `openai/gpt-oss-20b`, `qwen/qwen3.8-27b`)
- **Search & Retrieval:** Search API (`TAVILY_API_KEY`) + web fetching/credibility checks (`services/fetch.py`, `services/credibility.py`)
- **Persistence:** Neon PostgreSQL (`POSTGRES_URL`) + LangGraph checkpointing
- Copy `.env.example` to `.env` for local runs; never commit real secrets.

## 4. How to Run Locally (PowerShell)
Backend (FastAPI on port 8000):
`.\.venv\Scripts\Activate.ps1`
`.\.venv\Scripts\python.exe -m uvicorn main:app --host 127.0.0.1 --port 8000`

Frontend (Express on port 3000):
`cd Frontend`
`npm install`
`node server.js`

## 5. Evaluation, Reliability & Known Limitations
- Automated unit and workflow tests live in `test_*.py`.
- Evidence is tracked with IDs (`[E1]`, `[E2]`, ...) and unverified claims are separated for consultant review.
- Free-tier Groq rate limits (`429`) can trigger cooldowns and graceful fallbacks (such as skipping chart extraction or wording checks while still generating a draft PDF). Free web hosting tiers may also cold-start after idle periods and use ephemeral local disk, so rely on Neon PostgreSQL for persistence.

## 6. Submission Links
- **GitHub Repository:** https://github.com/Akash-0012/mckinsey-ai-market-research-engine
- **Live Working Product Demo:** Pending deployment
- **Demo Video (Google Drive):** Pending recording


## Live Deployment & Demo Links
- **Live Frontend App:** https://mckinsey-research-frontend.onrender.com
- **Live FastAPI Backend:** https://mckinsey-research-backend.onrender.com
- **GitHub Repository:** https://github.com/Akash-0012/mckinsey-ai-market-research-engine
- **Demo Video (Google Drive):** https://drive.google.com/file/d/1RqSxV6iYUBraAJwa5GuN9wQOtFiQyxYJ/view?usp=sharing


