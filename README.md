<div align="center">

# McKinsey AI Market Research & Strategy Engine

**Turn a business research prompt into a structured, 12-section strategic brief using live web search, a multi-agent LangGraph workflow, Groq LLMs, Neon PostgreSQL, and ReportLab PDF export.**

[![Live App](https://img.shields.io/badge/Live%20App-Vercel-000000?style=for-the-badge)](https://mckinsey-ai-market-research-engine-beta.vercel.app/)
[![Demo Video](https://img.shields.io/badge/Demo%20Video-Google%20Drive-4285F4?style=for-the-badge)](https://drive.google.com/file/d/1RqSxV6iYUBraAJwa5GuN9wQOtFiQyxYJ/view?usp=sharing)
[![GitHub Repo](https://img.shields.io/badge/GitHub-Repository-181717?style=for-the-badge)](https://github.com/Akash-0012/mckinsey-ai-market-research-engine)

![Python](https://img.shields.io/badge/Python-3.10+-3776AB?style=flat-square)
![FastAPI](https://img.shields.io/badge/FastAPI-Backend-009688?style=flat-square)
![Express](https://img.shields.io/badge/Express-Frontend-339933?style=flat-square)
![LangGraph](https://img.shields.io/badge/LangGraph-Agents-FF6F00?style=flat-square)
![Groq](https://img.shields.io/badge/Groq-LLMs-F55036?style=flat-square)
![Neon PostgreSQL](https://img.shields.io/badge/Neon-PostgreSQL-4169E1?style=flat-square)

</div>

---

## Project Links

| Deliverable | Link |
| :--- | :--- |
| **Live App** | https://mckinsey-ai-market-research-engine-beta.vercel.app/ |
| **GitHub Repository** | https://github.com/Akash-0012/mckinsey-ai-market-research-engine |
| **Demo Video (Google Drive)** | https://drive.google.com/file/d/1RqSxV6iYUBraAJwa5GuN9wQOtFiQyxYJ/view?usp=sharing |

---

## Overview & Business Problem

Manual market research across sizing, competition, strategic frameworks, financials, and risk takes days of fragmented desk work. This project automates that workflow into a guided web experience where users enter a research question, target market, geography, optional timeframe, and optional competitors to generate a structured consulting report and downloadable PDF.

- **Domain & Function:** Corporate strategy, market intelligence, product planning, and growth research
- **Target Users:** Strategy consultants, founders, product managers, analysts, and business researchers
- **Inputs:** Research question, target market, geography, optional timeframe, and optional competitors
- **Outputs:** Structured 12-section consulting brief in the web UI, persisted job/report records in Neon PostgreSQL, and a ReportLab PDF report

### 12 Sections in the Generated Brief
1. **Executive Strategy Synthesis** — Core takeaways, positioning, and priority recommendations
2. **Market Sizing & TAM** — TAM, SAM, SOM estimates, growth drivers, and market outlook
3. **Competitive Landscape** — Key competitors, differentiation, and market dynamics
4. **Customer Personas** — Target segments, pain points, and adoption triggers
5. **Industry Trends (5-Year)** — Macro, technology, and regulatory shifts
6. **SWOT & Porter's Five Forces** — Internal capabilities and external market forces
7. **Pricing Strategy (3-Tier)** — Tiered pricing and monetization models
8. **Go-To-Market (GTM) Plan** — Channels, partnerships, and launch sequencing
9. **Customer Journey Mapping** — Key stages from awareness to retention
10. **Financial Modeling (3-Year)** — Revenue projections, unit economics, and margin assumptions
11. **Risk Assessment (15 Risks)** — Market, operational, and regulatory risks with mitigations
12. **Market Entry Strategy (12-Month)** — Phased execution roadmap

---

## System Architecture & Agent Workflow

```text
+-----------------------------------------------------------------------+
|                             User Browser                              |
|          Research Input Form  |  Report View  |  PDF Download         |
+-----------------------------------+-----------------------------------+
                                    | HTTPS / REST
                                    v
+-----------------------------------------------------------------------+
|                   Frontend & Proxy (Express.js)                       |
|            Frontend/server.js  |  UI Delivery  |  API Proxy          |
+-----------------------------------+-----------------------------------+
                                    | JSON API
                                    v
+-----------------------------------------------------------------------+
|                     Backend Service (FastAPI)                         |
|      Backend/main.py  |  Validation  |  Job State  |  Error Logs     |
+------------------+------------------------------------+---------------+
                   |                                    |
                   v                                    v
+------------------------------------+  +-------------------------------+
|    LangGraph Multi-Agent Engine    |  |    Neon PostgreSQL (pg8000)   |
|  - Search & Query Planning Agent   |  |  - Research jobs & status     |
|  - Web Retrieval Agent (Tavily)    |  |  - Saved report outputs       |
|  - Extraction & Structuring Agent  |  |  - Persistent run history     |
|  - Market, Competitor & Framework  |  +-------------------------------+
|    Analysis Agents (Groq LLMs)     |
|  - Strategy, Financial & Risk      |
|    Synthesis Agent                 |
+------------------+-----------------+
                   |
                   v
+-----------------------------------------------------------------------+
|                     PDF Export (ReportLab)                            |
|               Generates Formatted Consulting Brief (.pdf)             |
+-----------------------------------------------------------------------+
