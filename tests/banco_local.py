"""
Trava de segurança dos testes: eles APAGAM todas as tabelas, então só rodam
contra um PostgreSQL local cujo nome de banco contenha "test".
"""

from sqlalchemy.engine import make_url

HOSTS_LOCAIS = {"localhost", "127.0.0.1", "::1"}


def validar_url_de_teste(url: str | None) -> str:
    """Devolve a própria URL se ela for segura para testes; senão levanta RuntimeError."""
    if not url:
        raise RuntimeError("Defina TEST_DATABASE_URL apontando para um PostgreSQL local de teste.")
    alvo = make_url(url)
    if alvo.drivername != "postgresql+psycopg":
        raise RuntimeError("TEST_DATABASE_URL deve começar com postgresql+psycopg://")
    # Parâmetros na URL (?host=..., ?service=...) podem redirecionar a conexão
    if alvo.query:
        raise RuntimeError("TEST_DATABASE_URL não aceita parâmetros depois de '?'.")
    if alvo.host not in HOSTS_LOCAIS:
        raise RuntimeError("TEST_DATABASE_URL precisa apontar para localhost: os testes apagam o banco.")
    if "test" not in (alvo.database or ""):
        raise RuntimeError("O nome do banco de teste precisa conter 'test'.")
    return url
