import pytest

from tests.conftest import EMAIL, SENHA


@pytest.mark.parametrize(
    "email, senha",
    [(EMAIL, "senha-errada"), ("outra@example.com", SENHA)],
)
def test_login_errado_responde_401_sem_criar_sessao(cliente, email, senha):
    resposta = cliente.post("/api/auth/login", json={"email": email, "senha": senha})
    assert resposta.status_code == 401
    assert resposta.json() == {"detail": "E-mail ou senha inválidos."}
    assert "set-cookie" not in resposta.headers


@pytest.mark.parametrize(
    "metodo, rota",
    [
        ("get", "/api/perfil"),
        ("get", "/api/quests"),
        ("get", "/api/recompensas"),
        ("get", "/api/historico"),
        ("get", "/api/atributos"),
        ("get", "/api/ranking"),
        ("get", "/api/auth/me"),
        ("post", "/api/quests"),
        ("post", "/api/perfil/reset"),
        ("patch", "/api/quests/1/concluir"),
        ("delete", "/api/quests/1"),
        ("get", "/api/rota-que-nao-existe"),
    ],
)
def test_rota_sem_sessao_responde_401(cliente, metodo, rota):
    assert getattr(cliente, metodo)(rota).status_code == 401


def test_login_cria_cookie_protegido_e_logout_o_remove(cliente):
    resposta = cliente.post("/api/auth/login", json={"email": EMAIL, "senha": SENHA})
    cookie = resposta.headers["set-cookie"].lower()
    assert "httponly" in cookie and "samesite=lax" in cookie
    assert cliente.get("/api/perfil").status_code == 200

    assert cliente.post("/api/auth/logout").status_code == 204
    assert cliente.get("/api/perfil").status_code == 401
