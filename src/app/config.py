from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=PROJECT_ROOT / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    data_path: Path = Field(
        default=PROJECT_ROOT / "data" / "processed" / "restaurants.parquet",
        alias="DATA_PATH",
    )
    hf_dataset_id: str = Field(
        default="ManikaSaini/zomato-restaurant-recommendation",
        alias="HF_DATASET_ID",
    )
    budget_low_max: float = Field(default=500.0, alias="BUDGET_LOW_MAX")
    budget_medium_max: float = Field(default=1500.0, alias="BUDGET_MEDIUM_MAX")
    max_candidates: int = Field(default=30, alias="MAX_CANDIDATES")
    default_min_rating: float = Field(default=3.5, alias="DEFAULT_MIN_RATING")
    max_top_k: int = Field(default=20, alias="MAX_TOP_K")

    llm_provider: str = Field(default="groq", alias="LLM_PROVIDER")
    llm_api_key: str = Field(default="", alias="LLM_API_KEY")
    llm_model: str = Field(default="llama-3.3-70b-versatile", alias="LLM_MODEL")
    llm_temperature: float = Field(default=0.3, alias="LLM_TEMPERATURE")
    llm_timeout_seconds: float = Field(default=30.0, alias="LLM_TIMEOUT_SECONDS")
    llm_max_retries: int = Field(default=1, alias="LLM_MAX_RETRIES")
    llm_base_url: str = Field(
        default="https://api.groq.com/openai/v1",
        alias="LLM_BASE_URL",
        description="Base URL for Groq (OpenAI-compatible) or Ollama",
    )
    max_additional_preferences_chars: int = Field(
        default=500,
        alias="MAX_ADDITIONAL_PREFERENCES_CHARS",
    )
    cors_origins: str = Field(
        default="http://localhost:5173,http://127.0.0.1:5173",
        alias="CORS_ORIGINS",
        description="Comma-separated origins for React dev server (P4/P5)",
    )
    rate_limit_per_minute: int = Field(
        default=0,
        alias="RATE_LIMIT_PER_MINUTE",
        description="Max POST /recommendations per IP per minute; 0 = disabled (P6 stub)",
    )

    @property
    def cors_origins_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def data_path_resolved(self) -> Path:
        path = Path(self.data_path)
        if not path.is_absolute():
            return PROJECT_ROOT / path
        return path


settings = Settings()
