import pytest

from tests.banco_local import validar_url_de_teste


@pytest.mark.parametrize(
    "url",
    [
        None,
        "",
        "postgresql+psycopg://u:s@db.exemplo.com:5432/quest_test",
        "postgresql+psycopg://u:s@localhost:5432/quest_test?host=db.exemplo.com",
        "postgresql+psycopg://u:s@localhost:5432/producao",
        "postgresql://u:s@localhost:5432/quest_test",
    ],
)
def test_recusa_banco_que_nao_seja_local_de_teste(url):
    with pytest.raises(RuntimeError):
        validar_url_de_teste(url)


@pytest.mark.parametrize("host", ["localhost", "127.0.0.1", "[::1]"])
def test_aceita_banco_local_de_teste(host):
    url = f"postgresql+psycopg://u:s@{host}:5432/quest_test"
    assert validar_url_de_teste(url) == url
