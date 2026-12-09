"""Configuration settings for the Shivaizer FastAPI AI Copilot service."""

from functools import lru_cache
from pathlib import Path
from typing import Dict, Tuple
from urllib.parse import urlparse

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT_ENV_PATH = Path(__file__).resolve().parents[2] / ".env"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(ROOT_ENV_PATH),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    ai_service_port: int = Field(default=8000, alias="AI_SERVICE_PORT")
    internal_service_secret: str = Field(
        default="shivaizer-internal-spring-to-fastapi-hmac-secret-2026",
        alias="INTERNAL_SERVICE_SECRET",
    )

    mysql_host: str = Field(default="127.0.0.1", alias="MYSQL_HOST")
    mysql_port: int = Field(default=3306, alias="MYSQL_PORT")
    mysql_control_db: str = Field(default="shivaizer_control", alias="MYSQL_CONTROL_DB")
    mysql_admin_user: str = Field(default="root", alias="MYSQL_ADMIN_USER")
    mysql_admin_password: str = Field(default="", alias="MYSQL_ADMIN_PASSWORD")

    mysql_tenant_alpha_db: str = Field(
        default="shivaizer_tenant_alpha", alias="MYSQL_TENANT_ALPHA_DB"
    )
    mysql_tenant_beta_db: str = Field(
        default="shivaizer_tenant_beta", alias="MYSQL_TENANT_BETA_DB"
    )

    mysql_copilot_alpha_user: str = Field(
        default="copilot_alpha", alias="MYSQL_COPILOT_ALPHA_USER"
    )
    mysql_copilot_alpha_password: str = Field(
        default="AlphaReadOnly!2026", alias="MYSQL_COPILOT_ALPHA_PASSWORD"
    )
    mysql_copilot_beta_user: str = Field(
        default="copilot_beta", alias="MYSQL_COPILOT_BETA_USER"
    )
    mysql_copilot_beta_password: str = Field(
        default="BetaReadOnly!2026", alias="MYSQL_COPILOT_BETA_PASSWORD"
    )

    llm_mode: str = Field(default="auto", alias="LLM_MODE")
    azure_openai_api_key: str = Field(default="", alias="AZURE_OPENAI_API_KEY")
    azure_openai_endpoint: str = Field(default="", alias="AZURE_OPENAI_ENDPOINT")
    azure_openai_deployment: str = Field(
        default="gpt-4o-mini", alias="AZURE_OPENAI_DEPLOYMENT"
    )
    azure_openai_api_version: str = Field(
        default="2024-10-21", alias="AZURE_OPENAI_API_VERSION"
    )
    ollama_base_url: str = Field(
        default="http://127.0.0.1:11434/v1", alias="OLLAMA_BASE_URL"
    )
    ollama_model: str = Field(default="llama3.1:latest", alias="OLLAMA_MODEL")

    def normalized_azure_endpoint(self) -> str:
        raw = self.azure_openai_endpoint.strip()
        if not raw:
            return ""
        parsed = urlparse(raw)
        if parsed.scheme and parsed.netloc:
            return f"{parsed.scheme}://{parsed.netloc}/"
        return raw

    def azure_is_configured(self) -> bool:
        return bool(
            self.azure_openai_api_key.strip()
            and self.azure_openai_endpoint.strip()
            and "your_" not in self.azure_openai_api_key.lower()
            and "your-resource-name" not in self.azure_openai_endpoint.lower()
        )

    def ollama_is_configured(self) -> bool:
        return bool(self.ollama_base_url.strip() and self.ollama_model.strip())

    def tenant_db_registry(self) -> Dict[str, Tuple[str, str, str]]:
        """Map tenant_id -> (db_name, read_only_user, read_only_password)."""
        return {
            "tenant_alpha": (
                self.mysql_tenant_alpha_db,
                self.mysql_copilot_alpha_user,
                self.mysql_copilot_alpha_password,
            ),
            "tenant_beta": (
                self.mysql_tenant_beta_db,
                self.mysql_copilot_beta_user,
                self.mysql_copilot_beta_password,
            ),
        }


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
