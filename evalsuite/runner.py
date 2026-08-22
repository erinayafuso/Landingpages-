"""Orquestração assíncrona da execução da suíte.

Cada caso vira uma coroutine; um Semaphore limita a concorrência para não
estourar rate limits nem custo. Falhas de um caso são isoladas (não derrubam
os demais) e registradas no CaseResult.
"""

from __future__ import annotations

import asyncio

from evalsuite.config import Settings
from evalsuite.errors import EvalSuiteError
from evalsuite.evaluators import resolve_evaluator
from evalsuite.models import (
    CaseResult,
    ProviderResponse,
    RunMode,
    Suite,
    SuiteReport,
    TestCase,
    Usage,
)
from evalsuite.providers import Provider, build_provider


async def _run_case(
    case: TestCase,
    suite: Suite,
    provider: Provider,
    settings: Settings,
    semaphore: asyncio.Semaphore,
) -> CaseResult:
    """Executa um único caso: 1 completion + N avaliadores."""
    async with semaphore:
        try:
            response = await provider.complete(
                case,
                model=suite.model,
                temperature=suite.temperature,
                max_tokens=suite.max_tokens,
            )
        except EvalSuiteError as exc:
            # Falha de provider: caso pontua zero, mas a suíte continua.
            empty = ProviderResponse(text="", usage=Usage(), model=suite.model)
            return CaseResult(
                case_id=case.id, response=empty, evaluator_results=[], error=str(exc)
            )

        results = []
        for spec in case.evaluators:
            try:
                evaluator = resolve_evaluator(
                    spec.type, provider=provider, judge_model=settings.judge_model
                )
                results.append(await evaluator.evaluate(response, spec))
            except EvalSuiteError as exc:
                # Um avaliador quebrado não invalida os outros do mesmo caso.
                from evalsuite.models import EvaluatorResult

                results.append(
                    EvaluatorResult(
                        type=spec.type,
                        passed=False,
                        score=0.0,
                        weight=spec.weight,
                        detail=f"erro no avaliador: {exc}",
                    )
                )
        return CaseResult(case_id=case.id, response=response, evaluator_results=results)


async def run_suite(suite: Suite, mode: RunMode, settings: Settings) -> SuiteReport:
    """Roda a suíte inteira em paralelo (limitado) e agrega o relatório."""
    provider = build_provider(mode, settings)
    semaphore = asyncio.Semaphore(settings.max_concurrency)

    tasks = [
        _run_case(case, suite, provider, settings, semaphore) for case in suite.cases
    ]
    case_results = await asyncio.gather(*tasks)

    return SuiteReport(
        suite_name=suite.name,
        model=suite.model,
        pass_threshold=suite.pass_threshold,
        case_results=list(case_results),
    )
