from tests.conftest import EMAIL, SENHA, criar_quest


def test_sexta_tentativa_de_login_no_minuto_e_bloqueada(cliente):
    errado = {"email": EMAIL, "senha": "senha-errada"}
    status = [cliente.post("/api/auth/login", json=errado).status_code for _ in range(5)]
    assert status == [401] * 5

    # Nem a senha certa passa depois do limite
    bloqueada = cliente.post("/api/auth/login", json={"email": EMAIL, "senha": SENHA})
    assert bloqueada.status_code == 429
    assert 1 <= int(bloqueada.headers["retry-after"]) <= 60


def test_escritas_sao_limitadas_a_60_por_minuto_mas_leituras_nao(logado):
    quest = criar_quest(logado)  # 1ª escrita (o login tem limite próprio)
    rota = f"/api/quests/{quest['id']}"
    status = [logado.patch(rota, json={}).status_code for _ in range(59)]
    assert status == [200] * 59

    assert logado.patch(rota, json={}).status_code == 429
    assert logado.get("/api/quests").status_code == 200
