from tests.conftest import criar_quest


def perfil(cliente) -> dict:
    return cliente.get("/api/perfil").json()


def test_concluir_quest_credita_xp_creditos_e_historico(logado):
    quest = criar_quest(logado, dificuldade="Difícil")
    resposta = logado.patch(f"/api/quests/{quest['id']}/concluir")

    assert resposta.status_code == 200
    assert resposta.json()["subiu_nivel_usuario"] is True
    atual = perfil(logado)
    assert (atual["xp_total"], atual["nivel"], atual["creditos_lazer"]) == (100, 2, 60)
    assert len(logado.get("/api/historico").json()) == 1


def test_concluir_a_mesma_quest_duas_vezes_nao_credita_de_novo(logado):
    quest = criar_quest(logado)
    rota = f"/api/quests/{quest['id']}/concluir"
    assert logado.patch(rota).status_code == 200

    segunda = logado.patch(rota)
    assert segunda.status_code == 409
    atual = perfil(logado)
    assert (atual["xp_total"], atual["creditos_lazer"]) == (50, 25)
    assert len(logado.get("/api/historico").json()) == 1


def test_resgate_sem_creditos_e_recusado_e_nada_muda(logado):
    item = logado.get("/api/recompensas").json()[0]
    resposta = logado.post(f"/api/recompensas/{item['id']}/resgatar")

    assert resposta.status_code == 400
    assert "Saldo insuficiente" in resposta.json()["detail"]
    assert perfil(logado)["creditos_lazer"] == 0
    assert logado.get("/api/recompensas").json()[0]["vezes_resgatada"] == 0


def test_resgate_com_saldo_desconta_os_creditos(logado):
    quest = criar_quest(logado, dificuldade="Difícil")  # rende 60 créditos
    logado.patch(f"/api/quests/{quest['id']}/concluir")
    item = logado.get("/api/recompensas").json()[0]  # a mais barata: 30

    resposta = logado.post(f"/api/recompensas/{item['id']}/resgatar")
    assert resposta.status_code == 200
    assert resposta.json()["saldo_restante"] == 30


def test_reset_zera_o_progresso_e_preserva_quests_pendentes(logado):
    concluida = criar_quest(logado, titulo="Concluída")
    criar_quest(logado, titulo="Pendente")
    logado.patch(f"/api/quests/{concluida['id']}/concluir")

    resposta = logado.post("/api/perfil/reset", json={"limpar_quests_concluidas": True})
    assert resposta.status_code == 200
    assert (resposta.json()["xp_total"], resposta.json()["creditos_lazer"]) == (0, 0)
    assert [q["titulo"] for q in logado.get("/api/quests").json()] == ["Pendente"]
    assert logado.get("/api/historico").json() == []


def test_quest_concluida_nao_pode_ser_editada(logado):
    quest = criar_quest(logado)
    logado.patch(f"/api/quests/{quest['id']}/concluir")

    resposta = logado.patch(f"/api/quests/{quest['id']}", json={"recompensa_xp": 5000})
    assert resposta.status_code == 409
    assert logado.get("/api/quests").json()[0]["recompensa_xp"] == 50


def test_atributo_com_quests_nao_pode_ser_excluido(logado):
    quest = criar_quest(logado)
    resposta = logado.delete(f"/api/atributos/{quest['atributo_id']}")

    assert resposta.status_code == 409
    assert "quests vinculadas" in resposta.json()["detail"]


def test_mudar_a_dificuldade_recalcula_as_recompensas(logado):
    quest = criar_quest(logado)  # Média: 50 XP e 25 créditos
    editada = logado.patch(f"/api/quests/{quest['id']}", json={"dificuldade": "Difícil"}).json()
    assert (editada["recompensa_xp"], editada["recompensa_creditos"]) == (100, 60)
