"""A API não pode iniciar com a senha ou a chave que estão publicadas no .env.example."""

from pathlib import Path

import pytest
from pydantic import ValidationError

from app.core.config import Settings

EXEMPLO = dict(
    linha.split("=", 1)
    for linha in (Path(__file__).parents[1] / ".env.example").read_text(encoding="utf-8").splitlines()
    if "=" in linha and not linha.startswith("#")
)
PROPRIOS = {
    "AUTH_EMAIL": "demo@example.com",
    "AUTH_PASSWORD": "minha-senha-ficticia",
    "AUTH_SECRET_KEY": "k" * 48,
}


def configurar(**valores) -> Settings:
    return Settings(_env_file=None, **{**PROPRIOS, **valores})


@pytest.mark.parametrize("variavel", ["AUTH_PASSWORD", "AUTH_SECRET_KEY"])
def test_recusa_o_valor_do_env_example(variavel):
    with pytest.raises(ValidationError, match=f"{variavel} ainda é o valor de exemplo"):
        configurar(**{variavel: EXEMPLO[variavel]})


@pytest.mark.parametrize("variavel", ["AUTH_PASSWORD", "AUTH_SECRET_KEY"])
def test_aceita_valor_proprio_mesmo_parecido_com_o_exemplo(variavel):
    valor = EXEMPLO[variavel] + "-meu"
    assert getattr(configurar(**{variavel: valor}), variavel) == valor


def test_email_de_exemplo_continua_aceito():
    assert configurar(AUTH_EMAIL=EXEMPLO["AUTH_EMAIL"]).AUTH_EMAIL == EXEMPLO["AUTH_EMAIL"]
