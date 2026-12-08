# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project

Quest To-Do: a single-user, RPG-themed gamified to-do app (MVP). FastAPI + SQLAlchemy 2.0 + PostgreSQL 16 backend, with a vanilla HTML/CSS/JS front-end served by the same FastAPI app. All code identifiers, comments, API messages, and commit messages are in **Portuguese** (pt-BR); keep that convention. Commits follow Conventional Commits (`feat:`, `fix(security):`, ...).

## Commands

```bash
# Run the full stack (Postgres + API on http://localhost:8000). Requires a .env (copy .env.example).
docker compose up --build

# API container bind-mounts ./app (":z" for SELinux hosts), but uvicorn runs without --reload: restart to pick up Python changes.
docker compose restart api
# "restart" does NOT re-read .env nor rebuild: after changing .env or the Dockerfile use
docker compose up -d --build api

# Logs / DB shell
docker compose logs -f api
docker compose exec db psql -U quest_user -d quest_todo_db

# Run locally outside Docker (DATABASE_URL in .env must point to a reachable host, e.g. localhost instead of "db")
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Interactive API docs: `/docs` (disabled when `APP_ENV=production`). Health check: `GET /api/health`.

Tests: `pytest` (API, needs a real PostgreSQL; the suite **drops all tables**, so it only accepts a `TEST_DATABASE_URL` on localhost whose database name contains `test`) and `node --test tests/js/*.test.mjs` (front-end, no dependencies). Dev dependencies are in `requirements-dev.txt`; see the "Testes" section of `README.md`. GitHub Actions (`.github/workflows/testes.yml`) runs both on push and pull request. No linter or formatter is configured.

There is also a manual concurrency script that runs against a live server. It logs in with `AUTH_EMAIL`/`AUTH_PASSWORD` from the environment, and without `--id` it always creates its own test quest (never completes a real one). It defaults to `localhost:8000`: pass `--url` to target a test instance. Zero the resulting XP afterwards with `POST /api/perfil/reset` (this erases real progress too):

```bash
set -a; . ./.env; set +a                                           # export the credentials
python scripts/test_race_condition.py --mode quest [--id N]       # 15 parallel PATCH /api/quests/{id}/concluir → expect 1×200, rest 409
python scripts/test_race_condition.py --mode recompensa [--id N]  # 15 parallel POST /api/recompensas/{id}/resgatar → only as many 200 as balance allows
```

Remember the write rate limit (default 60/min per IP) and login limit (5/min) when firing many requests in a row.

## Architecture

- **No migrations.** Schema is created by `Base.metadata.create_all()` in the `lifespan` hook of `app/main.py`, followed by the idempotent `seed_database()` (`app/db/seed.py`), which creates the ranks (`Patente`), the default user with 4 attributes, and two sample rewards. `create_all` does not alter existing tables: changing a model on an existing DB needs manual SQL: never drop tables or volumes of an instance with data. Existing databases are upgraded with the scripts in `sql/` (see `docs/atualizar-banco.md`), and the code must keep working against the old schema, because Render deploys automatically on merge.
- **Auth (single user, no users table changes).** Credentials live only in env vars (`AUTH_EMAIL`, `AUTH_PASSWORD`, `AUTH_SECRET_KEY` ≥32 chars, required — the app refuses to start without them, or if the password or secret key is still the exact `.env.example` value; `AUTH_SESSAO_HORAS`, `COOKIE_SECURE`). `POST /api/auth/login` (compares with `secrets.compare_digest`) sets the `quest_sessao` cookie (HttpOnly, SameSite=Lax, HMAC-SHA256-signed token with `exp`, see `app/core/seguranca.py`); `POST /api/auth/logout` clears it; `GET /api/auth/me` returns the session. The `autenticacao` middleware in `app/main.py` protects **every** `/api/*` path except `ROTAS_PUBLICAS` (`/api/auth/login`, `/api/health`) and returns 401 — new routers are protected by default, don't add per-route exceptions casually.
- **Hardening middlewares (`app/main.py`, outermost first):** `seguranca_e_erros` (security headers `nosniff`/`DENY`/`strict-origin-when-cross-origin`, `Cache-Control: no-store` on `/api`, and any unhandled exception → generic 500 `{"detail": "Erro interno do servidor."}`, details only in logs) → `rate_limit` (in-memory sliding window per IP: `RATE_LIMIT_LOGIN_POR_MINUTO`=5 on login, `RATE_LIMIT_ESCRITA_POR_MINUTO`=60 on POST/PUT/PATCH/DELETE → 429 + `Retry-After`; state is per process and resets on restart) → `autenticacao`. Client IP only trusts `X-Forwarded-For` when `TRUSTED_PROXY_HOPS` > 0 (Render: 1). Middlewares must decide by `request.scope["path"]` (`_caminho()`), never `request.url.path`, which is rebuilt from the client's `Host` header. Listing routes cap `limit` at 100 (`/api/quests`, `/api/recompensas`, `/api/historico`).
- **Single implicit user.** Every endpoint resolves "the" user via `_get_current_user()` in `app/routers/perfil.py` (first user by id), and other routers import it from there along with `_get_status_patente()`. All queries must still be scoped by `user_id`.
- **Concurrency rule.** Any endpoint that reads-then-modifies the user's XP or credits must call `_get_current_user(db, lock=True)` (`SELECT ... FOR UPDATE`) *before* reading the quest/reward, so the whole check-and-update is serialized in one transaction. See `concluir_quest` (`app/routers/quests.py`) and `resgatar_recompensa` (`app/routers/recompensas.py`). Check-then-write on other data takes the same lock (e.g. `criar_quest` and `remover_atributo`). `editar_quest` (`PATCH /api/quests/{id}`, partial update via `QuestUpdate`, pending quests only → 409 otherwise) also locks, since it changes the rewards `concluir_quest` reads. `resetar_progresso` (`POST /api/perfil/reset`, optional body `{"limpar_quests_concluidas": bool}`) locks too and, in one commit, zeroes user XP/level/credits and attribute XP/level, deletes `HistoricoXP` and optionally completed quests (reward redemption counters are kept).
- **Quest completion** (`PATCH /api/quests/{id}/concluir`) is the core business transaction: marks the quest done, adds XP to both `User` and the quest's `Atributo` (recomputing levels), adds `creditos_lazer`, and writes a `HistoricoXP` audit row — all in one commit.
- **Gamification rules** live as pure functions in `app/core/gamification.py`: level = `xp // 100 + 1` (used for both user and attributes), and default XP/credit rewards per difficulty when a quest omits them. Rank (`Patente`) is derived at read time from `xp_total` against the `patentes` table; the seeded `Patente.nivel` values are consistent with the level formula (`xp_minimo = (nivel-1)*100`).
- **Layering:** `app/db/models.py` (ORM, enums `DificuldadeQuest`/`StatusQuest`: the API uses their Portuguese *values*, while the Postgres enum types store the member *names*) → `app/schemas/` (Pydantic input/output) → `app/routers/` (all under `/api` prefix; routers contain the business logic directly, no service layer). The engine (`app/db/database.py`) uses `pool_pre_ping=True`, `pool_recycle=300` and `connect_timeout=15` to survive Neon auto-suspend/cold starts. Config comes from `.env` via `pydantic-settings` (`app/core/config.py`); `settings.database_url` uses `DATABASE_URL` when set (normalizing `postgres://`/`postgresql://` to `postgresql+psycopg://`, as injected by Render/Railway/Koyeb) or builds it from `POSTGRES_*`. The production Neon URL lives only in the git-ignored `.env.production` (`.gitignore` ignores `.env.*` except `.env.example`); docker-compose never reads it.
- **Deploy:** the `Dockerfile` runs as non-root `appuser` and binds `${PORT:-8000}`. `render.yaml` is a Render Blueprint for the **web service only** (free plan, region `virginia`): the database is an external persistent Postgres (Neon, AWS us-east-1, direct/non-pooled connection string) pasted into `DATABASE_URL` — don't add a Render free Postgres, it expires and deletes data. `AUTH_SECRET_KEY` is generated; `DATABASE_URL`/`AUTH_EMAIL`/`AUTH_PASSWORD` are set in the dashboard (`sync: false`); `COOKIE_SECURE=true`, `APP_ENV=production` (also enables HSTS and disables `/docs`), `TRUSTED_PROXY_HOPS=1`. Failed logins and 429s are logged as WARNING with the computed IP and raw `X-Forwarded-For` (never the password/e-mail) — use them to validate `TRUSTED_PROXY_HOPS`.
- **Front-end:** `app/static/index.html` is served at `/`, assets under `/static`. Microsoft To Do–style layout: sidebar (player card + lists: all/completed/store/one per attribute), main list with quick-add, and a details drawer. `app.js` holds a global `state` object, loads all quests (paging through `/api/quests` 100 at a time) and filters per view client-side, and talks to the API same-origin through `apiFetch()`, which surfaces the API's `detail` field as the error message (shown via toasts). DOM is built with `createElement`/`textContent` (no `innerHTML` with data). Light/dark theme and last view are stored in `localStorage` (`quest-theme`, `quest-view`). Any 401 from `apiFetch()` (except on login) shows the `#tela-login` screen instead of a toast (`notificarErro()` skips them); "Sair" calls logout; the player card has "Resetar progresso" (dialog requiring the word RESETAR); quest rows have a hover delete button (`confirm()` first). No build step.

## Regras de AppSec e Concorrência

- Nunca remover ou contornar `lock=True` (`SELECT FOR UPDATE`) em operações que alterem XP, créditos, inventário ou status de quests/recompensas.
- Sempre validar transição de estado (ex: impedir concluir quest já concluída ou resgatar item sem saldo) dentro da mesma transação travada.
- Nunca expor stack traces internos ou segredos do `.env` nas respostas HTTP.

## Modo Didático (Python & Arquitetura)

- Antes de escrever código novo, apresentar um plano curto das mudanças e aguardar aprovação quando estiver fora do auto mode.
- Após cada alteração em arquivos `.py`, explicar de forma objetiva o que os recursos de Python/FastAPI usados fazem (ex: `Depends()`, `Session`, transações, type hints, list comprehensions), para consolidar meu aprendizado na linguagem.
