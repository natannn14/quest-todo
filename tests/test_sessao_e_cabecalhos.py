"""Sessão forjada ou vencida, cabeçalhos de segurança e IP do rate limit."""

import base64
import hashlib
import hmac
import json
import time

import pytest

from app.core.config import settings
from tests.conftest import EMAIL, SENHA


def b64(dados: bytes) -> str:
    return base64.urlsafe_b64encode(dados).rstrip(b"=").decode()


def montar_token(chave: str, expira_em: int) -> str:
    """Monta o cookie por fora da aplicação, no formato payload.assinatura."""
    conteudo = b64(json.dumps({"sub": EMAIL, "exp": expira_em}).encode())
    return f"{conteudo}.{b64(hmac.new(chave.encode(), conteudo.encode(), hashlib.sha256).digest())}"


@pytest.mark.parametrize(
    "chave, validade, esperado",
    [
        (None, 600, 200),  # controle: assinado com a chave certa e no prazo
        ("outra-chave-qualquer-com-mais-de-32-caracteres", 600, 401),
        (None, -10, 401),
    ],
    ids=["valido", "assinatura-forjada", "vencido"],
)
def test_so_aceita_token_assinado_pela_aplicacao_e_no_prazo(cliente, chave, validade, esperado):
    token = montar_token(chave or settings.AUTH_SECRET_KEY, int(time.time()) + validade)
    resposta = cliente.get("/api/perfil", headers={"Cookie": f"quest_sessao={token}"})
    assert resposta.status_code == esperado


@pytest.mark.parametrize("rota", ["/", "/api/health", "/api/perfil"])
def test_respostas_levam_os_cabecalhos_de_seguranca(cliente, rota):
    cabecalhos = cliente.get(rota).headers
    assert cabecalhos["x-content-type-options"] == "nosniff"
    assert cabecalhos["x-frame-options"] == "DENY"
    assert cabecalhos["referrer-policy"] == "strict-origin-when-cross-origin"
    if rota.startswith("/api"):
        assert cabecalhos["cache-control"] == "no-store"


def tentar_login(cliente, encaminhado: str) -> int:
    return cliente.post(
        "/api/auth/login",
        json={"email": EMAIL, "senha": "senha-errada"},
        headers={"X-Forwarded-For": encaminhado},
    ).status_code


def test_sem_proxy_confiavel_trocar_o_x_forwarded_for_nao_escapa_do_limite(cliente):
    status = [tentar_login(cliente, f"10.0.0.{n}") for n in range(6)]
    assert status == [401] * 5 + [429]


def test_com_um_proxy_vale_o_ip_que_o_proxy_acrescentou(cliente, monkeypatch):
    monkeypatch.setattr(settings, "TRUSTED_PROXY_HOPS", 1)
    status = [tentar_login(cliente, f"10.0.0.{n}, 203.0.113.7") for n in range(6)]
    assert status == [401] * 5 + [429]
    # Outro cliente real continua podendo tentar
    assert cliente.post(
        "/api/auth/login",
        json={"email": EMAIL, "senha": SENHA},
        headers={"X-Forwarded-For": "203.0.113.8"},
    ).status_code == 200


# Um Host malformado já fez o Starlette informar um caminho diferente do realmente pedido
# (GHSA-86qp-5c8j-p5mr): os middlewares precisam decidir pelo caminho que o roteador usa.
HOST_MALFORMADO = {"Host": "exemplo/outro?x="}


@pytest.mark.parametrize("metodo, rota", [("get", "/api/perfil"), ("post", "/api/perfil/reset"), ("get", "/api/quests")])
def test_host_malformado_nao_contorna_o_login(cliente, metodo, rota):
    assert getattr(cliente, metodo)(rota, headers=HOST_MALFORMADO).status_code == 401


def test_host_malformado_nao_contorna_o_limite_de_login(cliente):
    errado = {"email": EMAIL, "senha": "senha-errada"}
    status = [cliente.post("/api/auth/login", json=errado, headers=HOST_MALFORMADO).status_code for _ in range(6)]
    assert status == [401] * 5 + [429]
