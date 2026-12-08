from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import Atributo, Patente, Recompensa, User


PATENTES_INICIAIS = [
    {"nivel": 1, "xp_minimo": 0, "titulo": "Recruta"},
    {"nivel": 10, "xp_minimo": 900, "titulo": "Aventureiro"},
    {"nivel": 25, "xp_minimo": 2400, "titulo": "Veterano"},
    {"nivel": 50, "xp_minimo": 4900, "titulo": "Guardião"},
    {"nivel": 85, "xp_minimo": 8400, "titulo": "Mestre"},
    {"nivel": 135, "xp_minimo": 13400, "titulo": "Lenda"},
]

ATRIBUTOS_INICIAIS = [
    "Infraestrutura",
    "Segurança",
    "Código",
    "Físico",
]


def seed_database(db: Session) -> None:
    """
    Popula o banco de dados com registros iniciais caso estejam vazios (idempotente).
    Como este é um MVP de uso pessoal, cria 1 personagem padrão e seus atributos iniciais.
    """
    # 1. Popula a tabela de patentes (Ranking) se estiver vazia
    patente_existente = db.scalar(select(Patente.id).limit(1))
    if patente_existente is None:
        for item in PATENTES_INICIAIS:
            db.add(Patente(**item))

    # 2. Cria o usuário padrão e seus 4 atributos iniciais se não houver nenhum usuário
    user_existente = db.scalar(select(User.id).limit(1))
    if user_existente is None:
        usuario = User(
            # Diferente de qualquer patente, para a tela não dizer "faltam XP para <seu nome>"
            nome="Herói",
            xp_total=0,
            nivel=1,
            creditos_lazer=0,
        )
        db.add(usuario)
        db.flush()  # Garante que usuario.id seja gerado antes de criar os atributos

        for nome_attr in ATRIBUTOS_INICIAIS:
            db.add(
                Atributo(
                    user_id=usuario.id,
                    nome=nome_attr,
                    xp=0,
                    nivel=1,
                )
            )

        # Itens iniciais de exemplo para a Loja de Lazer
        db.add_all([
            Recompensa(
                user_id=usuario.id,
                titulo="1h de Jogo",
                descricao="Uma hora livre jogando sem culpa",
                custo_creditos=30,
            ),
            Recompensa(
                user_id=usuario.id,
                titulo="Assistir a um Filme",
                descricao="Sessão de cinema pessoal",
                custo_creditos=50,
            ),
        ])

    db.commit()
