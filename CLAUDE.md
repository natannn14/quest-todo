# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project

Quest To-Do: a single-user, RPG-themed gamified to-do app (MVP). FastAPI + SQLAlchemy 2.0 + PostgreSQL 16 backend, with a vanilla HTML/CSS/JS front-end served by the same FastAPI app. All code identifiers, comments, API messages, and commit messages are in **Portuguese** (pt-BR); keep that convention. Commits follow Conventional Commits (`feat:`, `fix(security):`, ...).

## Commands

```bash
# Run the full stack (Postgres + API on http://localhost:8000). Requires a .env (copy .env.example).
docker compose up --build

# API container bind-mounts ./app, but uvicorn runs without --reload: restart to pick up Python changes.
docker compose restart api

# Logs / DB shell
docker compose logs -f api
docker compose exec db psql -U quest_user -d quest_todo_db

# Run locally outside Docker (DATABASE_URL in .env must point to a reachable host, e.g. localhost instead of "db")
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Interactive API docs: `/docs`. Health check: `GET /api/health`.

There is no test suite, linter, or formatter configured. The only test is a manual concurrency script that runs against a live server:

```bash
python scripts/test_race_condition.py --mode quest [--id N]       # 15 parallel PATCH /api/quests/{id}/concluir → expect 1×200, rest 409
python scripts/test_race_condition.py --mode recompensa [--id N]  # 15 parallel POST /api/recompensas/{id}/resgatar → only as many 200 as balance allows
```

## Architecture

- **No migrations.** Schema is created by `Base.metadata.create_all()` in the `lifespan` hook of `app/main.py`, followed by the idempotent `seed_database()` (`app/db/seed.py`), which creates the ranks (`Patente`), the default user with 4 attributes, and two sample rewards. `create_all` does not alter existing tables: changing a model on an existing DB requires dropping the table/volume (`docker compose down -v`) or manual SQL.
- **Single implicit user.** There is no auth. Every endpoint resolves "the" user via `_get_current_user()` in `app/routers/perfil.py` (first user by id), and other routers import it from there along with `_get_status_patente()`. All queries must still be scoped by `user_id`.
- **Concurrency rule.** Any endpoint that reads-then-modifies the user's XP or credits must call `_get_current_user(db, lock=True)` (`SELECT ... FOR UPDATE`) *before* reading the quest/reward, so the whole check-and-update is serialized in one transaction. See `concluir_quest` (`app/routers/quests.py`) and `resgatar_recompensa` (`app/routers/recompensas.py`). `editar_quest` (`PATCH /api/quests/{id}`, partial update via `QuestUpdate`, pending quests only → 409 otherwise) also locks, since it changes the rewards `concluir_quest` reads.
- **Quest completion** (`PATCH /api/quests/{id}/concluir`) is the core business transaction: marks the quest done, adds XP to both `User` and the quest's `Atributo` (recomputing levels), adds `creditos_lazer`, and writes a `HistoricoXP` audit row — all in one commit.
- **Gamification rules** live as pure functions in `app/core/gamification.py`: level = `xp // 100 + 1` (used for both user and attributes), and default XP/credit rewards per difficulty when a quest omits them. Rank (`Patente`) is derived at read time from `xp_total` against the `patentes` table; the seeded `Patente.nivel` values are consistent with the level formula (`xp_minimo = (nivel-1)*100`).
- **Layering:** `app/db/models.py` (ORM, enums `DificuldadeQuest`/`StatusQuest` whose *values* are Portuguese strings stored as Postgres enums) → `app/schemas/` (Pydantic input/output) → `app/routers/` (all under `/api` prefix; routers contain the business logic directly, no service layer). Config comes from `.env` via `pydantic-settings` (`app/core/config.py`).
- **Front-end:** `app/static/index.html` is served at `/`, assets under `/static`. Microsoft To Do–style layout: sidebar (player card + lists: all/completed/store/one per attribute), main list with quick-add, and a details drawer. `app.js` holds a global `state` object, loads all quests once and filters per view client-side, and talks to the API same-origin through `apiFetch()`, which surfaces the API's `detail` field as the error message (shown via toasts). DOM is built with `createElement`/`textContent` (no `innerHTML` with data). Light/dark theme and last view are stored in `localStorage` (`quest-theme`, `quest-view`). No build step.

## Regras de AppSec e Concorrência

- Nunca remover ou contornar `lock=True` (`SELECT FOR UPDATE`) em operações que alterem XP, créditos, inventário ou status de quests/recompensas.
- Sempre validar transição de estado (ex: impedir concluir quest já concluída ou resgatar item sem saldo) dentro da mesma transação travada.
- Nunca expor stack traces internos ou segredos do `.env` nas respostas HTTP.

## Modo Didático (Python & Arquitetura)

- Antes de escrever código novo, apresentar um plano curto das mudanças e aguardar aprovação quando estiver fora do auto mode.
- Após cada alteração em arquivos `.py`, explicar de forma objetiva o que os recursos de Python/FastAPI usados fazem (ex: `Depends()`, `Session`, transações, type hints, list comprehensions), para consolidar meu aprendizado na linguagem.
