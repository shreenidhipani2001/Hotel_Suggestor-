# Project Context: AI-Powered Restaurant Recommendation System

This document captures the full context from [problemStatement.txt](./problemStatement.txt) for use during design, implementation, and review.

---

## Overview

Build an **AI-powered restaurant recommendation service** inspired by **Zomato**. The system combines **structured restaurant data** with a **Large Language Model (LLM)** to produce personalized, human-like suggestions based on user preferences.

---

## Primary Objective

Design and implement an application that:

1. Accepts user preferences (location, budget, cuisine, ratings, and more)
2. Uses a real-world restaurant dataset
3. Uses an LLM to generate personalized, natural-language recommendations
4. Presents clear, useful results to the user

---

## Data Source

| Item | Detail |
|------|--------|
| Dataset | Zomato restaurant data on Hugging Face |
| URL | https://huggingface.co/datasets/ManikaSaini/zomato-restaurant-recommendation |
| Ingestion | Load and preprocess the dataset |
| Fields to extract | Restaurant name, location, cuisine, cost, rating, and other relevant attributes |

---

## System Workflow

### 1. Data Ingestion

- Load the Zomato dataset from Hugging Face
- Preprocess records for downstream filtering and LLM use
- Extract fields: name, location, cuisine, cost, rating, etc.

### 2. User Input

Collect preferences from the user:

| Preference | Examples / notes |
|------------|------------------|
| Location | Delhi, Bangalore, etc. |
| Budget | low, medium, high |
| Cuisine | Italian, Chinese, etc. |
| Minimum rating | Numeric threshold |
| Additional | family-friendly, quick service, etc. |

### 3. Integration Layer

- Filter and prepare restaurant data matching user input
- Pass structured candidate results into an LLM prompt
- Design prompts so the LLM can **reason** and **rank** options effectively

### 4. Recommendation Engine (LLM)

The LLM should:

- Rank restaurants against user preferences
- Explain why each recommendation fits
- Optionally summarize the overall set of choices

### 5. Output Display

Present top recommendations in a user-friendly format. Each item should include:

- Restaurant name
- Cuisine
- Rating
- Estimated cost
- AI-generated explanation (why it was recommended)

---

## High-Level Architecture (Conceptual)

```
[Hugging Face Dataset] → [Preprocess / Filter] → [Structured candidates]
                                                        ↓
[User preferences] ──────────────────────────→ [LLM prompt + ranking]
                                                        ↓
                                              [Formatted recommendations]
```

---

## Key Design Constraints

- **Hybrid approach**: Deterministic filtering on structured data first; LLM for ranking, explanation, and optional summary—not as the sole source of truth for hard filters (budget, location, min rating).
- **Explainability**: Every top recommendation should include a human-readable rationale from the LLM.
- **Usability**: Output must be scannable and actionable (name, cuisine, rating, cost, explanation).

---

## Success Criteria (Derived)

- [ ] Dataset loads and preprocesses from the specified Hugging Face source
- [ ] User can specify location, budget, cuisine, minimum rating, and optional preferences
- [ ] System filters data before LLM invocation
- [ ] LLM ranks options and produces per-restaurant explanations
- [ ] UI or presentation layer shows top picks with all required fields

---

## Out of Scope (Not Specified in Problem Statement)

The problem statement does not mandate: specific tech stack, deployment target, authentication, persistence of user history, or API vs. CLI vs. web UI. These should be chosen during implementation unless further requirements are added.

---

## Reference

- Source document: `docs/problemStatement.txt`
- Dataset: [ManikaSaini/zomato-restaurant-recommendation](https://huggingface.co/datasets/ManikaSaini/zomato-restaurant-recommendation)
