# Concierge Travel Agent (Google ADK)

A production-oriented multi-agent **Concierge Travel Planner** built with the [Google Agent Development Kit (ADK)](https://google.github.io/adk-docs/), designed around AgentOps best practices: strict tool schemas, strategic model routing, context compaction, persistent sessions, async memory consolidation, OpenTelemetry tracing, PII redaction, Human-in-the-Loop (HITL) booking confirmation, and Terraform IaC.

> **Note:** All flight and booking tools operate on strictly synthetic catalog data for safe public demonstration.

---

## Architecture

```
User Query
   │
   ▼
SequentialAgent ("ResearchSystem")
   ├── 1. ParallelAgent ("ParallelResearchTeam")  [gemini-2.5-flash]
   │      ├── ConciergeAgent   (PreloadMemoryTool, save_traveler_preference)
   │      ├── DestinationAgent (google_search)
   │      ├── ActivityAgent    (google_search)
   │      ├── TravelAgent      (search_verified_flights, estimate_trip_budget)
   │      └── WeatherAgent     (google_search)
   │
   └── 2. AggregatorAgent                           [gemini-2.5-pro]
          └── Synthesizes itinerary, verifies budget, and executes
              reserve_travel_booking (HITL request_confirmation)
```

### Key Capabilities
- **Tool & Interface Design (`app/schemas/travel.py`, `app/tools/travel_tools.py`)**:
  - Descriptive tool names (`search_verified_flights`, `estimate_trip_budget`, `save_traveler_preference`, `reserve_travel_booking`).
  - Strict Pydantic input/output schemas with validation and guided `recovery_hint` errors.
  - Mandatory HITL pause via `tool_context.request_confirmation(...)` before finalizing any reservation.
- **Context & Memory (`app/agent.py`, `app/memory/session_memory.py`, `app/prompts.py`)**:
  - Constitutional system prompt (`TRAVEL_CONSTITUTION`).
  - `EventsCompactionConfig` (sliding-window summarization) and `ContextCacheConfig` on `App`.
  - Persistent `DatabaseSessionService` (SQLite/PostgreSQL) or `VertexAiSessionService`, paired with `PreloadMemoryTool` and non-blocking `asyncio.create_task` memory consolidation.
- **Orchestration & Guardrails (`app/plugins/agentops_plugin.py`)**:
  - Strategic model routing (`gemini-2.5-flash` for parallel research, `gemini-2.5-pro` for synthesis & planning).
  - Global `AgentOpsGuardrailPlugin` (`BasePlugin`) enforcing prompt-injection screening and spending-cap policies.
- **Observability & PII Redaction (`app/observability/`)**:
  - Structured JSON logging (`StructuredJsonFormatter`) with `trace_id`/`span_id` correlation.
  - Explicit **intent vs. outcome** logging around model and tool executions.
  - OpenTelemetry distributed tracing (`init_tracing`).
  - Active PII scrubbing (`redact_pii_text` / `redact_pii_data`) with optional Google Cloud DLP integration.
- **Infrastructure, Secrets & Evaluation (`infra/`, `app/config/secrets.py`, `tests/`)**:
  - Secret retrieval via Google Cloud Secret Manager (`get_secret`) with local `.env` fallback.
  - Terraform IaC (`infra/main.tf`) for APIs, least-privilege IAM, and Secret Manager.
  - Automated unit tests (`tests/test_tools_and_guardrails.py`), golden-dataset evaluation (`tests/eval/run_eval.py`), and GitHub Actions CI (`.github/workflows/ci.yml`).

---

## Local Setup & Running with ADK / Agent CLI

### 1. Install dependencies
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

### 2. Configure environment (never commit `.env`)
```bash
export GOOGLE_API_KEY="your-gemini-api-key"
# Optional: enable Secret Manager & Cloud DLP in GCP
# export GCP_PROJECT_ID="your-gcp-project-id"
# export ENABLE_CLOUD_DLP="true"
```

### 3. Run locally with ADK CLI or Agent CLI
```bash
# Interactive ADK web UI
adk web

# CLI chat session
adk run app

# Or using google-agents-cli
agents-cli run "Plan a 5-day spring trip from SFO to Tokyo for 2 travelers under $3500"
```

---

## Testing & Evaluation

```bash
# Unit tests
python3 -m unittest discover -s tests -v

# Golden dataset evaluation harness
python3 tests/eval/run_eval.py

# Lint
ruff check app tests
```

---

## Infrastructure & Deployment (Terraform + ADK)

1. Provision GCP APIs, least-privilege service account, and Secret Manager secret:
   ```bash
   cd infra
   terraform init
   terraform apply -var="project_id=YOUR_GCP_PROJECT_ID"
   ```
2. Populate the `GEMINI_API_KEY` secret version in Google Cloud Secret Manager.
3. Deploy to Vertex AI Agent Engine or Cloud Run:
   ```bash
   adk deploy agent_engine --project=YOUR_GCP_PROJECT_ID --region=us-central1 app
   # or via Agent CLI:
   # agents-cli infra single-project
   ```
