"""Exceções customizadas do domínio.

Centralizar exceções evita `except Exception` genérico espalhado pelo código
e permite tratamento granular (ex.: falha de provider != falha de avaliador).
"""

from __future__ import annotations


class EvalSuiteError(Exception):
    """Exceção base do framework. Todo erro esperado herda daqui."""


class ConfigError(EvalSuiteError):
    """Configuração inválida ou faltando (ex.: API key ausente em modo live)."""


class SuiteLoadError(EvalSuiteError):
    """Falha ao carregar/parsear o arquivo de suíte (YAML/JSON inválido)."""


class ProviderError(EvalSuiteError):
    """Falha ao obter uma resposta do provider (rede, rate limit, etc.)."""


class CassetteMissError(ProviderError):
    """Modo replay ativo mas não há cassete gravado para o caso solicitado."""


class EvaluatorError(EvalSuiteError):
    """Falha ao executar um avaliador (config de avaliador malformada)."""
