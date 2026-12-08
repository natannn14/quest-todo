"""Entradas inválidas precisam ser recusadas (422), nunca gravadas nem virar erro 500."""

import pytest

from tests.conftest import criar_quest


@pytest.mark.parametrize(
    "metodo, rota, corpo",
    [
        ("post", "/api/quests", {"titulo": "    ", "atributo_id": 1}),
        ("post", "/api/atributos", {"nome": "    "}),
        ("post", "/api/recompensas", {"titulo": "   ", "custo_creditos": 10}),
        ("patch", "/api/perfil", {"nome": "   "}),
        ("post", "/api/quests", {"titulo": " a ", "atributo_id": 1}),
    ],
)
def test_texto_so_com_espacos_e_recusado(logado, metodo, rota, corpo):
    resposta = getattr(logado, metodo)(rota, json=corpo)
    assert resposta.status_code == 422, resposta.text


def test_edicao_nao_aceita_titulo_so_com_espacos(logado):
    quest = criar_quest(logado)
    resposta = logado.patch(f"/api/quests/{quest['id']}", json={"titulo": "    "})
    assert resposta.status_code == 422


def test_espacos_nas_pontas_sao_removidos(logado):
    quest = criar_quest(logado, titulo="  Estudar sub-redes  ", descricao="   ")
    assert quest["titulo"] == "Estudar sub-redes"
    assert quest["descricao"] is None


@pytest.mark.parametrize(
    "metodo, rota",
    [
        ("patch", "/api/quests/99999999999/concluir"),
        ("delete", "/api/quests/99999999999"),
        ("delete", "/api/atributos/99999999999"),
        ("post", "/api/recompensas/99999999999/resgatar"),
        ("delete", "/api/recompensas/99999999999"),
        ("get", "/api/quests?atributo_id=99999999999"),
    ],
)
def test_id_maior_que_o_inteiro_do_banco_e_recusado(logado, metodo, rota):
    assert getattr(logado, metodo)(rota).status_code == 422


@pytest.mark.parametrize(
    "rota, corpo",
    [
        ("/api/quests", {"titulo": "abc", "atributo_id": 99999999999}),
        ("/api/quests", {"titulo": "ab\u0000c", "atributo_id": 1}),
        ("/api/quests", {"titulo": "abc", "descricao": "a\u0000", "atributo_id": 1}),
        ("/api/atributos", {"nome": "ab\u0000"}),
        ("/api/recompensas", {"titulo": "ab\u0000", "custo_creditos": 10}),
    ],
)
def test_valores_que_o_banco_nao_aceita_sao_recusados(logado, rota, corpo):
    assert logado.post(rota, json=corpo).status_code == 422


@pytest.mark.parametrize("cookie", [b"quest_sessao=\xe9\xe9.abc", b"quest_sessao=abc.\xe9", b"quest_sessao=abc.def"])
def test_cookie_adulterado_recebe_401(cliente, cookie):
    resposta = cliente.get("/api/perfil", headers={"Cookie": cookie})
    assert resposta.status_code == 401
