# ResearchMate – Multi-Agent AI Research Assistant

ResearchMate is a full-stack Flask application that coordinates five specialized AI agents with **LangGraph**, **Groq API** (via the OpenAI Python SDK), **Tavily Search**, **MongoDB Atlas**, and **ReportLab** to conduct web-backed research, verify claims, and generate downloadable PDF reports.

## Project Structure

```text
.
├── app.py                              # Flask application entry point
├── config.py                           # Flask configuration class
├── Procfile                            # Production Gunicorn process file
├── requirements.txt                    # Python dependencies
├── .env.example                        # Environment variable template
├── .gitignore                          # Git ignore rules (.env, venv, __pycache__)
├── README.md                           # Project documentation
├── agents/
│   ├── base.py                         # Shared agent execution & error handling
│   ├── research_agent.py               # Tavily web search & note organization
│   ├── analysis_agent.py               # Pattern & key finding analysis
│   ├── fact_verification_agent.py      # Claim verification against sources
│   ├── summary_agent.py                # Structured executive summary
│   └── report_generation_agent.py      # Final multi-section report builder
├── routes/
│   └── research.py                     # REST & streaming NDJSON API endpoints
├── services/
│   ├── llm_service.py                # Groq LLM client (OpenAI-compatible SDK)
│   ├── tavily_service.py               # Tavily web search & URL deduplication
│   ├── db_service.py                   # MongoDB Atlas CRUD operations
│   └── pdf_service.py                  # ReportLab PDF generator
├── workflow/
│   └── research_workflow.py            # LangGraph StateGraph & shared state
├── templates/
│   └── index.html                      # Dark-theme SaaS dashboard UI
└── static/
    ├── css/
    │   └── style.css                   # Responsive dark-theme styles
    └── js/
        └── main.js                     # Streaming fetch, agent status, history & PDF
```

## Installation

1. **Clone the repository and navigate into the project folder:**
   ```bash
   cd "Multi Agent"
   ```

2. **Create and activate a virtual environment:**
   ```powershell
   python -m venv venv
   .\venv\Scripts\Activate.ps1
   ```
   *(On macOS/Linux: `source venv/bin/activate`)*

3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

## Environment Variable Setup

1. **Create `.env` from the template:**
   ```powershell
   copy .env.example .env
   ```
2. **Configure your credentials in `.env`:**
   ```env
   FLASK_ENV=development
   SECRET_KEY=replace-with-a-random-secret-key
   GROQ_API_KEY=your_groq_api_key
   GROQ_MODEL=openai/gpt-oss-120b
   TAVILY_API_KEY=your-tavily-api-key
   MONGO_URI=mongodb+srv://<username>:<password>@<cluster>.mongodb.net/researchmate?retryWrites=true&w=majority
   ```
   - **Groq API Key:** Create one at [Groq Console](https://console.groq.com/keys).
   - **Tavily API Key:** Create one at [Tavily](https://app.tavily.com/).
   - **MongoDB Atlas URI:** Create a free cluster on [MongoDB Atlas](https://www.mongodb.com/atlas) and copy your connection string.
   - **Security Note:** `.env` is ignored by `.gitignore` and must never be committed to GitHub.

## Local Execution

```powershell
.\venv\Scripts\python.exe app.py
```
Open `http://127.0.0.1:5000` in your browser.

## Deployment Instructions (Render / Railway / Gunicorn)

1. Push the repository to GitHub (confirm `.env` is **not** tracked).
2. Create a new **Web Service** pointing to your repository.
3. Set the **Build Command** to:
   ```bash
   pip install -r requirements.txt
   ```
4. Set the **Start Command** to (also defined in `Procfile`):
   ```bash
   gunicorn app:app --bind 0.0.0.0:$PORT --timeout 120
   ```
5. Add all environment variables (`FLASK_ENV=production`, `SECRET_KEY`, `GROQ_API_KEY`, `GROQ_MODEL`, `TAVILY_API_KEY`, `MONGO_URI`) in your hosting provider's dashboard.
