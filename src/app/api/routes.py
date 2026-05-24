"""API Router and endpoints."""

import logging

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.responses import JSONResponse

from app.api.dependencies import require_loaded_repository
from app.api.schemas import HealthResponse, RecommendationResponse, UserPreferences
from app.data.repository import RestaurantRepository, get_repository
from app.services.llm_client import LLMError, LLMRateLimitError, LLMServerError
from app.services.orchestrator import RecommendationOrchestrator

logger = logging.getLogger(__name__)

router = APIRouter()


def get_orchestrator(
    repo: RestaurantRepository = Depends(require_loaded_repository),
) -> RecommendationOrchestrator:
    """Dependency injection helper for RecommendationOrchestrator."""
    return RecommendationOrchestrator(repository=repo)


@router.get("/health", response_model=HealthResponse)
def health_check(repo: RestaurantRepository = Depends(get_repository)):
    """
    Liveness and store status check.

    Returns 200 if store is loaded and has records, 503 otherwise.
    """
    try:
        loaded = repo.loaded
        count = repo.count()
    except Exception as exc:
        logger.warning("Health check failed to access repository: %s", exc)
        loaded = False
        count = 0

    if not loaded:
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content={"status": "unhealthy", "loaded": False, "count": 0},
        )

    return HealthResponse(status="healthy", loaded=True, count=count)


@router.post("/recommendations", response_model=RecommendationResponse)
def recommendations(
    preferences: UserPreferences,
    request: Request,
    orchestrator: RecommendationOrchestrator = Depends(get_orchestrator),
):
    """
    Submit preference criteria and get ranked restaurant suggestions.

    Delegates to RecommendationOrchestrator only (P4.1 / P4 acceptance).
    """
    request_id = getattr(request.state, "request_id", None)
    try:
        response = orchestrator.execute(preferences, request_id=request_id)
        logger.info(
            "[%s] POST /recommendations -> %s results (llm_skipped=%s)",
            response.meta.get("request_id", request_id),
            len(response.recommendations),
            response.meta.get("llm_skipped"),
        )
        return response
    except (LLMRateLimitError, LLMServerError) as exc:
        logger.warning("LLM upstream error: %s", exc)
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="LLM provider unavailable. Try again later.",
        ) from exc
    except LLMError as exc:
        logger.warning("LLM error: %s", exc)
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=str(exc),
        ) from exc
    except HTTPException:
        raise
    except Exception as exc:
        logger.exception("Error during recommendation generation: %s", exc)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to generate recommendations due to an internal server error.",
        ) from exc


@router.get("/metadata/locations", response_model=list[str])
def locations(repo: RestaurantRepository = Depends(require_loaded_repository)):
    """Distinct cities and areas for location autocomplete (P4.6 / P5.8)."""
    return repo.distinct_locations()


@router.get("/metadata/cuisines", response_model=list[str])
def cuisines(repo: RestaurantRepository = Depends(require_loaded_repository)):
    """Distinct cuisines for cuisine autocomplete (P4.6)."""
    return repo.distinct_cuisines()
