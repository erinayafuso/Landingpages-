"""Geração de relatórios: terminal (rich) e HTML autocontido.

O relatório é a camada de observabilidade: score de qualidade, contagem de
passes, tokens totais (proxy de custo) e detalhe por avaliador.
"""

from __future__ import annotations

import html
from pathlib import Path

from rich.console import Console
from rich.table import Table

from evalsuite.models import SuiteReport


def render_terminal(report: SuiteReport, console: Console | None = None) -> None:
    """Imprime uma tabela colorida no terminal."""
    console = console or Console()
    table = Table(title=f"Suíte: {report.suite_name}  ·  Modelo: {report.model}")
    table.add_column("Caso", style="bold")
    table.add_column("Status", justify="center")
    table.add_column("Score", justify="right")
    table.add_column("Tokens", justify="right")
    table.add_column("Detalhe")

    for case in report.case_results:
        status = "[green]PASS[/green]" if case.passed else "[red]FAIL[/red]"
        detail = case.error or "; ".join(
            f"{r.type.value}={r.score:.2f}" for r in case.evaluator_results
        )
        table.add_row(
            case.case_id,
            status,
            f"{case.weighted_score:.2f}",
            str(case.response.usage.total_tokens),
            detail,
        )

    console.print(table)
    verdict = "[green]APROVADA[/green]" if report.suite_passed else "[red]REPROVADA[/red]"
    console.print(
        f"\nScore geral: [bold]{report.overall_score:.2%}[/bold] "
        f"(limiar {report.pass_threshold:.0%}) → {verdict}  ·  "
        f"{report.passed_count}/{len(report.case_results)} casos  ·  "
        f"{report.total_tokens} tokens"
    )


def render_html(report: SuiteReport, out_path: str | Path) -> Path:
    """Gera um HTML autocontido (sem CDN) e retorna o caminho gravado."""
    rows = []
    for case in report.case_results:
        badge = "pass" if case.passed else "fail"
        label = "PASS" if case.passed else "FAIL"
        evs = "".join(
            f"<li><code>{html.escape(r.type.value)}</code>: {r.score:.2f} — "
            f"{html.escape(r.detail)}</li>"
            for r in case.evaluator_results
        )
        err = (
            f"<p class='err'>Erro: {html.escape(case.error)}</p>" if case.error else ""
        )
        rows.append(
            f"""<tr>
  <td class="id">{html.escape(case.case_id)}</td>
  <td><span class="badge {badge}">{label}</span></td>
  <td class="num">{case.weighted_score:.2f}</td>
  <td class="num">{case.response.usage.total_tokens}</td>
  <td>{err}<ul>{evs}</ul></td>
</tr>"""
        )

    verdict_class = "pass" if report.suite_passed else "fail"
    verdict_text = "APROVADA" if report.suite_passed else "REPROVADA"
    document = f"""<!doctype html>
<html lang="pt-br"><head><meta charset="utf-8">
<title>Prompt Regression Guard — {html.escape(report.suite_name)}</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<style>
  @import url('https://fonts.googleapis.com/css2?family=Shippori+Mincho:wght@500;700&family=Zen+Kaku+Gothic+New:wght@400;500&display=swap');
  body {{ font-family: 'Zen Kaku Gothic New', system-ui, sans-serif; margin: 2.5rem auto; max-width: 900px; padding: 0 1.5rem; color: #1A1918; background: #F9F8F6; }}
  .mark {{ font-family: 'Shippori Mincho', serif; font-size: 2.6rem; font-weight: 700; line-height: 1; }}
  .name {{ font-family: 'Shippori Mincho', serif; letter-spacing: .4rem; text-transform: uppercase; color: #5C6B57; font-size: .85rem; }}
  .rule {{ width: 56px; height: 2px; background: #C5A059; margin: .8rem 0 1.4rem; }}
  h1 {{ font-family: 'Shippori Mincho', serif; font-size: 1.3rem; font-weight: 500; margin: .2rem 0; }}
  .summary {{ padding: 1.1rem 1.25rem; border-radius: 6px; background: #EBE7E0; margin-bottom: 1.6rem; }}
  .badge {{ padding: .15rem .55rem; border-radius: 4px; font-size: .8rem; font-weight: 700; color: #F9F8F6; }}
  .badge.pass, .summary .pass {{ background: #5C6B57; }}
  .badge.fail, .summary .fail {{ background: #9b4a3b; }}
  .summary .pass, .summary .fail {{ padding: .15rem .6rem; border-radius: 4px; color:#F9F8F6; font-family: 'Shippori Mincho', serif; }}
  table {{ border-collapse: collapse; width: 100%; }}
  th {{ font-family: 'Shippori Mincho', serif; font-weight: 500; color: #5C6B57; }}
  th, td {{ text-align: left; padding: .65rem; border-bottom: 1px solid #ddd6ca; vertical-align: top; }}
  .num {{ text-align: right; font-variant-numeric: tabular-nums; }}
  .id {{ font-weight: 500; }}
  ul {{ margin: .2rem 0; padding-left: 1.1rem; }}
  code {{ background: #EBE7E0; padding: 0 .3rem; border-radius: 3px; color: #5C6B57; }}
  .err {{ color: #9b4a3b; }}
</style></head><body>
<div class="mark">雅</div>
<div class="name">Miyabi</div>
<div class="rule"></div>
<h1>Prompt Regression Guard</h1>
<div class="summary">
  <p><strong>Suíte:</strong> {html.escape(report.suite_name)} ·
     <strong>Modelo:</strong> {html.escape(report.model)}</p>
  <p><strong>Score geral:</strong> {report.overall_score:.2%}
     (limiar {report.pass_threshold:.0%}) →
     <span class="{verdict_class}">{verdict_text}</span></p>
  <p><strong>Casos:</strong> {report.passed_count}/{len(report.case_results)} ·
     <strong>Tokens:</strong> {report.total_tokens}</p>
</div>
<table>
  <thead><tr><th>Caso</th><th>Status</th><th>Score</th><th>Tokens</th><th>Avaliadores</th></tr></thead>
  <tbody>{''.join(rows)}</tbody>
</table>
</body></html>"""

    out = Path(out_path)
    out.write_text(document, encoding="utf-8")
    return out
