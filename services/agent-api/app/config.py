import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    database_url: str = os.getenv("DATABASE_URL", "sqlite:///./agentdesk.db")
    jwt_secret: str = os.getenv("JWT_SECRET", "dev-only-change-me-agentdesk-secret-32chars")
    jwt_expire_minutes: int = int(os.getenv("JWT_EXPIRE_MINUTES", "720"))
    openai_api_key: str = os.getenv("OPENAI_API_KEY", "")
    openai_base_url: str = os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1")
    openai_model: str = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
    cors_origins: str = os.getenv("CORS_ORIGINS", "http://localhost:3000,http://127.0.0.1:3000")
    demo_admin_email: str = os.getenv("DEMO_ADMIN_EMAIL", "admin@agentdesk.ai")
    demo_admin_password: str = os.getenv("DEMO_ADMIN_PASSWORD", "demo1234")
    max_agent_steps: int = int(os.getenv("MAX_AGENT_STEPS", "6"))

    @property
    def provider(self) -> str:
        return "openai-compatible" if self.openai_api_key else "mock"

    @property
    def model(self) -> str:
        return self.openai_model if self.openai_api_key else "mock-llm-v1 (demo mode)"


settings = Settings()
