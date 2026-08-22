"""Autenticação simples para o app web (cadastro + login).

ATENÇÃO: isto é autenticação de nível DEMONSTRAÇÃO para portfólio. As senhas
são guardadas com hash bcrypt (nunca em texto puro) num arquivo JSON local.
Para produção real, use um provedor de identidade dedicado (Auth0, Cognito,
Firebase Auth, etc.) — não reinvente autenticação séria.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import bcrypt

_USERS_FILE = Path(".users.json")
_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _load_users() -> dict[str, str]:
    """Lê o mapa {email: hash} do disco (vazio se não existir)."""
    if not _USERS_FILE.exists():
        return {}
    try:
        return json.loads(_USERS_FILE.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return {}


def _save_users(users: dict[str, str]) -> None:
    _USERS_FILE.write_text(json.dumps(users, indent=2), encoding="utf-8")


def signup(email: str, password: str) -> tuple[bool, str]:
    """Cadastra um novo usuário. Retorna (sucesso, mensagem)."""
    email = email.strip().lower()
    if not _EMAIL_RE.match(email):
        return False, "E-mail inválido."
    if len(password) < 8:
        return False, "A senha precisa ter ao menos 8 caracteres."
    users = _load_users()
    if email in users:
        return False, "Este e-mail já está cadastrado."
    hashed = bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt())
    users[email] = hashed.decode("utf-8")
    _save_users(users)
    return True, "Cadastro realizado! Agora é só entrar."


def login(email: str, password: str) -> tuple[bool, str]:
    """Valida credenciais. Retorna (sucesso, mensagem)."""
    email = email.strip().lower()
    users = _load_users()
    stored = users.get(email)
    if stored is None:
        return False, "E-mail ou senha incorretos."
    if not bcrypt.checkpw(password.encode("utf-8"), stored.encode("utf-8")):
        return False, "E-mail ou senha incorretos."
    return True, "Bem-vindo(a) de volta!"
