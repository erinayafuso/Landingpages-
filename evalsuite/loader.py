"""Carregamento e validação de suítes a partir de YAML ou JSON."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import yaml
from pydantic import ValidationError

from evalsuite.errors import SuiteLoadError
from evalsuite.models import Suite


def parse_suite(raw: str, fmt: str = "yaml") -> Suite:
    """Valida uma suíte a partir de texto puro (usado pela interface web)."""
    try:
        data: Any = json.loads(raw) if fmt == "json" else yaml.safe_load(raw)
    except (json.JSONDecodeError, yaml.YAMLError) as exc:
        raise SuiteLoadError(f"Texto da suíte inválido: {exc}") from exc
    try:
        return Suite.model_validate(data)
    except ValidationError as exc:
        raise SuiteLoadError(f"Suíte inválida:\n{exc}") from exc


def load_suite(path: str | Path) -> Suite:
    """Lê e valida um arquivo de suíte. Levanta SuiteLoadError em qualquer falha."""
    p = Path(path)
    if not p.exists():
        raise SuiteLoadError(f"Arquivo de suíte não encontrado: {p}")

    raw = p.read_text(encoding="utf-8")
    try:
        data: Any = (
            json.loads(raw) if p.suffix.lower() == ".json" else yaml.safe_load(raw)
        )
    except (json.JSONDecodeError, yaml.YAMLError) as exc:
        raise SuiteLoadError(f"Falha ao parsear {p.name}: {exc}") from exc

    try:
        return Suite.model_validate(data)
    except ValidationError as exc:
        raise SuiteLoadError(f"Suíte inválida em {p.name}:\n{exc}") from exc
