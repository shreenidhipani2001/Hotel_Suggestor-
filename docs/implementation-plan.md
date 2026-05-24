# Phase-Wise Implementation Plan

This document is the execution roadmap for the **AI-Powered Restaurant Recommendation System**, derived from [context.md](./context.md) and [architecture.md](./architecture.md).

---

## Document Purpose

| Audience | Use |
|----------|-----|
| Developers | Day-to-day task order, acceptance criteria, file targets |
| Reviewers | Phase gates and traceability to requirements |
| Agents / contributors | Single source for “what to build next” |

---

## Executive Summary

The build follows **seven phases (P0–P6)** in strict dependency order. Each phase ends with a **verifiable milestone** before the next begins. The critical path is:

**Data → Filter → LLM → Backend API → React Frontend → Integration & Hardening**

### Target architecture (production)

| Layer | Stack | Role |
|-------|--------|------|
| **Backend** | Python 3.10+, FastAPI, Pydantic | REST API, orchestration, Groq LLM, data access |
| **Frontend** | React 18+, Vite, TypeScript | Preference form, results UI, calls backend only |
| **LLM** | Groq (OpenAI-compatible API) | Ranking and explanations |

**Not the production UI:** Streamlit (`src/app/ui/streamlit_app.py`) and one-off CLI scripts (`scripts/filter_demo.py`, etc.) are **interim dev/demo tools** only. The milestone UI is the **React SPA** talking to **FastAPI** over HTTP.

Estimated total effort for a solo developer: **~3–4 weeks** at moderate pace.

```mermaid
gantt
    title Implementation Timeline (indicative)
    dateFormat  YYYY-MM-DD
    section Foundation
    P0 Project setup           :p0, 2026-05-24, 2d
    P1 Data ingestion          :p1, after p0, 3d
    section Core
    P2 Filter service          :p2, after p1, 2d
    P3 LLM integration         :p3, after p2, 3d
    section Delivery
    P4 Backend API             :p4, after p3, 2d
    P5 React frontend          :p5, after p4, 4d
    P6 Integration             :p6, after p5, 2d
```

---

## Success Criteria Traceability

Requirements from [context.md](./context.md) map to phases as follows:

| # | Success criterion | Phase |
|---|-------------------|-------|
| SC-1 | Dataset loads and preprocesses from Hugging Face | P1 |
| SC-2 | User can specify location, budget, cuisine, min rating, optional extras | P5, P6 |
| SC-3 | System filters data before LLM invocation | P2, P4 |
| SC-4 | LLM ranks options and produces per-restaurant explanations | P3, P4 |
| SC-5 | UI shows top picks with name, cuisine, rating, cost, explanation | P5, P6 |

---

## Phase Overview

| Phase | Name | Goal | Depends on |
|-------|------|------|------------|
| **P0** | Project foundation | Repo, config, tooling, monorepo layout (backend + frontend) | — |
| **P1** | Data ingestion & store | Load HF dataset, normalize, persist/query | P0 |
| **P2** | Deterministic filtering | Hard filters + candidate cap | P1 |
| **P3** | LLM recommendation engine | Prompt, call, parse, fallback (Groq) | P2 |
| **P4** | **Backend API** | FastAPI + orchestrator; REST contract for frontend | P3 |
| **P5** | **React frontend** | Vite SPA: form, results, API client | P4 |
| **P6** | Integration & hardening | E2E, CORS, docs, deploy notes, polish | P5 |

### Implementation status (aligned)

| Phase | Status | Notes |
|-------|--------|--------|
| **P0** | Done | Monorepo: `src/app/` + `frontend/` scaffold; Streamlit = dev-only |
| **P1** | Done | Ingest + parquet + repository; canonical cities + areas |
| **P2** | Done | `FilterService` + tests |
| **P3** | Done | Groq LLM, parser, merger, fallback |
| **P4** | Done | FastAPI, orchestrator, CORS, 503/502, metadata, `api_smoke.py` |
| **P5** | Done | React + Vite SPA in `frontend/` |
| **P6** | Done | E2E tests, contract tests, Docker, README, E2E checklist |

---

## P0 — Project Foundation

**Goal**: Establish repository structure, dependencies, configuration, and development workflow so later phases plug in cleanly.

### Tasks

| ID | Task | Details |
|----|------|---------|
| P0.1 | Initialize repository layout | Create structure per [architecture.md § Proposed Repository Structure](./architecture.md) |
| P0.2 | Python environment | Python 3.11+, `venv`, `requirements.txt` |
| P0.3 | Core dependencies | `datasets`, `pandas`, `pydantic`, `pydantic-settings`, `python-dotenv` |
| P0.4 | Dev dependencies | `pytest`, `pytest-cov`, `ruff` or `black` + `isort` |
| P0.5 | Configuration module | `src/app/config.py` with env vars: `LLM_*`, `DATA_PATH`, `MAX_CANDIDATES`, budget thresholds |
| P0.6 | `.env.example` | Document all required variables without secrets |
| P0.7 | Domain model stubs | Empty or minimal Pydantic models: `Restaurant`, `UserPreferences`, `Recommendation`, `RecommendationResponse` in `src/app/models/` |
| P0.8 | README skeleton | Setup, env, how to run (filled in during P5) |
| P0.9 | Monorepo layout | `src/app/` (backend), `frontend/` (React + Vite); document in README |
| P0.10 | UI path decision | **Production: React + FastAPI**. Streamlit allowed only as temporary dev UI (not milestone) |

### Deliverables

- [x] `requirements.txt`, `.env.example`, `src/app/config.py`
- [x] `src/app/models/` with Pydantic stubs
- [x] `tests/` with `conftest.py` and one smoke test (`pytest` passes)
- [x] README with setup instructions (minimal)
- [x] `frontend/` scaffold (full React app in P5)

### Acceptance criteria

- `pip install -r requirements.txt` succeeds
- `pytest` runs (even if only smoke tests)
- `from app.config import settings` loads without error when `.env` is present

### Files to create

```text
src/app/__init__.py
src/app/config.py
src/app/models/__init__.py
src/app/models/domain.py
tests/conftest.py
tests/test_smoke.py
requirements.txt
.env.example
README.md
.gitignore
```

**Estimated effort**: 0.5–1 day

---

## P1 — Data Ingestion & Restaurant Store

**Goal**: Load [ManikaSaini/zomato-restaurant-recommendation](https://huggingface.co/datasets/ManikaSaini/zomato-restaurant-recommendation), normalize to canonical `Restaurant` model, persist artifacts, expose `RestaurantRepository`.

**Satisfies**: SC-1

### Tasks

| ID | Task | Details |
|----|------|---------|
| P1.1 | Schema discovery | Load sample rows; print/log column names; document mapping in `config/dataset_mapping.yaml` or inline in normalizer |
| P1.2 | `DatasetLoader` | `src/app/ingestion/loader.py` — `load_dataset()` via Hugging Face `datasets` |
| P1.3 | `SchemaNormalizer` | Map raw columns → `Restaurant` (name, location, cuisines, rating, estimated_cost, budget_band, id) |
| P1.4 | Preprocessing rules | Trim strings, parse cuisine lists, coerce rating float, drop invalid rows, dedupe by `(name, location)` |
| P1.5 | Budget band derivation | Apply thresholds from config (`BUDGET_LOW_MAX`, `BUDGET_MEDIUM_MAX`) per architecture |
| P1.6 | Persistence | Write `data/processed/restaurants.parquet` (or pickle/SQLite per stack choice) |
| P1.7 | Ingest CLI | `scripts/ingest.py` or `python -m app.ingestion.pipeline` — one-shot offline ingest |
| P1.8 | `RestaurantRepository` | `get_all()`, `filter(criteria)`, `get_by_ids()` — in-memory or pandas-backed |
| P1.9 | Startup load | On app start, load processed artifact if exists; else warn or trigger ingest |
| P1.10 | Unit tests | Normalizer tests with 3–5 fixture rows; repository read tests |

### Deliverables

- [x] `src/app/ingestion/loader.py`, `normalizer.py`, `pipeline.py`
- [x] `src/app/data/repository.py`
- [x] `scripts/ingest.py`
- [x] `data/processed/` artifact after first ingest
- [x] `tests/test_normalizer.py`, `tests/test_repository.py`
- [x] Column mapping documented (comment block or YAML)

### Acceptance criteria

- Ingest completes for full dataset (~51k rows) without unhandled exceptions
- `Restaurant` records have non-null `id`, `name`, `location`, `rating`, `budget_band`
- Repository returns all restaurants in &lt;1s from memory
- At least 5 distinct cities available for later filter tests (log count during ingest)

### Validation commands

```bash
python scripts/ingest.py
pytest tests/test_normalizer.py tests/test_repository.py -v
```

**Estimated effort**: 2–3 days

---

## P2 — User Input & Deterministic Filter Service

**Goal**: Validate `UserPreferences`, apply hard filters (location, budget, cuisine, min_rating), cap and pre-sort candidates. No LLM in this phase.

**Satisfies**: SC-3 (filter logic; wired in P4)

### Tasks

| ID | Task | Details |
|----|------|---------|
| P2.1 | Complete `UserPreferences` model | Required: location, budget, cuisine, min_rating; optional: additional_preferences, top_k |
| P2.2 | Validation rules | Reject empty location/cuisine; `min_rating` in [0, 5]; budget enum |
| P2.3 | `FilterCriteria` mapper | `UserPreferences` → repository query criteria |
| P2.4 | `FilterService` | `filter(preferences, repository) -> FilterResult` with candidates, counts, applied_filters |
| P2.5 | Location filter | Case-insensitive match on city/locality |
| P2.6 | Rating filter | `rating >= min_rating` |
| P2.7 | Budget filter | `budget_band == preferences.budget` |
| P2.8 | Cuisine filter | Any-match on `cuisines` list (substring, case-insensitive) |
| P2.9 | Post-filter sort & cap | Sort by rating desc; cap at `MAX_CANDIDATES` (default 30) |
| P2.10 | Edge cases | Zero matches → empty `FilterResult`; log `total_before_cap` |
| P2.11 | Unit tests | One test per filter dimension + combined + empty result |

### Deliverables

- [x] `src/app/models/domain.py` — full `UserPreferences`, `FilterResult`
- [x] `src/app/services/filter_service.py`
- [x] `tests/test_filter_service.py`

### Acceptance criteria

- Given known fixture data, filter returns expected subset
- Zero-match query returns empty list without error
- Candidate count never exceeds `MAX_CANDIDATES`
- `additional_preferences` is **not** used for structural filtering (only stored for P3)

### Manual verification (CLI script or notebook)

```python
# Example: filter Bangalore, medium, Italian, min_rating=4.0
# Print len(candidates), first 3 names
```

**Estimated effort**: 1–2 days

---

## P3 — LLM Integration (Recommendation Engine)

**Goal**: Build prompt from preferences + candidates, call LLM, parse structured JSON, merge with restaurant records, fallback on failure.

**Satisfies**: SC-4

### Tasks

| ID | Task | Details |
|----|------|---------|
| P3.1 | `LLMClient` interface | `complete(messages, options) -> str` |
| P3.2 | Provider implementation | **Groq** (primary, OpenAI-compatible API); optional Ollama for local dev |
| P3.3 | `PromptBuilder` | System + user messages; candidate JSON block; ranking instructions; JSON output contract |
| P3.4 | Grounding rules in prompt | Only recommend from listed `restaurant_id`s; no invented venues |
| P3.5 | `ResponseParser` | Parse JSON; validate schema; handle markdown-fenced JSON |
| P3.6 | `RecommendationMerger` | Join `restaurant_id` → `Restaurant`; build `Recommendation` list |
| P3.7 | Fallback path | On timeout/invalid JSON: top-K by rating + template explanation |
| P3.8 | Retry logic | One retry with backoff on 429/5xx |
| P3.9 | Config | `LLM_PROVIDER=groq`, `LLM_API_KEY`, `LLM_MODEL`, `LLM_BASE_URL`, temperature ~0.3 |
| P3.10 | Unit tests | Parser fixtures (valid/invalid JSON); mock LLM client; merger tests |
| P3.11 | Integration test | Mock LLM returns fixed JSON; assert merged response shape |

### Deliverables

- [x] `src/app/services/prompt_builder.py`
- [x] `src/app/services/llm_client.py`
- [x] `src/app/services/response_parser.py`
- [x] `tests/fixtures/llm_response_valid.json`, `llm_response_invalid.json`
- [x] `tests/test_response_parser.py`, `tests/test_prompt_builder.py`

### Acceptance criteria

- Prompt includes all candidate IDs and user preferences
- Valid LLM response produces `RecommendationResponse` with explanations
- Invalid response triggers fallback without crashing
- No recommendation references unknown `restaurant_id` (dropped + logged)

### LLM output contract (must enforce)

```json
{
  "summary": "string (optional)",
  "recommendations": [
    {
      "restaurant_id": "string",
      "rank": 1,
      "explanation": "string"
    }
  ]
}
```

**Estimated effort**: 2–3 days

---

## P4 — Backend API (FastAPI)

**Goal**: Expose the full recommendation pipeline as a **REST backend** that the React frontend (P5) will consume. No business logic in routes — only validation, orchestration delegation, and HTTP mapping.

**LLM provider**: **Groq** via `LLM_PROVIDER=groq`, `LLM_API_KEY`, `LLM_BASE_URL=https://api.groq.com/openai/v1`.

**Satisfies**: SC-3, SC-4 (API-only; SC-2/SC-5 completed in P5–P6 via frontend)

### Tasks

| ID | Task | Details |
|----|------|---------|
| P4.1 | `RecommendationOrchestrator` | `execute(preferences) -> RecommendationResponse` per architecture sequence |
| P4.2 | Skip LLM when empty | If `FilterResult.candidates` empty, return empty response immediately |
| P4.3 | API schemas | Request/response Pydantic models in `src/app/api/schemas.py` |
| P4.4 | FastAPI routes | `POST /api/v1/recommendations`, `GET /api/v1/health` |
| P4.5 | Error mapping | 422 validation, 503 store not loaded, 500/502 on upstream failures |
| P4.6 | Metadata endpoints | `GET /api/v1/metadata/locations`, `GET /api/v1/metadata/cuisines` (required for P5 dropdowns) |
| P4.7 | App lifespan | Load restaurant store on startup; health reflects loaded state |
| P4.8 | CORS | Allow `frontend` dev origin (e.g. `http://localhost:5173`) |
| P4.9 | OpenAPI | `/docs` reflects request/response schemas for frontend team |
| P4.10 | Integration tests | Full path with mocked LLM; empty filter path |
| P4.11 | API smoke test | `curl` or `httpx` POST with sample body returns 200 + JSON |

### Deliverables

- [x] `src/app/services/orchestrator.py`
- [x] `src/app/api/routes.py`, `schemas.py`, `dependencies.py`
- [x] `src/app/main.py` — FastAPI app factory
- [x] `tests/test_orchestrator.py`, `tests/test_api.py`
- [x] `scripts/api_smoke.py` (P4.11)

### Acceptance criteria

- `POST /api/v1/recommendations` with valid body returns ranked results with explanations
- Health returns 200 when store loaded, 503 otherwise
- Empty filter returns 200 with empty `recommendations` and helpful `meta`
- Orchestrator is the **only** entry point called by API (no route → LLM directly)

### Sample request

```json
{
  "location": "Bangalore",
  "budget": "medium",
  "cuisine": "Italian",
  "min_rating": 4.0,
  "additional_preferences": "family-friendly, quick service",
  "top_k": 5
}
```

### Validation commands

```bash
pytest tests/test_orchestrator.py tests/test_api.py -v
python scripts/run_api.py   # separate terminal
python scripts/api_smoke.py
```

**Estimated effort**: 1–2 days

---

## P5 — React Frontend

**Goal**: Build a **proper SPA** that talks only to the FastAPI backend (no in-process Python UI). Users submit preferences and view recommendation cards in the browser.

**Satisfies**: SC-2, SC-5 (UI)

### Tasks

| ID | Task | Details |
|----|------|---------|
| P5.1 | Scaffold frontend | `frontend/` with Vite + React + TypeScript |
| P5.2 | API client | `frontend/src/api/client.ts` — base URL from `VITE_API_BASE_URL` (default `http://localhost:8000`) |
| P5.3 | Types | TS interfaces mirroring `UserPreferences` and `RecommendationResponse` |
| P5.4 | Preference form | location, budget, cuisine, min_rating, additional_preferences, top_k |
| P5.5 | Metadata dropdowns | Load locations/cuisines from `GET /api/v1/metadata/*` on mount |
| P5.6 | Submit flow | `POST /api/v1/recommendations`; disable form while loading |
| P5.7 | Loading state | Spinner/skeleton during LLM call (2–15s) |
| P5.8 | Results cards | Name, cuisine, rating, estimated cost, explanation, rank |
| P5.9 | Summary block | Show LLM `summary` when present |
| P5.10 | Empty state | Message when no matches; suggest relaxing filters |
| P5.11 | Error handling | Network errors, 422 validation, 503 unhealthy backend, fallback banner when `meta.llm_fallback` |
| P5.12 | Layout & styling | Responsive layout; clean typography (CSS modules or Tailwind) |
| P5.13 | Footer | Dataset attribution + link to Hugging Face source |

### Deliverables

- [x] `frontend/package.json`, `frontend/vite.config.ts`, `frontend/tsconfig.json`
- [x] `frontend/src/App.tsx` (components: `PreferenceForm`, `RecommendationList`, etc.)
- [x] `frontend/src/api/client.ts`, `frontend/src/types/api.ts`
- [x] `frontend/.env.example` with `VITE_API_BASE_URL=http://localhost:8000`
- [x] `scripts/run_frontend.py`

### Acceptance criteria

- [x] Frontend runs with `npm run dev` (port 5173 default)
- [x] Backend runs separately with `python scripts/run_api.py` (port 8000)
- [x] Form submits to API; results render without page reload
- [x] All preference fields map 1:1 to API request body
- [x] Cards show name, cuisine, rating, cost, explanation

### Suggested structure

```text
frontend/
├── package.json
├── vite.config.ts
├── tsconfig.json
├── .env.example
├── index.html
└── src/
    ├── main.tsx
    ├── App.tsx
    ├── api/
    │   └── client.ts
    ├── types/
    │   └── api.ts
    └── components/
        ├── PreferenceForm.tsx
        ├── RecommendationCard.tsx
        ├── RecommendationList.tsx
        ├── LoadingSpinner.tsx
        └── EmptyState.tsx
```

### Validation commands

```bash
cd frontend && npm install && npm run dev
# separate terminal: python scripts/run_api.py
```

**Estimated effort**: 3–4 days

---

## P6 — Integration, Testing & Hardening

**Goal**: Wire backend + frontend for demo/production readiness; document how to run both; verify success criteria end-to-end.

**Satisfies**: SC-1–SC-5 (full stack)

### Tasks

| ID | Task | Details |
|----|------|---------|
| P6.1 | Dev workflow | Document two-terminal run: API + `npm run dev` |
| P6.2 | Backend E2E test | `tests/test_e2e.py` — orchestrator golden path (mocked LLM) |
| P6.3 | Frontend smoke test | Optional: Playwright/Cypress **or** manual checklist in README |
| P6.4 | API contract test | Ensure frontend types match OpenAPI / Pydantic schemas |
| P6.5 | Logging review | Backend logs `request_id`, filter count, LLM latency; frontend logs errors to console |
| P6.6 | README | Full setup: ingest, `.env`, Groq key, run API, run frontend |
| P6.7 | Deprecate interim UI | Mark Streamlit as `dev-only` in README (do not delete unless desired) |
| P6.8 | Optional polish | Rate limit stub, `additional_preferences` max length in form |

### Deliverables

- [x] Updated [README.md](../README.md) with frontend + backend instructions
- [x] `tests/test_e2e.py` — orchestrator + API paths (mocked LLM)
- [x] `tests/test_api_contract.py` — OpenAPI ↔ frontend types
- [x] `docs/E2E_CHECKLIST.md` — manual full-stack checklist (P6.3)
- [x] `scripts/verify_stack.py` — API readiness script
- [x] `docker-compose.yml` + `Dockerfile` + `frontend/Dockerfile` (optional)

### Acceptance criteria (final milestone)

- [x] **SC-1**: Dataset ingested from Hugging Face
- [x] **SC-2**: User enters all preferences in **React** form
- [x] **SC-3**: Filtering before LLM (visible in API `meta` or backend logs)
- [x] **SC-4**: Each result has AI explanation; summary shown when present
- [x] **SC-5**: Cards display name, cuisine, rating, cost, explanation
- [x] New developer can run full demo in &lt;5 minutes using README

### Validation commands

```bash
python scripts/verify_stack.py
pytest tests/test_e2e.py tests/test_api_contract.py -v
# Manual: docs/E2E_CHECKLIST.md with API + npm run dev
```

**Estimated effort**: 1–2 days

---

## Interim / dev-only tools (not milestone UI)

These exist for quick local testing without running the React app. **Do not** treat them as the production presentation layer.

| Tool | Path | Use |
|------|------|-----|
| Streamlit (legacy dev UI) | `src/app/ui/streamlit_app.py` | In-process demo; bypasses REST |
| Filter demo script | `scripts/filter_demo.py` | P2 CLI verification |
| Ingest script | `scripts/ingest.py` | P1 data pipeline |
| API runner | `scripts/run_api.py` | Start backend only |

---

## Phase Dependencies Diagram

```mermaid
flowchart LR
    P0[P0 Foundation] --> P1[P1 Data]
    P1 --> P2[P2 Filter]
    P2 --> P3[P3 LLM]
    P3 --> P4[P4 Backend API]
    P4 --> P5[P5 React Frontend]
    P5 --> P6[P6 Integration]
```

**Do not start** P5 until P4 API returns valid JSON (mocked or live Groq). **Do not start** P6 until the React app can load metadata and submit recommendations against a running API.

---

## Testing Matrix by Phase

| Phase | Unit | Integration | E2E |
|-------|------|-------------|-----|
| P0 | Smoke | — | — |
| P1 | Normalizer, repository | Ingest pipeline | — |
| P2 | FilterService | — | — |
| P3 | Parser, prompt snapshots | Mock LLM + merger | — |
| P4 | Orchestrator | API + mock LLM | — |
| P5 | Component tests (optional) | Manual / Playwright | — |
| P6 | E2E backend | API + mock LLM | Full-stack manual |

---

## Risk Register & Mitigations

| Risk | Impact | Mitigation | Phase |
|------|--------|------------|-------|
| Unknown HF column names | Blocks normalization | Schema discovery script first | P1 |
| LLM API cost / quota | Blocks testing | Groq free tier / mocks in tests; optional Ollama local | P0, P3 |
| Slow first dataset download | Delays P1 | Cache with `datasets` cache_dir; document size (~574 MB) | P1 |
| LLM returns invalid JSON | Broken UX | Parser + rating fallback | P3 |
| Zero filter matches | Empty UI | Clear empty state; optional relax filters (future) | P2, P5 |
| Prompt injection via `additional_preferences` | Misbehavior | Max length, delimiter in prompt, system rules | P3, P5 |

---

## Configuration Checklist (All Phases)

Ensure these exist in `.env` before running integrated phases:

| Variable | Required from | Example |
|----------|---------------|---------|
| `DATA_PATH` | P1 | `data/processed/restaurants.parquet` |
| `MAX_CANDIDATES` | P2 | `30` |
| `BUDGET_LOW_MAX` | P1 | `500` |
| `BUDGET_MEDIUM_MAX` | P1 | `1500` |
| `LLM_PROVIDER` | P3, P4 | `groq` |
| `LLM_API_KEY` | P3, P4 | Groq API key (`gsk_...`) |
| `LLM_MODEL` | P3, P4 | `llama-3.3-70b-versatile` (or other Groq model) |
| `LLM_BASE_URL` | P3, P4 | `https://api.groq.com/openai/v1` |

---

## Definition of Done (Project)

The project is **complete** when:

1. All five [context.md success criteria](./context.md#success-criteria-derived) are met
2. Architecture constraints are honored: filter-before-LLM, bounded candidates, no fabricated restaurants
3. `pytest` passes for unit and integration suites
4. README enables ingest → run → recommend without author assistance
5. At least one successful demo query documented (inputs + expected behavior)

---

## Optional Backlog (Post-MVP)

Not required for initial milestone; track separately:

| Item | Source |
|------|--------|
| Fuzzy location matching / city suggestions | architecture § Filter edge cases |
| Relaxed filters when zero matches | architecture § Filter edge cases |
| Response cache by preference hash | architecture § Cost control |
| SQLite store instead of in-memory | architecture § Technology Option B |
| Async job queue for LLM | architecture § Future extensions |
| Docker Compose full stack | P6 optional |
| User accounts & history | context § Out of scope |

---

## Quick Reference: What to Build When

| If you are on… | Build next | Verify with |
|----------------|------------|-------------|
| Day 1 | P0 + start P1 ingest | `pytest`, ingest script |
| Day 2–3 | Finish P1, start P2 | filter unit tests |
| Day 4–5 | P3 LLM + parser | mock LLM integration test |
| Day 6–7 | P4 backend API + CORS | `curl POST /recommendations`, `/docs` |
| Day 8–11 | P5 React frontend | `npm run dev` + API on :8000 |
| Day 12–13 | P6 integration + README | full-stack demo |

---

## References

- [context.md](./context.md) — Requirements and workflow
- [architecture.md](./architecture.md) — Components, API, data models, testing strategy
- [problemStatement.txt](./problemStatement.txt) — Original problem statement
- [Dataset on Hugging Face](https://huggingface.co/datasets/ManikaSaini/zomato-restaurant-recommendation)
