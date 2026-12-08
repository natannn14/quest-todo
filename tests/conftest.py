"""
Configuração dos testes. As variáveis de ambiente são definidas ANTES de importar a aplicação,
porque app/core/config.py as lê na importação. Elas têm prioridade sobre um eventual .env.
"""

import os

import pytest

from tests.banco_local import validar_url_de_teste

URL_TESTE = validar_url_de_teste(os.environ.get("TEST_DATABASE_URL"))

# O libpq também lê estas variáveis, que poderiam desviar a conexão para outro servidor
for variavel in ("PGHOST", "PGHOSTADDR", "PGSERVICE", "PGSERVICEFILE"):
    os.environ.pop(variavel, None)

EMAIL = "demo@example.com"
SENHA = "senha-ficticia-123"

os.environ.update(
    {
        "DATABASE_URL": URL_TESTE,
        "APP_ENV": "development",
        "AUTH_EMAIL": EMAIL,
        "AUTH_PASSWORD": SENHA,
        "AUTH_SECRET_KEY": "chave-ficticia-usada-somente-nos-testes-0123456789",
        "AUTH_SESSAO_HORAS": "1",
        "COOKIE_SECURE": "false",
        "RATE_LIMIT_LOGIN_POR_MINUTO": "5",
        "RATE_LIMIT_ESCRITA_POR_MINUTO": "60",
        "TRUSTED_PROXY_HOPS": "0",
    }
)

from fastapi.testclient import TestClient  # noqa: E402

from app.core.seguranca import limite_escrita, limite_login  # noqa: E402
from app.db.database import Base, engine  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture
def cliente():
    """API com banco zerado (o lifespan recria as tabelas e o seed) e rate limit limpo."""
    Base.metadata.drop_all(bind=engine)
    limite_login.limpar()
    limite_escrita.limpar()
    with TestClient(app) as teste:
        yield teste


@pytest.fixture
def logado(cliente):
    resposta = cliente.post("/api/auth/login", json={"email": EMAIL, "senha": SENHA})
    assert resposta.status_code == 200
    return cliente


def criar_quest(cliente, titulo="Estudar redes", **campos) -> dict:
    atributo_id = cliente.get("/api/atributos").json()[0]["id"]
    resposta = cliente.post("/api/quests", json={"titulo": titulo, "atributo_id": atributo_id, **campos})
    assert resposta.status_code == 201, resposta.text
    return resposta.json()
