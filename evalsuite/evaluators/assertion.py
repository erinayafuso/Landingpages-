"""Avaliadores assertivos e determinísticos (grátis, offline).

Estes são a espinha dorsal do CI: resultado binário, reprodutível, zero custo.
"""

from __future__ import annotations

import json
import re

from evalsuite.errors import EvaluatorError
from evalsuite.models import EvaluatorResult, EvaluatorSpec, EvaluatorType, ProviderResponse


class ContainsEvaluator:
    """Passa se `value` está (ou não) contido no texto — case-insensitive."""

    def __init__(self, *, negate: bool = False) -> None:
        self._negate = negate

    async def evaluate(
        self, response: ProviderResponse, spec: EvaluatorSpec
    ) -> EvaluatorResult:
        assert spec.value is not None  # garantido pela validação do modelo
        found = spec.value.lower() in response.text.lower()
        passed = (not found) if self._negate else found
        verb = "não contém" if self._negate else "contém"
        detail = f"Esperado que a resposta {verb} {spec.value!r} — {'ok' if passed else 'falhou'}"
        etype = EvaluatorType.NOT_CONTAINS if self._negate else EvaluatorType.CONTAINS
        return EvaluatorResult(
            type=etype,
            passed=passed,
            score=1.0 if passed else 0.0,
            weight=spec.weight,
            detail=detail,
        )


class RegexEvaluator:
    """Passa se o padrão regex casa em algum ponto do texto."""

    async def evaluate(
        self, response: ProviderResponse, spec: EvaluatorSpec
    ) -> EvaluatorResult:
        assert spec.value is not None
        try:
            pattern = re.compile(spec.value, re.MULTILINE | re.DOTALL)
        except re.error as exc:
            raise EvaluatorError(f"Regex inválida {spec.value!r}: {exc}") from exc
        passed = bool(pattern.search(response.text))
        return EvaluatorResult(
            type=EvaluatorType.REGEX,
            passed=passed,
            score=1.0 if passed else 0.0,
            weight=spec.weight,
            detail=f"Padrão {spec.value!r} — {'casou' if passed else 'não casou'}",
        )


class JsonValidEvaluator:
    """Passa se a resposta (ou o maior bloco {...}/[...] nela) é JSON válido.

    Modelos costumam embrulhar JSON em prosa ou cercas ```; extraímos antes.
    """

    @staticmethod
    def _extract_json_candidate(text: str) -> str:
        fenced = re.search(r"```(?:json)?\s*(.*?)```", text, re.DOTALL)
        if fenced:
            return fenced.group(1).strip()
        start = min(
            [i for i in (text.find("{"), text.find("[")) if i != -1],
            default=-1,
        )
        end = max(text.rfind("}"), text.rfind("]"))
        if start != -1 and end != -1 and end > start:
            return text[start : end + 1]
        return text.strip()

    async def evaluate(
        self, response: ProviderResponse, spec: EvaluatorSpec
    ) -> EvaluatorResult:
        candidate = self._extract_json_candidate(response.text)
        try:
            json.loads(candidate)
            passed, detail = True, "JSON válido e parseável."
        except (json.JSONDecodeError, ValueError) as exc:
            passed, detail = False, f"JSON inválido: {exc}"
        return EvaluatorResult(
            type=EvaluatorType.JSON_VALID,
            passed=passed,
            score=1.0 if passed else 0.0,
            weight=spec.weight,
            detail=detail,
        )
