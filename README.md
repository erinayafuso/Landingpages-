# Prompt Regression Guard

<!-- Badges já preenchidos com o repositório real. -->
![Evals](https://github.com/erinayafuso/prompt-regression-guard/actions/workflows/evals.yml/badge.svg)
![License](https://img.shields.io/badge/license-PolyForm%20Noncommercial-orange)
![Python](https://img.shields.io/badge/python-3.11%2B-blue)

📊 **[Ver relatório de evals ao vivo](https://erinayafuso.github.io/prompt-regression-guard/)**

🌸 **[Testar o app interativo](https://prompt-regression-guard.streamlit.app/)**

Framework de **avaliação (evals) e detecção de regressão** para prompts que rodam
na Anthropic API. Roda como uma suíte de testes: define casos, aplica avaliadores,
mede qualidade + custo em tokens e **quebra o CI (exit code ≠ 0) quando o prompt
regride** abaixo de um limiar.

Projetado para **funcionar 100% offline e de graça** via provider mock e cassetes
(record/replay), então você demonstra o projeto sem gastar um token.

## Por que este projeto

Trocar de modelo, ajustar temperatura ou reescrever um prompt são mudanças que
podem silenciosamente degradar 20% dos casos de uso. Este framework transforma
"eu acho que melhorou" em um número medido e versionável. Demonstra as quatro
competências mais cobradas em engenharia de IA: **evals, observabilidade,
controle de custo e integração CI/CD**.

## Arquitetura

```
prompt-regression-guard/
├── evalsuite/
│   ├── models.py            # Contratos Pydantic v2 (Suite, TestCase, Report...)
│   ├── config.py            # Settings via .env (Pydantic Settings)
│   ├── errors.py            # Exceções customizadas granulares
│   ├── loader.py            # Carrega/valida suítes YAML|JSON
│   ├── runner.py            # Orquestração async (asyncio + Semaphore)
│   ├── report.py            # Relatório terminal (rich) + HTML autocontido
│   ├── cli.py               # CLI Typer (run/show) com exit code semântico
│   ├── providers/
│   │   ├── base.py          # Protocol Provider (inversão de dependência)
│   │   ├── mock.py          # MockProvider + CassetteProvider (record/replay)
│   │   └── anthropic.py     # Provider real (SDK importado lazy)
│   └── evaluators/
│       ├── assertion.py     # contains / regex / json_valid (determinístico)
│       ├── semantic.py      # embeddings locais ou fallback léxico
│       └── judge.py         # LLM-as-judge + fallback heurístico offline
├── suites/example.yaml      # Suíte de exemplo (3 estratégias)
├── tests/                   # Testes pytest (rodam em modo mock)
└── .github/workflows/       # CI que executa a suíte
```

## Instalação

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"          # núcleo + testes (offline, leve)
# opcionais:
pip install -e ".[live]"         # SDK anthropic p/ modo live/record
pip install -e ".[semantic]"     # embeddings locais p/ avaliador semântico
```

## Uso (Claude Code / CLI)

```bash
# 1. Validar a suíte sem chamar provider
prg show suites/example.yaml

# 2. Rodar offline e grátis (modo mock) + gerar HTML
prg run suites/example.yaml --mode mock --html report.html

# 3. Gravar cassetes uma vez com API real (precisa de key)
export PRG_ANTHROPIC_API_KEY=sk-ant-...
prg run suites/example.yaml --mode record

# 4. Depois, reproduzir de graça para sempre
prg run suites/example.yaml --mode replay --html report.html
```

O comando `run` retorna **exit code 0** se o score geral ≥ `pass_threshold`, e
**1** se houve regressão — é isso que integra com qualquer CI.

## Modos de execução

| Modo     | Rede | Custo | Uso                                            |
|----------|------|-------|------------------------------------------------|
| `mock`   | não  | zero  | Desenvolvimento e CI usando `mock_response`.    |
| `replay` | não  | zero  | Reproduz respostas reais gravadas em cassetes. |
| `live`   | sim  | tokens| Chamada real, sem persistir.                   |
| `record` | sim  | tokens| Chamada real + grava cassetes para replay.     |

## Estendendo

- **Novo avaliador**: implemente `Evaluator` e registre em `evaluators/__init__.py`.
- **Novo provider**: implemente o `Provider` Protocol; o runner não muda.
- **Embeddings reais**: instale o extra `semantic`; o avaliador troca sozinho.
```
