"""
Script temporário para testar prevenção de Race Condition (TOCTOU).
Dispara 15 requisições simultâneas contra a API local (http://localhost:8000)
usando apenas bibliotecas nativas do Python.

Uso:
  python scripts/test_race_condition.py
  python scripts/test_race_condition.py --mode recompensa --id 1
  python scripts/test_race_condition.py --mode quest --id 1
"""

import argparse
import json
import urllib.error
import urllib.request
from collections import Counter
from concurrent.futures import ThreadPoolExecutor

BASE_URL = "http://localhost:8000"
TOTAL_REQUISICOES = 15


def request_json(method: str, path: str, payload: dict | None = None) -> tuple[int, dict | str]:
    url = f"{BASE_URL}{path}"
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    headers = {"Content-Type": "application/json"} if payload is not None else {}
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


def obter_ou_criar_quest_pendente() -> int:
    status_code, quests = request_json("GET", "/api/quests?status=pendente")
    if status_code == 200 and isinstance(quests, list) and quests:
        return quests[0]["id"]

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
    parser = argparse.ArgumentParser(description="Teste de concorrência (TOCTOU)")
    parser.add_argument("--mode", choices=["quest", "recompensa"], default="quest")
    parser.add_argument("--id", type=int, default=None, help="ID da quest ou recompensa")
    args = parser.parse_args()

    if args.mode == "quest":
        target_id = args.id if args.id is not None else obter_ou_criar_quest_pendente()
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
