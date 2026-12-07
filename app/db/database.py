from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.core.config import settings

# Engine de conexão com o PostgreSQL.
# - pool_pre_ping=True: testa a conexão (SELECT 1) antes de usá-la; se o banco reiniciou ou
#   o Neon suspendeu o compute por inatividade (auto-suspend), descarta e reconecta sem erro.
# - pool_recycle=300: renova conexões com mais de 5 min, antes que o servidor/proxy as encerre.
# - connect_timeout=15: tempo para abrir a conexão, cobrindo o "cold start" do Neon sem travar.
# SSL/channel binding vêm da própria URL (?sslmode=require&channel_binding=require no Neon).
engine = create_engine(
    settings.database_url,
    pool_pre_ping=True,
    pool_recycle=300,
    connect_args={"connect_timeout": 15},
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
