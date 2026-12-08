// Uso só pelo teclado: setas na dificuldade e foco de volta depois de fechar o painel.
import assert from "node:assert/strict";
import test from "node:test";
import { carregarApp } from "./dom.mjs";

function grupo(app) {
  const botoes = ["Fácil", "Média", "Difícil"].map((dif) => ({
    dataset: { dif },
    disabled: false,
    clicado: 0,
    focado: 0,
    click() {
      this.clicado++;
    },
    focus() {
      this.focado++;
    },
    classList: { toggle() {} },
    setAttribute() {},
  }));
  return { botoes, container: { querySelectorAll: () => botoes } };
}

const tecla = (key, target) => ({ key, target: { closest: () => target }, preventDefault() {} });

for (const [key, de, para] of [
  ["ArrowRight", 1, 2],
  ["ArrowDown", 2, 0],
  ["ArrowLeft", 0, 2],
  ["ArrowUp", 1, 0],
]) {
  test(`${key} leva da opção ${de} para a ${para}`, () => {
    const app = carregarApp();
    const { botoes, container } = grupo(app);
    app.contexto.navegarSegmented(container, tecla(key, botoes[de]));
    assert.deepEqual(botoes.map((b) => [b.clicado, b.focado]), [0, 1, 2].map((i) => (i === para ? [1, 1] : [0, 0])));
  });
}

test("só a opção marcada entra na ordem do Tab", () => {
  const app = carregarApp();
  const { botoes, container } = grupo(app);
  app.contexto.marcarSegmented(container, "Difícil");
  assert.deepEqual(botoes.map((b) => b.tabIndex), [-1, -1, 0]);
});

test("fechar o painel devolve o foco à linha da quest, mesmo redesenhada", () => {
  const app = carregarApp();
  let focada = 0;
  app.contexto.linha = { focus: () => focada++ };
  app.rodar(`
    document.querySelector = (s) => (s === '.task[data-id="7"]' ? linha : null);
    state.questAberta = 7;
    $("drawer").hidden = false;
    fecharDrawer();
  `);
  assert.equal(focada, 1);
});
