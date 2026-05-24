"""FastAPI Application Entry Point."""

import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.middleware import RequestIdMiddleware, rate_limit_middleware_factory
from app.api.routes import router as api_router
from app.config import settings
from app.data.repository import init_repository

# Set up logging configuration if running as entry point
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Handle app startup and shutdown lifespan events.
    
    Initializes the restaurant database/store when the app starts.
    """
    logger.info("Initializing restaurant database on startup...")
    init_repository()
    yield
    logger.info("Shutting down application...")


app = FastAPI(
    title="AI-Powered Restaurant Recommendation API",
    description="REST API for filtering and ranking restaurants with AI-generated explanations.",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS for React + Vite dev server (P4.8)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# P6: request tracing + optional rate limit (outermost = runs first on request)
app.add_middleware(rate_limit_middleware_factory)
app.add_middleware(RequestIdMiddleware)

app.include_router(api_router, prefix="/api/v1")
