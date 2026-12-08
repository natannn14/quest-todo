import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";
import vm from "node:vm";

const codigo = readFileSync(new URL("../../app/static/app.js", import.meta.url), "utf8");

test("o front busca todas as páginas de quests", async () => {
  const todas = Array.from({ length: 205 }, (_, id) => ({ id }));
  const contexto = vm.createContext({
    document: { addEventListener() {} },
    URL,
    fetch: async (url) => {
      const offset = Number(new URL(url, "http://local").searchParams.get("offset") || 0);
      return { ok: true, status: 200, json: async () => todas.slice(offset, offset + 100) };
    },
  });
  vm.runInContext(codigo, contexto);
  await contexto.carregarQuests();
  assert.equal(vm.runInContext("state.quests.length", contexto), 205);
});
