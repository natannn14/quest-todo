from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Path, status
from sqlalchemy import delete, func, select, update
from sqlalchemy.orm import Session, selectinload

from app.core.gamification import calcular_xp_proximo_nivel
from app.db.database import get_db
from app.db.models import Atributo, HistoricoXP, Patente, Quest, StatusQuest, User
from app.schemas.perfil import (
    AtributoCreate,
    AtributoOut,
    RankingOut,
    ResetProgressoIn,
    UserPerfilOut,
    UserUpdate,
)
from app.schemas.tipos import MAIOR_INTEIRO

router = APIRouter(prefix="/api", tags=["Perfil, Atributos e Ranking"])


def _get_current_user(
    db: Session,
    load_atributos: bool = False,
    lock: bool = False,
) -> User:
    """
    Busca o usuário principal do MVP (uso pessoal).
    Quando lock=True, aplica SELECT ... FOR UPDATE para travar a linha do usuário
    no PostgreSQL até o fim da transação, prevenindo race conditions (TOCTOU).
    """
    stmt = select(User).order_by(User.id.asc()).limit(1)
    if load_atributos:
        stmt = stmt.options(selectinload(User.atributos))
    if lock:
        stmt = stmt.with_for_update()
    user = db.scalar(stmt)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Personagem não encontrado no banco de dados.",
        )
    return user


def _get_status_patente(db: Session, xp_total: int) -> tuple[str, str | None, int]:
    """
    Retorna uma tupla com:
    (titulo_patente_atual, titulo_proxima_patente, xp_faltante_para_proxima).
    Consulta sempre a maior patente já alcançada e a próxima patente acima do XP atual.
    """
    patente_atual = db.scalar(
        select(Patente)
        .where(Patente.xp_minimo <= xp_total)
        .order_by(Patente.xp_minimo.desc())
        .limit(1)
    )
    proxima_patente = db.scalar(
        select(Patente)
        .where(Patente.xp_minimo > xp_total)
        .order_by(Patente.xp_minimo.asc())
        .limit(1)
    )

    titulo_atual = patente_atual.titulo if patente_atual else "Recruta"
    if proxima_patente is None:
        return titulo_atual, None, 0

    xp_faltante = max(0, proxima_patente.xp_minimo - xp_total)
    return titulo_atual, proxima_patente.titulo, xp_faltante


def _build_perfil_out(db: Session, user: User) -> UserPerfilOut:
    """Monta a resposta padronizada do perfil do personagem."""
    patente_atual, proxima_patente, xp_para_proxima = _get_status_patente(db, user.xp_total)
    return UserPerfilOut(
        id=user.id,
        nome=user.nome,
        xp_total=user.xp_total,
        nivel=user.nivel,
        creditos_lazer=user.creditos_lazer,
        patente_atual=patente_atual,
        proxima_patente=proxima_patente,
        xp_para_proxima_patente=xp_para_proxima,
        xp_proximo_nivel=calcular_xp_proximo_nivel(user.nivel),
        criado_em=user.criado_em,
        atributos=sorted(user.atributos, key=lambda a: a.id),
    )


@router.get("/perfil", response_model=UserPerfilOut)
def obter_perfil(db: Session = Depends(get_db)):
    """Retorna os dados do personagem, sua patente atual e seus atributos."""
    user = _get_current_user(db, load_atributos=True)
    return _build_perfil_out(db, user)


@router.patch("/perfil", response_model=UserPerfilOut)
def atualizar_perfil(payload: UserUpdate, db: Session = Depends(get_db)):
    """Atualiza parcialmente o perfil do personagem (neste MVP, apenas o nome)."""
    user = _get_current_user(db, load_atributos=True)
    user.nome = payload.nome
    db.commit()
    db.refresh(user)
    return _build_perfil_out(db, user)


@router.post("/perfil/reset", response_model=UserPerfilOut)
def resetar_progresso(
    payload: Optional[ResetProgressoIn] = None,
    db: Session = Depends(get_db),
):
    """
    Reseta o progresso do personagem em uma única transação atômica:
    zera XP, nível e créditos do usuário, zera XP/nível de todos os atributos,
    apaga o histórico de XP e, opcionalmente, as quests já concluídas.
    """
    opcoes = payload or ResetProgressoIn()
    # Trava a linha do usuário: serializa com conclusões de quest e resgates simultâneos
    user = _get_current_user(db, load_atributos=True, lock=True)

    user.xp_total = 0
    user.nivel = 1
    user.creditos_lazer = 0

    db.execute(
        update(Atributo)
        .where(Atributo.user_id == user.id)
        .values(xp=0, nivel=1)
    )
    db.execute(delete(HistoricoXP).where(HistoricoXP.user_id == user.id))

    if opcoes.limpar_quests_concluidas:
        db.execute(
            delete(Quest).where(
                Quest.user_id == user.id,
                Quest.status == StatusQuest.CONCLUIDA,
            )
        )

    db.commit()
    db.refresh(user)
    return _build_perfil_out(db, user)


@router.get("/atributos", response_model=list[AtributoOut])
def listar_atributos(db: Session = Depends(get_db)):
    """Lista todos os atributos do personagem ordenados por ID."""
    user = _get_current_user(db)
    atributos = db.scalars(
        select(Atributo)
        .where(Atributo.user_id == user.id)
        .order_by(Atributo.id.asc())
    ).all()
    return list(atributos)


@router.post("/atributos", response_model=AtributoOut, status_code=status.HTTP_201_CREATED)
def criar_atributo(payload: AtributoCreate, db: Session = Depends(get_db)):
    """Cria um novo atributo para o personagem, evitando nomes duplicados."""
    # A trava faz "verificar se já existe" e "inserir" acontecerem uma requisição por vez
    user = _get_current_user(db, lock=True)
    nome_limpo = payload.nome

    duplicado = db.scalar(
        select(Atributo.id).where(
            Atributo.user_id == user.id,
            # lower() dos dois lados no banco: mesma regra do índice único
            func.lower(Atributo.nome) == func.lower(nome_limpo),
        ).limit(1)
    )
    if duplicado is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"O atributo '{nome_limpo}' já existe.",
        )

    novo_atributo = Atributo(user_id=user.id, nome=nome_limpo, xp=0, nivel=1)
    db.add(novo_atributo)
    db.commit()
    db.refresh(novo_atributo)
    return novo_atributo


@router.delete("/atributos/{atributo_id}", status_code=status.HTTP_204_NO_CONTENT)
def remover_atributo(
    atributo_id: int = Path(gt=0, le=MAIOR_INTEIRO),
    db: Session = Depends(get_db),
):
    """Remove um atributo, desde que não possua quests vinculadas."""
    # Mesma trava de criar_quest: ninguém vincula uma quest enquanto o atributo é excluído
    user = _get_current_user(db, lock=True)
    atributo = db.scalar(
        select(Atributo).where(
            Atributo.id == atributo_id,
            Atributo.user_id == user.id,
        )
    )
    if atributo is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Atributo não encontrado.",
        )

    possui_quests = db.scalar(
        select(Quest.id).where(Quest.atributo_id == atributo.id).limit(1)
    )
    if possui_quests is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Não é possível excluir um atributo que já possui quests vinculadas.",
        )

    db.delete(atributo)
    db.commit()


@router.get("/ranking", response_model=RankingOut)
def obter_ranking(db: Session = Depends(get_db)):
    """Retorna todas as patentes do sistema, a patente atual e o XP para a próxima."""
    user = _get_current_user(db)
    patentes = db.scalars(select(Patente).order_by(Patente.xp_minimo.asc())).all()
    patente_atual, proxima_patente, xp_para_proxima = _get_status_patente(db, user.xp_total)

    return RankingOut(
        patente_atual=patente_atual,
        proxima_patente=proxima_patente,
        xp_para_proxima_patente=xp_para_proxima,
        xp_total=user.xp_total,
        patentes=list(patentes),
    )
