import logging

from fastapi import APIRouter, HTTPException, Request, Response, status

from app.core.config import settings
from app.core.seguranca import (
    NOME_COOKIE_SESSAO,
    credenciais_validas,
    criar_token_sessao,
    ip_do_cliente,
)
from app.schemas.auth import LoginIn, SessaoOut

router = APIRouter(prefix="/api/auth", tags=["Autenticação"])
logger = logging.getLogger("quest_todo.auth")


def _parametros_cookie() -> dict:
    """Atributos do cookie de sessão (iguais na criação e na remoção)."""
    return {
        "httponly": True,
        "samesite": "lax",
        "secure": settings.COOKIE_SECURE,
        "path": "/",
    }


@router.post("/login", response_model=SessaoOut)
def login(payload: LoginIn, request: Request, response: Response):
    """
    Autentica o usuário único comparando e-mail e senha com as variáveis de ambiente.
    Em caso de sucesso, emite um cookie HttpOnly, SameSite=Lax, assinado com AUTH_SECRET_KEY.
    (O limite de 5 tentativas/minuto por IP é aplicado pelo middleware em app/main.py.)
    """
    if not credenciais_validas(payload.email, payload.senha):
        # Trilha de auditoria: registra IP (nunca a senha nem o e-mail digitado)
        logger.warning(
            "Falha de login | ip=%s | x-forwarded-for=%s",
            ip_do_cliente(request), request.headers.get("x-forwarded-for", "-"),
        )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="E-mail ou senha inválidos.",
        )

    response.set_cookie(
        key=NOME_COOKIE_SESSAO,
        value=criar_token_sessao(),
        max_age=settings.AUTH_SESSAO_HORAS * 3600,
        **_parametros_cookie(),
    )
    return SessaoOut(email=settings.AUTH_EMAIL.strip().lower())


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(response: Response):
    """Encerra a sessão removendo o cookie do navegador."""
    response.delete_cookie(key=NOME_COOKIE_SESSAO, **_parametros_cookie())


@router.get("/me", response_model=SessaoOut)
def sessao_atual(request: Request):
    """Retorna a sessão atual (o middleware já garantiu que ela é válida)."""
    return SessaoOut(email=request.state.usuario_email)
