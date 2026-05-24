"""FastAPI dependencies shared across routes."""

from fastapi import Depends, HTTPException, status

from app.data.repository import RestaurantRepository, get_repository


def require_loaded_repository(
    repo: RestaurantRepository = Depends(get_repository),
) -> RestaurantRepository:
    """Return repository or 503 if ingest has not been run (P4.7)."""
    if not repo.loaded:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Restaurant store not loaded. Run: python scripts/ingest.py",
        )
    return repo
