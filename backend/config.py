from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_prefix="PROMPTLENS_",
        extra="ignore",
    )

    db_url: str = "sqlite+aiosqlite:///./promptlens.db"
    tasks_dir: Path = Path("./tasks")
    max_concurrency: int = 5
    max_retries: int = 3
    retry_base_delay: float = 1.0   # seconds; doubles each attempt
    requests_per_minute: int = 60   # token-bucket cap on Anthropic calls
    anthropic_api_key: str = ""
    default_model: str = "claude-3-5-sonnet-20241022"

    def model_post_init(self, __context) -> None:
        import os
        if not self.anthropic_api_key:
            self.anthropic_api_key = os.environ.get("ANTHROPIC_API_KEY", "")


settings = Settings()
