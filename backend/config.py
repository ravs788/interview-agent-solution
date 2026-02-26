"""Configuration management for Interview Agent.

Loads configuration from environment variables with sensible defaults.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

# Load .env file if it exists
load_dotenv()


@dataclass(frozen=True)
class LlmConfig:
    """LLM provider configuration."""

    base_url: str
    model: str
    timeout_s: float
    temperature: float
    max_retries: int

    @classmethod
    def from_env(cls) -> LlmConfig:
        """Load LLM configuration from environment variables."""
        return cls(
            base_url=os.getenv("OLLAMA_BASE_URL", "http://localhost:11434"),
            model=os.getenv("OLLAMA_MODEL", "mistral"),
            timeout_s=float(os.getenv("LLM_TIMEOUT_S", "20.0")),
            temperature=float(os.getenv("LLM_TEMPERATURE", "0.3")),
            max_retries=int(os.getenv("LLM_MAX_RETRIES", "2")),
        )


@dataclass(frozen=True)
class DatabaseConfig:
    """Database configuration."""

    path: Path

    @classmethod
    def from_env(cls) -> DatabaseConfig:
        """Load database configuration from environment variables."""
        return cls(
            path=Path(os.getenv("DATABASE_PATH", "data/interview_agent.db"))
        )


@dataclass(frozen=True)
class ApiConfig:
    """API server configuration."""

    host: str
    port: int
    reload: bool

    @classmethod
    def from_env(cls) -> ApiConfig:
        """Load API configuration from environment variables."""
        return cls(
            host=os.getenv("API_HOST", "0.0.0.0"),
            port=int(os.getenv("API_PORT", "8000")),
            reload=os.getenv("API_RELOAD", "true").lower() == "true",
        )


@dataclass(frozen=True)
class AppConfig:
    """Application-wide configuration."""

    llm: LlmConfig
    database: DatabaseConfig
    api: ApiConfig

    @classmethod
    def from_env(cls) -> AppConfig:
        """Load all configuration from environment variables."""
        return cls(
            llm=LlmConfig.from_env(),
            database=DatabaseConfig.from_env(),
            api=ApiConfig.from_env(),
        )


# Global configuration instance
config = AppConfig.from_env()
