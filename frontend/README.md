# Frontend (P5 — React + Vite)

Production UI for the restaurant recommendation system. Talks to the FastAPI backend only over HTTP.

## Prerequisites

- Node.js 18+
- Backend running with ingested data

## Setup

```bash
cd frontend
npm install
copy .env.example .env    # Windows
# cp .env.example .env    # macOS/Linux
```

## Run (two terminals)

**Terminal 1 — API**

```bash
# from repo root
python scripts/run_api.py
```

**Terminal 2 — Frontend**

```bash
cd frontend
npm run dev
```

Open http://localhost:5173

## Environment

| Variable | Default | Purpose |
|----------|---------|---------|
| `VITE_API_BASE_URL` | `http://localhost:8000` | FastAPI base URL (no trailing slash) |

Ensure backend `CORS_ORIGINS` includes `http://localhost:5173`.

From repo root (API running):

```bash
python scripts/verify_stack.py
```

Full-stack manual checklist: [../docs/E2E_CHECKLIST.md](../docs/E2E_CHECKLIST.md)

## Scripts

| Command | Description |
|---------|-------------|
| `npm run dev` | Dev server (port 5173) |
| `npm run build` | Production build → `dist/` |
| `npm run preview` | Preview production build |
| `npm run lint` | Typecheck |

## Structure

```text
src/
  api/client.ts       # HTTP client
  types/api.ts        # Mirrors Pydantic schemas
  components/         # Form, cards, loading, errors
  App.tsx             # Main page
```
