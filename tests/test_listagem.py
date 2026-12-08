from app.db.database import SessionLocal
from app.db.models import DificuldadeQuest, Quest, User


def inserir_quests(quantidade: int) -> None:
    """Insere direto no banco para não esbarrar no limite de escritas por minuto."""
    with SessionLocal() as db:
        usuario = db.query(User).one()
        db.add_all(
            Quest(
                user_id=usuario.id,
                atributo_id=usuario.atributos[0].id,
                titulo=f"Quest fictícia {n}",
                dificuldade=DificuldadeQuest.FACIL,
                recompensa_xp=25,
                recompensa_creditos=10,
            )
            for n in range(quantidade)
        )
        db.commit()


def test_offset_alcanca_as_quests_alem_das_100_primeiras(logado):
    inserir_quests(105)
    primeira = logado.get("/api/quests?limit=100").json()
    segunda = logado.get("/api/quests?limit=100&offset=100").json()
    assert (len(primeira), len(segunda)) == (100, 5)
    # Todas foram criadas no mesmo instante: o desempate por ID evita repetir ou pular itens
    assert len({q["id"] for q in primeira + segunda}) == 105
