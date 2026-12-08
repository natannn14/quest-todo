from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.tipos import texto


class RecompensaCreate(BaseModel):
    """Schema de entrada (JSON) para cadastrar um item na Loja de Lazer."""
    titulo: texto(2, 120) = Field(..., examples=["1h de Jogo"])
    descricao: Optional[texto(maximo=500)] = Field(
        default=None,
        examples=["Uma hora livre jogando RPG sem culpa"],
    )
    custo_creditos: int = Field(..., ge=1, le=10000, examples=[30])


class RecompensaOut(BaseModel):
    """Schema de saída (JSON) representando uma recompensa da loja."""
    id: int
    titulo: str
    descricao: Optional[str]
    custo_creditos: int
    vezes_resgatada: int
    criada_em: datetime

    model_config = ConfigDict(from_attributes=True)


class ResgateOut(BaseModel):
    """Resposta retornada após o resgate bem-sucedido de uma recompensa."""
    recompensa: RecompensaOut
    creditos_gastos: int
    saldo_restante: int
    mensagem: str
