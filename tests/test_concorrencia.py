"""
Concorrência: toda operação que lê e depois altera o progresso precisa esperar
a trava (SELECT ... FOR UPDATE) na linha do usuário.
"""

import threading
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager

import pytest
from sqlalchemy import func, select

from app.db.database import SessionLocal
from app.db.models import Atributo
from app.routers.perfil import _get_current_user
from tests.conftest import criar_quest


@contextmanager
def usuario_travado():
    """Simula outra transação em andamento segurando a linha do usuário."""
    db = SessionLocal()
    try:
        _get_current_user(db, lock=True)
        yield
    finally:
        db.rollback()
        db.close()


def assert_espera_a_trava(requisicao) -> int:
    resultado = []
    with usuario_travado():
        thread = threading.Thread(target=lambda: resultado.append(requisicao().status_code))
        thread.start()
        thread.join(timeout=1)
        terminou_sem_esperar = not thread.is_alive()
    thread.join(timeout=10)
    assert not terminou_sem_esperar, f"respondeu {resultado} sem esperar a trava"
    return resultado[0]


def test_excluir_quest_espera_a_conclusao_em_andamento(logado):
    quest = criar_quest(logado)
    assert assert_espera_a_trava(lambda: logado.delete(f"/api/quests/{quest['id']}")) == 204


def test_excluir_recompensa_espera_o_resgate_em_andamento(logado):
    recompensa = logado.get("/api/recompensas").json()[0]
    assert assert_espera_a_trava(lambda: logado.delete(f"/api/recompensas/{recompensa['id']}")) == 204


def em_paralelo(requisicao, vezes=10) -> list[int]:
    with ThreadPoolExecutor(max_workers=vezes) as executor:
        return sorted(executor.map(lambda _: requisicao().status_code, range(vezes)))


def test_criacoes_simultaneas_nao_duplicam_atributo(logado):
    assert em_paralelo(lambda: logado.post("/api/atributos", json={"nome": "Redes"})) == [201] + [409] * 9
    with SessionLocal() as db:
        assert db.scalar(select(func.count()).select_from(Atributo).where(Atributo.nome == "Redes")) == 1


def test_conclusoes_simultaneas_dao_xp_uma_unica_vez(logado):
    quest = criar_quest(logado)
    status = em_paralelo(lambda: logado.patch(f"/api/quests/{quest['id']}/concluir"))
    assert status == [200] + [409] * 9
    assert logado.get("/api/perfil").json()["xp_total"] == quest["recompensa_xp"]


@pytest.mark.parametrize("rodada", range(3))
def test_excluir_e_concluir_ao_mesmo_tempo_nunca_da_500(logado, rodada):
    quest = criar_quest(logado)
    with ThreadPoolExecutor(max_workers=2) as executor:
        concluir = executor.submit(logado.patch, f"/api/quests/{quest['id']}/concluir")
        excluir = executor.submit(logado.delete, f"/api/quests/{quest['id']}")
    assert concluir.result().status_code in (200, 404)
    assert excluir.result().status_code == 204


def test_excluir_atributo_e_criar_quest_nele_nunca_da_500(logado):
    for rodada in range(8):
        atributo = logado.post("/api/atributos", json={"nome": f"Corrida {rodada}"}).json()["id"]
        with ThreadPoolExecutor(max_workers=2) as executor:
            criar = executor.submit(logado.post, "/api/quests", json={"titulo": "abc", "atributo_id": atributo})
            excluir = executor.submit(logado.delete, f"/api/atributos/{atributo}")
        # Ou a quest chega primeiro e a exclusão é recusada, ou o atributo some e a quest não é criada
        assert (criar.result().status_code, excluir.result().status_code) in [(201, 409), (404, 204)]


def test_resgate_espera_outra_alteracao_do_saldo(logado):
    # Sem saldo de propósito: sem a trava, a resposta 400 sairia na hora
    item = logado.get("/api/recompensas").json()[0]
    assert assert_espera_a_trava(lambda: logado.post(f"/api/recompensas/{item['id']}/resgatar")) == 400


def test_edicao_espera_a_conclusao_em_andamento(logado):
    quest = criar_quest(logado)
    rota = f"/api/quests/{quest['id']}"
    assert assert_espera_a_trava(lambda: logado.patch(rota, json={"titulo": "Novo título"})) == 200


def test_reset_espera_a_alteracao_em_andamento(logado):
    # Personagem zerado: o reset não grava na linha do usuário, só a trava o faz esperar
    assert assert_espera_a_trava(lambda: logado.post("/api/perfil/reset")) == 200


def test_resgates_simultaneos_gastam_o_saldo_uma_unica_vez(logado):
    quest = criar_quest(logado, dificuldade="Média", recompensa_creditos=30)
    logado.patch(f"/api/quests/{quest['id']}/concluir")
    item = logado.get("/api/recompensas").json()[0]  # custa 30

    assert em_paralelo(lambda: logado.post(f"/api/recompensas/{item['id']}/resgatar")) == [200] + [400] * 9
    assert logado.get("/api/perfil").json()["creditos_lazer"] == 0
