from pydantic import BaseModel, Field


class LoginIn(BaseModel):
    """Schema de entrada (JSON) para login do usuário único."""
    email: str = Field(..., min_length=3, max_length=254, examples=["voce@example.com"])
    senha: str = Field(..., min_length=1, max_length=256)


class SessaoOut(BaseModel):
    """Dados da sessão autenticada atual."""
    email: str
    autenticado: bool = True
