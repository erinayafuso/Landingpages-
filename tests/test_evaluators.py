"""Testes dos avaliadores e do runner em modo mock (offline, sem API)."""

from __future__ import annotations

import asyncio

import pytest

from evalsuite.config import Settings
from evalsuite.evaluators.assertion import JsonValidEvaluator
from evalsuite.models import (
    EvaluatorSpec,
    EvaluatorType,
    ProviderResponse,
    Suite,
    TestCase,
    Usage,
)
from evalsuite.runner import run_suite


def _resp(text: str) -> ProviderResponse:
    return ProviderResponse(text=text, usage=Usage(), model="mock")


@pytest.mark.asyncio
async def test_json_valid_extracts_from_fenced_block() -> None:
    ev = JsonValidEvaluator()
    resp = _resp('Claro! ```json\n{"ok": true}\n``` pronto.')
    result = await ev.evaluate(resp, EvaluatorSpec(type=EvaluatorType.JSON_VALID))
    assert result.passed is True
    assert result.score == 1.0


@pytest.mark.asyncio
async def test_json_valid_fails_on_garbage() -> None:
    ev = JsonValidEvaluator()
    result = await ev.evaluate(_resp("isto não é json {"), EvaluatorSpec(type=EvaluatorType.JSON_VALID))
    assert result.passed is False


@pytest.mark.asyncio
async def test_run_suite_mock_end_to_end() -> None:
    suite = Suite(
        name="smoke",
        pass_threshold=0.5,
        cases=[
            TestCase(
                id="c1",
                prompt="oi",
                mock_response='{"prioridade": "alta"}',
                evaluators=[
                    EvaluatorSpec(type=EvaluatorType.JSON_VALID),
                    EvaluatorSpec(type=EvaluatorType.CONTAINS, value="alta"),
                ],
            )
        ],
    )
    report = await run_suite(suite, mode="mock", settings=Settings())
    assert report.suite_passed is True
    assert report.case_results[0].passed is True
    assert report.total_tokens > 0
