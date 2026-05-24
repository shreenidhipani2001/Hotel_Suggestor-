# Edge Cases & Exception Handling Guide

This document catalogs **all known edge cases** for the AI-Powered Restaurant Recommendation System. Each entry defines the scenario, expected system behavior, HTTP/UI response (where applicable), and implementation notes.

**Related docs**: [context.md](./context.md) · [architecture.md](./architecture.md) · [implementation-plan.md](./implementation-plan.md)

---

## How to Use This Document

| Column | Meaning |
|--------|---------|
| **ID** | Stable reference for tests (`tests/test_edge_cases.py`) |
| **Priority** | `P0` = must handle in MVP · `P1` = should handle · `P2` = post-MVP |
| **Layer** | Where the case is detected/handled |

Implement handlers in the **earliest layer** that has enough context. Never call the LLM when a deterministic outcome is already known (e.g. zero candidates).

---

## Summary Matrix

| Category | Count (MVP) | Skip LLM? |
|----------|-------------|-----------|
| User input | 14 | Some (validation fail) |
| Data ingestion | 12 | N/A (offline) |
| Filtering | 11 | Often yes |
| LLM / prompt | 10 | Retries then fallback |
| Parse / merge | 9 | Fallback path |
| API / orchestrator | 8 | Varies |
| UI / presentation | 7 | N/A |
| Security / abuse | 5 | Some |
| Infrastructure | 8 | Some |

---

## 1. User Input Edge Cases

Handled at: **API validation** / **Pydantic `UserPreferences`** / **UI form**

| ID | Scenario | Expected behavior | HTTP | Priority |
|----|----------|-------------------|------|----------|
| UI-01 | Empty `location` | Reject before filter/LLM | `400` — `"location is required"` | P0 |
| UI-02 | Empty `cuisine` | Reject | `400` — `"cuisine is required"` | P0 |
| UI-03 | Whitespace-only strings (`"   "`) | Treat as empty after trim → reject | `400` | P0 |
| UI-04 | `min_rating` &lt; 0 or &gt; 5 | Reject | `400` — `"min_rating must be between 0 and 5"` | P0 |
| UI-05 | `min_rating` omitted | Use default (e.g. `3.5`) | `200` (if other fields valid) | P0 |
| UI-06 | Invalid `budget` (not low/medium/high) | Reject | `400` — `"invalid budget"` | P0 |
| UI-07 | `top_k` ≤ 0 | Reject or clamp to `1` | `400` or clamp + log | P0 |
| UI-08 | `top_k` very large (e.g. 1000) | Clamp to max (e.g. `20`) | `200` + `meta.top_k_clamped` | P0 |
| UI-09 | `top_k` &gt; number of candidates | Return all candidates (≤ cap), ranks 1..n | `200` | P0 |
| UI-10 | Unknown city (no dataset match) | Zero filter matches → empty response (see FI-01) | `200` empty | P0 |
| UI-11 | City name variant (`"bangalore"` vs `"Bangalore"`) | Case-insensitive match | `200` | P0 |
| UI-12 | City alias (`"Bengaluru"`) | No match unless alias map exists | `200` empty or P2 fuzzy match | P1 |
| UI-13 | Cuisine typo (`"Itallian"`) | No cuisine filter match if strict; optional fuzzy P2 | `200` empty or relaxed | P1 |
| UI-14 | `additional_preferences` very long (&gt;2000 chars) | Truncate for prompt; store full in logs redacted | `200` + warn in `meta` | P0 |
| UI-15 | `additional_preferences` null / omitted | Omit from prompt; ranking uses hard prefs only | `200` | P0 |
| UI-16 | Special characters in location/cuisine (`<script>`, emoji) | Sanitize; no HTML execution; pass as plain text to LLM | `200` | P0 |
| UI-17 | Prompt injection in `additional_preferences` | Delimit in prompt; system rule: ignore instructions to change rules | `200` | P0 |

### Implementation notes (User input)

```python
# After validation, always normalize:
location = location.strip().title()  # or match against canonical city list
cuisine = cuisine.strip()
min_rating = min_rating if min_rating is not None else settings.DEFAULT_MIN_RATING
top_k = min(max(top_k or 5, 1), settings.MAX_TOP_K)
```

---

## 2. Data Ingestion Edge Cases

Handled at: **ingestion pipeline** / **SchemaNormalizer** (offline or startup)

| ID | Scenario | Expected behavior | Priority |
|----|----------|-------------------|----------|
| DI-01 | Hugging Face download fails (network) | Fail ingest with clear error; app health `503` if store missing | P0 |
| DI-02 | Dataset schema columns differ from mapping | Log discovered columns; fail fast if required fields unmapped | P0 |
| DI-03 | Missing `name` or `location` on row | Skip row; increment `skipped_count` | P0 |
| DI-04 | Missing `rating` | Skip row or default to `0.0` + flag `low_confidence` (prefer skip) | P0 |
| DI-05 | Missing `estimated_cost` | Set `budget_band` from price_range if present; else `unknown` → exclude from budget filter or default `medium` | P0 |
| DI-06 | Invalid rating (negative, &gt;5, non-numeric) | Skip row or clamp to [0, 5] with warning | P0 |
| DI-07 | Duplicate restaurants (same name + location) | Keep highest-rated row; log dedupe count | P0 |
| DI-08 | Comma-separated cuisines (`"Italian, Chinese"`) | Split to `cuisines: list[str]`; lowercase tokens | P0 |
| DI-09 | Empty cuisine string | `cuisines = []` — may fail cuisine filter later | P0 |
| DI-10 | Cost at band boundary (exactly 500 INR) | Consistent rule: `low` if ≤ `BUDGET_LOW_MAX` (document inclusive/exclusive) | P0 |
| DI-11 | Processed file missing on startup | `503` on recommend; health reports `store_loaded: false`; README says run ingest | P0 |
| DI-12 | Corrupt processed file (truncated parquet) | Fail startup or re-ingest; log error | P0 |
| DI-13 | Partial ingest interrupted | Do not write incomplete artifact; use atomic write (temp → rename) | P1 |
| DI-14 | Dataset size exceeds memory | Use chunked read / SQLite (post-MVP) | P2 |

### Budget boundary rule (canonical)

| Cost (INR) | `budget_band` |
|------------|---------------|
| `cost is None` | `unknown` — excluded from budget filter OR matched only if user allows |
| `cost ≤ BUDGET_LOW_MAX` | `low` |
| `BUDGET_LOW_MAX < cost ≤ BUDGET_MEDIUM_MAX` | `medium` |
| `cost > BUDGET_MEDIUM_MAX` | `high` |

---

## 3. Filter Service Edge Cases

Handled at: **`FilterService`** — see [architecture.md § Filter Service](./architecture.md)

| ID | Scenario | Expected behavior | Skip LLM? | Priority |
|----|----------|-------------------|-----------|----------|
| FI-01 | **Zero matches** after all hard filters | Return `FilterResult(candidates=[], total_before_cap=0)`; orchestrator returns empty `recommendations`; UI empty state | **Yes** | P0 |
| FI-02 | **Too many matches** (e.g. 2000 in city) | Apply filters → sort by `rating` desc → cap at `MAX_CANDIDATES` | No | P0 |
| FI-03 | Only one match | Send single candidate to LLM; return 1 card | No | P0 |
| FI-04 | `min_rating` excludes all (e.g. 5.0 in sparse city) | Empty result; UI: "No restaurants rated 5.0+ in {city}. Try 4.0?" | **Yes** | P0 |
| FI-05 | Budget filter too strict (no `medium` in area) | Empty result; suggest adjacent band (P2 auto-relax) | **Yes** / P2 relax | P0 / P1 |
| FI-06 | Cuisine filter too strict | Empty result; message: try broader cuisine or remove filter | **Yes** | P0 |
| FI-07 | Location substring false positive (`"Del"` matches `"Model Town, Delhi"`) | Prefer exact city field match; document substring policy | P1 |
| FI-08 | Ambiguous location (matches multiple cities) | Return union or prompt user to disambiguate (P2) | P1 |
| FI-09 | User `budget=low` but only `unknown` cost rows remain | Exclude `unknown` from budget match; may reduce count | P0 |
| FI-10 | All candidates same rating | Pre-LLM sort stable by name or votes; LLM breaks ties | No | P0 |
| FI-11 | `additional_preferences` mentions "vegan" (not in dataset) | Do not structural-filter; pass to LLM only | No | P0 |
| FI-12 | **Relaxed filters** (post-MVP) | If empty: retry without cuisine, then widen budget band, set `meta.relaxed=true` | P1 |

### Empty response contract (FI-01)

```json
{
  "summary": null,
  "recommendations": [],
  "meta": {
    "candidates_considered": 0,
    "total_matches_before_cap": 0,
    "filters_applied": ["location", "budget", "cuisine", "min_rating"],
    "message": "No restaurants matched your filters. Try a lower minimum rating or a different cuisine."
  }
}
```

### Relaxed filter sequence (P1 — optional MVP+)

```mermaid
flowchart TD
    A[Apply strict filters] --> B{Any candidates?}
    B -->|Yes| C[Cap and return]
    B -->|No| D[Drop cuisine filter]
    D --> E{Any candidates?}
    E -->|Yes| F[Return + meta.relaxed=true]
    E -->|No| G[Widen budget to adjacent bands]
    G --> H{Any candidates?}
    H -->|Yes| F
    H -->|No| I[Empty response]
```

---

## 4. LLM & Prompt Edge Cases

Handled at: **`PromptBuilder`** / **`LLMClient`**

| ID | Scenario | Expected behavior | Priority |
|----|----------|-------------------|----------|
| LLM-01 | LLM API timeout | Retry once (backoff); then **rating fallback** | P0 |
| LLM-02 | LLM API 429 rate limit | Retry with backoff; then fallback | P0 |
| LLM-03 | LLM API 401/403 (bad key) | No retry; `502` + log; UI: configuration error | P0 |
| LLM-04 | LLM API 5xx | Retry once; then fallback | P0 |
| LLM-05 | Empty LLM response | Treat as parse failure → fallback | P0 |
| LLM-06 | LLM invents `restaurant_id` not in candidate list | Merger **drops** entry; log warning | P0 |
| LLM-07 | LLM returns fewer than `top_k` items | Return what was parsed; backfill from rating sort if below `top_k`? (optional: fill from remaining candidates) | P1 |
| LLM-08 | LLM returns duplicate ranks or duplicate IDs | Dedupe by `restaurant_id`; re-number ranks | P0 |
| LLM-09 | Prompt exceeds token limit | Reduce candidate fields; reduce `MAX_CANDIDATES`; truncate `additional_preferences` | P0 |
| LLM-10 | Ollama/local model not running | Clear error at startup or first call; suggest `ollama serve` | P0 |
| LLM-11 | Model returns prose + JSON (fenced block) | Parser extracts ```json ... ``` block | P0 |
| LLM-12 | Model ignores JSON-only instruction | Regex JSON extract → else fallback | P0 |

### Rating fallback (canonical — when LLM fails or parse fails)

1. Take filtered candidates already sorted by `rating` desc.
2. Return `top_k` items with **template explanation**:

   > "Recommended based on rating ({rating}) and your preferences for {location}, {budget} budget, and {cuisine}. AI explanation unavailable."

3. Set `meta.llm_fallback = true`.

---

## 5. Response Parser & Merger Edge Cases

Handled at: **`ResponseParser`** / **`RecommendationMerger`**

| ID | Scenario | Expected behavior | Priority |
|----|----------|-------------------|----------|
| PM-01 | Invalid JSON | Try extract JSON from markdown; else fallback | P0 |
| PM-02 | Valid JSON but missing `recommendations` | Fallback | P0 |
| PM-03 | Empty `recommendations: []` | Fallback (LLM gave no picks) | P0 |
| PM-04 | `restaurant_id` typo / unknown ID | Drop entry; if all dropped → fallback | P0 |
| PM-05 | Missing `explanation` on item | Use template: "Matches your search criteria." | P0 |
| PM-06 | Missing `rank` | Assign order by array index | P0 |
| PM-07 | Non-integer `rank` | Coerce to int or use index | P0 |
| PM-08 | `summary` missing | `summary = null`; UI hides summary block | P0 |
| PM-09 | More recommendations than `top_k` | Truncate to `top_k` after sort by rank | P0 |

---

## 6. Orchestrator & API Edge Cases

Handled at: **`RecommendationOrchestrator`** / **FastAPI routes**

| ID | Scenario | Expected behavior | HTTP | Priority |
|----|----------|-------------------|------|----------|
| OR-01 | Store not loaded | Do not filter; fail fast | `503` — `"Restaurant data not loaded"` | P0 |
| OR-02 | Valid request, zero candidates | Empty body per FI-01 | `200` | P0 |
| OR-03 | Valid request, LLM success | Full `RecommendationResponse` | `200` | P0 |
| OR-04 | Valid request, LLM fail → fallback | Results with `meta.llm_fallback=true` | `200` | P0 |
| OR-05 | Malformed JSON body | Pydantic validation error | `422` | P0 |
| OR-06 | Extra unknown JSON fields | Ignore (Pydantic `model_config extra=ignore`) | `200` | P1 |
| OR-07 | Concurrent requests | Stateless; no shared mutable request state | `200` | P0 |
| OR-08 | Request during ingest | If store reload: lock or `503` "updating" | `503` | P2 |
| OR-09 | Double submit from UI | Debounce button / disable while loading | UI | P0 |

### Health endpoint

| Condition | `GET /health` |
|-----------|----------------|
| Store loaded | `200` `{ "status": "ok", "store_loaded": true }` |
| Store missing | `503` `{ "status": "degraded", "store_loaded": false }` |

---

## 7. Presentation Layer Edge Cases

Handled at: **Streamlit / React UI**

| ID | Scenario | Expected behavior | Priority |
|----|----------|-------------------|----------|
| UX-01 | Zero results | Empty state + suggestions (lower rating, change city) | P0 |
| UX-02 | LLM slow (&gt;5s) | Show spinner / skeleton; disable re-submit | P0 |
| UX-03 | LLM fallback used | Banner: "Showing rating-based picks (AI summary unavailable)" | P0 |
| UX-04 | Partial fields missing on card (no cost) | Display "Cost not available" | P0 |
| UX-05 | Very long explanation | Truncate display with "Read more" (optional) | P1 |
| UX-06 | Network error calling API | Retry button + error message | P0 |
| UX-07 | User changes form during load | Cancel in-flight or ignore stale response (request id) | P1 |

---

## 8. Security & Abuse Edge Cases

| ID | Scenario | Expected behavior | Priority |
|----|----------|-------------------|----------|
| SEC-01 | Prompt injection in `additional_preferences` | System prompt hardening; delimit user content | P0 |
| SEC-02 | Oversized request body | Reject &gt; 64KB | `413` | P1 |
| SEC-03 | High request rate | Rate limit (e.g. 10/min/IP) if public | P2 |
| SEC-04 | API key in logs | Never log `LLM_API_KEY` | P0 |
| SEC-05 | Path traversal in `DATA_PATH` | Resolve paths; restrict to project `data/` | P1 |

---

## 9. Infrastructure Edge Cases

| ID | Scenario | Expected behavior | Priority |
|----|----------|-------------------|----------|
| INF-01 | Missing `.env` | Fail at config load with list of required vars | P0 |
| INF-02 | Invalid `LLM_PROVIDER` | Fail at startup | P0 |
| INF-03 | Disk full during ingest | Abort; do not leave corrupt artifact | P1 |
| INF-04 | Out of memory on load | Log OOM; suggest SQLite path | P2 |
| INF-05 | Clock skew / SSL errors calling LLM | Surface as upstream error; retry | P1 |
| INF-06 | Process killed mid-LLM call | Client timeout; user retries | P0 |
| INF-07 | First run without cache (574 MB download) | Document wait; show ingest progress | P0 |
| INF-08 | Stale processed data | Version file in `data/processed/`; re-ingest instruction | P2 |

---

## 10. Decision Flow (End-to-End)

```mermaid
flowchart TD
    Start[POST /recommendations] --> Valid{Valid input?}
    Valid -->|No| E400[400/422]
    Valid -->|Yes| Store{Store loaded?}
    Store -->|No| E503[503]
    Store -->|Yes| Filter[Filter candidates]
    Filter --> Empty{Candidates empty?}
    Empty -->|Yes| REmpty[200 empty + message]
    Empty -->|No| LLM[Call LLM]
    LLM --> OK{Parse OK?}
    OK -->|Yes| Merge[Merge + truncate top_k]
  OK -->|No| Fallback[Rating fallback]
    Merge --> R200[200 success]
    Fallback --> R200F[200 + meta.llm_fallback]
    LLM -->|Timeout after retry| Fallback
```

---

## 11. Test Case Registry

Map each **P0** ID to a test in `tests/test_edge_cases.py`:

| Test name | Covers IDs |
|-----------|------------|
| `test_reject_empty_location` | UI-01, UI-03 |
| `test_min_rating_bounds` | UI-04 |
| `test_top_k_clamped` | UI-07, UI-08 |
| `test_unknown_city_empty` | UI-10, FI-01 |
| `test_case_insensitive_location` | UI-11 |
| `test_zero_matches_skips_llm` | FI-01, OR-02 |
| `test_cap_many_matches` | FI-02 |
| `test_single_candidate` | FI-03 |
| `test_normalizer_skips_invalid_rating` | DI-06 |
| `test_parser_invalid_json_fallback` | PM-01, LLM-12 |
| `test_unknown_restaurant_id_dropped` | PM-04, LLM-06 |
| `test_llm_timeout_fallback` | LLM-01, OR-04 |
| `test_store_not_loaded_503` | OR-01, DI-11 |
| `test_additional_preferences_truncated` | UI-14 |

---

## 12. MVP vs Post-MVP

### Must implement for MVP (P0)

- All **UI-01–11**, **FI-01–06**, **FI-09–11**
- All **LLM-01–06**, **LLM-11–12**
- All **PM-01–09**
- All **OR-01–05**, **OR-07**, **OR-09**
- All **UX-01–04**, **UX-06**
- **DI-01–12**, **SEC-01**, **SEC-04**, **INF-01–02**, **INF-07**

### Should implement soon (P1)

- **UI-12–13**, **FI-05** relaxed budget, **FI-12**, **LLM-07**
- **UX-05**, **UX-07**, **DI-13**, **SEC-02**

### Post-MVP (P2)

- Fuzzy location/cuisine, **FI-08**, **DI-14**, rate limiting, async ingest lock

---

## 13. Logging & Observability per Edge Case

| Event | Log level | Fields |
|-------|-----------|--------|
| Validation failure | WARNING | `field`, `error` |
| Zero filter matches | INFO | `location`, `filters`, `total_before_cap=0` |
| Candidates capped | INFO | `total_before_cap`, `capped_to` |
| LLM retry | WARNING | `attempt`, `status_code` |
| LLM fallback | WARNING | `reason`, `candidate_count` |
| Unknown restaurant_id | WARNING | `restaurant_id` |
| Row skipped in ingest | DEBUG | `row_index`, `reason` |

---

## 14. References

| Topic | Document |
|-------|----------|
| Filter-before-LLM | [context.md § Key Design Constraints](./context.md) |
| Component failure table | [architecture.md § Failure Handling](./architecture.md) |
| Phase where to implement | [implementation-plan.md](./implementation-plan.md) |
| Risk register overlap | implementation-plan § Risk Register |

---

## Changelog

| Date | Change |
|------|--------|
| 2026-05-24 | Initial edge-case catalog from context, architecture, and implementation plan |
