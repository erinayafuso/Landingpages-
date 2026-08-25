"""Registro e resolução de avaliadores por tipo."""

from __future__ import annotations

from evalsuite.evaluators.assertion import (
    ContainsEvaluator,
    JsonValidEvaluator,
    RegexEvaluator,
)
from evalsuite.evaluators.base import Evaluator
from evalsuite.evaluators.judge import JudgeEvaluator
from evalsuite.evaluators.semantic import SemanticEvaluator
from evalsuite.models import EvaluatorType
from evalsuite.providers.base import Provider

__all__ = ["Evaluator", "resolve_evaluator"]


def resolve_evaluator(
    etype: EvaluatorType, *, provider: Provider, judge_model: str
) -> Evaluator:
    """Fabrica o avaliador certo para o tipo. JUDGE recebe o provider injetado."""
    match etype:
        case EvaluatorType.CONTAINS:
            return ContainsEvaluator(negate=False)
        case EvaluatorType.NOT_CONTAINS:
            return ContainsEvaluator(negate=True)
        case EvaluatorType.REGEX:
            return RegexEvaluator()
        case EvaluatorType.JSON_VALID:
            return JsonValidEvaluator()
        case EvaluatorType.SEMANTIC:
            return SemanticEvaluator()
        case EvaluatorType.JUDGE:
            return JudgeEvaluator(provider, judge_model=judge_model)
        case _:  # pragma: no cover - enum é exaustivo
            raise ValueError(f"Tipo de avaliador não suportado: {etype}")
