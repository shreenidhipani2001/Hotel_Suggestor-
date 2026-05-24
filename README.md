# AI-Powered Restaurant Recommendation System

Zomato-inspired restaurant recommendations: **structured filtering** (Python) + **Groq LLM** ranking and explanations, delivered via **FastAPI** and a **React** SPA.

## Prerequisites

| Tool | Version |
|------|---------|
| Python | 3.10+ |
| Node.js | 18+ (for frontend) |
| Disk | ~600 MB for first dataset download |
| Groq API key | [console.groq.com](https://console.groq.com/) |

## Quick start (< 5 minutes)

### 1. Backend setup

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows
# source .venv/bin/activate     # macOS/Linux

pip install -r requirements.txt
copy .env.example .env          # Windows
# cp .env.example .env          # macOS/Linux
```

Edit `.env` and set `LLM_API_KEY` to your Groq key.

```bash
python scripts/ingest.py
```

### 2. Run full stack (two terminals)

**Terminal 1 — API (port 8000)**

```bash
python scripts/run_api.py
```

**Terminal 2 — React frontend (port 5173)**

```bash
cd frontend
npm install
copy .env.example .env
npm run dev
```

Or from repo root: `python scripts/run_frontend.py`

Open **http://localhost:5173**

### 3. Verify

```bash
python scripts/verify_stack.py   # API health + metadata
python scripts/api_smoke.py      # sample recommendation (live Groq)
pytest                           # all unit/integration tests
```

Manual full-stack checklist: [docs/E2E_CHECKLIST.md](docs/E2E_CHECKLIST.md)

---

## Dev workflow (P6)

```text
┌─────────────────────┐     HTTP      ┌─────────────────────┐
│  React (Vite :5173) │ ────────────► │  FastAPI (:8000)    │
│  frontend/          │               │  src/app/           │
└─────────────────────┘               └──────────┬──────────┘
                                               │
                                    filter → Groq LLM
                                               │
                                    data/processed/*.parquet
```

| Step | Command |
|------|---------|
| Ingest data | `python scripts/ingest.py` |
| Start API | `python scripts/run_api.py` |
| Start UI | `cd frontend && npm run dev` |
| Verify API | `python scripts/verify_stack.py` |
| API smoke | `python scripts/api_smoke.py` |
| Tests | `pytest` |

**API endpoints**

| Method | Path | Purpose |
|--------|------|---------|
| GET | `/api/v1/health` | Store loaded? |
| GET | `/api/v1/metadata/locations` | Location dropdown |
| GET | `/api/v1/metadata/cuisines` | Cuisine dropdown |
| POST | `/api/v1/recommendations` | Search + rank |
| GET | `/docs` | OpenAPI UI |

Example POST body:

```json
{
  "location": "Bangalore",
  "budget": "medium",
  "cuisine": "Italian",
  "min_rating": 4.0,
  "additional_preferences": "family-friendly",
  "top_k": 5
}
```

---

## Success criteria

| # | Criterion | How to verify |
|---|-----------|----------------|
| SC-1 | Dataset ingested from Hugging Face | `python scripts/ingest.py` → parquet; health `count` > 0 |
| SC-2 | User enters all preferences | React form at http://localhost:5173 |
| SC-3 | Filter before LLM | UI: **How this search worked**; API `meta.total_matches_before_cap`; logs: `Filter complete` |
| SC-4 | AI explanations | Each card shows explanation; summary when present |
| SC-5 | Card fields | Name, cuisine, rating, cost, explanation, rank |

---

## Dev-only tools (not production UI)

| Tool | Command | Notes |
|------|---------|-------|
| Streamlit | `python scripts/run_streamlit.py` | In-process demo; bypasses REST |
| Filter CLI | `python scripts/filter_demo.py` | P2 filter verification |

---

## Docker (optional)

Requires ingested data and `.env` with `LLM_API_KEY`:

```bash
python scripts/ingest.py
docker compose up --build
```

| Service | URL |
|---------|-----|
| API | http://localhost:8000 |
| Frontend (static) | http://localhost:8080 |

The browser still calls the API at `http://localhost:8000` (set via `VITE_API_BASE_URL` at build time).

---

## Tests

```bash
pytest
pytest tests/test_e2e.py tests/test_api_contract.py -v
```

| Suite | Covers |
|-------|--------|
| `test_e2e.py` | Orchestrator + API golden path (mocked LLM) |
| `test_api_contract.py` | OpenAPI ↔ frontend type alignment |
| `test_api.py` | HTTP status codes, metadata |

---

## Project structure

```text
src/app/              # Backend (FastAPI, services, ingestion)
frontend/             # React + Vite SPA (production UI)
scripts/              # ingest, run_api, run_frontend, verify_stack, api_smoke
data/processed/       # restaurants.parquet (after ingest)
docs/                 # architecture, implementation plan, E2E checklist
docker-compose.yml    # optional full stack
```

---

## Configuration

| Variable | Purpose |
|----------|---------|
| `LLM_PROVIDER` | `groq` (default) |
| `LLM_API_KEY` | Groq API key |
| `LLM_MODEL` | e.g. `llama-3.3-70b-versatile` |
| `LLM_BASE_URL` | `https://api.groq.com/openai/v1` |
| `MAX_CANDIDATES` | Max rows sent to LLM after filter (default 30) |
| `CORS_ORIGINS` | React dev origins (default `localhost:5173`) |
| `RATE_LIMIT_PER_MINUTE` | Optional POST limit per IP; `0` = off |
| `VITE_API_BASE_URL` | Frontend → API URL (in `frontend/.env`) |

---

## Logging (P6)

**Backend** — each recommendation request logs:

- `request_id` (also in response `meta` and `X-Request-ID` header)
- Filter match count and duration
- LLM duration and fallback flag

**Frontend** — errors logged to browser console with prefix `[restaurant-reco]`.

---

## Docs

- [docs/context.md](docs/context.md)
- [docs/architecture.md](docs/architecture.md)
- [docs/implementation-plan.md](docs/implementation-plan.md)
- [docs/edge-cases.md](docs/edge-cases.md)
- [docs/E2E_CHECKLIST.md](docs/E2E_CHECKLIST.md)
- [frontend/README.md](frontend/README.md)

## Dataset

[ManikaSaini/zomato-restaurant-recommendation](https://huggingface.co/datasets/ManikaSaini/zomato-restaurant-recommendation) (~51k rows, predominantly Bangalore)

Column mapping: [config/dataset_mapping.yaml](config/dataset_mapping.yaml)
