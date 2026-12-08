"""O banco novo precisa recusar dados inválidos mesmo que um bug passe pela API."""

import pytest
from sqlalchemy import inspect, text
from sqlalchemy.exc import IntegrityError

from app.db.database import engine


@pytest.mark.parametrize(
    "comando",
    [
        "UPDATE users SET creditos_lazer = -1",
        "UPDATE users SET xp_total = -1",
        "UPDATE users SET nome = '   '",
        "UPDATE atributos SET xp = -1",
        "UPDATE atributos SET nome = ''",
        "UPDATE atributos SET nome = 'código' WHERE nome = 'Físico'",
        "UPDATE recompensas SET custo_creditos = 0",
        "UPDATE recompensas SET titulo = ' '",
        "INSERT INTO quests (user_id, atributo_id, titulo, dificuldade, status, recompensa_xp, recompensa_creditos) "
        "VALUES (1, 1, 'abc', 'FACIL', 'PENDENTE', 0, 0)",
        "INSERT INTO quests (user_id, atributo_id, titulo, dificuldade, status, recompensa_xp, recompensa_creditos) "
        "VALUES (1, 1, '', 'FACIL', 'PENDENTE', 10, 0)",
        "INSERT INTO historico_xp (user_id, xp_ganho, creditos_ganhos, descricao) VALUES (1, -5, 0, 'x')",
    ],
)
def test_banco_recusa_dado_invalido(cliente, comando):
    with pytest.raises(IntegrityError), engine.begin() as conexao:
        conexao.execute(text(comando))


def test_chaves_estrangeiras_do_historico_tem_indice(cliente):
    colunas = [tuple(i["column_names"]) for i in inspect(engine).get_indexes("historico_xp")]
    assert ("quest_id",) in colunas
    assert ("atributo_id",) in colunas


def test_chave_primaria_nao_tem_indice_duplicado(cliente):
    inspetor = inspect(engine)
    for tabela in inspetor.get_table_names():
        for indice in inspetor.get_indexes(tabela):
            assert indice["column_names"] != ["id"], indice["name"]
