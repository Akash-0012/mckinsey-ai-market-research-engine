# McKinsey AI Market Research & Strategy Engine

An AI-powered market research platform that automates the process of researching industries, identifying market opportunities, validating information, and generating structured research reports.

> **Disclaimer:** This is an independent educational project. It is not affiliated with, endorsed by, or officially connected to McKinsey & Company.

## 1. Project Overview

The **AI Market Research & Strategy Engine** is an intelligent research platform designed to simplify and accelerate market research using AI agents.

Users can submit a research question along with details such as industry, geography, timeframe, and competitors. The system then plans the research, searches public sources, extracts relevant information, evaluates evidence, and generates a structured report.

The platform uses a multi-agent workflow coordinated through LangGraph to transform raw web information into organized, evidence-backed insights.

## 2. Business Problem

Market research is an important part of business strategy and decision-making. However, traditional research often involves several time-consuming activities:

- Searching across multiple websites and reports.
- Collecting information from different sources.
- Identifying reliable and relevant information.
- Comparing market trends and competitors.
- Organizing findings into a structured report.
- Verifying whether conclusions are supported by evidence.

These activities can require significant time and manual effort.

The project addresses this problem by automating key stages of the research process while maintaining a focus on source transparency and evidence validation.

## 3. Product Goal

The goal is to build an AI-powered research assistant that can:

- Understand a user's research objective.
- Create a structured research plan.
- Search relevant public information.
- Extract important facts and supporting evidence.
- Evaluate the quality and relevance of collected evidence.
- Identify information gaps and refine searches.
- Generate structured research reports.
- Export reports as PDF documents.
- Allow users to submit feedback for review.

The platform is designed to support research across different industries and geographical markets.

## 4. Key Features

### AI-Powered Research Planning
Converts a research question into smaller research tasks and defines the information required.

### Automated Web Research
Uses web search to discover relevant public sources, articles, company websites, and reports.

### Information Extraction
Extracts important claims, facts, and supporting text from retrieved web pages.

### Evidence Validation
Evaluates collected information based on factors such as relevance, credibility, recency, confidence, and supporting evidence.

### Adaptive Research Workflow
Identifies research gaps and can refine searches to improve information coverage.

### Structured Research Reports
Combines validated findings into organized reports with supporting source references.

### Data Visualization
Generates charts when sufficient structured data is available.

### PDF Export
Allows users to export generated research reports as PDF files.

### Research History
Stores research jobs and generated report data for later access.

### User Feedback
Provides a feedback mechanism to support human review and improve the research process.

## 5. System Architecture

The application follows a multi-agent architecture. Each agent is responsible for a specific stage of the research process, while LangGraph coordinates the overall workflow.

### Architecture Overview

```mermaid
flowchart TD
    A[User Research Query] --> B[Frontend]
    B --> C[Backend API]
    C --> D[LangGraph Workflow]

    D --> E[Planning Agent]
    E --> F[Search Agent]
    F --> G[Extraction Agent]
    G --> H[Validation Agent]
    H --> I{Evidence Sufficient?}

    I -->|No| F
    I -->|Yes| J[Aggregation Agent]

    J --> K[Report Generation Agent]
    K --> L[Charts and PDF Generation]
    L --> M[Save Research Results]
    M --> N[Display Final Report]
```

### Main Components

| Component | Responsibility |
|---|---|
| Frontend | Collects research inputs and displays results |
| Backend API | Handles requests and application logic |
| LangGraph | Coordinates the AI research workflow |
| AI Agents | Perform planning, searching, extraction, validation, and reporting |
| Services | Handle LLM calls, web fetching, credibility checks, charts, and PDFs |
| Storage | Stores research jobs, reports, and related data |

## 6. AI Workflow Explanation

The system uses multiple specialized agents to complete the research process.

### Step 1: Research Planning

The Planning Agent analyzes the user's research question and converts it into smaller research tasks.

### Step 2: Web Search

The Search Agent uses the Tavily Search API to find relevant public web pages and information.

### Step 3: Information Extraction

The Extraction Agent processes retrieved content and extracts relevant claims, facts, and supporting excerpts.

### Step 4: Evidence Validation

The Validation Agent evaluates extracted evidence using factors such as:

- Source credibility.
- Information relevance.
- Recency.
- Confidence.
- Supporting text.
- Consistency with the research objective.

Evidence is classified into three categories:

| Status | Meaning |
|---|---|
| Accepted | Evidence meets the validation requirements |
| Needs Review | Evidence requires additional verification |
| Rejected | Evidence does not meet the validation requirements |

### Step 5: Research Refinement

If the collected evidence is insufficient, the workflow can identify information gaps and perform additional searches.

### Step 6: Information Aggregation

The Aggregation Agent organizes accepted findings and combines relevant information into a structured research dataset.

### Step 7: Report Generation

The Report Generation Agent prepares the final report using the aggregated findings.

### Step 8: Visualization and Export

The system generates charts when suitable data is available and creates a PDF version of the report.

### Step 9: Storage and Feedback

Research results are saved for future access, and users can submit feedback for review.

## 7. Tools and Technologies Used

| Technology | Purpose |
|---|---|
| Python | Core application and AI workflow development |
| LangGraph | Multi-agent workflow orchestration |
| Groq API | Large Language Model inference |
| Tavily Search API | Web search and information discovery |
| FastAPI | Backend API development |
| Uvicorn | ASGI server |
| Pydantic | Data validation and structured outputs |
| Requests | HTTP requests |
| Trafilatura | Web page content extraction |
| Matplotlib | Data visualization |
| Plotly | Interactive visualizations |
| ReportLab | PDF report generation |
| HTML, CSS, JavaScript | Frontend development |
| Node.js | Frontend server runtime |
| Express.js | Frontend server and API proxy |
| JSON / Local Files | Local data and research storage |
| PostgreSQL | Optional database support |
| Pytest | Testing |

## 8. Data Sources Used

The application uses publicly accessible online information retrieved through the Tavily Search API.

Potential sources include:

- Public company websites.
- Industry and market reports available online.
- News articles.
- Research publications.
- Public business and industry information.
- Other relevant publicly accessible web pages.

The platform does not claim access to private company databases or proprietary market research datasets.

The availability and quality of information depend on the public sources discovered during each research task.

## 9. How to Run Locally

### Prerequisites

Make sure the following tools are installed:

- Python 3.10 or later.
- Node.js and npm.
- Git.
- A Groq API key.
- A Tavily API key.

### Step 1: Clone the Repository

```bash
git clone https://github.com/Akash-0012/mckinsey-ai-market-research-engine.git
cd mckinsey-ai-market-research-engine
```

### Step 2: Create a Python Virtual Environment

```bash
python -m venv venv
```

Activate the environment.

**Windows:**

```bash
venv\Scripts\activate
```

**macOS / Linux:**

```bash
source venv/bin/activate
```

### Step 3: Install Python Dependencies

```bash
pip install -r requirements.txt
```

### Step 4: Configure Environment Variables

Create a `.env` file in the project root directory and add the required API keys.

```env
GROQ_API_KEY=your_groq_api_key
GROQ_MODEL=openai/gpt-oss-120b

TAVILY_API_KEY=your_tavily_api_key

# Optional database configuration
POSTGRES_URL=
DATABASE_URL=
SUPABASE_DB_URL=
```

Do not share your API keys or commit your `.env` file to GitHub.

### Step 5: Start the Backend

From the project root directory, run:

```bash
uvicorn main:app --reload --host 127.0.0.1 --port 8000
```

The backend will be available at:

```text
http://127.0.0.1:8000
```

### Step 6: Start the Frontend

Open a new terminal and run:

```bash
cd Frontend
npm install
```

Create a frontend `.env` file if required:

```env
BACKEND_URL=http://127.0.0.1:8000
```

Start the frontend:

```bash
npm start
```

The frontend will be available at:

```text
http://localhost:3000
```

### Step 7: Start Research

Open the frontend in your browser, enter a research question, provide the required details, and start the research process.

### Optional: Run Through the Command Line

The project also provides a command-line entry point:

```bash
python langgraph_runner.py "AI market opportunities in India" --geography "India" --timeframe "2025-2030" --industry "Artificial Intelligence"
```

## 10. Environment Variables

| Variable | Required | Description |
|---|---|---|
| `GROQ_API_KEY` | Yes | API key for Groq |
| `GROQ_MODEL` | Recommended | Model used for LLM inference |
| `TAVILY_API_KEY` | Yes | API key for Tavily Search |
| `POSTGRES_URL` | Optional | PostgreSQL connection URL |
| `DATABASE_URL` | Optional | Alternative database connection URL |
| `SUPABASE_DB_URL` | Optional | Supabase PostgreSQL connection URL |
| `BACKEND_URL` | Frontend configuration | Backend API base URL |

Actual configuration requirements may depend on the selected storage and deployment setup.

## 11. Live Demo

The application can be accessed using the following link:

[Open Live Application](https://mckinsey-ai-market-research-engine-beta.vercel.app/)

## 12. API Documentation

The backend exposes API endpoints for research management, report retrieval, PDF export, and feedback.

| Method | Endpoint | Description |
|---|---|---|
| GET | `/` | Backend root endpoint |
| POST | `/api/research-jobs` | Creates a research job |
| GET | `/api/research-jobs` | Retrieves research jobs |
| GET | `/api/reports/{job_id}` | Retrieves a generated report |
| GET | `/api/reports/{job_id}/pdf` | Downloads a report as PDF |
| POST | `/api/feedback` | Submits user feedback |

The frontend Express server also exposes:

| Method | Endpoint | Description |
|---|---|---|
| POST | `/api/research` | Handles frontend research requests |

### Example Research Request

**Endpoint:**

```http
POST /api/research-jobs
```

**Example JSON Body:**

```json
{
  "question": "What are the opportunities and challenges in India's electric vehicle market?",
  "geography": "India",
  "timeframe": "2025-2030",
  "industry": "Electric Vehicles",
  "per_task": 2,
  "extraction_workers": 2,
  "support_workers": 2
}
```

The backend processes the request through the research workflow and generates the corresponding research results.

## 13. Evaluation Approach

The system should be evaluated based on the quality, reliability, and usefulness of its research outputs.

The following criteria can be used:

| Evaluation Area | What to Evaluate |
|---|---|
| Research Planning | Whether the generated research tasks cover the user's objective |
| Source Relevance | Whether retrieved sources are relevant to the research topic |
| Information Extraction | Whether extracted claims accurately represent source content |
| Evidence Validation | Whether evidence classifications are appropriate |
| Source Traceability | Whether findings can be traced back to supporting sources |
| Research Coverage | Whether important parts of the research question are addressed |
| Report Quality | Whether the final report is clear, structured, and useful |
| Error Handling | Whether the system handles API failures and insufficient evidence |
| User Experience | Whether the research process is easy to understand and use |

### Suggested Test Scenarios

- Research questions with sufficient public information.
- Research topics with limited available information.
- Conflicting information from different sources.
- Research questions involving multiple competitors.
- API failures and search rate limits.
- Topics that do not require traditional market-size or competitor analysis.

No benchmark accuracy, success rate, or performance score is claimed here. These should be added after running documented evaluations.

## 14. Known Limitations

The application has some limitations:

- Research quality depends on the availability of public web information.
- Some websites may block automated content retrieval.
- AI-generated extraction and validation can contain errors.
- Source credibility scoring is heuristic and should not be treated as a guarantee.
- Market figures from different sources may use different methodologies, currencies, and reporting periods.
- Charts and competitor comparisons depend on the availability of sufficient structured evidence.
- API rate limits, network failures, and provider availability can affect research execution.
- Local file-based storage is not designed for production-level security, backups, or multi-user access.
- Human review is recommended before using findings for important business decisions.

## 15. Individual Contribution

This is an individual project developed as part of a learning and practical implementation initiative.

The project involves end-to-end development, including:

- Project planning and requirement analysis.
- Application architecture design.
- AI agent development and workflow orchestration.
- Backend API development.
- Frontend development and integration.
- Web search and information extraction.
- Evidence validation and report generation.
- PDF export and data visualization.
- Testing, debugging, and documentation.

All major project components were developed and integrated as part of the individual project implementation.

## 16. Demo Walkthrough

A typical demonstration of the application follows this sequence:

1. Open the live application.
2. Enter a market research question.
3. Select the industry, geography, and timeframe.
4. Submit the research request.
5. Allow the AI workflow to perform research and validate evidence.
6. Review the generated findings and supporting sources.
7. Explore available charts and insights.
8. Export the final report as a PDF.

## 17. Project Structure

```text
mckinsey-ai-market-research-engine/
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
│   ├── state.py
│   ├── db.py
│   └── utils.py
│
├── Frontend/
│   ├── public/
│   │   ├── index.html
│   │   ├── css/
│   │   │   └── style.css
│   │   └── js/
│   │       └── app.js
│   ├── server.js
│   └── package.json
│
├── data/
├── storage/
│
├── main.py
├── langgraph_runner.py
├── schemas.py
├── requirements.txt
├── .env.example
└── README.md
```

*Note: The `storage/` directory may be created or populated at runtime.*

## 18. Future Improvements

Potential areas for future development include:

- More advanced source credibility evaluation.
- Improved handling of conflicting market information.
- Better research coverage and evidence scoring.
- More interactive charts and dashboards.
- Advanced competitor comparison.
- Improved report customization.
- Production-ready database and user authentication.
- More comprehensive automated testing.
- Support for additional research and export formats.

## 19. Project Links

- **GitHub Repository:** [View Source Code](https://github.com/Akash-0012/mckinsey-ai-market-research-engine)
- **Live Application:** [Open Project](https://mckinsey-ai-market-research-engine-beta.vercel.app/)
- **Demo Video:** [Watch Project Demo](https://drive.google.com/file/d/1RqSxV6iYUBraAJwa5GuN9wQOtFiQyxYJ/view?usp=sharing)

---

**Developed as an independent AI-powered market research project.**
