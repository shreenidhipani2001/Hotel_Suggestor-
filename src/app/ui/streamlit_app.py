"""Streamlit UI for restaurant recommendations (Phase 5)."""

from __future__ import annotations

import logging
import sys
from pathlib import Path

import streamlit as st

# Ensure src is importable when run via `streamlit run`
ROOT = Path(__file__).resolve().parents[3]
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))

from app.config import settings
from app.data.repository import RestaurantRepository, init_repository
from app.models.domain import UserBudget, UserPreferences
from app.services.orchestrator import RecommendationOrchestrator

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)

BUDGET_OPTIONS = {
    "Low": UserBudget.LOW,
    "Medium": UserBudget.MEDIUM,
    "High": UserBudget.HIGH,
}


@st.cache_resource
def load_repository() -> RestaurantRepository:
    return init_repository()


def _location_options(repo: RestaurantRepository) -> list[str]:
    cities = repo.distinct_cities()
    areas = repo.distinct_areas()
    combined = sorted(set(cities) | set(areas))
    return combined if combined else ["Bangalore"]


def _cuisine_options(repo: RestaurantRepository) -> list[str]:
    cuisines = repo.distinct_cuisines()
    return cuisines if cuisines else ["Italian", "Chinese", "North Indian"]


def _format_cost(estimated_cost: float | None, budget_band: str) -> str:
    if estimated_cost is not None:
        return f"₹{int(estimated_cost)} for two"
    return f"Cost not available ({budget_band} band)"


def _render_result_card(rank: int, name: str, cuisines: list[str], rating: float, cost: str, explanation: str, area: str | None) -> None:
    location_line = f" · {area}" if area else ""
    st.markdown(f"### #{rank} {name}")
    st.caption(f"{' · '.join(cuisines)}{location_line}")
    col1, col2, col3 = st.columns(3)
    col1.metric("Rating", f"{rating:.1f}")
    col2.metric("Estimated cost", cost)
    col3.metric("Rank", rank)
    st.info(explanation)


def main() -> None:
    st.set_page_config(
        page_title="Restaurant Recommendations",
        page_icon="🍽️",
        layout="wide",
    )

    st.warning(
        "**Dev-only UI** — not the production app. For the milestone experience, run "
        "`python scripts/run_api.py` and `npm run dev` in `frontend/` (see README)."
    )

    st.title("🍽️ AI Restaurant Recommendations")
    st.markdown(
        "Personalized Zomato-style suggestions powered by structured filters and **Groq** LLM ranking."
    )

    try:
        repo = load_repository()
    except Exception as exc:
        st.error(
            "Restaurant data is not loaded. Run `python scripts/ingest.py` first, "
            "then restart this app."
        )
        st.code(str(exc))
        st.stop()

    if not repo.loaded:
        st.warning("No restaurants in store. Run `python scripts/ingest.py`.")
        st.stop()

    locations = _location_options(repo)
    cuisines = _cuisine_options(repo)

    with st.form("preferences_form"):
        st.subheader("Your preferences")
        col_a, col_b = st.columns(2)

        with col_a:
            location = st.selectbox(
                "Location (city or area)",
                options=locations,
                index=locations.index("Bangalore") if "Bangalore" in locations else 0,
            )
            budget_label = st.selectbox("Budget", options=list(BUDGET_OPTIONS.keys()), index=1)
            cuisine = st.selectbox("Cuisine", options=cuisines, index=0)

        with col_b:
            min_rating = st.slider("Minimum rating", min_value=0.0, max_value=5.0, value=3.5, step=0.5)
            top_k = st.slider("Number of recommendations", min_value=1, max_value=settings.max_top_k, value=5)
            additional = st.text_area(
                "Additional preferences (optional)",
                placeholder="e.g. family-friendly, quick service",
                max_chars=settings.max_additional_preferences_chars,
            )

        submitted = st.form_submit_button("Get recommendations", type="primary", use_container_width=True)

    if not submitted:
        st.info("Fill in your preferences and click **Get recommendations**.")
        st.caption(
            f"Dataset: {repo.count():,} restaurants · "
            f"[Hugging Face source](https://huggingface.co/datasets/ManikaSaini/zomato-restaurant-recommendation)"
        )
        return

    try:
        preferences = UserPreferences(
            location=location,
            budget=BUDGET_OPTIONS[budget_label],
            cuisine=cuisine,
            min_rating=min_rating,
            additional_preferences=additional or None,
            top_k=top_k,
        )
    except Exception as exc:
        st.error(f"Invalid input: {exc}")
        return

    orchestrator = RecommendationOrchestrator(repository=repo)

    with st.spinner("Finding restaurants and generating AI recommendations (may take 5–15 seconds)..."):
        try:
            response = orchestrator.execute(preferences)
        except Exception as exc:
            logger.exception("Recommendation failed")
            st.error(f"Something went wrong: {exc}")
            return

    meta = response.meta or {}

    if meta.get("llm_fallback"):
        st.warning(
            "Showing rating-based picks — AI summary was unavailable. "
            "Check your Groq API key and model in `.env`."
        )

    if not response.recommendations:
        st.warning(meta.get("message") or "No restaurants matched your filters.")
        st.markdown(
            "**Suggestions:** try a lower minimum rating, a broader cuisine, or a different area."
        )
        if meta:
            with st.expander("Debug info"):
                st.json(meta)
        return

    if response.summary:
        st.success(response.summary)

    st.subheader(f"Top {len(response.recommendations)} recommendations")

    for rec in response.recommendations:
        r = rec.restaurant
        _render_result_card(
            rank=rec.rank,
            name=r.name,
            cuisines=r.cuisines,
            rating=r.rating,
            cost=_format_cost(r.estimated_cost, r.budget_band.value),
            explanation=rec.explanation,
            area=r.area,
        )
        st.divider()

    with st.expander("How this search worked"):
        st.write(
            f"- **Matches before cap:** {meta.get('total_matches_before_cap', '—')}\n"
            f"- **Sent to LLM:** {meta.get('candidates_considered', '—')}\n"
            f"- **Filter time:** {meta.get('filter_duration_ms', '—')} ms\n"
            f"- **LLM time:** {meta.get('llm_duration_ms', '—')} ms\n"
            f"- **Request ID:** `{meta.get('request_id', '—')}`"
        )

    st.caption(
        "Data: [ManikaSaini/zomato-restaurant-recommendation](https://huggingface.co/datasets/ManikaSaini/zomato-restaurant-recommendation) "
        "on Hugging Face. Recommendations are grounded in the dataset — no invented restaurants."
    )


if __name__ == "__main__":
    main()
