# Google Stitch UI Design Prompt

Copy everything below the line into Google Stitch.

---

## Project

Design a **production-quality web UI** for an **AI-powered restaurant recommendation app** inspired by **Zomato**. Users enter dining preferences; the app filters ~9,400 real restaurants (Hugging Face Zomato dataset, mostly Bangalore), then an LLM (Groq) ranks matches and writes a short explanation for each pick.

**Product promise:** “Smart filters first, AI explains why each restaurant fits you.”

**Audience:** Urban diners in India (18–40) who already use food-discovery apps; expect familiar patterns (search filters, cards, ratings, ₹ pricing) with a modern, trustworthy feel—not a generic admin dashboard.

**Platform:** Responsive **web app** (desktop-first, mobile-friendly). React 18 + Vite implementation will follow your designs; keep components realistic for handoff.

---

## Brand & visual direction

- **Mood:** Warm, appetizing, confident—food discovery meets thoughtful AI assistant (not sci-fi, not corporate SaaS).
- **References (tone only, do not copy):** Zomato’s clarity and food photography energy; Swiggy’s friendly orange accents; Airbnb’s scannable cards and whitespace.
- **Avoid:** Dark hacker aesthetic, purple “AI slop” gradients, cluttered data tables, emoji-heavy childish UI.
- **Suggested palette (flexible):** Warm off-white/cream background; deep charcoal text; primary accent **terracotta / saffron / tomato red** for CTAs; subtle green for ratings; muted borders.
- **Typography:** Distinctive pairing—e.g. elegant serif for headlines + clean sans for UI/body (current build uses Instrument Serif + DM Sans; you may improve this).
- **Imagery:** Optional placeholder food/restaurant imagery on cards; support **no photo** fallback (dataset has no images).

---

## Technical constraints (must respect)

- **Single-page flow** on one main screen (scrollable): hero → preference form → results (no multi-page auth).
- Form fields are **fixed** (API contract); do not remove or rename:
  - **Location** — autocomplete/combobox (city or area, e.g. Bangalore, Koramangala)
  - **Budget** — Low | Medium | High (segmented control or select)
  - **Cuisine** — autocomplete/combobox
  - **Minimum rating** — 0–5 slider or stepper
  - **Additional preferences** — optional textarea, max 500 chars, helper text (“family-friendly, outdoor seating…”)
  - **Number of results** — 1–20 (top_k)
  - **Primary CTA:** “Get recommendations”
- Results come from API after **2–15 second** wait (LLM)—design a **prominent loading state** (skeleton cards or animated search, not a tiny spinner only).
- **No login**, no maps, no ordering, no saved favorites (out of scope).

---

## Screens & sections to design

### 1. Landing / search (default state)

- **Hero:** App name + one-line value prop (“Personalized restaurant picks, explained by AI”).
- **Trust line:** Small text—~9k restaurants, filters before AI, powered by Groq (subtle, not dominant).
- **Preference form** in a clear card/panel with logical grouping:
  - Row 1: Location + Cuisine
  - Row 2: Budget + Min rating + # of results
  - Row 3: Additional preferences (optional)
  - Sticky or visually strong **submit button**
- **Footer:** Dataset attribution link (Hugging Face Zomato dataset); disclaimer “Not live Zomato data.”

### 2. Loading state

- Form disabled or dimmed; CTA shows “Finding recommendations…”
- Skeleton **3–5 restaurant cards** OR illustrated “searching + AI ranking” panel.
- Subcopy: “Usually takes 2–15 seconds.”

### 3. Results — success

- Optional **AI summary** block at top (2–3 sentences, quote-style or highlighted panel).
- **Ranked restaurant cards** (vertical list or responsive grid), each showing:
  - **Rank badge** (#1, #2, …)
  - **Restaurant name** (primary)
  - **Cuisine tags** + **area/city** (secondary line)
  - **Rating** (e.g. 4.5 ★)
  - **Estimated cost** (e.g. “₹900 for two” or “Medium budget band”)
  - **AI explanation** — visually distinct (tinted box, left border, or “Why we picked this” label)—this is the hero content of each card
- **Expandable “How this search worked”** section (transparency): shows filter stats (matches before cap, candidates sent to AI, filters applied)—for curious users, collapsed by default.

### 4. Results — empty

- Friendly empty illustration/icon.
- Message: no restaurants matched filters.
- **Actionable tips:** broaden location, lower rating, change cuisine/budget.

### 5. Error & edge states

- **Backend offline / store not loaded:** Banner at top with clear fix (“Start API” / “Run ingest”)—amber/warning style.
- **Validation error (422):** Inline or banner, plain language.
- **LLM unavailable (502):** Error banner; optional retry.
- **AI fallback mode:** When LLM fails, results still show with template explanations—use a **notice banner** (“Showing rating-based picks while AI is unavailable”)—yellow/info style, not alarming red.

---

## Component inventory (for design system)

| Component | Notes |
|-----------|--------|
| `PreferenceForm` | All fields above; accessible labels |
| `Combobox` | Location & cuisine with typeahead dropdown |
| `BudgetSelector` | 3 options, clear selected state |
| `RatingInput` | Min 0, max 5, step 0.1 |
| `PrimaryButton` | Default + loading + disabled |
| `RecommendationCard` | Rank, name, meta, stats row, explanation |
| `SummaryPanel` | Optional LLM summary |
| `LoadingSkeleton` | Card-shaped placeholders |
| `EmptyState` | Illustration + tips list |
| `ErrorBanner` | Dismissible |
| `FallbackBanner` | Info/warning for non-AI ranking |
| `MetaPanel` | Collapsible debug/transparency |
| `Footer` | Attribution |

---

## User flow (for Stitch prototypes)

```
Open app → See hero + form
  → User fills location, budget, cuisine, rating, optional extras, top_k
  → Tap "Get recommendations"
  → Loading (2–15s)
  → [Success] Summary (optional) + ranked cards + expand "How this search worked"
  → [Empty] Empty state + tips
  → [Error] Banner + form still usable
```

---

## UX principles (from product architecture)

1. **Explainability first** — AI explanation must be the most readable element on each card.
2. **Scannable hierarchy** — Name → cuisine/location → rating/cost → explanation.
3. **Transparency** — Optional panel shows filtering happened *before* AI (builds trust).
4. **Progressive disclosure** — Don’t overwhelm; hide technical meta by default.
5. **Accessibility** — WCAG-minded contrast, focus states, touch targets ≥44px on mobile.

---

## Responsive behavior

- **Desktop (≥1024px):** Centered max-width ~920–1100px; form 2-column grid; cards full width or 2-column grid for wide screens.
- **Tablet:** Single column form; full-width cards.
- **Mobile (≤640px):** Stack all fields; sticky bottom CTA optional; cards single column; stats row may stack.

---

## Current implementation (what you’re improving)

The live app is **functional but visually basic**: cream background, simple bordered cards, minimal spacing, no photography, generic form controls. **Your job is a full visual redesign** that keeps the same information architecture and API fields—elevate polish, hierarchy, micro-interactions, and brand personality.

**Do not design:** Admin panels, settings pages, user profiles, payment, maps, or chat interfaces.

---

## Deliverables requested from Stitch

1. **High-fidelity mockups** — Landing+form, Loading, Results (3+ cards), Empty, Error banner, Fallback banner.
2. **Design tokens** — Colors, type scale, spacing, radii, shadows.
3. **Component specs** — States: default, hover, focus, disabled, loading.
4. **Mobile + desktop** variants for at least the results view.
5. Optional: **light mode only** (no dark mode required for MVP).

---

## Sample content for realistic mocks

**Form values:** Location `Bangalore`, Budget `Medium`, Cuisine `Italian`, Min rating `4.0`, Additional `family-friendly, outdoor seating`, Results `5`.

**Card 1:** #1 — *Truffles* — Italian · Continental · Koramangala — ★ 4.6 — ₹900 for two — *“Perfect for families: spacious seating, strong Italian menu, and ratings above your threshold in Koramangala.”*

**Card 2:** #2 — *Mezzanine* — Italian · Indiranagar — ★ 4.4 — ₹850 for two — *“Cozy mid-range Italian with consistently high reviews; matches your medium budget and cuisine preference.”*

**Summary:** *“Here are five well-rated Italian restaurants in Bangalore that fit a medium budget, with a focus on family-friendly vibes.”*

---

## One-line brief (if Stitch has a short prompt field)

*Design a warm, Zomato-inspired React web UI for an AI restaurant recommender: preference form → loading → ranked cards with ratings, ₹ cost, and prominent AI explanations; include empty, error, and fallback states; desktop and mobile.*
