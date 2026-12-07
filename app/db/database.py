from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.core.config import settings

# Engine de conexão com o PostgreSQL.
# pool_pre_ping=True verifica se a conexão ainda está ativa antes de usá-la,
# evitando erros caso o banco reinicie ou feche conexões ociosas.
engine = create_engine(
    settings.database_url,
    pool_pre_ping=True,
)

# Fábrica de sessões do banco de dados
SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine,
)


class Base(DeclarativeBase):
    """Classe base para todos os modelos ORM do SQLAlchemy 2.0."""
    pass


def get_db() -> Generator[Session, None, None]:
    """
    Dependência do FastAPI (Dependency Injection) que abre uma sessão
    com o banco por requisição HTTP e garante o fechamento ao final.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
