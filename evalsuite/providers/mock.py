"""Provider mock e de replay (VCR-style).

Dois papéis:
1. MockProvider  -> gera resposta determinística a partir de `case.mock_response`.
                    Roda 100% offline e grátis. Ideal para desenvolvimento e CI
                    sem custo de tokens.
2. Cassetes      -> gravar respostas reais uma vez (modo record) e reproduzi-las
                    depois (modo replay), sem gastar API novamente.

O hash do caso (prompt+system+model) é a chave do cassete, garantindo que se o
prompt mudar, o cassete antigo não é reutilizado por engano (segurança de eval).
"""

from __future__ import annotations

import asyncio
import hashlib
import json
from pathlib import Path

from evalsuite.errors import CassetteMissError
from evalsuite.models import ProviderResponse, TestCase, Usage


def _case_key(case: TestCase, model: str, temperature: float) -> str:
    """Chave estável e determinística para indexar cassetes."""
    payload = json.dumps(
        {
            "prompt": case.prompt,
            "system": case.system,
            "model": model,
            "temperature": temperature,
        },
        sort_keys=True,
        ensure_ascii=False,
    )
    digest = hashlib.sha256(payload.encode("utf-8")).hexdigest()[:16]
    return f"{case.id}-{digest}"


def _estimate_tokens(text: str) -> int:
    """Estimativa barata de tokens (~4 chars/token) para observabilidade offline."""
    return max(1, len(text) // 4)


class MockProvider:
    """Retorna `case.mock_response` de forma determinística. Zero custo, zero rede."""

    name = "mock"

    async def complete(
        self,
        case: TestCase,
        *,
        model: str,
        temperature: float,
        max_tokens: int,
    ) -> ProviderResponse:
        # Simula latência de I/O sem realmente esperar muito (mantém async real).
        await asyncio.sleep(0)
        text = case.mock_response
        if text is None:
            # Fallback determinístico: nunca quebra, apenas sinaliza ausência.
            text = f"[mock:sem-resposta-definida para o caso '{case.id}']"
        usage = Usage(
            input_tokens=_estimate_tokens(case.prompt + (case.system or "")),
            output_tokens=_estimate_tokens(text),
            latency_ms=0.0,
        )
        return ProviderResponse(text=text, usage=usage, model=model, from_cache=False)


class CassetteProvider:
    """Grava (record) ou reproduz (replay) respostas em disco como JSON.

    Envolve um provider "real" quando em modo record; em replay, não precisa dele.
    """

    name = "cassette"

    def __init__(
        self,
        cassette_dir: str | Path,
        *,
        inner: object | None = None,
        record: bool = False,
    ) -> None:
        self._dir = Path(cassette_dir)
        self._dir.mkdir(parents=True, exist_ok=True)
        self._inner = inner  # provider real (necessário só em record)
        self._record = record

    def _path(self, key: str) -> Path:
        return self._dir / f"{key}.json"

    async def complete(
        self,
        case: TestCase,
        *,
        model: str,
        temperature: float,
        max_tokens: int,
    ) -> ProviderResponse:
        key = _case_key(case, model, temperature)
        path = self._path(key)

        if self._record:
            # Chama o provider real e persiste a resposta para uso futuro.
            assert self._inner is not None, "record exige um provider interno"
            resp: ProviderResponse = await self._inner.complete(  # type: ignore[attr-defined]
                case, model=model, temperature=temperature, max_tokens=max_tokens
            )
            path.write_text(
                resp.model_dump_json(indent=2), encoding="utf-8"
            )
            return resp

        # Modo replay: exige cassete existente.
        if not path.exists():
            raise CassetteMissError(
                f"Cassete ausente para o caso '{case.id}' (chave {key}). "
                f"Rode em modo 'record' com uma API key para gerá-lo."
            )
        data = json.loads(path.read_text(encoding="utf-8"))
        resp = ProviderResponse.model_validate(data)
        resp.from_cache = True
        return resp
