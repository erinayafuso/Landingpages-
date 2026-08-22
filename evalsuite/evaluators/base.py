"""Base de avaliadores.

Um Evaluator recebe a resposta do modelo + a spec e devolve um EvaluatorResult
(passou/score/detalhe). Avaliadores determinísticos são síncronos por natureza,
mas o JUDGE precisa chamar um provider — por isso a interface é async.
"""

from __future__ import annotations

from typing import Protocol

from evalsuite.models import EvaluatorResult, EvaluatorSpec, ProviderResponse


class Evaluator(Protocol):
    """Interface de um avaliador."""

    async def evaluate(
        self, response: ProviderResponse, spec: EvaluatorSpec
    ) -> EvaluatorResult:
        ...
