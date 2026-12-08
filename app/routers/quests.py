from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Path, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.core.gamification import calcular_nivel_por_xp, obter_recompensas_padrao
from app.db.database import get_db
from app.db.models import Atributo, HistoricoXP, Quest, StatusQuest
from app.routers.perfil import _get_current_user, _get_status_patente
from app.schemas.quest import (
    HistoricoXPOut,
    QuestConclusaoOut,
    QuestCreate,
    QuestOut,
    QuestUpdate,
)
from app.schemas.tipos import MAIOR_INTEIRO

router = APIRouter(prefix="/api", tags=["Quests e Histórico de XP"])


def _quest_to_out(quest: Quest) -> QuestOut:
    """Converte o modelo ORM Quest para o schema QuestOut incluindo o nome do atributo."""
    return QuestOut(
        id=quest.id,
        titulo=quest.titulo,
        descricao=quest.descricao,
        dificuldade=quest.dificuldade,
        status=quest.status,
        atributo_id=quest.atributo_id,
        atributo_nome=quest.atributo.nome if quest.atributo else "",
        recompensa_xp=quest.recompensa_xp,
        recompensa_creditos=quest.recompensa_creditos,
        criada_em=quest.criada_em,
        concluida_em=quest.concluida_em,
    )


@router.get("/quests", response_model=list[QuestOut])
def listar_quests(
    status_filtro: Optional[StatusQuest] = Query(default=None, alias="status"),
    atributo_id: Optional[int] = Query(default=None, gt=0, le=MAIOR_INTEIRO),
    limit: int = Query(default=100, ge=1, le=100),
    offset: int = Query(default=0, ge=0, le=MAIOR_INTEIRO),
    db: Session = Depends(get_db),
):
    """
    Lista as quests do personagem, com filtros opcionais por status e atributo.
    Ordena colocando quests pendentes primeiro e as mais recentes no topo.
    """
    user = _get_current_user(db)
    stmt = (
        select(Quest)
        .options(selectinload(Quest.atributo))
        .where(Quest.user_id == user.id)
    )

    if status_filtro is not None:
        stmt = stmt.where(Quest.status == status_filtro)
    if atributo_id is not None:
        stmt = stmt.where(Quest.atributo_id == atributo_id)

    stmt = stmt.order_by(Quest.status.asc(), Quest.criada_em.desc(), Quest.id.desc())
    stmt = stmt.limit(limit).offset(offset)
    quests = db.scalars(stmt).all()
    return [_quest_to_out(q) for q in quests]


@router.post("/quests", response_model=QuestOut, status_code=status.HTTP_201_CREATED)
def criar_quest(payload: QuestCreate, db: Session = Depends(get_db)):
    """Cria uma nova quest vinculada a um atributo existente do personagem."""
    # A trava impede que o atributo seja excluído entre a verificação e a inserção
    user = _get_current_user(db, lock=True)
    atributo = db.scalar(
        select(Atributo).where(
            Atributo.id == payload.atributo_id,
            Atributo.user_id == user.id,
        )
    )
    if atributo is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Atributo informado não encontrado.",
        )

    xp_padrao, creditos_padrao = obter_recompensas_padrao(payload.dificuldade)
    recompensa_xp = payload.recompensa_xp if payload.recompensa_xp is not None else xp_padrao
    recompensa_creditos = (
        payload.recompensa_creditos
        if payload.recompensa_creditos is not None
        else creditos_padrao
    )

    nova_quest = Quest(
        user_id=user.id,
        atributo_id=atributo.id,
        titulo=payload.titulo,
        descricao=payload.descricao or None,
        dificuldade=payload.dificuldade,
        status=StatusQuest.PENDENTE,
        recompensa_xp=recompensa_xp,
        recompensa_creditos=recompensa_creditos,
    )
    db.add(nova_quest)
    db.commit()
    db.refresh(nova_quest)
    nova_quest.atributo = atributo
    return _quest_to_out(nova_quest)


@router.patch("/quests/{quest_id}", response_model=QuestOut)
def editar_quest(
    payload: QuestUpdate,
    quest_id: int = Path(gt=0, le=MAIOR_INTEIRO),
    db: Session = Depends(get_db),
):
    """
    Edita parcialmente uma quest pendente (título, descrição, dificuldade, atributo e recompensas).
    Trava a linha do usuário (FOR UPDATE) para não competir com a conclusão simultânea da quest.
    """
    user = _get_current_user(db, lock=True)
    quest = db.scalar(
        select(Quest)
        .options(selectinload(Quest.atributo))
        .where(Quest.id == quest_id, Quest.user_id == user.id)
    )
    if quest is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Quest não encontrada.",
        )

    if quest.status == StatusQuest.CONCLUIDA:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Não é possível editar uma quest já concluída.",
        )

    # Apenas os campos efetivamente enviados no JSON
    dados = payload.model_dump(exclude_unset=True)

    if dados.get("atributo_id") is not None and dados["atributo_id"] != quest.atributo_id:
        atributo = db.scalar(
            select(Atributo).where(
                Atributo.id == dados["atributo_id"],
                Atributo.user_id == user.id,
            )
        )
        if atributo is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Atributo informado não encontrado.",
            )
        quest.atributo = atributo

    if dados.get("titulo") is not None:
        quest.titulo = dados["titulo"]

    if "descricao" in dados:
        quest.descricao = dados["descricao"] or None

    nova_dificuldade = dados.get("dificuldade")
    if nova_dificuldade is not None and nova_dificuldade != quest.dificuldade:
        quest.dificuldade = nova_dificuldade
        # Recalcula as recompensas padrão quando não foram informadas explicitamente
        xp_padrao, creditos_padrao = obter_recompensas_padrao(nova_dificuldade)
        if dados.get("recompensa_xp") is None:
            quest.recompensa_xp = xp_padrao
        if dados.get("recompensa_creditos") is None:
            quest.recompensa_creditos = creditos_padrao

    if dados.get("recompensa_xp") is not None:
        quest.recompensa_xp = dados["recompensa_xp"]
    if dados.get("recompensa_creditos") is not None:
        quest.recompensa_creditos = dados["recompensa_creditos"]

    db.commit()
    db.refresh(quest)
    return _quest_to_out(quest)


@router.patch("/quests/{quest_id}/concluir", response_model=QuestConclusaoOut)
def concluir_quest(
    quest_id: int = Path(gt=0, le=MAIOR_INTEIRO),
    db: Session = Depends(get_db),
):
    """
    Conclui uma quest pendente em uma única transação atômica:
    1. Marca a quest como 'concluída' e registra a data/hora;
    2. Soma XP no usuário e recalcula seu nível;
    3. Soma XP no atributo vinculado e recalcula seu nível;
    4. Adiciona os créditos de lazer ao saldo do usuário;
    5. Registra o evento na tabela historico_xp.
    """
    user = _get_current_user(db, lock=True)
    quest = db.scalar(
        select(Quest)
        .options(selectinload(Quest.atributo))
        .where(Quest.id == quest_id, Quest.user_id == user.id)
    )
    if quest is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Quest não encontrada.",
        )

    if quest.status == StatusQuest.CONCLUIDA:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Esta quest já foi concluída anteriormente.",
        )

    atributo = quest.atributo
    nivel_user_antes = user.nivel
    nivel_attr_antes = atributo.nivel

    # Atualiza status da quest
    quest.status = StatusQuest.CONCLUIDA
    quest.concluida_em = datetime.now(timezone.utc)

    # Atualiza XP, nível e créditos do usuário
    user.xp_total += quest.recompensa_xp
    user.nivel = calcular_nivel_por_xp(user.xp_total)
    user.creditos_lazer += quest.recompensa_creditos

    # Atualiza XP e nível do atributo vinculado
    atributo.xp += quest.recompensa_xp
    atributo.nivel = calcular_nivel_por_xp(atributo.xp)

    # Registra no histórico de XP
    log_xp = HistoricoXP(
        user_id=user.id,
        quest_id=quest.id,
        atributo_id=atributo.id,
        xp_ganho=quest.recompensa_xp,
        creditos_ganhos=quest.recompensa_creditos,
        descricao=f"Quest concluída: {quest.titulo} ({atributo.nome})",
    )
    db.add(log_xp)

    # Persiste todas as alterações juntas no PostgreSQL
    db.commit()
    db.refresh(quest)
    db.refresh(user)
    db.refresh(atributo)

    patente_atual, _, _ = _get_status_patente(db, user.xp_total)

    return QuestConclusaoOut(
        quest=_quest_to_out(quest),
        xp_ganho=quest.recompensa_xp,
        creditos_ganhos=quest.recompensa_creditos,
        novo_xp_total=user.xp_total,
        novo_nivel_usuario=user.nivel,
        novo_xp_atributo=atributo.xp,
        novo_nivel_atributo=atributo.nivel,
        patente_atual=patente_atual,
        subiu_nivel_usuario=user.nivel > nivel_user_antes,
        subiu_nivel_atributo=atributo.nivel > nivel_attr_antes,
    )


@router.delete("/quests/{quest_id}", status_code=status.HTTP_204_NO_CONTENT)
def remover_quest(
    quest_id: int = Path(gt=0, le=MAIOR_INTEIRO),
    db: Session = Depends(get_db),
):
    """Remove uma quest pelo ID."""
    # Trava o usuário para não excluir a quest no meio de uma conclusão ou edição
    user = _get_current_user(db, lock=True)
    quest = db.scalar(
        select(Quest).where(Quest.id == quest_id, Quest.user_id == user.id)
    )
    if quest is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Quest não encontrada.",
        )

    db.delete(quest)
    db.commit()


@router.get("/historico", response_model=list[HistoricoXPOut])
def listar_historico_xp(
    limit: int = Query(default=30, ge=1, le=100),
    db: Session = Depends(get_db),
):
    """Lista os registros mais recentes do histórico de XP e créditos ganhos."""
    user = _get_current_user(db)
    registros = db.scalars(
        select(HistoricoXP)
        .options(selectinload(HistoricoXP.atributo))
        .where(HistoricoXP.user_id == user.id)
        .order_by(HistoricoXP.criado_em.desc(), HistoricoXP.id.desc())
        .limit(limit)
    ).all()

    return [
        HistoricoXPOut(
            id=r.id,
            quest_id=r.quest_id,
            atributo_id=r.atributo_id,
            atributo_nome=r.atributo.nome if r.atributo else None,
            xp_ganho=r.xp_ganho,
            creditos_ganhos=r.creditos_ganhos,
            descricao=r.descricao,
            criado_em=r.criado_em,
        )
        for r in registros
    ]
