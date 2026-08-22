"""Contrato de Provider.

Toda fonte de completions (API real, mock, cassete) implementa esta interface.
Isso permite trocar o backend sem tocar no runner — princípio de inversão de
dependência, e é o que torna o modo offline possível.
"""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from evalsuite.models import ProviderResponse, TestCase


@runtime_checkable
class Provider(Protocol):
    """Interface assíncrona mínima de um provider de completions."""

    name: str

    async def complete(
        self,
        case: TestCase,
        *,
        model: str,
        temperature: float,
        max_tokens: int,
    ) -> ProviderResponse:
        """Gera uma resposta para o `case`. Deve levantar ProviderError em falha."""
        ...
