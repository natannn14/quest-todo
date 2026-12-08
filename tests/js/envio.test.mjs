// Enter duas vezes seguidas não pode criar o mesmo item duas vezes.
import assert from "node:assert/strict";
import test from "node:test";
import { carregarApp } from "./dom.mjs";

const evento = () => ({ preventDefault() {}, target: { reset() {} } });

function app() {
  const a = carregarApp((url) => (url.startsWith("/api/perfil") ? { atributos: [] } : []));
  // Redesenhar a tela não é o que está em teste
  a.rodar("recarregar = async () => {}");
  return a;
}

for (const [nome, funcao, campos, rota] of [
  ["quest", "criarQuestRapida", { "quick-titulo": "Estudar", "quick-atributo": "1" }, "/api/quests"],
  ["recompensa", "criarRecompensa", { "recompensa-titulo": "Filme", "recompensa-custo": "10" }, "/api/recompensas"],
]) {
  test(`envio duplo cria uma só ${nome}`, async () => {
    const a = app();
    Object.entries(campos).forEach(([id, valor]) => (a.$(id).value = valor));
    await Promise.all([a.contexto[funcao](evento()), a.contexto[funcao](evento())]);
    assert.equal(a.requisicoes.filter((r) => r.url === rota).length, 1);
  });

  test(`depois de terminar, dá para criar outra ${nome}`, async () => {
    const a = app();
    for (let i = 0; i < 2; i++) {
      Object.entries(campos).forEach(([id, valor]) => (a.$(id).value = valor));
      await a.contexto[funcao](evento());
    }
    assert.equal(a.requisicoes.filter((r) => r.url === rota).length, 2);
  });
}
