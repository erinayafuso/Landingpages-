"""Modelos de domínio (Pydantic v2).

Estes modelos são o "contrato" do framework: definem como uma suíte de testes,
um caso e um resultado são estruturados. Como tudo passa por validação Pydantic,
qualquer YAML/JSON malformado falha cedo e com mensagem clara.
"""

from __future__ import annotations

from enum import Enum
from typing import Any, Literal

from pydantic import BaseModel, Field, model_validator


class EvaluatorType(str, Enum):
    """Tipos de avaliador suportados."""

    CONTAINS = "contains"
    NOT_CONTAINS = "not_contains"
    REGEX = "regex"
    JSON_VALID = "json_valid"
    SEMANTIC = "semantic"
    JUDGE = "judge"


class EvaluatorSpec(BaseModel):
    """Especificação de um avaliador dentro de um caso de teste.

    Campos são opcionais e interpretados conforme `type`. Ex.: `value` é o texto
    esperado em CONTAINS, o padrão em REGEX, ou a referência em SEMANTIC.
    """

    type: EvaluatorType
    value: str | None = None
    threshold: float = Field(default=0.7, ge=0.0, le=1.0)
    weight: float = Field(default=1.0, gt=0.0)
    # `rubric` só é usado por JUDGE: o critério que o modelo-juiz deve aplicar.
    rubric: str | None = None

    @model_validator(mode="after")
    def _validate_required_fields(self) -> EvaluatorSpec:
        needs_value = {
            EvaluatorType.CONTAINS,
            EvaluatorType.NOT_CONTAINS,
            EvaluatorType.REGEX,
            EvaluatorType.SEMANTIC,
        }
        if self.type in needs_value and not self.value:
            raise ValueError(f"Avaliador '{self.type.value}' exige o campo 'value'.")
        if self.type is EvaluatorType.JUDGE and not self.rubric:
            raise ValueError("Avaliador 'judge' exige o campo 'rubric'.")
        return self


class TestCase(BaseModel):
    """Um caso de teste: entrada (prompt) + avaliadores esperados."""

    # Evita que o pytest tente coletar esta classe (nome começa com "Test").
    __test__ = False

    id: str
    prompt: str
    system: str | None = None
    evaluators: list[EvaluatorSpec] = Field(min_length=1)
    # Resposta canônica usada SOMENTE no modo mock/offline. Ignorada em modo live.
    mock_response: str | None = None


class Suite(BaseModel):
    """Uma suíte: metadados + modelo alvo + lista de casos."""

    name: str
    model: str = "claude-sonnet-4-5"
    temperature: float = Field(default=0.0, ge=0.0, le=1.0)
    max_tokens: int = Field(default=1024, gt=0)
    # Limiar de aprovação da suíte (0.85 = 85% do score ponderado precisa passar).
    pass_threshold: float = Field(default=0.85, ge=0.0, le=1.0)
    cases: list[TestCase] = Field(min_length=1)


class Usage(BaseModel):
    """Métricas de consumo de uma chamada — base da observabilidade de custo."""

    input_tokens: int = 0
    output_tokens: int = 0
    latency_ms: float = 0.0

    @property
    def total_tokens(self) -> int:
        return self.input_tokens + self.output_tokens


class ProviderResponse(BaseModel):
    """Resposta normalizada de qualquer provider (real ou mock)."""

    text: str
    usage: Usage = Field(default_factory=Usage)
    model: str
    from_cache: bool = False


class EvaluatorResult(BaseModel):
    """Resultado de um único avaliador aplicado a uma resposta."""

    type: EvaluatorType
    passed: bool
    score: float = Field(ge=0.0, le=1.0)
    weight: float
    detail: str = ""


class CaseResult(BaseModel):
    """Resultado agregado de um caso (todos os seus avaliadores)."""

    case_id: str
    response: ProviderResponse
    evaluator_results: list[EvaluatorResult]
    error: str | None = None

    @property
    def weighted_score(self) -> float:
        """Score ponderado do caso em [0, 1]."""
        if self.error or not self.evaluator_results:
            return 0.0
        total_w = sum(r.weight for r in self.evaluator_results)
        if total_w == 0:
            return 0.0
        return sum(r.score * r.weight for r in self.evaluator_results) / total_w

    @property
    def passed(self) -> bool:
        return self.error is None and all(r.passed for r in self.evaluator_results)


class SuiteReport(BaseModel):
    """Relatório final da suíte — o objeto que vira HTML/terminal/exit code."""

    suite_name: str
    model: str
    pass_threshold: float
    case_results: list[CaseResult]

    @property
    def overall_score(self) -> float:
        if not self.case_results:
            return 0.0
        return sum(c.weighted_score for c in self.case_results) / len(self.case_results)

    @property
    def passed_count(self) -> int:
        return sum(1 for c in self.case_results if c.passed)

    @property
    def total_tokens(self) -> int:
        return sum(c.response.usage.total_tokens for c in self.case_results)

    @property
    def suite_passed(self) -> bool:
        """A suíte passa se o score geral atinge o limiar configurado."""
        return self.overall_score >= self.pass_threshold


# Alias explícito para modos de execução do runner.
RunMode = Literal["mock", "replay", "live", "record"]
