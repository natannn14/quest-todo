// Mensagens que a pessoa vê quando algo não dá certo.
import assert from "node:assert/strict";
import test from "node:test";
import { carregarApp } from "./dom.mjs";

test("sem conexão a mensagem vem em português", async () => {
  const app = carregarApp(() => {
    throw new TypeError("Failed to fetch");
  });
  await assert.rejects(app.contexto.apiFetch("/api/quests"), {
    message: "Sem conexão com o servidor. Confira sua internet e tente novamente.",
  });
});

for (const nome of ["a", "   ", "x".repeat(101)]) {
  test(`nome com ${nome.trim().length} caractere(s) avisa o limite e não é enviado`, async () => {
    const app = carregarApp();
    app.contexto.prompt = () => nome;
    await app.contexto.editarNome();
    assert.deepEqual(app.requisicoes, []);
    assert.deepEqual(app.toasts(), ["O nome precisa ter de 2 a 100 caracteres."]);
  });
}

test("cancelar a troca de nome não mostra aviso", async () => {
  const app = carregarApp();
  app.contexto.prompt = () => null;
  await app.contexto.editarNome();
  assert.deepEqual(app.toasts(), []);
});
