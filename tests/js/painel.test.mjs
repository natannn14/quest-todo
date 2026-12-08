// Painel de detalhes: o que a pessoa digitou não pode sumir nem virar outro valor.
import assert from "node:assert/strict";
import test from "node:test";
import { carregarApp } from "./dom.mjs";

const quest = (campos = {}) => ({
  id: 1,
  titulo: "Estudar redes",
  descricao: null,
  atributo_id: 1,
  dificuldade: "Média",
  status: "pendente",
  recompensa_xp: 50,
  recompensa_creditos: 25,
  criada_em: "2026-01-01T12:00:00Z",
  concluida_em: null,
  ...campos,
});

function comPainelAberto(campos) {
  const app = carregarApp();
  app.contexto.q = quest(campos);
  app.rodar("state.quests = [q]; abrirDrawer(1)");
  return app;
}

// Simula o que o recarregar() faz depois de qualquer ação: dados novos e painel redesenhado
function chegamDados(app, campos) {
  app.contexto.q = quest(campos);
  app.rodar("state.quests = [q]; renderDrawer()");
}

test("recarregar não apaga o que ainda não foi salvo", () => {
  const app = comPainelAberto();
  app.$("drawer-descricao").value = "rascunho";
  app.$("drawer-xp").value = "80";
  chegamDados(app);
  assert.equal(app.$("drawer-descricao").value, "rascunho");
  assert.equal(String(app.$("drawer-xp").value), "80");
});

test("campo que não foi editado acompanha o dado novo", () => {
  const app = comPainelAberto();
  app.$("drawer-descricao").value = "rascunho";
  chegamDados(app, { titulo: "Título vindo do servidor" });
  assert.equal(app.$("drawer-titulo").value, "Título vindo do servidor");
});

test("quest concluída descarta o rascunho e mostra o que foi salvo", () => {
  const app = comPainelAberto();
  app.$("drawer-descricao").value = "rascunho";
  chegamDados(app, { status: "concluída", concluida_em: "2026-01-02T12:00:00Z" });
  assert.equal(app.$("drawer-descricao").value, "");
});

test("reabrir o painel começa dos dados salvos", () => {
  const app = comPainelAberto();
  app.$("drawer-descricao").value = "rascunho";
  app.rodar("fecharDrawer(); abrirDrawer(1)");
  assert.equal(app.$("drawer-descricao").value, "");
});

for (const campo of ["drawer-xp", "drawer-creditos"]) {
  test(`salvar com ${campo} vazio avisa e não grava zero`, async () => {
    const app = comPainelAberto();
    app.$(campo).value = "";
    await app.contexto.salvarQuest({ preventDefault() {} });
    assert.deepEqual(app.requisicoes, []);
    assert.deepEqual(app.toasts(), ["Preencha XP e Créditos antes de salvar. Créditos pode ser 0."]);
  });
}
