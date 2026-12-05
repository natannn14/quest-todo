from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.core.config import settings
from app.db.database import Base, SessionLocal, engine
from app.db.seed import seed_database
from app.routers import perfil, quests, recompensas

STATIC_DIR = Path(__file__).resolve().parent / "static"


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
    version="0.1.0",
    lifespan=lifespan,
)

# Registro dos módulos de rotas da API REST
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
