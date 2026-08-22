"""Provider real da Anthropic API.

O SDK `anthropic` é importado de forma preguiçosa (lazy) dentro do método, para
que o projeto INSTALE E RODE OFFLINE sem o SDK. Só quem usa modo live/record
precisa de `pip install anthropic`.
"""

from __future__ import annotations

import time

from evalsuite.errors import ConfigError, ProviderError
from evalsuite.models import ProviderResponse, TestCase, Usage


class AnthropicProvider:
    """Chama a Messages API real. Requer API key e o SDK `anthropic`."""

    name = "anthropic"

    def __init__(self, api_key: str | None, *, timeout_s: float = 60.0) -> None:
        if not api_key:
            raise ConfigError(
                "PRG_ANTHROPIC_API_KEY não definida. Necessária para modo live/record."
            )
        self._api_key = api_key
        self._timeout_s = timeout_s

    async def complete(
        self,
        case: TestCase,
        *,
        model: str,
        temperature: float,
        max_tokens: int,
    ) -> ProviderResponse:
        try:
            # Import lazy: mantém a dependência opcional.
            from anthropic import AsyncAnthropic
        except ImportError as exc:  # pragma: no cover - caminho de dependência
            raise ConfigError(
                "SDK 'anthropic' não instalado. Rode: pip install anthropic"
            ) from exc

        client = AsyncAnthropic(api_key=self._api_key, timeout=self._timeout_s)
        started = time.perf_counter()
        try:
            message = await client.messages.create(
                model=model,
                max_tokens=max_tokens,
                temperature=temperature,
                system=case.system or "",
                messages=[{"role": "user", "content": case.prompt}],
            )
        except Exception as exc:  # noqa: BLE001 - normalizamos para ProviderError
            raise ProviderError(f"Falha na chamada Anthropic: {exc}") from exc
        finally:
            await client.close()

        latency_ms = (time.perf_counter() - started) * 1000.0
        # A resposta pode ter múltiplos blocos; concatenamos os de texto.
        text = "".join(
            block.text for block in message.content if getattr(block, "type", "") == "text"
        )
        usage = Usage(
            input_tokens=message.usage.input_tokens,
            output_tokens=message.usage.output_tokens,
            latency_ms=latency_ms,
        )
        return ProviderResponse(text=text, usage=usage, model=model)
