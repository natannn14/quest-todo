"""
Utilitários de segurança: sessão assinada (HMAC), identificação do IP do cliente
e rate limiting em memória por IP. Tudo com a biblioteca padrão do Python.
"""

import base64
import hashlib
import hmac
import json
import secrets
import threading
import time
from collections import deque

from fastapi import Request

from app.core.config import settings

NOME_COOKIE_SESSAO = "quest_sessao"


# --------------------------------------------------------------------------
# Credenciais e sessão
# --------------------------------------------------------------------------

def credenciais_validas(email: str, senha: str) -> bool:
    """
    Compara e-mail e senha em tempo constante (secrets.compare_digest),
    evitando ataques de temporização. As duas comparações sempre executam.
    """
    email_ok = secrets.compare_digest(
        email.strip().lower().encode("utf-8"),
        settings.AUTH_EMAIL.strip().lower().encode("utf-8"),
    )
    senha_ok = secrets.compare_digest(
        senha.encode("utf-8"),
        settings.AUTH_PASSWORD.encode("utf-8"),
    )
    return email_ok and senha_ok


def _b64(dados: bytes) -> str:
    return base64.urlsafe_b64encode(dados).rstrip(b"=").decode("ascii")


def _b64_decode(texto: str) -> bytes:
    return base64.urlsafe_b64decode(texto + "=" * (-len(texto) % 4))


def _assinar(conteudo: str) -> str:
    assinatura = hmac.new(
        settings.AUTH_SECRET_KEY.encode("utf-8"),
        conteudo.encode("ascii"),
        hashlib.sha256,
    ).digest()
    return _b64(assinatura)


def criar_token_sessao() -> str:
    """Gera o valor do cookie: payload_base64.assinatura_hmac (expira em AUTH_SESSAO_HORAS)."""
    payload = {
        "sub": settings.AUTH_EMAIL.strip().lower(),
        "exp": int(time.time()) + settings.AUTH_SESSAO_HORAS * 3600,
    }
    conteudo = _b64(json.dumps(payload, separators=(",", ":")).encode("utf-8"))
    return f"{conteudo}.{_assinar(conteudo)}"


def validar_token_sessao(token: str | None) -> str | None:
    """Retorna o e-mail da sessão se o token for autêntico, não expirado e do usuário atual."""
    # Um token legítimo é só ASCII (base64); qualquer outra coisa foi adulterada
    if not token or not token.isascii() or token.count(".") != 1:
        return None
    conteudo, assinatura = token.split(".")
    if not secrets.compare_digest(assinatura.encode("ascii", "ignore"), _assinar(conteudo).encode("ascii")):
        return None
    try:
        payload = json.loads(_b64_decode(conteudo))
    except (ValueError, UnicodeDecodeError):
        return None
    if not isinstance(payload, dict) or int(payload.get("exp", 0)) < time.time():
        return None
    # Trocar AUTH_EMAIL invalida as sessões antigas
    if payload.get("sub") != settings.AUTH_EMAIL.strip().lower():
        return None
    return payload["sub"]


# --------------------------------------------------------------------------
# IP do cliente e rate limiting
# --------------------------------------------------------------------------

def ip_do_cliente(request: Request) -> str:
    """
    Descobre o IP do cliente. Só confia em X-Forwarded-For quando TRUSTED_PROXY_HOPS > 0,
    pegando o valor adicionado pelo proxy confiável (contando da direita), para que o
    cliente não consiga forjar o próprio IP e escapar do rate limit.
    """
    saltos = settings.TRUSTED_PROXY_HOPS
    if saltos > 0:
        cabecalho = request.headers.get("x-forwarded-for", "")
        ips = [ip.strip() for ip in cabecalho.split(",") if ip.strip()]
        if len(ips) >= saltos:
            return ips[-saltos]
    return request.client.host if request.client else "desconhecido"


class RateLimiter:
    """Janela deslizante em memória: no máximo `limite` eventos por `janela` segundos por chave."""

    def __init__(self, limite: int, janela_segundos: int = 60) -> None:
        self.limite = limite
        self.janela = janela_segundos
        self._eventos: dict[str, deque[float]] = {}
        self._lock = threading.Lock()

    def registrar(self, chave: str) -> tuple[bool, int]:
        """
        Registra uma tentativa. Retorna (permitido, segundos_para_tentar_de_novo).
        """
        agora = time.monotonic()
        with self._lock:
            fila = self._eventos.setdefault(chave, deque())
            while fila and agora - fila[0] >= self.janela:
                fila.popleft()

            if len(fila) >= self.limite:
                espera = int(self.janela - (agora - fila[0])) + 1
                return False, max(espera, 1)

            fila.append(agora)

            # Limpeza ocasional para a memória não crescer sem limite
            if len(self._eventos) > 10_000:
                self._eventos = {
                    k: v for k, v in self._eventos.items() if v and agora - v[-1] < self.janela
                }
            return True, 0

    def limpar(self) -> None:
        with self._lock:
            self._eventos.clear()


limite_login = RateLimiter(settings.RATE_LIMIT_LOGIN_POR_MINUTO)
limite_escrita = RateLimiter(settings.RATE_LIMIT_ESCRITA_POR_MINUTO)
