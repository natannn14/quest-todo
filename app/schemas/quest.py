from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field

from app.db.models import DificuldadeQuest, StatusQuest


class QuestCreate(BaseModel):
    """
    Schema de entrada (JSON) para criar uma nova Quest.
    Se recompensa_xp ou recompensa_creditos forem omitidos, o back-end
    preenche automaticamente com os valores padrão da dificuldade.
    """
    titulo: str = Field(..., min_length=2, max_length=150, examples=["Configurar firewall UFW"])
    descricao: Optional[str] = Field(
        default=None,
        max_length=1000,
        examples=["Liberar apenas portas 22, 80 e 443 no Ubuntu Server"],
    )
    dificuldade: DificuldadeQuest = Field(default=DificuldadeQuest.MEDIA)
    atributo_id: int = Field(..., gt=0, examples=[1])
    recompensa_xp: Optional[int] = Field(default=None, ge=1, le=5000)
    recompensa_creditos: Optional[int] = Field(default=None, ge=0, le=5000)


class QuestUpdate(BaseModel):
    """
    Schema de entrada (JSON) para editar parcialmente uma Quest pendente.
    Todos os campos são opcionais: apenas os enviados no JSON são aplicados.
    """
    titulo: Optional[str] = Field(default=None, min_length=2, max_length=150)
    descricao: Optional[str] = Field(default=None, max_length=1000)
    dificuldade: Optional[DificuldadeQuest] = None
    atributo_id: Optional[int] = Field(default=None, gt=0)
    recompensa_xp: Optional[int] = Field(default=None, ge=1, le=5000)
    recompensa_creditos: Optional[int] = Field(default=None, ge=0, le=5000)


class QuestOut(BaseModel):
    """Schema de saída (JSON) representando uma Quest."""
    id: int
    titulo: str
    descricao: Optional[str]
    dificuldade: DificuldadeQuest
    status: StatusQuest
    atributo_id: int
    atributo_nome: str
    recompensa_xp: int
    recompensa_creditos: int
    criada_em: datetime
    concluida_em: Optional[datetime]

    model_config = ConfigDict(from_attributes=True)


class QuestConclusaoOut(BaseModel):
    """
    Resposta retornada ao concluir uma Quest via PATCH.
    Traz a quest atualizada e o resumo da evolução do personagem para o front-end exibir feedback.
    """
    quest: QuestOut
    xp_ganho: int
    creditos_ganhos: int
    novo_xp_total: int
    novo_nivel_usuario: int
    novo_xp_atributo: int
    novo_nivel_atributo: int
    patente_atual: str
    subiu_nivel_usuario: bool
    subiu_nivel_atributo: bool


class HistoricoXPOut(BaseModel):
    """Schema de saída (JSON) para cada entrada no log de histórico de XP."""
    id: int
    quest_id: Optional[int]
    atributo_id: Optional[int]
    atributo_nome: Optional[str]
    xp_ganho: int
    creditos_ganhos: int
    descricao: str
    criado_em: datetime

    model_config = ConfigDict(from_attributes=True)
