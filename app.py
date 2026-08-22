"""Interface web (Streamlit) do Prompt Regression Guard.

Rode com:  streamlit run app.py

Fluxo: cadastro/login → cole ou edite a suíte → clique em "Rodar avaliação"
(modo mock, offline e grátis) → veja o placar colorido e baixe o relatório HTML.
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
from evalsuite.webapp import auth

st.set_page_config(page_title="Prompt Regression Guard", page_icon="🛡️", layout="centered")

# Suíte pré-carregada para o usuário ter um ponto de partida.
_DEFAULT_SUITE = Path("suites/example.yaml")
_EXAMPLE_TEXT = (
    _DEFAULT_SUITE.read_text(encoding="utf-8")
    if _DEFAULT_SUITE.exists()
    else "name: minha-suite\nmodel: claude-sonnet-4-5\ncases: []\n"
)


def _auth_screen() -> None:
    """Tela de entrada: abas de Login e Cadastro."""
    st.title("🛡️ Prompt Regression Guard")
    st.caption("Controle de qualidade automático para prompts de IA.")

    tab_login, tab_signup = st.tabs(["Entrar", "Criar conta"])

    with tab_login:
        email = st.text_input("E-mail", key="login_email")
        pwd = st.text_input("Senha", type="password", key="login_pwd")
        if st.button("Entrar", key="btn_login", type="primary"):
            ok, msg = auth.login(email, pwd)
            if ok:
                st.session_state["user"] = email.strip().lower()
                st.rerun()
            else:
                st.error(msg)

    with tab_signup:
        email = st.text_input("E-mail", key="su_email")
        pwd = st.text_input("Senha (mín. 8 caracteres)", type="password", key="su_pwd")
        if st.button("Criar conta", key="btn_signup"):
            ok, msg = auth.signup(email, pwd)
            st.success(msg) if ok else st.error(msg)


def _app_screen() -> None:
    """Tela principal (usuário autenticado): editor + botão + resultados."""
    with st.sidebar:
        st.write(f"👤 {st.session_state['user']}")
        if st.button("Sair"):
            st.session_state.pop("user", None)
            st.rerun()

    st.title("🛡️ Avaliar prompts")
    st.caption("Modo mock: roda offline, sem custo de API.")

    suite_text = st.text_area("Suíte de testes (YAML)", value=_EXAMPLE_TEXT, height=320)

    if st.button("▶ Rodar avaliação", type="primary"):
        try:
            suite = parse_suite(suite_text, fmt="yaml")
            report = asyncio.run(run_suite(suite, mode="mock", settings=Settings()))
        except EvalSuiteError as exc:
            st.error(f"Erro: {exc}")
            return

        # Placar resumido em métricas grandes.
        col1, col2, col3 = st.columns(3)
        col1.metric("Score geral", f"{report.overall_score:.0%}")
        col2.metric("Casos aprovados", f"{report.passed_count}/{len(report.case_results)}")
        col3.metric("Tokens", report.total_tokens)

        if report.suite_passed:
            st.success(f"APROVADA (limiar {report.pass_threshold:.0%})")
        else:
            st.error(f"REPROVADA (limiar {report.pass_threshold:.0%}) — regressão detectada")

        # Tabela por caso.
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

        # Download do relatório HTML autocontido.
        html_path = render_html(report, "web_report.html")
        st.download_button(
            "⬇ Baixar relatório HTML",
            data=Path(html_path).read_text(encoding="utf-8"),
            file_name="report.html",
            mime="text/html",
        )


def main() -> None:
    if "user" in st.session_state:
        _app_screen()
    else:
        _auth_screen()


main()
