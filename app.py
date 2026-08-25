"""Interface web (Streamlit) do Prompt Regression Guard — tema Miyabi 雅.

Rode com:  streamlit run app.py

A pessoa abre, cola ou edita a suíte e clica em "Rodar avaliação"
(modo mock, offline e grátis). O placar aparece com a identidade da marca.
"""

from __future__ import annotations

import asyncio
from pathlib import Path

import streamlit as st

from evalsuite.config import Settings
from evalsuite.errors import EvalSuiteError
from evalsuite.loader import parse_suite
from evalsuite.report import render_html
from evalsuite.runner import run_suite

st.set_page_config(page_title="Miyabi · Prompt Regression Guard", page_icon="雅", layout="centered")

# Paleta Miyabi
WASHI = "#F9F8F6"
SUMI = "#1A1918"
KUMO = "#EBE7E0"
KIN = "#C5A059"
MATSU = "#5C6B57"

# Identidade visual: tipografia serifada japonesa + assinatura 雅 + fio dourado.
st.markdown(
    f"""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Shippori+Mincho:wght@500;700&family=Zen+Kaku+Gothic+New:wght@400;500&display=swap');

    .stApp {{ background: {WASHI}; }}
    html, body, [data-testid="stAppViewContainer"] * {{
        font-family: 'Zen Kaku Gothic New', sans-serif;
        color: {SUMI};
    }}
    h1, h2, h3, .miyabi-mark {{ font-family: 'Shippori Mincho', serif; }}

    /* Cabeçalho de marca */
    .miyabi-head {{ text-align: center; padding: 1.2rem 0 0.4rem; }}
    .miyabi-mark {{
        font-size: 3.4rem; font-weight: 700; color: {SUMI};
        line-height: 1; letter-spacing: .1rem;
    }}
    .miyabi-name {{
        font-family: 'Shippori Mincho', serif; font-size: 1.05rem;
        letter-spacing: .45rem; text-transform: uppercase; color: {MATSU};
        margin-top: .35rem;
    }}
    .miyabi-rule {{
        width: 64px; height: 2px; margin: .9rem auto 0;
        background: {KIN};
    }}
    .miyabi-sub {{ text-align: center; color: {MATSU}; margin: .3rem 0 1.4rem; }}

    /* Botão de ação em dourado kin */
    .stButton > button {{
        background: {KIN}; color: {WASHI}; border: none;
        border-radius: 4px; font-weight: 500; letter-spacing: .02rem;
    }}
    .stButton > button:hover {{ background: #b08e47; color: {WASHI}; }}

    /* Verdito */
    .verdict {{ padding: .5rem 1rem; border-radius: 4px; font-weight: 700;
        display: inline-block; font-family: 'Shippori Mincho', serif; }}
    .verdict.ok {{ background: {MATSU}; color: {WASHI}; }}
    .verdict.no {{ background: #9b4a3b; color: {WASHI}; }}
    </style>
    """,
    unsafe_allow_html=True,
)

# Assinatura da marca no topo.
st.markdown(
    """
    <div class="miyabi-head">
      <div class="miyabi-mark">雅</div>
      <div class="miyabi-name">Miyabi</div>
      <div class="miyabi-rule"></div>
    </div>
    <div class="miyabi-sub">Prompt Regression Guard — avaliação de prompts, offline e sem custo</div>
    """,
    unsafe_allow_html=True,
)

# Suíte pré-carregada como ponto de partida.
_DEFAULT_SUITE = Path("suites/example.yaml")
_EXAMPLE_TEXT = (
    _DEFAULT_SUITE.read_text(encoding="utf-8")
    if _DEFAULT_SUITE.exists()
    else "name: minha-suite\nmodel: claude-sonnet-4-5\ncases: []\n"
)

suite_text = st.text_area("Suíte de testes (YAML)", value=_EXAMPLE_TEXT, height=320)

if st.button("Rodar avaliação", type="primary"):
    try:
        suite = parse_suite(suite_text, fmt="yaml")
        report = asyncio.run(run_suite(suite, mode="mock", settings=Settings()))
    except EvalSuiteError as exc:
        st.error(f"Não foi possível avaliar: {exc}")
        st.stop()

    col1, col2, col3 = st.columns(3)
    col1.metric("Score geral", f"{report.overall_score:.0%}")
    col2.metric("Casos aprovados", f"{report.passed_count}/{len(report.case_results)}")
    col3.metric("Tokens", report.total_tokens)

    if report.suite_passed:
        st.markdown(
            f'<span class="verdict ok">APROVADA · limiar {report.pass_threshold:.0%}</span>',
            unsafe_allow_html=True,
        )
    else:
        st.markdown(
            f'<span class="verdict no">REGRESSÃO · limiar {report.pass_threshold:.0%}</span>',
            unsafe_allow_html=True,
        )

    st.markdown("")
    st.dataframe(
        [
            {
                "Caso": c.case_id,
                "Status": "PASS" if c.passed else "FAIL",
                "Score": round(c.weighted_score, 2),
                "Tokens": c.response.usage.total_tokens,
            }
            for c in report.case_results
        ],
        use_container_width=True,
        hide_index=True,
    )

    html_path = render_html(report, "web_report.html")
    st.download_button(
        "Baixar relatório",
        data=Path(html_path).read_text(encoding="utf-8"),
        file_name="report.html",
        mime="text/html",
    )
