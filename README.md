<div align="center">

# AI Market Research & Strategy Engine

### AI-powered market intelligence. Evidence-backed insights. Automated research reports.

<p>
  <a href="https://mckinsey-research-frontend.onrender.com/">
    <img src="https://img.shields.io/badge/Live_Demo-Visit_App-2ea44f?style=for-the-badge&logo=render&logoColor=white" alt="Live Demo">
  </a>
  <a href="https://github.com/Akash-0012/mckinsey-ai-market-research-engine">
    <img src="https://img.shields.io/badge/GitHub-Source_Code-181717?style=for-the-badge&logo=github" alt="GitHub">
  </a>
</p>

<p>
  <img src="https://img.shields.io/badge/Python-3.10%2B-blue?logo=python" alt="Python">
  <img src="https://img.shields.io/badge/LangGraph-Workflow-orange" alt="LangGraph">
  <img src="https://img.shields.io/badge/Google_Gemini-AI-blue?logo=google" alt="Gemini">
  <img src="https://img.shields.io/badge/FastAPI-Backend-009688?logo=fastapi" alt="FastAPI">
  <img src="https://img.shields.io/badge/Tavily-Web_Search-black" alt="Tavily">
</p>

</div>

---

## Overview

AI Market Research & Strategy Engine is an AI-powered application that transforms a research question into a structured, source-backed market research report.

The application combines **LangGraph, Google Gemini, Tavily Search, FastAPI, and automated PDF generation** to conduct research, extract factual claims, validate evidence, identify market insights, and generate professional research reports.

The system is designed to make market research more organized, traceable, and efficient by connecting AI-generated insights with supporting evidence.

> **Disclaimer:** This is an independent educational project inspired by consulting-style market research. It is not affiliated with, endorsed by, or officially connected to McKinsey & Company.

## Live Demo

<div align="center">

### [🚀 Launch the AI Market Research Application](https://mckinsey-research-frontend.onrender.com/)

</div>

The deployed frontend communicates with the FastAPI backend through its server-side `BACKEND_URL` configuration.

---

## Table of Contents

- [Overview](#overview)
- [Live Demo](#live-demo)
- [Key Features](#key-features)
- [How It Works](#how-it-works)
- [System Architecture](#system-architecture)
- [Technology Stack](#technology-stack)
- [Project Structure](#project-structure)
- [Installation](#installation)
- [Environment Configuration](#environment-configuration)
- [Running the Application](#running-the-application)
- [Command-Line Usage](#command-line-usage)
- [API Endpoints](#api-endpoints)
- [Evidence Validation](#evidence-validation)
- [Research Output](#research-output)
- [Testing](#testing)
- [Current Implementation Notes](#current-implementation-notes)
- [Limitations](#limitations)
- [Project Links](#project-links)

---

## Key Features

| Feature | Description |
|---|---|
| AI Research Planning | Converts research objectives into structured research tasks |
| Web Search | Collects relevant public web sources using Tavily |
| Information Extraction | Extracts factual claims, entities, dates, and source excerpts |
| Evidence Validation | Evaluates relevance, credibility, support, and evidence quality |
| Semantic Support Checking | Uses Gemini to check whether evidence supports extracted claims |
| Market Insights | Aggregates accepted evidence into structured findings |
| Competitor Research | Organizes competitor-related information when supported by evidence |
| Market Analysis | Identifies suitable market-size data for analysis |
| Automated Charts | Generates charts when suitable structured data is available |
| AI Report Generation | Produces a structured research report with citations |
| PDF Export | Generates downloadable PDF reports |
| Job Persistence | Saves research artifacts for later retrieval |
| Feedback API | Supports feedback submission for research jobs |

---

## How It Works

The application follows a multi-stage AI research workflow.

1. **Research Planning**  
   Gemini converts the user's research question into research objectives, tasks, and search queries.

2. **Web Search**  
   Tavily searches the public web and collects relevant sources.

3. **Content Extraction**  
   The extraction agent retrieves webpage content and extracts factual claims with supporting excerpts.

4. **Evidence Validation**  
   The validation process evaluates source credibility, relevance, factual support, recency, duplicates, and conflicts.

5. **Semantic Support Check**  
   Gemini checks whether the extracted evidence supports the corresponding claim.

6. **Evidence Aggregation**  
   Accepted evidence is organized into findings, market information, competitor information, and chart-ready data.

7. **Report Generation**  
   Gemini generates a structured research report using the available validated evidence.

8. **PDF Generation**  
   ReportLab creates a downloadable PDF containing the research report and supporting material.

9. **Persistence**  
   Research artifacts are saved as JSON files, PDF reports, and optional database records.

---

## System Architecture

```text
                    USER
                     |
                     v
             FRONTEND INTERFACE
          HTML + CSS + JavaScript
                     |
                     v
               EXPRESS SERVER
                     |
                     v
               FASTAPI BACKEND
                     |
                     v
             LANGGRAPH WORKFLOW
                     |
       +-------------+-------------+
       |             |             |
       v             v             v
  PLANNER AGENT  SEARCH AGENT  EXTRACT AGENT
    (Gemini)      (Tavily)      (Gemini)
       |             |             |
       +-------------+-------------+
                     |
                     v
             EVIDENCE VALIDATION
                     |
                     v
             SEMANTIC SUPPORT CHECK
                     |
                     v
              EVIDENCE AGGREGATION
                     |
                     v
              MARKET INSIGHTS
                     |
                     v
              REPORT GENERATION
                     |
                     v
               PDF GENERATION
                     |
                     v
             SAVE JSON AND PDF
                     |
                     v
              DISPLAY RESULTS
```

### Workflow Components

| Component | Responsibility |
|---|---|
| Planner Agent | Creates the research plan |
| Search Agent | Finds and collects web sources |
| Extraction Agent | Extracts claims and supporting evidence |
| Validation Agent | Evaluates evidence quality |
| Aggregation Agent | Builds structured findings and insights |
| Report Agent | Generates the final research report |
| LangGraph | Orchestrates the research workflow |

---

## Technology Stack

### AI and Research

| Technology | Purpose |
|---|---|
| Google Gemini API | Research planning, extraction, support checks, report generation |
| LangGraph | Multi-stage workflow orchestration |
| Tavily Search API | Public web search |
| Pydantic | Structured data models and validation |

### Backend

| Technology | Purpose |
|---|---|
| Python | Core research pipeline |
| FastAPI | Backend API |
| Uvicorn | ASGI server |
| Requests | HTTP requests |
| Trafilatura | Webpage content extraction |

### Data and Reporting

| Technology | Purpose |
|---|---|
| ReportLab | PDF generation |
| Matplotlib | Chart image generation |
| Plotly | Chart data and visualization support |
| SQLite | Local workflow checkpointing |
| PostgreSQL | Optional persistent job and feedback storage |

### Frontend

| Technology | Purpose |
|---|---|
| Node.js | JavaScript runtime |
| Express.js | Frontend server and API proxy |
| HTML | Page structure |
| CSS | Styling and layout |
| Vanilla JavaScript | Frontend interactions |

---

## Project Structure

```text
AI-Market-Research-Engine/
│
├── agents/
│   ├── planner.py
│   ├── search.py
│   ├── extract.py
│   ├── validate.py
│   ├── aggregate.py
│   └── report.py
│
├── services/
│   ├── llm.py
│   ├── fetch.py
│   ├── credibility.py
│   ├── charts.py
│   └── pdf.py
│
├── workflow/
│   ├── graph.py
│   ├── db.py
│   └── ...
│
├── Frontend/
│   ├── public/
│   │   ├── index.html
│   │   ├── css/
│   │   ├── js/
│   │   └── images/
│   │
│   ├── server.js
│   └── package.json
│
├── data/
│
├── storage/
│   ├── cache/
│   ├── jobs/
│   ├── reports/
│   ├── charts/
│   └── checkpoints.sqlite
│
├── main.py
├── langgraph_runner.py
├── schemas.py
├── requirements.txt
├── .env.example
└── README.md
```

---

## Installation

<details>
<summary><strong>Step 1 — Prerequisites</strong></summary>

Install the following software:

- Python 3.10 or compatible version
- Node.js 18 or later
- npm
- Gemini API key
- Tavily API key

Optional:

- PostgreSQL database

</details>

<details>
<summary><strong>Step 2 — Clone the Repository</strong></summary>

```bash
git clone https://github.com/Akash-0012/mckinsey-ai-market-research-engine.git
```

Navigate into the project:

```bash
cd mckinsey-ai-market-research-engine
```

</details>

<details>
<summary><strong>Step 3 — Create a Python Virtual Environment</strong></summary>

```powershell
python -m venv .venv
```

Activate it:

```powershell
.\.venv\Scripts\Activate.ps1
```

Upgrade pip:

```bash
python -m pip install --upgrade pip
```

Install dependencies:

```bash
pip install -r requirements.txt
```

</details>

---

## Environment Configuration

Create a `.env` file in the project root.

```env
GEMINI_API_KEY=your_gemini_api_key
GEMINI_MODEL=

TAVILY_API_KEY=your_tavily_api_key

POSTGRES_URL=
DATABASE_URL=
SUPABASE_DB_URL=
```

### Environment Variables

| Variable | Description |
|---|---|
| `GEMINI_API_KEY` | Google Gemini API key |
| `GEMINI_MODEL` | Optional Gemini model selection |
| `TAVILY_API_KEY` | Tavily Search API key |
| `POSTGRES_URL` | Optional PostgreSQL connection |
| `DATABASE_URL` | Optional database connection |
| `SUPABASE_DB_URL` | Optional Supabase PostgreSQL connection |

**Important:** Never commit your `.env` file or expose API keys publicly.

The current `.env.example` still contains older Groq settings. The current Python LLM implementation uses Gemini, so configure the Gemini variables shown above.

---

## Running the Application

### Start the Backend

From the project root:

```bash
uvicorn main:app --reload --host 127.0.0.1 --port 8000
```

Backend:

```text
http://127.0.0.1:8000
```

Interactive API documentation:

```text
http://127.0.0.1:8000/docs
```

### Start the Frontend

Open a second terminal:

```bash
cd Frontend
npm install
```

Configure the backend URL:

```env
BACKEND_URL=http://127.0.0.1:8000
```

Start the frontend:

```bash
npm start
```

Open the application:

```text
http://localhost:3000
```

### Run a Research Job

Use the frontend to enter a research question and submit it.

The frontend sends the request to its Express API route, which forwards it to the FastAPI backend. The backend executes the LangGraph workflow and returns the generated research results.

---

## Command-Line Usage

The research pipeline can also be executed without the frontend.

```bash
python langgraph_runner.py "AI market opportunities in India" --geography "India" --timeframe "2025-2030" --industry "Artificial Intelligence"
```

### Optional Execution Controls

| Argument | Purpose |
|---|---|
| `--per-task` | Maximum selected sources per task |
| `--extraction-workers` | Number of concurrent extraction workers |
| `--support-workers` | Number of concurrent semantic support-check workers |

---

## API Endpoints

The FastAPI backend exposes the following endpoints:

| Method | Endpoint | Description |
|---|---|---|
| GET | `/` | Backend health/status |
| POST | `/api/research-jobs` | Run a research job |
| GET | `/api/research-jobs` | List recent research jobs |
| GET | `/api/research-jobs/{job_id}` | Retrieve job details |
| GET | `/api/reports/{job_id}` | Retrieve report artifacts |
| GET | `/api/reports/{job_id}/pdf` | Download a PDF report |
| POST | `/api/feedback` | Submit job feedback |

The Express frontend provides browser-facing proxy routes, including `/api/research`, `/api/research-jobs`, report routes, PDF downloads, and feedback.

---

## Evidence Validation

The project uses evidence validation to improve the reliability of generated research.

### Evidence Categories

| Status | Meaning |
|---|---|
| Accepted | Passed validation and can be used in findings |
| Needs Review | Relevant but requires additional verification |
| Rejected | Failed validation or is unsuitable for use |

### Validation Considerations

- Source credibility
- Claim relevance
- Evidence support
- Recency
- Corroboration
- Duplicate claims
- Conflicting information
- Unsupported numerical claims
- Geographic and timeframe consistency

Semantic support-check results are cached in:

```text
storage/cache/support_check_cache.json
```

The report includes source references and an evidence appendix to help readers trace claims back to their sources.

---

## Research Output

Each research job saves its artifacts under:

```text
storage/jobs/<job_id>/
```

Typical files:

```text
plan.json
validated_evidence.json
report.json
run_summary.json
```

Generated PDF reports are stored under:

```text
storage/reports/<job_id>.pdf
```

Chart images are stored under:

```text
storage/charts/
```

The project also maintains cache files under:

```text
storage/cache/
```

PostgreSQL can optionally store job summaries, reports, and feedback. Local JSON files and SQLite checkpointing are also used.

---

## Testing

The repository includes tests for:

- Research planning
- Evidence extraction
- Evidence validation
- Aggregation rules
- Competitor aggregation
- Chart generation
- Source credibility
- PDF generation
- Generic research topics
- LangGraph workflow

Run the complete test suite:

```bash
python -m pytest
```

Run selected regression tests:

```bash
python -m pytest test_generic_topics.py test_pdf.py test_aggregate_rules.py
```

Some AI integration tests require valid API credentials and internet access.

---

## Current Implementation Notes

- The planner uses Gemini structured output.
- The current planner implementation limits the generated plan to 3 tasks and 2 search queries per task.
- Tavily search uses basic search depth, up to 5 results per query, concurrent workers, and retries.
- Extraction processes a limited number of text chunks per source to control cost and latency.
- Market-size and competitor charts are generated only when suitable structured evidence is available.
- The LangGraph graph contains a `refine_search` node, but the current low-evidence conditional route maps to aggregation rather than refinement.
- PostgreSQL is optional.
- Local JSON artifacts and SQLite checkpointing are also used.
- The frontend is built with Express, HTML, CSS, and Vanilla JavaScript; it does not require React or Next.js.

---

## Limitations

- Search coverage depends on Tavily and the sources available on the public web.
- Some websites block automated retrieval or provide incomplete content.
- AI extraction and report generation may contain errors.
- Evidence confidence and source credibility are heuristic signals.
- Market estimates may differ based on definitions, geography, currency, and reporting year.
- API rate limits, network failures, and service outages may affect research generation.
- Generated reports should be treated as research drafts and verified before important business decisions.

---

## Project Links

<div align="center">

| Resource | Link |
|---|---|
| Live Application | [Launch App](https://mckinsey-research-frontend.onrender.com/) |
| GitHub Repository | [View Source Code](https://github.com/Akash-0012/mckinsey-ai-market-research-engine) |
| Project Demo | [Watch Demo Video](https://drive.google.com/file/d/1RqSxV6iYUBraAJwa5GuN9wQOtFiQyxYJ/view?usp=sharing) |

</div>

---

<div align="center">

### Built with Python, LangGraph, Gemini, Tavily, and FastAPI

**An independent AI-powered market research project**

</div>
