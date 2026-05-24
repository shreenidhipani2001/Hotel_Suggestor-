# Full-stack E2E checklist (P6.3)

Manual verification after backend + frontend are running. Use this when you do not run Playwright.

## Prerequisites

- [ ] `python scripts/ingest.py` completed (`data/processed/restaurants.parquet` exists)
- [ ] `.env` has valid `LLM_API_KEY` (Groq)
- [ ] Terminal 1: `python scripts/run_api.py` — health returns 200 at http://localhost:8000/api/v1/health
- [ ] Terminal 2: `cd frontend && npm run dev` — http://localhost:5173 loads

Optional automated checks:

```bash
python scripts/verify_stack.py
python scripts/api_smoke.py
pytest tests/test_e2e.py tests/test_api_contract.py -v
```

## SC-1 — Dataset ingested

- [ ] API health shows `loaded: true` and `count` > 0
- [ ] Metadata locations returns a non-empty list

## SC-2 — User enters all preferences (React)

- [ ] Location field accepts/selects a value (e.g. Bangalore)
- [ ] Budget: Low / Medium / High
- [ ] Cuisine selected
- [ ] Minimum rating set (0–5)
- [ ] Optional additional preferences (max 500 chars)
- [ ] Number of results (top_k) set
- [ ] Submit disables form / shows loading state

## SC-3 — Filtering before LLM

- [ ] After results load, expand **How this search worked**
- [ ] `total_matches_before_cap` or `Matches before cap` is shown
- [ ] `candidates_considered` > 0 when results exist
- [ ] Backend logs include `[request_id] Filter complete` (terminal running API)

## SC-4 — AI explanations

- [ ] Each card has an explanation paragraph
- [ ] Summary block appears when LLM returns one
- [ ] If Groq fails, fallback banner appears and cards still show template explanations

## SC-5 — Card fields

For each recommendation card:

- [ ] Restaurant name
- [ ] Cuisine(s)
- [ ] Rating
- [ ] Estimated cost (or budget band fallback)
- [ ] Rank (#1, #2, …)
- [ ] Explanation text

## Error paths

- [ ] Stop API → frontend shows connection / backend notice
- [ ] Invalid rating (e.g. 6) → 422 validation message
- [ ] Obscure filters (no matches) → empty state with tips

## Response headers

- [ ] Browser devtools → Network → POST `/recommendations` includes `X-Request-ID` response header

---

**Pass criteria:** All SC sections checked for one successful search and one empty-filter search.
