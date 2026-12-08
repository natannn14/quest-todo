// Testa o tratamento de erros do front sem navegador e sem dependências (node --test).
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";
import vm from "node:vm";

const codigo = readFileSync(new URL("../../app/static/app.js", import.meta.url), "utf8");

// Carrega o app.js com um DOM mínimo: o suficiente para toasts e apiFetch
function carregarApp(resposta) {
  const toasts = [];
  const contexto = vm.createContext({
    document: {
      addEventListener() {},
      getElementById: () => ({ appendChild: (filho) => toasts.push(filho) }),
      createElement: () => ({ remove() {} }),
    },
    setTimeout() {},
    fetch: async () => resposta,
  });
  vm.runInContext(codigo, contexto);
  return { contexto, toasts };
}

test("erro da API aparece em um toast", () => {
  const { contexto, toasts } = carregarApp();
  contexto.notificarErro(new Error("O atributo 'Código' já existe."));
  assert.equal(toasts.length, 1);
  assert.equal(toasts[0].textContent, "O atributo 'Código' já existe.");
  assert.equal(toasts[0].className, "toast error");
});

test("401 não gera toast (a tela de login já cobre)", () => {
  const { contexto, toasts } = carregarApp();
  contexto.notificarErro(Object.assign(new Error("Não autenticado."), { naoAutenticado: true }));
  assert.equal(toasts.length, 0);
});

test("erro de validação (422) vira mensagem legível", async () => {
  const { contexto } = carregarApp({
    ok: false,
    status: 422,
    json: async () => ({ detail: [{ loc: ["body", "titulo"], msg: "String should have at least 2 characters" }] }),
  });
  await assert.rejects(contexto.apiFetch("/api/quests"), (erro) => {
    assert.equal(erro.message, "Dados inválidos. Confira os campos e tente novamente.");
    return true;
  });
});
