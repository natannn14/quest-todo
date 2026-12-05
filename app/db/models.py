import enum
from datetime import datetime
from typing import Optional

from sqlalchemy import DateTime, Enum as SAEnum, ForeignKey, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.database import Base


class DificuldadeQuest(str, enum.Enum):
    """Níveis de dificuldade possíveis para uma Quest."""
    FACIL = "Fácil"
    MEDIA = "Média"
    DIFICIL = "Difícil"


class StatusQuest(str, enum.Enum):
    """Ciclo de vida de uma Quest no MVP."""
    PENDENTE = "pendente"
    CONCLUIDA = "concluída"


class User(Base):
    """
    Representa o personagem/usuário do sistema.
    Armazena o progresso global (XP total, nível) e o saldo de créditos de lazer.
    """
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    nome: Mapped[str] = mapped_column(String(100), nullable=False)
    xp_total: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    nivel: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    creditos_lazer: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    criado_em: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    # Relacionamentos 1:N
    atributos: Mapped[list["Atributo"]] = relationship(
        back_populates="user",
        cascade="all, delete-orphan",
    )
    quests: Mapped[list["Quest"]] = relationship(
        back_populates="user",
        cascade="all, delete-orphan",
    )
    recompensas: Mapped[list["Recompensa"]] = relationship(
        back_populates="user",
        cascade="all, delete-orphan",
    )
    historico_xp: Mapped[list["HistoricoXP"]] = relationship(
        back_populates="user",
        cascade="all, delete-orphan",
    )


class Atributo(Base):
    """
    Árvore de habilidades do usuário (1:N com User).
    Exemplos iniciais: Infraestrutura, Segurança, Código e Físico.
    """
    __tablename__ = "atributos"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    nome: Mapped[str] = mapped_column(String(60), nullable=False)
    xp: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    nivel: Mapped[int] = mapped_column(Integer, default=1, nullable=False)

    user: Mapped["User"] = relationship(back_populates="atributos")
    quests: Mapped[list["Quest"]] = relationship(back_populates="atributo")


class Quest(Base):
    """
    Missão/tarefa gamificada vinculada a um usuário e a um atributo específico.
    Ao ser concluída, concede XP (ao User e ao Atributo) e créditos de lazer.
    """
    __tablename__ = "quests"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    atributo_id: Mapped[int] = mapped_column(
        ForeignKey("atributos.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    titulo: Mapped[str] = mapped_column(String(150), nullable=False)
    descricao: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    dificuldade: Mapped[DificuldadeQuest] = mapped_column(
        SAEnum(DificuldadeQuest, name="dificuldade_quest_enum"),
        nullable=False,
    )
    status: Mapped[StatusQuest] = mapped_column(
        SAEnum(StatusQuest, name="status_quest_enum"),
        default=StatusQuest.PENDENTE,
        nullable=False,
        index=True,
    )
    recompensa_xp: Mapped[int] = mapped_column(Integer, nullable=False)
    recompensa_creditos: Mapped[int] = mapped_column(Integer, nullable=False)
    criada_em: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
    concluida_em: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    user: Mapped["User"] = relationship(back_populates="quests")
    atributo: Mapped["Atributo"] = relationship(back_populates="quests")
    historico_xp: Mapped[list["HistoricoXP"]] = relationship(back_populates="quest")


class Recompensa(Base):
    """
    Item da loja pessoal de lazer (1:N com User).
    Ex.: '1h de jogo', 'Assistir a um filme'.
    """
    __tablename__ = "recompensas"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    titulo: Mapped[str] = mapped_column(String(120), nullable=False)
    descricao: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    custo_creditos: Mapped[int] = mapped_column(Integer, nullable=False)
    vezes_resgatada: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    criada_em: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    user: Mapped["User"] = relationship(back_populates="recompensas")


class HistoricoXP(Base):
    """
    Registro de auditoria/log de todo XP e crédito ganho pelo usuário.
    Garante rastreabilidade da evolução do personagem ao longo do tempo.
    """
    __tablename__ = "historico_xp"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    quest_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("quests.id", ondelete="SET NULL"),
        nullable=True,
    )
    atributo_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("atributos.id", ondelete="SET NULL"),
        nullable=True,
    )
    xp_ganho: Mapped[int] = mapped_column(Integer, nullable=False)
    creditos_ganhos: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    descricao: Mapped[str] = mapped_column(String(255), nullable=False)
    criado_em: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    user: Mapped["User"] = relationship(back_populates="historico_xp")
    quest: Mapped[Optional["Quest"]] = relationship(back_populates="historico_xp")
    atributo: Mapped[Optional["Atributo"]] = relationship()


class Patente(Base):
    """
    Tabela de Ranking que define a patente do personagem com base no XP total.
    Ex.: Nível 1 (0 XP) -> Recruta; Nível 2 (100 XP) -> Aventureiro; etc.
    """
    __tablename__ = "patentes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    nivel: Mapped[int] = mapped_column(Integer, unique=True, nullable=False)
    xp_minimo: Mapped[int] = mapped_column(Integer, unique=True, nullable=False, index=True)
    titulo: Mapped[str] = mapped_column(String(80), nullable=False)
