from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class AtributoCreate(BaseModel):
    """Schema de entrada (JSON) para criar um novo Atributo."""
    nome: str = Field(..., min_length=2, max_length=60, examples=["Redes"])


class AtributoOut(BaseModel):
    """Schema de saída (JSON) representando um Atributo do personagem."""
    id: int
    nome: str
    xp: int
    nivel: int

    model_config = ConfigDict(from_attributes=True)


class PatenteOut(BaseModel):
    """Schema de saída (JSON) representando uma patente do Ranking."""
    id: int
    nivel: int
    xp_minimo: int
    titulo: str

    model_config = ConfigDict(from_attributes=True)


class RankingOut(BaseModel):
    """Lista completa de patentes, patente atual e quanto falta para a próxima."""
    patente_atual: str
    proxima_patente: Optional[str] = None
    xp_para_proxima_patente: int = 0
    xp_total: int
    patentes: list[PatenteOut]


class UserUpdate(BaseModel):
    """Schema de entrada (JSON) para atualizar o nome do personagem."""
    nome: str = Field(..., min_length=2, max_length=100, examples=["Natã"])


class ResetProgressoIn(BaseModel):
    """Opções do reset de progresso do personagem."""
    limpar_quests_concluidas: bool = False


class UserPerfilOut(BaseModel):
    """Schema de saída (JSON) completo do perfil do personagem."""
    id: int
    nome: str
    xp_total: int
    nivel: int
    creditos_lazer: int
    patente_atual: str
    proxima_patente: Optional[str] = None
    xp_para_proxima_patente: int = 0
    xp_proximo_nivel: int
    criado_em: datetime
    atributos: list[AtributoOut]

    model_config = ConfigDict(from_attributes=True)
