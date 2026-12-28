from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "ICTC GEOINT AI VIETNAM PROFESSIONAL 2027"
    app_version: str = "1.0.0-mvp"
    api_prefix: str = "/api/v1"
    cors_origins: list[str] = [
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ]
    database_url: str = "sqlite+aiosqlite:///./geoint_vietnam.db"
    static_dir: str | None = None
    max_upload_mb: int = 25
    # Privacy-first defaults: never send image/queries externally unless user opts in
    default_privacy_mode: bool = True
    default_store_images: bool = False
    allow_live_osint_queries: bool = False
    nominatim_user_agent: str = "ICTC-GEOINT-AI-Vietnam-2027/1.0 (open-source-research)"
    overpass_endpoint: str = "https://overpass-api.de/api/interpreter"
    nominatim_endpoint: str = "https://nominatim.openstreetmap.org"
    ollama_base_url: str = "http://localhost:11434"
    ollama_vlm_model: str = "qwen2.5vl:7b"

    model_config = SettingsConfigDict(
        env_prefix="GEOINT_",
        env_file=".env",
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()
