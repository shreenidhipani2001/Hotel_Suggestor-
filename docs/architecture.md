Architecture: AI-Powered Restaurant Recommendation System
This document describes the technical architecture for the Zomato-inspired restaurant recommendation service. It is derived from [docs/context.md](./context.md) and defines components, data flows, interfaces, and implementation guidance for a greenfield build.

Table of Contents
Goals and Constraints
High-Level Architecture
Logical Layers
Component Design
Data Architecture
Request Lifecycle
LLM Integration Architecture
API Design
Presentation Layer
Cross-Cutting Concerns
Proposed Repository Structure
Technology Options
Deployment Topology
Non-Functional Requirements
Future Extensions

Goals and Constraints
Primary Goals
Goal
Description
Personalization
Recommendations reflect location, budget, cuisine, rating, and free-text preferences
Explainability
Each result includes an LLM-generated rationale, not only structured fields
Grounding
Suggestions must come from the real Zomato dataset—no fabricated restaurants
Usability
Clear input form and scannable output (name, cuisine, rating, cost, explanation)

Architectural Constraints
Filter before generate: Apply deterministic filters on structured data before calling the LLM to control cost, latency, and hallucination risk.
Bounded context: Pass only a capped set of candidate restaurants into the prompt (e.g., top 20–50 after filtering).
Structured + generative: Dataset fields are source of truth; LLM ranks and explains within that candidate set.
Single-tenant MVP: No multi-user auth required for initial milestone; design should allow adding it later.
Out of Scope (Initial Milestone)
User accounts, saved favorites, or order placement
Real-time restaurant availability or live Zomato API integration
Fine-tuned custom models (use hosted LLM APIs)
Geographic routing or map visualization (optional later)

High-Level Architecture
The system follows a pipeline architecture: ingest once (or on schedule), serve many recommendation requests through filter → prompt → LLM → render.
flowchart TB
    subgraph External
        HF[(Hugging Face Dataset)]
        LLM_API[LLM Provider API]
    end

    subgraph Application
        UI[Presentation Layer<br/>Web UI / CLI]
        API[Application API<br/>REST or in-process]
        ORCH[Recommendation Orchestrator]
        FILTER[Filter Service]
        PROMPT[Prompt Builder]
        PARSER[Response Parser]
        CACHE[(Optional Cache)]
    end

    subgraph Data
        STORE[(Restaurant Store<br/>Parquet / SQLite / in-memory)]
    end

    HF -->|ingest & preprocess| STORE
    UI -->|user preferences| API
    API --> ORCH
    ORCH --> FILTER
    FILTER -->|read candidates| STORE
    FILTER --> PROMPT
    PROMPT --> LLM_API
    LLM_API --> PARSER
    PARSER --> ORCH
    ORCH --> API
    API --> UI
    ORCH -.-> CACHE
Architecture Style
Aspect
Choice
Rationale
Style
Layered pipeline + orchestrator
Matches context workflow; easy to test each stage
Coupling
Orchestrator coordinates services; no direct UI → LLM
Clear boundaries, swappable LLM provider
State
Stateless request handling; restaurant data in local store
Simple deployment for learning/milestone
Sync vs async
Synchronous for MVP; async job queue optional later
User waits for recommendations in one session


Logical Layers
┌────────────────────────────────────────────────────────────────────────────┐
│                        PRESENTATION LAYER                                  │
│  Forms (location, budget, cuisine, rating, extras) · Results cards/list   │
└────────────────────────────────────────────────────────────────────────────┘
                                      │
                                      ▼
┌────────────────────────────────────────────────────────────────────────────┐
│                        APPLICATION / API LAYER                             │
│  Validate input · Map DTOs · Invoke orchestrator · Return JSON/view models │
└────────────────────────────────────────────────────────────────────────────┘
                                      │
                                      ▼
┌────────────────────────────────────────────────────────────────────────────┐
│                        DOMAIN / ORCHESTRATION LAYER                        │
│  RecommendationOrchestrator: filter → build prompt → LLM → parse → rank   │
└────────────────────────────────────────────────────────────────────────────┘
                                      │
                    ┌─────────────────┼─────────────────┐
                    ▼                 ▼                 ▼
┌──────────────────────┐ ┌──────────────────┐ ┌────────────────────────────┐
│   DATA ACCESS LAYER  │ │  INTEGRATION     │ │  RECOMMENDATION ENGINE     │
│   Restaurant repo    │ │  Prompt builder  │ │  LLM client + parser       │
│   Filter queries     │ │  Template mgmt   │ │  Ranking instructions      │
└──────────────────────┘ └──────────────────┘ └────────────────────────────┘
                    │
                    ▼
┌────────────────────────────────────────────────────────────────────────────┐
│                        DATA INGESTION LAYER (offline / startup)            │
│  Hugging Face loader · normalize · persist · index                         │
└────────────────────────────────────────────────────────────────────────────┘

Component Design
1. Data Ingestion Pipeline
Responsibility: Load the Zomato dataset from Hugging Face, normalize schema, and persist for fast filtering.
Sub-component
Role
DatasetLoader
Fetch dataset via datasets library or HF hub
SchemaNormalizer
Map raw columns → canonical Restaurant model
Preprocessor
Clean nulls, normalize location strings, parse cuisine lists, map cost to budget bands
PersistenceWriter
Write to Parquet, SQLite, or pickle for runtime reads

Execution modes:
Startup load: Load into memory on app boot (fine for milestone-sized data)
CLI ingest: python -m app.ingest writes artifacts to data/processed/
Scheduled refresh: Cron/job to re-fetch dataset (future)
Normalization rules (examples):
Raw concept
Canonical field
Notes
Restaurant name
name: str
Trim, dedupe key component
City / locality
location: str
Case-insensitive match for user input
Cuisines
cuisines: list[str]
Split comma-separated; lowercase
Cost for two / price
estimated_cost: float
Derive budget_band: low | medium | high via configurable thresholds
Aggregate rating
rating: float
Filter rating >= min_rating
Address, votes, etc.
optional metadata
Pass to LLM only if useful


2. Restaurant Store & Repository
Responsibility: Abstract read access to preprocessed restaurants.
RestaurantRepository
├── get_all() -> list[Restaurant]
├── filter(criteria: FilterCriteria) -> list[Restaurant]
└── get_by_ids(ids: list[str]) -> list[Restaurant]
FilterCriteria (from user input):
Field
Type
Filter logic
location
str
Substring or exact match on city/locality (configurable)
budget
enum
Map to budget_band
cuisine
str
Any-match on cuisines list
min_rating
float
rating >= min_rating
additional_preferences
str
Not filtered structurally; forwarded to LLM

Post-filter ranking (pre-LLM):
Sort by rating descending, then by votes if available
Cap candidates at MAX_CANDIDATES (e.g., 30) before prompt construction

3. User Input Module
Responsibility: Collect and validate preferences at the presentation or API boundary.
Input model (UserPreferences):
# Conceptual schema (language-agnostic)
UserPreferences:
  location: str              # required
  budget: Literal["low", "medium", "high"]  # required
  cuisine: str               # required
  min_rating: float           # required, e.g. 3.5
  additional_preferences: str | None  # optional free text
  top_k: int = 5             # optional, number of recommendations to return
Validation:
Reject empty location/cuisine
min_rating in [0, 5]
Normalize strings (trim, title-case location for display)

4. Filter Service
Responsibility: Apply deterministic filters; return candidate list.
FilterService.filter(preferences, repository) -> FilterResult
  ├── candidates: list[Restaurant]
  ├── total_before_cap: int
  └── applied_filters: dict  # for logging/debug
Edge cases:
Scenario
Behavior
Zero matches after hard filters
Return empty result; UI shows message; skip LLM call
Too many matches
Cap + pre-sort by rating before LLM
Ambiguous location
Fuzzy match or suggest closest cities (future)


5. Integration Layer (Prompt Builder)
Responsibility: Turn UserPreferences + candidates into a single LLM prompt with clear instructions.
Prompt structure:
System message: Role (restaurant advisor), constraints (only recommend from provided list, no inventing venues)
User context: Serialized preferences including additional_preferences
Candidate block: JSON or markdown table of restaurants (id, name, location, cuisines, rating, cost, budget_band)
Task instructions: Rank top N, explain each, optional one-paragraph summary
Output format: Request JSON for reliable parsing (see below)
Example output contract (recommended):
{
  "summary": "Brief overview of the selection for this user.",
  "recommendations": [
    {
      "restaurant_id": "abc123",
      "rank": 1,
      "explanation": "Why this fits location, budget, cuisine, and extra preferences."
    }
  ]
}

6. Recommendation Engine (LLM Client)
Responsibility: Call LLM, handle retries, parse structured response, merge with dataset records.
Sub-component
Role
LLMClient
Thin wrapper over **Groq** (primary) via OpenAI-compatible API; optional Ollama for local dev
PromptTemplates
Versioned templates for A/B and iteration
ResponseParser
JSON parse, validate ranks/ids, fallback on malformed output
RecommendationMerger
Join LLM output with Restaurant entities by restaurant_id

Ranking policy:
Primary: LLM order in recommendations[].rank
Fallback: If parse fails, return top-K by rating from filtered list with generic explanation
Token management:
Send minimal fields per candidate
Cap candidate count
Truncate long additional_preferences if needed

7. Recommendation Orchestrator
Responsibility: Single entry point for the recommendation use case.
RecommendRestaurantsUseCase.execute(preferences) -> RecommendationResponse

Steps:
  1. Validate preferences
  2. candidates = FilterService.filter(...)
  3. if candidates.empty: return empty response
  4. prompt = PromptBuilder.build(preferences, candidates)
  5. raw = LLMClient.complete(prompt)
  6. parsed = ResponseParser.parse(raw)
  7. results = Merger.merge(parsed, candidates)
  8. return RecommendationResponse(summary, results)
This is the only component the API layer should call for the main flow.

8. Output / Presentation Layer
Responsibility: Render RecommendationResponse for humans.
Per-item view model (RecommendationCard):
Field
Source
Restaurant name
Dataset
Cuisine
Dataset (cuisines joined)
Rating
Dataset
Estimated cost
Dataset
AI explanation
LLM
Rank
LLM
Location
Dataset (optional display)

UI patterns:
Form section → loading state → results grid or list
Show summary above cards if present
Empty state and error banners

Data Architecture
Canonical Domain Model
Restaurant
├── id: str
├── name: str
├── location: str
├── cuisines: list[str]
├── rating: float
├── estimated_cost: float
├── budget_band: "low" | "medium" | "high"
└── metadata: dict (optional)

UserPreferences
├── location, budget, cuisine, min_rating
├── additional_preferences: optional str
└── top_k: int

Recommendation
├── restaurant: Restaurant
├── rank: int
└── explanation: str

RecommendationResponse
├── summary: optional str
└── recommendations: list[Recommendation]
Dataset Source
Property
Value
Provider
Hugging Face
Dataset
ManikaSaini/zomato-restaurant-recommendation
URL
https://huggingface.co/datasets/ManikaSaini/zomato-restaurant-recommendation

Ingestion must inspect actual column names on first load and map them in SchemaNormalizer—do not assume column names without verification.
Budget Band Mapping
Configurable thresholds on estimated_cost (example defaults—tune after exploring data):
Band
Example rule
low
cost ≤ 500
medium
500 < cost ≤ 1500
high
cost > 1500

User selects budget; filter keeps restaurants where budget_band matches.

Request Lifecycle
Sequence Diagram
sequenceDiagram
    actor User
    participant UI
    participant API
    participant Orch as Orchestrator
    participant Filter
    participant Repo as RestaurantRepository
    participant Prompt as PromptBuilder
    participant LLM
    participant Parser

    User->>UI: Submit preferences
    UI->>API: POST /recommendations
    API->>Orch: execute(preferences)
    Orch->>Filter: filter(preferences)
    Filter->>Repo: query(criteria)
    Repo-->>Filter: restaurants[]
    Filter-->>Orch: candidates[]

    alt no candidates
        Orch-->>API: empty response
    else has candidates
        Orch->>Prompt: build(preferences, candidates)
        Prompt-->>Orch: prompt
        Orch->>LLM: complete(prompt)
        LLM-->>Orch: raw text
        Orch->>Parser: parse(raw)
        Parser-->>Orch: structured ranks + explanations
        Orch-->>API: RecommendationResponse
    end

    API-->>UI: JSON
    UI-->>User: Display cards
Latency Budget (MVP targets)
Stage
Target
Filter + DB read
< 100 ms (in-memory)
LLM call
2–15 s (provider-dependent)
Parse + merge
< 50 ms
End-to-end
Dominated by LLM; show loading indicator


LLM Integration Architecture

### Provider: Groq (P3 / P4)

| Setting | Value |
|---------|--------|
| Provider | [Groq](https://console.groq.com/) |
| API style | OpenAI-compatible Chat Completions |
| Base URL | `https://api.groq.com/openai/v1` |
| Default model | `llama-3.3-70b-versatile` (configurable via `LLM_MODEL`) |
| Auth | `LLM_API_KEY` (Groq secret key) |

Groq is the **production LLM** for this milestone. Do not call OpenAI directly unless switching providers via config.

Provider Abstraction
interface LLMClient:
  complete(messages: list[Message], options: CompletionOptions) -> str
Implementations: **GroqClient** (default — `https://api.groq.com/openai/v1`), OpenAI-compatible client wrapper, optional OllamaClient for local dev.
Prompting Principles
Grounding: Explicitly list allowed restaurant_id values; instruct model not to add restaurants outside the list.
Preference-aware ranking: Weight location and cuisine heavily; use additional_preferences for tie-breaking and tone.
Structured output: Prefer JSON mode / response_format when supported.
Determinism vs creativity: Low temperature (0.2–0.5) for stable rankings; slightly higher for explanation prose if desired.
Failure Handling
Failure
Mitigation
API timeout
Retry once with backoff; then fallback ranking
Invalid JSON
Regex extract JSON block; else rating-based fallback
Unknown restaurant_id in response
Drop entry; log warning
Rate limit
Queue or return cached result for identical preferences (optional)

Cost Control
Hard cap on candidates sent to LLM
Cache responses keyed by hash of (preferences, candidate_ids) optional
Batch ingest offline; never call LLM during ingest

API Design
REST Endpoints (if web/API split)
Method
Path
Description
POST
/api/v1/recommendations
Generate recommendations from body
GET
/api/v1/health
Liveness
GET
/api/v1/metadata/locations
Optional: distinct cities for autocomplete
GET
/api/v1/metadata/cuisines
Optional: distinct cuisines for dropdown

Request / Response
Request body:
{
  "location": "Bangalore",
  "budget": "medium",
  "cuisine": "Italian",
  "min_rating": 4.0,
  "additional_preferences": "family-friendly, quick service",
  "top_k": 5
}
Response body:
{
  "summary": "Five strong Italian options in Bangalore within a medium budget.",
  "recommendations": [
    {
      "rank": 1,
      "restaurant": {
        "id": "r1",
        "name": "Example Bistro",
        "location": "Bangalore",
        "cuisines": ["Italian", "Continental"],
        "rating": 4.5,
        "estimated_cost": 1200,
        "budget_band": "medium"
      },
      "explanation": "Highly rated Italian restaurant matching your budget and family-friendly preference."
    }
  ],
  "meta": {
    "candidates_considered": 28,
    "filters_applied": ["location", "budget", "cuisine", "min_rating"]
  }
}
Error responses: 400 validation, 502 LLM upstream failure, 503 if store not loaded.

Presentation Layer

**Production stack (target): React frontend + FastAPI backend**

| Layer | Technology | Responsibility |
|-------|------------|----------------|
| Frontend | React 18+, Vite, TypeScript | Preference form, results cards, API client only |
| Backend | FastAPI, Pydantic | REST API, orchestrator, Groq LLM, repository |
| Dev only | Streamlit (`src/app/ui/streamlit_app.py`) | Interim in-process demo — **not** the milestone UI |

```mermaid
flowchart LR
    Browser[React SPA :5173] -->|HTTP JSON| API[FastAPI :8000]
    API --> Orch[Orchestrator]
    Orch --> Filter[Filter Service]
    Orch --> LLM[Groq API]
    Filter --> Store[(Parquet / memory)]
```

UI Flow
[Preference Form] → [POST /api/v1/recommendations] → [Loading] → [Summary optional] → [Recommendation Cards × top_k]

Form fields map 1:1 to `UserPreferences`. Location and cuisine dropdowns load from `GET /api/v1/metadata/locations` and `GET /api/v1/metadata/cuisines`.

Frontend env: `VITE_API_BASE_URL=http://localhost:8000` (see `frontend/.env.example`).

Cross-Cutting Concerns
Configuration
Environment-driven settings:
Variable
Purpose
LLM_PROVIDER
`groq` (default for P3/P4)
LLM_API_KEY
Groq API key (`gsk_...`)
LLM_MODEL
Groq model id (e.g. `llama-3.3-70b-versatile`)
LLM_BASE_URL
`https://api.groq.com/openai/v1` (OpenAI-compatible endpoint)
DATA_PATH
Processed restaurant artifact path
MAX_CANDIDATES
Cap before LLM
BUDGET_LOW_MAX, etc.
Band thresholds

Use .env locally; never commit secrets.
Logging & Observability
Log filter counts, prompt token estimate, LLM latency, parse success/failure
Correlation id per request for debugging
Optional: log prompt/response redacted in dev only
Security
Validate and sanitize all user strings (max length on additional_preferences)
No SQL from user input—parameterized queries or in-memory filter only
Rate-limit public API if deployed
Testing Strategy
Layer
Test type
SchemaNormalizer
Unit tests with sample HF rows
FilterService
Unit tests for each filter dimension
PromptBuilder
Snapshot tests for prompt shape
ResponseParser
Unit tests with valid/invalid LLM JSON
Orchestrator
Integration test with mocked LLM
E2E
One golden path with recorded LLM fixture


Proposed Repository Structure
zomato-milestone/
├── docs/
├── data/
│   └── processed/               # restaurants.parquet
├── frontend/                    # P5 — React + Vite (production UI)
│   ├── package.json
│   ├── vite.config.ts
│   └── src/
│       ├── api/client.ts
│       ├── types/api.ts
│       └── components/
├── src/app/                     # Backend (Python)
│   ├── main.py                  # FastAPI entry
│   ├── config.py
│   ├── models/
│   ├── ingestion/
│   ├── data/
│   ├── services/                # filter, LLM, orchestrator
│   ├── api/                     # routes, schemas
│   └── ui/streamlit_app.py      # dev-only; not production UI
├── tests/
├── scripts/
│   ├── ingest.py
│   └── run_api.py
├── .env.example
├── requirements.txt
└── README.md
 
Technology Stack (production)
Concern
Choice
Backend runtime
Python 3.10+
API framework
FastAPI + Uvicorn
Frontend
React 18+ / Vite / TypeScript
LLM
Groq (OpenAI-compatible API)
Data
Parquet + in-memory repository
Data load
datasets, pandas
—
Storage
In-memory / Parquet
—
LLM
Groq API
—
Config
pydantic-settings (backend), VITE_* (frontend)
—




