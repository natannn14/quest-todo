// DOM mínimo para testar o app.js no Node, sem navegador e sem dependências.
import { readFileSync } from "node:fs";
import vm from "node:vm";

const codigo = readFileSync(new URL("../../app/static/app.js", import.meta.url), "utf8");

function elemento() {
  const classes = new Set();
  return {
    value: "",
    textContent: "",
    hidden: false,
    disabled: false,
    checked: false,
    dataset: {},
    style: {},
    filhos: [],
    classList: {
      add: (...n) => n.forEach((c) => classes.add(c)),
      remove: (...n) => n.forEach((c) => classes.delete(c)),
      toggle: (c, ligar) => (ligar ? classes.add(c) : classes.delete(c)),
      contains: (c) => classes.has(c),
    },
    appendChild(filho) {
      this.filhos.push(filho);
    },
    querySelectorAll: () => [],
    setAttribute() {},
    removeAttribute() {},
    focus() {},
    reset() {},
    remove() {},
    setSelectionRange() {},
  };
}

// responder(url, opcoes) devolve o corpo JSON de cada requisição
export function carregarApp(responder = () => ({})) {
  const porId = new Map();
  const requisicoes = [];
  const document = {
    activeElement: null,
    body: elemento(),
    addEventListener() {},
    contains: () => false,
    createElement: elemento,
    querySelector: () => null,
    querySelectorAll: () => [],
    getElementById(id) {
      if (!porId.has(id)) porId.set(id, elemento());
      return porId.get(id);
    },
  };
  const contexto = vm.createContext({
    document,
    setTimeout() {},
    fetch: async (url, opcoes = {}) => {
      requisicoes.push({ url, metodo: opcoes.method || "GET", corpo: opcoes.body && JSON.parse(opcoes.body) });
      const corpo = await responder(url, opcoes);
      return { ok: true, status: 200, json: async () => corpo };
    },
  });
  vm.runInContext(codigo, contexto);
  return {
    contexto,
    requisicoes,
    $: (id) => document.getElementById(id),
    rodar: (js) => vm.runInContext(js, contexto),
    toasts: () => document.getElementById("toast-container").filhos.map((t) => t.textContent),
  };
}
