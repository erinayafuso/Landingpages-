"""Avaliador LLM-as-judge.

Pede a um modelo-juiz que pontue a resposta segundo uma `rubric` (0.0–1.0) e
retorne um veredito em JSON estrito. Em modo offline (mock), onde não há juiz
real, cai para uma heurística determinística baseada na cobertura dos termos da
rubric — assim o projeto continua rodando e demonstrável sem custo de API.
"""

from __future__ import annotations

import json
import re

from evalsuite.evaluators.semantic import _tokens
from evalsuite.models import (
    EvaluatorResult,
    EvaluatorSpec,
    EvaluatorType,
    ProviderResponse,
    TestCase,
)
from evalsuite.providers.base import Provider

_JUDGE_SYSTEM = (
    "Você é um avaliador rigoroso e imparcial de respostas de LLM. "
    "Responda SOMENTE com um objeto JSON válido, sem texto extra."
)

_JUDGE_TEMPLATE = """Avalie a RESPOSTA abaixo segundo o CRITÉRIO.

CRITÉRIO:
{rubric}

RESPOSTA:
\"\"\"{answer}\"\"\"

Retorne JSON no formato exato:
{{"score": <float 0.0-1.0>, "reason": "<breve justificativa>"}}"""


def _heuristic_score(answer: str, rubric: str) -> float:
    """Fallback offline: fração de termos da rubric presentes na resposta."""
    rubric_terms = _tokens(rubric)
    if not rubric_terms:
        return 0.0
    answer_terms = _tokens(answer)
    covered = len(rubric_terms & answer_terms) / len(rubric_terms)
    return round(min(1.0, covered), 3)


def _parse_verdict(text: str) -> tuple[float, str] | None:
    """Extrai {score, reason} de um texto possivelmente sujo. None se falhar."""
    match = re.search(r"\{.*\}", text, re.DOTALL)
    if not match:
        return None
    try:
        data = json.loads(match.group(0))
        score = float(data["score"])
        return max(0.0, min(1.0, score)), str(data.get("reason", ""))
    except (json.JSONDecodeError, KeyError, ValueError, TypeError):
        return None


class JudgeEvaluator:
    """Usa um provider como modelo-juiz; heurística offline como fallback."""

    def __init__(self, provider: Provider, *, judge_model: str) -> None:
        self._provider = provider
        self._judge_model = judge_model

    async def evaluate(
        self, response: ProviderResponse, spec: EvaluatorSpec
    ) -> EvaluatorResult:
        assert spec.rubric is not None
        judge_case = TestCase(
            id="__judge__",
            prompt=_JUDGE_TEMPLATE.format(rubric=spec.rubric, answer=response.text),
            system=_JUDGE_SYSTEM,
            evaluators=[EvaluatorSpec(type=EvaluatorType.JSON_VALID)],
        )
        verdict: tuple[float, str] | None = None
        try:
            judge_resp = await self._provider.complete(
                judge_case, model=self._judge_model, temperature=0.0, max_tokens=256
            )
            verdict = _parse_verdict(judge_resp.text)
        except Exception:  # noqa: BLE001 - juiz nunca deve derrubar a suíte
            verdict = None

        if verdict is not None:
            score, reason = verdict
            backend = "llm-judge"
        else:
            score = _heuristic_score(response.text, spec.rubric)
            reason = "veredito heurístico (offline): cobertura de termos da rubric"
            backend = "heurística"

        passed = score >= spec.threshold
        return EvaluatorResult(
            type=EvaluatorType.JUDGE,
            passed=passed,
            score=score,
            weight=spec.weight,
            detail=f"score={score:.2f} (>= {spec.threshold:.2f}?) via {backend} — {reason}",
        )
