from fastapi import APIRouter, Depends, HTTPException, Path, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.db.models import Recompensa
from app.routers.perfil import _get_current_user
from app.schemas.recompensa import RecompensaCreate, RecompensaOut, ResgateOut
from app.schemas.tipos import MAIOR_INTEIRO

router = APIRouter(prefix="/api", tags=["Loja de Recompensas"])


@router.get("/recompensas", response_model=list[RecompensaOut])
def listar_recompensas(
    limit: int = Query(default=100, ge=1, le=100),
    db: Session = Depends(get_db),
):
    """Lista todas as recompensas cadastradas na loja pessoal, ordenadas por custo."""
    user = _get_current_user(db)
    recompensas = db.scalars(
        select(Recompensa)
        .where(Recompensa.user_id == user.id)
        .order_by(Recompensa.custo_creditos.asc(), Recompensa.id.asc())
        .limit(limit)
    ).all()
    return list(recompensas)


@router.post("/recompensas", response_model=RecompensaOut, status_code=status.HTTP_201_CREATED)
def criar_recompensa(payload: RecompensaCreate, db: Session = Depends(get_db)):
    """Cadastra um novo item de lazer na loja pessoal."""
    user = _get_current_user(db)
    nova_recompensa = Recompensa(
        user_id=user.id,
        titulo=payload.titulo,
        descricao=payload.descricao or None,
        custo_creditos=payload.custo_creditos,
        vezes_resgatada=0,
    )
    db.add(nova_recompensa)
    db.commit()
    db.refresh(nova_recompensa)
    return nova_recompensa


@router.post("/recompensas/{recompensa_id}/resgatar", response_model=ResgateOut)
def resgatar_recompensa(
    recompensa_id: int = Path(gt=0, le=MAIOR_INTEIRO),
    db: Session = Depends(get_db),
):
    """
    Resgata um item da loja descontando seu custo do saldo de creditos_lazer do usuário.
    Retorna 400 Bad Request se o saldo for insuficiente.
    """
    user = _get_current_user(db, lock=True)
    recompensa = db.scalar(
        select(Recompensa).where(
            Recompensa.id == recompensa_id,
            Recompensa.user_id == user.id,
        )
    )
    if recompensa is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Recompensa não encontrada.",
        )

    if user.creditos_lazer < recompensa.custo_creditos:
        faltam = recompensa.custo_creditos - user.creditos_lazer
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                f"Saldo insuficiente de créditos de lazer. "
                f"Você tem {user.creditos_lazer} e precisa de {recompensa.custo_creditos} "
                f"(faltam {faltam})."
            ),
        )

    user.creditos_lazer -= recompensa.custo_creditos
    recompensa.vezes_resgatada += 1

    db.commit()
    db.refresh(user)
    db.refresh(recompensa)

    return ResgateOut(
        recompensa=recompensa,
        creditos_gastos=recompensa.custo_creditos,
        saldo_restante=user.creditos_lazer,
        mensagem=f"Recompensa '{recompensa.titulo}' resgatada com sucesso!",
    )


@router.delete("/recompensas/{recompensa_id}", status_code=status.HTTP_204_NO_CONTENT)
def remover_recompensa(
    recompensa_id: int = Path(gt=0, le=MAIOR_INTEIRO),
    db: Session = Depends(get_db),
):
    """Remove uma recompensa da loja pessoal."""
    # Trava o usuário para não excluir o item no meio de um resgate
    user = _get_current_user(db, lock=True)
    recompensa = db.scalar(
        select(Recompensa).where(
            Recompensa.id == recompensa_id,
            Recompensa.user_id == user.id,
        )
    )
    if recompensa is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Recompensa não encontrada.",
        )

    db.delete(recompensa)
    db.commit()
