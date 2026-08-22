"""Interface de linha de comando (Typer).

Comandos:
  run   -> executa uma suíte e (opcional) gera HTML; exit code != 0 se reprovar.
  show  -> valida e imprime o resumo de uma suíte sem chamar provider.

O exit code é o que integra com CI: qualquer regressão abaixo do limiar quebra
o build, exatamente como um teste unitário falho.
"""

from __future__ import annotations

import asyncio
from pathlib import Path
from typing import cast

import typer
from rich.console import Console

from evalsuite.config import load_settings
from evalsuite.errors import EvalSuiteError
from evalsuite.loader import load_suite
from evalsuite.models import RunMode
from evalsuite.report import render_html, render_terminal
from evalsuite.runner import run_suite

app = typer.Typer(add_completion=False, help="Prompt Regression Guard — evals de prompts.")
console = Console()


@app.command()
def run(
    suite_path: str = typer.Argument(..., help="Caminho do arquivo de suíte (.yaml/.json)."),
    mode: str = typer.Option("mock", help="mock | replay | live | record"),
    html_out: str | None = typer.Option(None, "--html", help="Gera relatório HTML no caminho."),
) -> None:
    """Executa a suíte e falha o processo se o score ficar abaixo do limiar."""
    valid_modes = {"mock", "replay", "live", "record"}
    if mode not in valid_modes:
        console.print(f"[red]Modo inválido:[/red] {mode}. Use: {', '.join(valid_modes)}")
        raise typer.Exit(code=2)

    try:
        suite = load_suite(suite_path)
        settings = load_settings()
        report = asyncio.run(
            run_suite(suite, mode=cast(RunMode, mode), settings=settings)
        )
    except EvalSuiteError as exc:
        console.print(f"[red]Erro:[/red] {exc}")
        raise typer.Exit(code=2) from exc

    render_terminal(report, console)

    if html_out:
        path = render_html(report, html_out)
        console.print(f"\nRelatório HTML: [cyan]{Path(path).resolve()}[/cyan]")

    # Exit code semântico: 0 = passou, 1 = regressão detectada.
    raise typer.Exit(code=0 if report.suite_passed else 1)


@app.command()
def show(suite_path: str = typer.Argument(...)) -> None:
    """Valida a suíte e mostra um resumo (sem executar avaliações)."""
    try:
        suite = load_suite(suite_path)
    except EvalSuiteError as exc:
        console.print(f"[red]Erro:[/red] {exc}")
        raise typer.Exit(code=2) from exc

    console.print(f"[bold]{suite.name}[/bold] · modelo={suite.model} · "
                  f"casos={len(suite.cases)} · limiar={suite.pass_threshold:.0%}")
    for case in suite.cases:
        console.print(f"  • {case.id}: {len(case.evaluators)} avaliador(es)")


def main() -> None:
    app()


if __name__ == "__main__":
    main()
