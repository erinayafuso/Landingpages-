"""Factory de providers conforme o modo de execução."""

from __future__ import annotations

from evalsuite.config import Settings
from evalsuite.models import RunMode
from evalsuite.providers.anthropic import AnthropicProvider
from evalsuite.providers.base import Provider
from evalsuite.providers.mock import CassetteProvider, MockProvider

__all__ = ["Provider", "build_provider", "MockProvider", "CassetteProvider", "AnthropicProvider"]


def build_provider(mode: RunMode, settings: Settings) -> Provider:
    """Constrói o provider correto para o modo pedido.

    - mock   : offline, usa `case.mock_response`.
    - replay : offline, lê cassetes gravados.
    - live   : chama a API real (não persiste).
    - record : chama a API real E grava cassetes.
    """
    if mode == "mock":
        return MockProvider()
    if mode == "replay":
        return CassetteProvider(settings.cassette_dir, record=False)
    if mode in ("live", "record"):
        real = AnthropicProvider(
            settings.anthropic_api_key, timeout_s=settings.request_timeout_s
        )
        if mode == "live":
            return real
        return CassetteProvider(settings.cassette_dir, inner=real, record=True)
    raise ValueError(f"Modo desconhecido: {mode!r}")
