"""Configuração central via Pydantic Settings.

Lê variáveis do ambiente / arquivo .env. Nunca hardcode chaves: o campo
`anthropic_api_key` só é exigido quando o modo de execução é 'live' ou 'record'.
"""

from __future__ import annotations

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Configurações globais do framework."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_prefix="PRG_",
        extra="ignore",
    )

    anthropic_api_key: str | None = Field(default=None)
    # Concorrência máxima de chamadas simultâneas ao provider.
    max_concurrency: int = Field(default=5, gt=0, le=50)
    # Diretório onde cassetes (record/replay) são gravados/lidos.
    cassette_dir: str = Field(default="cassettes")
    # Modelo usado pelo avaliador LLM-as-judge (pode diferir do modelo testado).
    judge_model: str = Field(default="claude-sonnet-4-5")
    request_timeout_s: float = Field(default=60.0, gt=0)


def load_settings() -> Settings:
    """Factory testável — facilita injeção de settings em testes."""
    return Settings()
