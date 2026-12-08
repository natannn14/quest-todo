"""
Script temporário para testar prevenção de Race Condition (TOCTOU).
Dispara 15 requisições simultâneas contra uma API local usando apenas
bibliotecas nativas do Python.

ATENÇÃO: o teste GRAVA dados (cria quest, ganha XP ou gasta créditos) na API
apontada. O padrão é http://localhost:8000; para usar outra, passe --url ou
defina BASE_URL.

A API exige login: as credenciais vêm das variáveis de ambiente AUTH_EMAIL e
AUTH_PASSWORD (as mesmas do .env). Exemplo carregando o .env no shell:
  set -a; . ./.env; set +a

Uso:
  python scripts/test_race_condition.py
  python scripts/test_race_condition.py --mode recompensa --id 1
  python scripts/test_race_condition.py --mode quest --id 1
  python scripts/test_race_condition.py --url http://localhost:8001
"""

import argparse
import json
import os
import urllib.error
import urllib.request
from collections import Counter
from concurrent.futures import ThreadPoolExecutor

BASE_URL = os.environ.get("BASE_URL", "http://localhost:8000")
TOTAL_REQUISICOES = 15
COOKIE_SESSAO = ""


def request_json(method: str, path: str, payload: dict | None = None) -> tuple[int, dict | str]:
    url = f"{BASE_URL}{path}"
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    headers = {"Content-Type": "application/json"} if payload is not None else {}
    if COOKIE_SESSAO:
        headers["Cookie"] = COOKIE_SESSAO
    req = urllib.request.Request(url, data=data, headers=headers, method=method)

    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            body = resp.read().decode("utf-8")
            return resp.status, json.loads(body) if body else {}
    except urllib.error.HTTPError as err:
        body = err.read().decode("utf-8")
        try:
            return err.code, json.loads(body)
        except json.JSONDecodeError:
            return err.code, body


def fazer_login() -> None:
    """Autentica na API e guarda o cookie de sessão para as próximas requisições."""
    global COOKIE_SESSAO
    email = os.environ.get("AUTH_EMAIL")
    senha = os.environ.get("AUTH_PASSWORD")
    if not email or not senha:
        raise SystemExit("Defina AUTH_EMAIL e AUTH_PASSWORD no ambiente (ex.: set -a; . ./.env; set +a).")

    req = urllib.request.Request(
        f"{BASE_URL}/api/auth/login",
        data=json.dumps({"email": email, "senha": senha}).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            set_cookie = resp.headers.get("Set-Cookie", "")
    except urllib.error.HTTPError as err:
        raise SystemExit(f"Falha no login: HTTP {err.code}") from err
    COOKIE_SESSAO = set_cookie.split(";", 1)[0]


def criar_quest_de_teste() -> int:
    """
    Cria sempre uma quest dedicada ao teste, para nunca concluir uma quest real do usuário.
    (O XP/créditos ganhos podem ser zerados depois com POST /api/perfil/reset.)
    """
    _, atributos = request_json("GET", "/api/atributos")
    atributo_id = atributos[0]["id"]
    status_create, nova_quest = request_json(
        "POST",
        "/api/quests",
        {
            "titulo": "[Teste Race Condition] Missão Simultânea",
            "dificuldade": "Fácil",
            "atributo_id": atributo_id,
        },
    )
    if status_create != 201:
        raise RuntimeError(f"Falha ao criar quest de teste: {status_create} {nova_quest}")
    return nova_quest["id"]


def main() -> None:
    global BASE_URL
    parser = argparse.ArgumentParser(description="Teste de concorrência (TOCTOU)")
    parser.add_argument("--mode", choices=["quest", "recompensa"], default="quest")
    parser.add_argument("--id", type=int, default=None, help="ID da quest ou recompensa")
    parser.add_argument("--url", default=BASE_URL, help="endereço da API (padrão: %(default)s)")
    args = parser.parse_args()
    BASE_URL = args.url.rstrip("/")
    fazer_login()

    if args.mode == "quest":
        target_id = args.id if args.id is not None else criar_quest_de_teste()
        method = "PATCH"
        path = f"/api/quests/{target_id}/concluir"
    else:
        if args.id is None:
            _, recompensas = request_json("GET", "/api/recompensas")
            if not recompensas:
                raise RuntimeError("Nenhuma recompensa cadastrada para testar.")
            target_id = recompensas[0]["id"]
        else:
            target_id = args.id
        method = "POST"
        path = f"/api/recompensas/{target_id}/resgatar"

    print(f"Disparando {TOTAL_REQUISICOES} requisições simultâneas: {method} {BASE_URL}{path}")

    with ThreadPoolExecutor(max_workers=TOTAL_REQUISICOES) as executor:
        resultados = list(
            executor.map(lambda _: request_json(method, path), range(TOTAL_REQUISICOES))
        )

    contagem = Counter(status for status, _ in resultados)
    print("\nResumo dos status HTTP retornados:")
    for status_code, qtd in sorted(contagem.items()):
        print(f"  HTTP {status_code}: {qtd}x")

    sucessos = contagem.get(200, 0)
    bloqueios = contagem.get(400, 0) + contagem.get(409, 0)
    print(f"\nResultado: {sucessos} sucesso(s) (200 OK) | {bloqueios} bloqueada(s) (400/409)")


if __name__ == "__main__":
    main()
