import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from app.core.config import settings
from app.core.seguranca import (
    NOME_COOKIE_SESSAO,
    ip_do_cliente,
    limite_escrita,
    limite_login,
    validar_token_sessao,
)
from app.db.database import Base, SessionLocal, engine
from app.db.seed import seed_database
from app.routers import auth, perfil, quests, recompensas

STATIC_DIR = Path(__file__).resolve().parent / "static"
logger = logging.getLogger("quest_todo")

# Rotas /api/* acessíveis sem sessão
ROTAS_PUBLICAS = {"/api/auth/login", "/api/health"}
METODOS_ESCRITA = {"POST", "PUT", "PATCH", "DELETE"}
SECURITY_HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "strict-origin-when-cross-origin",
}


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """
    Ciclo de vida da aplicação:
    - Na inicialização: cria as tabelas no PostgreSQL (se não existirem)
      e executa o seed dos dados iniciais (usuário padrão, atributos e patentes).
    """
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_database(db)
    finally:
        db.close()
    yield


app = FastAPI(
    title=settings.APP_NAME,
    description="API REST para sistema de To-Do Gamificado com tema RPG de Mundo Aberto.",
    version="0.2.0",
    lifespan=lifespan,
    # Em produção, a documentação interativa não fica exposta publicamente
    docs_url=None if settings.is_producao else "/docs",
    redoc_url=None if settings.is_producao else "/redoc",
    openapi_url=None if settings.is_producao else "/openapi.json",
)


def _erro_json(status_code: int, detalhe: str, headers: dict | None = None) -> JSONResponse:
    return JSONResponse(status_code=status_code, content={"detail": detalhe}, headers=headers)


def _caminho(request: Request) -> str:
    """
    O mesmo caminho que o roteador usa. Não usar request.url.path em decisões de segurança:
    ele é reconstruído a partir do cabeçalho Host, que vem do cliente.
    """
    return request.scope["path"]


def _eh_rota_api(path: str) -> bool:
    return path == "/api" or path.startswith("/api/")


# --------------------------------------------------------------------------
# Middlewares (o último registrado é o mais externo)
# --------------------------------------------------------------------------

@app.middleware("http")
async def autenticacao(request: Request, call_next):
    """Exige sessão válida em todas as rotas /api/*, exceto as públicas (falha fechada)."""
    path = _caminho(request)
    if _eh_rota_api(path) and path not in ROTAS_PUBLICAS:
        email = validar_token_sessao(request.cookies.get(NOME_COOKIE_SESSAO))
        if email is None:
            return _erro_json(401, "Não autenticado. Faça login para continuar.")
        request.state.usuario_email = email
    return await call_next(request)


@app.middleware("http")
async def rate_limit(request: Request, call_next):
    """Limita tentativas de login e requisições de escrita por IP (janela de 1 minuto)."""
    path = _caminho(request)
    if _eh_rota_api(path) and request.method in METODOS_ESCRITA:
        ip = ip_do_cliente(request)
        if path == "/api/auth/login":
            permitido, espera = limite_login.registrar(ip)
            mensagem = "Muitas tentativas de login. Aguarde um minuto e tente novamente."
        else:
            permitido, espera = limite_escrita.registrar(ip)
            mensagem = "Muitas requisições em pouco tempo. Aguarde alguns segundos."
        if not permitido:
            logger.warning(
                "Rate limit atingido | rota=%s | ip=%s | x-forwarded-for=%s",
                path, ip, request.headers.get("x-forwarded-for", "-"),
            )
            return _erro_json(429, mensagem, headers={"Retry-After": str(espera)})
    return await call_next(request)


@app.middleware("http")
async def seguranca_e_erros(request: Request, call_next):
    """
    Camada mais externa: aplica security headers em todas as respostas e
    converte qualquer exceção não tratada em 500 genérico (sem stack trace nem detalhes do banco).
    """
    try:
        response = await call_next(request)
    except Exception:  # noqa: BLE001 - qualquer erro inesperado vira 500 genérico
        logger.exception("Erro não tratado em %s %s", request.method, request.url.path)
        response = _erro_json(500, "Erro interno do servidor.")

    for nome, valor in SECURITY_HEADERS.items():
        response.headers.setdefault(nome, valor)
    if _eh_rota_api(_caminho(request)):
        # Dados pessoais da API não devem ficar em cache de navegador/proxy
        response.headers.setdefault("Cache-Control", "no-store")
    if settings.is_producao:
        # Em produção (HTTPS), o navegador passa a recusar HTTP para este domínio por 1 ano
        response.headers.setdefault("Strict-Transport-Security", "max-age=31536000")
    return response


@app.exception_handler(Exception)
async def erro_generico(request: Request, _exc: Exception):
    """Rede de segurança: garante resposta 500 genérica para exceções não tratadas."""
    logger.exception("Erro não tratado em %s %s", request.method, request.url.path)
    return _erro_json(500, "Erro interno do servidor.")


# Registro dos módulos de rotas da API REST
app.include_router(auth.router)
app.include_router(perfil.router)
app.include_router(quests.router)
app.include_router(recompensas.router)

# Servir arquivos estáticos (CSS, JS) e a página principal na raiz (/)
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


@app.get("/", include_in_schema=False)
def servir_frontend():
    """Entrega o front-end SPA na rota raiz para evitar problemas de CORS."""
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/api/health", tags=["Sistema"])
def health_check():
    """Endpoint simples para verificar se a API está respondendo."""
    return {"status": "ok", "app": settings.APP_NAME}
