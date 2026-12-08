// ==========================================================================
// Quest To-Do — interface estilo Microsoft To Do (JS puro, sem build)
// ==========================================================================

// Estado global simples da interface
const state = {
  perfil: null,
  atributos: [],
  quests: [], // todas as quests (pendentes + concluídas); filtradas no cliente por view
  recompensas: [],
  ranking: null,
  historico: [],
  view: "todas", // "todas" | "concluidas" | "loja" | "atributo:ID"
  questAberta: null, // id da quest exibida no drawer
  dificuldadeRapida: "Média",
  concluindo: new Set(), // ids com conclusão em andamento (evita clique duplo)
  recemCriada: null, // "quest:ID" ou "recompensa:ID" que deve entrar animando
};

// Apenas para pré-visualização na interface; o back-end é quem aplica os valores reais
const RECOMPENSAS_PADRAO = {
  "Fácil": { xp: 25, creditos: 10 },
  "Média": { xp: 50, creditos: 25 },
  "Difícil": { xp: 100, creditos: 60 },
};

const PENDENTE = "pendente";
const CONCLUIDA = "concluída";

const $ = (id) => document.getElementById(id);

// Helper genérico para requisições JSON na mesma origem (sem CORS)
async function apiFetch(url, options = {}) {
  const config = {
    headers: { "Content-Type": "application/json", ...(options.headers || {}) },
    ...options,
  };

  let response;
  try {
    response = await fetch(url, config);
  } catch (e) {
    // O fetch só falha assim quando nem chegou resposta (sem rede ou servidor fora do ar)
    throw new Error("Sem conexão com o servidor. Confira sua internet e tente novamente.");
  }
  if (response.status === 204) {
    return null;
  }

  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    // Em erros de validação (422) o FastAPI devolve "detail" como lista, que não é legível
    const mensagem = Array.isArray(data.detail)
      ? "Dados inválidos. Confira os campos e tente novamente."
      : data.detail || `Erro HTTP ${response.status}`;
    const erro = new Error(mensagem);
    erro.status = response.status;
    // Sessão ausente/expirada: mostra a tela de login (exceto na própria tentativa de login)
    if (response.status === 401 && url !== "/api/auth/login") {
      erro.naoAutenticado = true;
      mostrarLogin();
    }
    throw erro;
  }
  return data;
}

// Exibe o erro da API em toast (401 já é tratado pela tela de login)
function notificarErro(err) {
  if (err && err.naoAutenticado) return;
  showToast(err.message, "error");
}

// Notificações Toast
function showToast(mensagem, tipo = "success") {
  const container = document.getElementById("toast-container");
  const toast = document.createElement("div");
  toast.className = `toast ${tipo}`;
  toast.textContent = mensagem;
  container.appendChild(toast);

  setTimeout(() => {
    toast.classList.add("saindo");
    setTimeout(() => toast.remove(), 200);
  }, 4000);
}

// Cria um elemento com classe e texto (sempre via textContent: evita XSS)
function el(tag, className, texto) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (texto !== undefined && texto !== null) node.textContent = texto;
  return node;
}

function criarCheckSvg() {
  const ns = "http://www.w3.org/2000/svg";
  const svg = document.createElementNS(ns, "svg");
  svg.setAttribute("viewBox", "0 0 24 24");
  svg.setAttribute("aria-hidden", "true");
  const circle = document.createElementNS(ns, "circle");
  circle.setAttribute("cx", "12");
  circle.setAttribute("cy", "12");
  circle.setAttribute("r", "10");
  const path = document.createElementNS(ns, "path");
  path.setAttribute("d", "M7 12.5l3.2 3.2L17 9");
  svg.append(circle, path);
  return svg;
}

function formatarData(iso) {
  return new Date(iso).toLocaleString("pt-BR", { dateStyle: "short", timeStyle: "short" });
}

function atributoDaView() {
  if (!state.view.startsWith("atributo:")) return null;
  const id = Number(state.view.split(":")[1]);
  return state.atributos.find((a) => a.id === id) || null;
}

// ==========================================================================
// Tema claro/escuro
// ==========================================================================

function aplicarTema(tema) {
  document.documentElement.dataset.theme = tema;
  try {
    localStorage.setItem("quest-theme", tema);
  } catch (e) {
    /* localStorage indisponível: apenas não persiste */
  }
  const escuro = tema === "dark";
  $("tema-icone").textContent = escuro ? "☀" : "☾";
  $("tema-label").textContent = escuro ? "Tema claro" : "Tema escuro";
}

// ==========================================================================
// Renderização: sidebar e cartão do jogador
// ==========================================================================

function renderPlayerCard() {
  const p = state.perfil;
  if (!p) return;

  $("hud-nivel").textContent = p.nivel;
  $("btn-editar-nome").textContent = p.nome;
  $("btn-patentes").textContent = p.patente_atual;
  $("hud-creditos").textContent = p.creditos_lazer;

  const xpNoNivel = p.xp_total % 100;
  $("hud-xp-nivel").textContent = `${xpNoNivel} / 100 XP`;
  $("hud-xp-total").textContent = `${p.xp_total} XP total`;
  $("hud-xp-barra").style.transform = `scaleX(${xpNoNivel / 100})`;
  $("hud-xp-progress").setAttribute("aria-valuenow", String(xpNoNivel));

  $("hud-proxima-patente").textContent = p.proxima_patente
    ? `Faltam ${p.xp_para_proxima_patente} XP p/ ${p.proxima_patente}`
    : "Patente máxima!";
}

function renderSidebar() {
  const pendentes = state.quests.filter((q) => q.status === PENDENTE);
  const concluidas = state.quests.filter((q) => q.status === CONCLUIDA);

  $("count-todas").textContent = pendentes.length || "";
  $("count-concluidas").textContent = concluidas.length || "";
  $("count-loja").textContent = state.perfil ? `🪙 ${state.perfil.creditos_lazer}` : "";

  const nav = $("nav-atributos");
  nav.replaceChildren();
  state.atributos.forEach((attr) => {
    const btn = el("button", "nav-item");
    btn.type = "button";
    btn.dataset.view = `atributo:${attr.id}`;

    const icon = el("span", "nav-icon", "◆");
    icon.setAttribute("aria-hidden", "true");
    const label = el("span", "nav-label", attr.nome);
    const lvl = el("span", "nav-attr-lvl", `Nv ${attr.nivel}`);
    const qtd = pendentes.filter((q) => q.atributo_id === attr.id).length;
    const count = el("span", "nav-count", qtd || "");

    btn.append(icon, label, lvl, count);
    nav.appendChild(btn);
  });

  document.querySelectorAll(".nav-item").forEach((b) => {
    const ativo = b.dataset.view === state.view;
    b.classList.toggle("active", ativo);
    if (ativo) b.setAttribute("aria-current", "page");
    else b.removeAttribute("aria-current");
  });
}

// Popula selects de atributo (adição rápida e drawer)
function renderSelectsAtributos() {
  const attrView = atributoDaView();
  [$("quick-atributo"), $("drawer-atributo")].forEach((select) => {
    const atual = select.value;
    select.replaceChildren();
    state.atributos.forEach((attr) => {
      const opt = el("option", null, attr.nome);
      opt.value = attr.id;
      select.appendChild(opt);
    });
    if (atual && state.atributos.some((a) => String(a.id) === atual)) {
      select.value = atual;
    }
  });
  if (attrView) $("quick-atributo").value = attrView.id;
}

// ==========================================================================
// Renderização: área principal
// ==========================================================================

function marcarSeRecemCriada(li, chave) {
  if (state.recemCriada !== chave) return;
  li.classList.add("nova");
  state.recemCriada = null;
}

function renderQuestRow(q) {
  const li = el("li", `task${q.status === CONCLUIDA ? " done" : ""}`);
  li.dataset.id = q.id;
  li.tabIndex = 0;
  li.setAttribute("aria-label", `Quest: ${q.titulo}`);
  if (state.questAberta === q.id) li.classList.add("selected");
  marcarSeRecemCriada(li, `quest:${q.id}`);

  const check = el("button", "check");
  check.type = "button";
  check.appendChild(criarCheckSvg());
  if (q.status === CONCLUIDA) {
    check.disabled = true;
    check.setAttribute("aria-label", "Quest concluída");
  } else {
    check.setAttribute("aria-label", `Concluir quest ${q.titulo}`);
    check.addEventListener("click", (e) => {
      e.stopPropagation();
      concluirQuest(q.id);
    });
  }

  const body = el("div", "task-body");
  const title = el("div", "task-title", q.titulo);
  const meta = el("div", "task-meta");

  if (!state.view.startsWith("atributo:")) {
    meta.appendChild(el("span", "meta-attr", q.atributo_nome));
  }
  const dif = el("span");
  const dot = el("span", `dif-dot dif-${q.dificuldade}`);
  dif.append(dot, document.createTextNode(q.dificuldade));
  meta.appendChild(dif);
  meta.appendChild(el("span", null, `⭐ +${q.recompensa_xp} XP`));
  meta.appendChild(el("span", null, `🪙 +${q.recompensa_creditos}`));
  if (q.descricao) meta.appendChild(el("span", null, "📝"));
  if (q.status === CONCLUIDA && q.concluida_em) {
    meta.appendChild(el("span", null, `Concluída ${formatarData(q.concluida_em)}`));
  }

  body.append(title, meta);

  const side = el("div", "task-side");
  const btnDel = el("button", "icon-btn danger task-del", "🗑");
  btnDel.type = "button";
  btnDel.title = "Excluir quest";
  btnDel.setAttribute("aria-label", `Excluir quest ${q.titulo}`);
  btnDel.addEventListener("click", (e) => {
    e.stopPropagation();
    removerQuest(q.id);
  });
  side.appendChild(btnDel);

  li.append(check, body, side);

  li.addEventListener("click", () => abrirDrawer(q.id));
  li.addEventListener("keydown", (e) => {
    if (e.key === "Enter" && e.target === li) abrirDrawer(q.id);
  });
  return li;
}

function renderEmpty(container, titulo, texto) {
  container.replaceChildren(el("strong", null, titulo), document.createTextNode(texto));
  container.hidden = false;
}

function renderQuests() {
  const listaPend = $("lista-pendentes");
  const listaConc = $("lista-concluidas");
  const bloco = $("bloco-concluidas");
  const empty = $("empty-quests");
  listaPend.replaceChildren();
  listaConc.replaceChildren();
  empty.hidden = true;
  bloco.hidden = true;

  const attr = atributoDaView();
  let principais = [];
  let concluidasBloco = [];

  if (state.view === "concluidas") {
    principais = state.quests
      .filter((q) => q.status === CONCLUIDA)
      .sort((a, b) => new Date(b.concluida_em) - new Date(a.concluida_em));
  } else {
    const base = attr ? state.quests.filter((q) => q.atributo_id === attr.id) : state.quests;
    principais = base.filter((q) => q.status === PENDENTE);
    if (attr) {
      concluidasBloco = base
        .filter((q) => q.status === CONCLUIDA)
        .sort((a, b) => new Date(b.concluida_em) - new Date(a.concluida_em));
    }
  }

  principais.forEach((q) => listaPend.appendChild(renderQuestRow(q)));
  concluidasBloco.forEach((q) => listaConc.appendChild(renderQuestRow(q)));

  if (concluidasBloco.length) {
    bloco.hidden = false;
    $("count-bloco-concluidas").textContent = concluidasBloco.length;
  }

  if (!principais.length) {
    if (state.view === "concluidas") {
      renderEmpty(empty, "Nada concluído ainda", "Conclua uma quest para vê-la aqui.");
    } else if (!(attr ? state.quests.some((q) => q.atributo_id === attr.id) : state.quests.length)) {
      renderEmpty(
        empty,
        "Nenhuma quest por aqui",
        "Escreva uma tarefa no campo acima e pressione Enter. Ao concluir, você ganha XP e créditos."
      );
    } else {
      renderEmpty(empty, "Tudo em dia! 🎉", "Todas as quests desta lista foram concluídas.");
    }
  }
}

function renderLoja() {
  const lista = $("lista-recompensas");
  lista.replaceChildren();
  $("empty-recompensas").hidden = state.recompensas.length > 0;

  const saldo = state.perfil ? state.perfil.creditos_lazer : 0;

  state.recompensas.forEach((rec) => {
    const li = el("li", "task reward");
    marcarSeRecemCriada(li, `recompensa:${rec.id}`);

    const icon = el("span", "reward-icon", "🎁");
    icon.setAttribute("aria-hidden", "true");

    const body = el("div", "task-body");
    body.appendChild(el("div", "task-title", rec.titulo));
    const meta = el("div", "task-meta");
    if (rec.descricao) meta.appendChild(el("span", null, rec.descricao));
    meta.appendChild(el("span", null, `Resgatada ${rec.vezes_resgatada}x`));
    body.appendChild(meta);

    const side = el("div", "task-side");
    side.appendChild(el("span", "reward-cost", `🪙 ${rec.custo_creditos}`));

    // Sem saldo não há o que clicar: mostra quanto falta em vez de um botão
    let acao;
    if (saldo >= rec.custo_creditos) {
      acao = el("button", "ghost-btn accent", "Resgatar");
      acao.type = "button";
      acao.addEventListener("click", () => resgatarRecompensa(rec.id, acao));
    } else {
      const faltam = rec.custo_creditos - saldo;
      acao = el("span", "reward-falta", `Faltam ${faltam} crédito${faltam === 1 ? "" : "s"}`);
    }

    const btnDel = el("button", "icon-btn danger", "🗑");
    btnDel.type = "button";
    btnDel.title = "Excluir recompensa";
    btnDel.setAttribute("aria-label", `Excluir recompensa ${rec.titulo}`);
    btnDel.addEventListener("click", () => removerRecompensa(rec.id, rec.titulo));

    side.append(acao, btnDel);
    li.append(icon, body, side);
    lista.appendChild(li);
  });
}

function renderHistorico() {
  const lista = $("lista-historico");
  lista.replaceChildren();
  $("empty-historico").hidden = state.historico.length > 0;

  state.historico.forEach((h) => {
    const li = el("li", "hist-item");
    const desc = el("div", "hist-desc");
    desc.appendChild(el("div", null, h.descricao));
    desc.appendChild(el("div", "muted small", formatarData(h.criado_em)));

    const gains = el("div", "hist-gains");
    gains.appendChild(el("span", "gain-xp", `+${h.xp_ganho} XP`));
    gains.appendChild(el("span", "gain-cred", `+${h.creditos_ganhos} 🪙`));

    li.append(desc, gains);
    lista.appendChild(li);
  });
}

function renderHeader() {
  const attr = atributoDaView();
  const titulo = $("view-titulo");
  const sub = $("view-subtitulo");
  const btnExcluirAttr = $("btn-excluir-atributo");
  const attrProgress = $("attr-progress");
  btnExcluirAttr.hidden = !attr;
  attrProgress.hidden = !attr;

  if (attr) {
    titulo.textContent = attr.nome;
    sub.textContent = `Nível ${attr.nivel} · ${attr.xp} XP acumulado`;
    const xpNoNivel = attr.xp % 100;
    $("attr-xp-barra").style.transform = `scaleX(${xpNoNivel / 100})`;
    $("attr-xp-texto").textContent = `${xpNoNivel} / 100 XP`;
  } else if (state.view === "concluidas") {
    titulo.textContent = "Concluídas";
    const n = state.quests.filter((q) => q.status === CONCLUIDA).length;
    sub.textContent = `${n} quest${n === 1 ? "" : "s"} concluída${n === 1 ? "" : "s"}`;
  } else if (state.view === "loja") {
    titulo.textContent = "Loja de Recompensas";
    sub.textContent = `Saldo disponível: ${state.perfil ? state.perfil.creditos_lazer : 0} créditos`;
  } else {
    titulo.textContent = "Todas as Quests";
    const hoje = new Date().toLocaleDateString("pt-BR", {
      weekday: "long",
      day: "numeric",
      month: "long",
    });
    sub.textContent = hoje.charAt(0).toUpperCase() + hoje.slice(1);
  }

  $("topbar-titulo").textContent = titulo.textContent;
  document.title = `${titulo.textContent} • Quest To-Do`;
}

function renderView() {
  // Atributo removido ou inexistente: volta para "Todas"
  if (state.view.startsWith("atributo:") && !atributoDaView()) {
    state.view = "todas";
  }

  const isLoja = state.view === "loja";
  $("view-quests").hidden = isLoja;
  $("view-loja").hidden = !isLoja;
  $("quick-add").hidden = state.view === "concluidas";

  renderHeader();
  renderSidebar();
  renderSelectsAtributos();
  if (isLoja) {
    renderLoja();
    renderHistorico();
  } else {
    renderQuests();
  }
}

function atualizarPreviewRapido() {
  const r = RECOMPENSAS_PADRAO[state.dificuldadeRapida];
  $("quick-preview").textContent = `⭐ +${r.xp} XP · 🪙 +${r.creditos}`;
}

function marcarSegmented(container, valor) {
  container.querySelectorAll("button[data-dif]").forEach((b) => {
    const ativo = b.dataset.dif === valor;
    b.classList.toggle("active", ativo);
    b.setAttribute("aria-checked", String(ativo));
    b.tabIndex = ativo ? 0 : -1; // grupo de rádio: um Tab entra, as setas escolhem
  });
}

function navegarSegmented(container, e) {
  const passo = { ArrowRight: 1, ArrowDown: 1, ArrowLeft: -1, ArrowUp: -1 }[e.key];
  const atual = e.target.closest("button[data-dif]");
  if (!passo || !atual) return;
  e.preventDefault();
  const botoes = [...container.querySelectorAll("button[data-dif]")];
  const destino = botoes[(botoes.indexOf(atual) + passo + botoes.length) % botoes.length];
  if (destino.disabled) return;
  destino.click();
  destino.focus();
}

// ==========================================================================
// Drawer de detalhes
// ==========================================================================

let drawerOrigem = null;
let drawerDificuldade = null;
// Valores que o painel recebeu por último: o que estiver diferente deles foi digitado e não pode ser apagado
let drawerBase = null;

function renderDrawer() {
  const q = state.quests.find((x) => x.id === state.questAberta);
  if (!q) {
    fecharDrawer();
    return;
  }

  const concluida = q.status === CONCLUIDA;
  const valores = {
    "drawer-titulo": q.titulo,
    "drawer-descricao": q.descricao || "",
    "drawer-atributo": String(q.atributo_id),
    "drawer-xp": String(q.recompensa_xp),
    "drawer-creditos": String(q.recompensa_creditos),
  };
  // Mesma quest ainda pendente: preserva os campos editados; senão, preenche tudo
  const base = !concluida && drawerBase && drawerBase.id === q.id ? drawerBase : null;
  Object.entries(valores).forEach(([id, valor]) => {
    if (!base || $(id).value === base.valores[id]) $(id).value = valor;
  });
  if (!base || drawerDificuldade === base.dificuldade) drawerDificuldade = q.dificuldade;
  drawerBase = { id: q.id, valores, dificuldade: q.dificuldade };
  marcarSegmented($("drawer-dificuldade"), drawerDificuldade);

  const campos = [
    $("drawer-titulo"),
    $("drawer-descricao"),
    $("drawer-atributo"),
    $("drawer-xp"),
    $("drawer-creditos"),
    $("drawer-salvar"),
    ...$("drawer-dificuldade").querySelectorAll("button"),
  ];
  campos.forEach((c) => (c.disabled = concluida));
  $("drawer-aviso").hidden = !concluida;

  const check = $("drawer-check");
  check.classList.toggle("checked", concluida);
  check.disabled = concluida || state.concluindo.has(q.id);
  check.setAttribute("aria-label", concluida ? "Quest concluída" : "Concluir quest");

  let meta = `Criada em ${formatarData(q.criada_em)}`;
  if (q.concluida_em) meta += ` · Concluída em ${formatarData(q.concluida_em)}`;
  $("drawer-meta").textContent = meta;
}

function abrirDrawer(questId) {
  drawerOrigem = document.activeElement;
  state.questAberta = questId;
  $("drawer").hidden = false;
  renderDrawer();
  document.querySelectorAll(".task[data-id]").forEach((li) => {
    li.classList.toggle("selected", Number(li.dataset.id) === questId);
  });
  const q = state.quests.find((x) => x.id === questId);
  if (q && q.status === PENDENTE) {
    const titulo = $("drawer-titulo");
    titulo.focus();
    // Cursor no início: títulos longos aparecem a partir da primeira letra
    titulo.setSelectionRange(0, 0);
    titulo.scrollLeft = 0;
  } else {
    $("drawer-fechar").focus();
  }
}

function fecharDrawer() {
  const estavaAberto = !$("drawer").hidden;
  const idAberto = state.questAberta;
  state.questAberta = null;
  $("drawer").hidden = true;
  document.querySelectorAll(".task.selected").forEach((li) => li.classList.remove("selected"));
  if (estavaAberto) {
    // Depois de salvar, a lista é redesenhada: procura a linha nova da mesma quest
    const origem =
      drawerOrigem && document.contains(drawerOrigem)
        ? drawerOrigem
        : document.querySelector(`.task[data-id="${idAberto}"]`);
    if (origem) origem.focus();
  }
  drawerOrigem = null;
  drawerBase = null;
}

// ==========================================================================
// Carregamentos da API
// ==========================================================================

async function carregarPerfil() {
  const perfil = await apiFetch("/api/perfil");
  state.perfil = perfil;
  state.atributos = perfil.atributos;
  renderPlayerCard();
}

async function carregarQuests() {
  // A API entrega no máximo 100 por vez: segue pedindo até vir uma página incompleta
  const todas = [];
  let pagina;
  do {
    pagina = await apiFetch(`/api/quests?limit=100&offset=${todas.length}`);
    todas.push(...pagina);
  } while (pagina.length === 100);
  state.quests = todas;
}

async function carregarRecompensas() {
  state.recompensas = await apiFetch("/api/recompensas");
}

async function carregarHistorico() {
  state.historico = await apiFetch("/api/historico?limit=30");
}

async function carregarRanking() {
  state.ranking = await apiFetch("/api/ranking");
}

// Recarrega perfil + quests e redesenha tudo
async function recarregar({ loja = false } = {}) {
  const tarefas = [carregarPerfil(), carregarQuests()];
  if (loja || state.view === "loja") tarefas.push(carregarRecompensas(), carregarHistorico());
  await Promise.all(tarefas);
  renderView();
  if (state.questAberta !== null) renderDrawer();
}

// ==========================================================================
// Ações do Usuário
// ==========================================================================

const esperar = (ms) => new Promise((r) => setTimeout(r, ms));

async function concluirQuest(questId) {
  if (state.concluindo.has(questId)) return;
  state.concluindo.add(questId);

  const quest = state.quests.find((q) => q.id === questId);
  const row = document.querySelector(`.task[data-id="${questId}"]`);
  const check = row ? row.querySelector(".check") : null;
  if (check) check.disabled = true;
  if (state.questAberta === questId) {
    $("drawer-check").disabled = true;
    $("drawer-check").classList.add("checked");
  }

  // Animação otimista: círculo preenchido, risco no título e "+XP" flutuante
  if (row) {
    row.classList.add("completing");
    if (quest) {
      const flutuante = el("span", "xp-float", `+${quest.recompensa_xp} XP`);
      row.appendChild(flutuante);
      setTimeout(() => flutuante.remove(), 1200);
    }
  }

  try {
    const [res] = await Promise.all([
      apiFetch(`/api/quests/${questId}/concluir`, { method: "PATCH" }),
      esperar(550),
    ]);

    let msg = `+${res.xp_ganho} XP e +${res.creditos_ganhos} créditos!`;
    if (res.subiu_nivel_usuario) {
      msg += ` 🎉 Subiu para o Nível ${res.novo_nivel_usuario}!`;
    } else if (res.subiu_nivel_atributo) {
      msg += ` ${res.quest.atributo_nome} subiu para o Nv. ${res.novo_nivel_atributo}!`;
    }
    showToast(msg, "success");

    if (row) {
      row.classList.add("leaving");
      await esperar(350);
    }
    state.concluindo.delete(questId);
    await recarregar();
  } catch (err) {
    state.concluindo.delete(questId);
    if (row) row.classList.remove("completing");
    if (check) check.disabled = false;
    if (state.questAberta === questId) renderDrawer();
    notificarErro(err);
  }
}

// Formulários com criação em andamento: um segundo Enter é ignorado
const enviando = new Set();

async function criarQuestRapida(e) {
  e.preventDefault();
  const titulo = $("quick-titulo").value.trim();
  const atributoId = Number($("quick-atributo").value);
  if (!atributoId) {
    showToast("Crie um atributo antes de adicionar quests.", "error");
    return;
  }

  if (enviando.has("quest")) return;
  enviando.add("quest");
  try {
    const criada = await apiFetch("/api/quests", {
      method: "POST",
      body: JSON.stringify({
        titulo,
        atributo_id: atributoId,
        dificuldade: state.dificuldadeRapida,
      }),
    });
    $("quick-titulo").value = "";
    state.recemCriada = `quest:${criada.id}`;
    showToast("Quest adicionada!", "success");
    await recarregar();
    $("quick-titulo").focus();
  } catch (err) {
    notificarErro(err);
  } finally {
    enviando.delete("quest");
  }
}

async function salvarQuest(e) {
  e.preventDefault();
  const q = state.quests.find((x) => x.id === state.questAberta);
  if (!q || q.status === CONCLUIDA) return;

  // Number("") é 0: sem esta checagem um campo apagado seria gravado como zero
  if ($("drawer-xp").value === "" || $("drawer-creditos").value === "") {
    showToast("Preencha XP e Créditos antes de salvar. Créditos pode ser 0.", "error");
    return;
  }

  // Envia apenas os campos alterados (o PATCH aplica só o que foi enviado)
  const payload = {};
  const titulo = $("drawer-titulo").value.trim();
  const descricao = $("drawer-descricao").value.trim();
  const atributoId = Number($("drawer-atributo").value);
  const xp = Number($("drawer-xp").value);
  const creditos = Number($("drawer-creditos").value);

  if (titulo !== q.titulo) payload.titulo = titulo;
  if (descricao !== (q.descricao || "")) payload.descricao = descricao || null;
  if (atributoId !== q.atributo_id) payload.atributo_id = atributoId;
  if (drawerDificuldade !== q.dificuldade) payload.dificuldade = drawerDificuldade;
  if (xp !== q.recompensa_xp) payload.recompensa_xp = xp;
  if (creditos !== q.recompensa_creditos) payload.recompensa_creditos = creditos;

  if (!Object.keys(payload).length) {
    showToast("Nenhuma alteração para salvar.", "success");
    return;
  }

  try {
    await apiFetch(`/api/quests/${q.id}`, {
      method: "PATCH",
      body: JSON.stringify(payload),
    });
    showToast("Quest atualizada!", "success");
    drawerBase = null; // salvo: o painel volta a mostrar exatamente o que o servidor gravou
    await recarregar();
  } catch (err) {
    notificarErro(err);
  }
}

async function removerQuest(questId) {
  const q = state.quests.find((x) => x.id === questId);
  if (!confirm(`Excluir a quest "${q ? q.titulo : questId}"?`)) return;
  try {
    await apiFetch(`/api/quests/${questId}`, { method: "DELETE" });
    if (state.questAberta === questId) fecharDrawer();
    showToast("Quest removida.", "success");
    await recarregar();
  } catch (err) {
    notificarErro(err);
  }
}

async function criarAtributo(e) {
  e.preventDefault();
  const input = $("atributo-nome");
  const nome = input.value.trim();
  try {
    const novo = await apiFetch("/api/atributos", {
      method: "POST",
      body: JSON.stringify({ nome }),
    });
    input.value = "";
    input.blur();
    showToast("Atributo criado!", "success");
    state.view = `atributo:${novo.id}`;
    salvarView();
    await recarregar();
  } catch (err) {
    notificarErro(err);
  }
}

async function removerAtributo() {
  const attr = atributoDaView();
  if (!attr) return;
  if (!confirm(`Excluir o atributo "${attr.nome}"?`)) return;
  try {
    await apiFetch(`/api/atributos/${attr.id}`, { method: "DELETE" });
    showToast("Atributo removido.", "success");
    state.view = "todas";
    salvarView();
    await recarregar();
  } catch (err) {
    notificarErro(err);
  }
}

async function resgatarRecompensa(recId, btn) {
  if (btn) btn.disabled = true;
  try {
    const res = await apiFetch(`/api/recompensas/${recId}/resgatar`, { method: "POST" });
    showToast(res.mensagem, "success");
    await recarregar({ loja: true });
  } catch (err) {
    if (btn) btn.disabled = false;
    notificarErro(err);
  }
}

async function criarRecompensa(e) {
  e.preventDefault();
  const payload = {
    titulo: $("recompensa-titulo").value.trim(),
    custo_creditos: Number($("recompensa-custo").value),
    descricao: $("recompensa-descricao").value.trim() || null,
  };

  if (enviando.has("recompensa")) return;
  enviando.add("recompensa");
  try {
    const criada = await apiFetch("/api/recompensas", {
      method: "POST",
      body: JSON.stringify(payload),
    });
    e.target.reset();
    state.recemCriada = `recompensa:${criada.id}`;
    showToast("Item adicionado à Loja!", "success");
    await recarregar({ loja: true });
    $("recompensa-titulo").focus();
  } catch (err) {
    notificarErro(err);
  } finally {
    enviando.delete("recompensa");
  }
}

async function removerRecompensa(recId, titulo) {
  if (!confirm(`Excluir a recompensa "${titulo}" da loja?`)) return;
  try {
    await apiFetch(`/api/recompensas/${recId}`, { method: "DELETE" });
    showToast("Recompensa removida da loja.", "success");
    await recarregar({ loja: true });
  } catch (err) {
    notificarErro(err);
  }
}

async function editarNome() {
  const atual = state.perfil ? state.perfil.nome : "Herói";
  const novoNome = prompt("Digite o novo nome do personagem:", atual);
  if (novoNome === null) return; // cancelou
  const tamanho = novoNome.trim().length;
  if (tamanho < 2 || tamanho > 100) {
    showToast("O nome precisa ter de 2 a 100 caracteres.", "error");
    return;
  }

  try {
    await apiFetch("/api/perfil", {
      method: "PATCH",
      body: JSON.stringify({ nome: novoNome.trim() }),
    });
    showToast("Nome atualizado!", "success");
    await carregarPerfil();
  } catch (err) {
    notificarErro(err);
  }
}

async function abrirPatentes() {
  const modal = $("modal-patentes");
  try {
    await carregarRanking();
  } catch (err) {
    notificarErro(err);
    return;
  }

  const lista = $("lista-patentes");
  lista.replaceChildren();
  state.ranking.patentes.forEach((pat) => {
    const atual = pat.titulo === state.ranking.patente_atual;
    const alcancada = state.ranking.xp_total >= pat.xp_minimo;
    const li = el("li", `rank-item ${atual ? "atual" : alcancada ? "alcancada" : "bloqueada"}`);
    const nome = el("span", null, `${alcancada ? "✓ " : "🔒 "}${pat.titulo}`);
    const req = el("span", "small", `Nv. ${pat.nivel} · ${pat.xp_minimo} XP`);
    li.append(nome, req);
    lista.appendChild(li);
  });
  modal.showModal();
}

// ==========================================================================
// Autenticação (login / logout)
// ==========================================================================

function mostrarLogin() {
  document.body.classList.remove("iniciando");
  if (document.body.classList.contains("login-ativo")) return;
  fecharDrawer();
  ["modal-patentes", "modal-reset"].forEach((id) => {
    if ($(id).open) $(id).close();
  });
  document.body.classList.add("login-ativo");
  $("tela-login").hidden = false;
  $("login-senha").value = "";
  setTimeout(() => ($("login-email").value ? $("login-senha") : $("login-email")).focus(), 0);
}

function esconderLogin() {
  document.body.classList.remove("login-ativo", "iniciando");
  $("tela-login").hidden = true;
  $("login-erro").hidden = true;
}

async function fazerLogin(e) {
  e.preventDefault();
  const erroEl = $("login-erro");
  const botao = $("login-entrar");
  erroEl.hidden = true;
  botao.disabled = true;
  try {
    await apiFetch("/api/auth/login", {
      method: "POST",
      body: JSON.stringify({ email: $("login-email").value.trim(), senha: $("login-senha").value }),
    });
    $("login-senha").value = "";
    esconderLogin();
    await recarregar({ loja: true });
  } catch (err) {
    erroEl.textContent = err.message;
    erroEl.hidden = false;
    $("login-senha").select();
  } finally {
    botao.disabled = false;
  }
}

async function sair() {
  try {
    await apiFetch("/api/auth/logout", { method: "POST" });
  } catch (err) {
    /* sessão já inválida: segue para a tela de login */
  }
  // Limpa os dados pessoais da memória da página
  Object.assign(state, { perfil: null, atributos: [], quests: [], recompensas: [], historico: [], ranking: null });
  mostrarLogin();
}

// ==========================================================================
// Resetar progresso
// ==========================================================================

function abrirReset() {
  $("reset-confirmacao").value = "";
  $("reset-limpar-concluidas").checked = false;
  $("reset-confirmar").disabled = true;
  $("modal-reset").showModal();
  $("reset-confirmacao").focus();
}

async function confirmarReset() {
  if ($("reset-confirmacao").value.trim().toUpperCase() !== "RESETAR") return;
  const botao = $("reset-confirmar");
  botao.disabled = true;
  try {
    await apiFetch("/api/perfil/reset", {
      method: "POST",
      body: JSON.stringify({ limpar_quests_concluidas: $("reset-limpar-concluidas").checked }),
    });
    $("modal-reset").close();
    showToast("Progresso resetado. Nova jornada começando!", "success");
    await recarregar({ loja: true });
  } catch (err) {
    botao.disabled = false;
    notificarErro(err);
  }
}

// ==========================================================================
// Navegação e eventos
// ==========================================================================

function salvarView() {
  try {
    localStorage.setItem("quest-view", state.view);
  } catch (e) {
    /* ignora */
  }
}

function abrirSidebar(aberta) {
  $("app").classList.toggle("sidebar-open", aberta);
  $("sidebar-overlay").hidden = !aberta;
  $("btn-menu").setAttribute("aria-expanded", String(aberta));
  // No celular o menu fechado fica invisível: o foco não pode ficar preso lá dentro
  if (!aberta && $("sidebar").contains(document.activeElement)) $("btn-menu").focus();
}

async function navegar(view) {
  state.view = view;
  salvarView();
  fecharDrawer();
  abrirSidebar(false);
  renderView();
  if (view === "loja") {
    try {
      await Promise.all([carregarRecompensas(), carregarHistorico()]);
      renderView();
    } catch (err) {
      notificarErro(err);
    }
  }
}

function setupEventos() {
  // Navegação por listas (delegação de eventos)
  document.querySelector(".nav-lists").addEventListener("click", (e) => {
    const btn = e.target.closest("[data-view]");
    if (btn) navegar(btn.dataset.view);
  });

  $("btn-menu").addEventListener("click", () => abrirSidebar(true));
  $("sidebar-overlay").addEventListener("click", () => abrirSidebar(false));

  $("btn-tema").addEventListener("click", () => {
    const atual = document.documentElement.dataset.theme;
    aplicarTema(atual === "dark" ? "light" : "dark");
  });

  $("btn-editar-nome").addEventListener("click", editarNome);
  $("form-login").addEventListener("submit", fazerLogin);
  $("btn-sair").addEventListener("click", sair);
  $("btn-reset").addEventListener("click", abrirReset);
  $("reset-confirmacao").addEventListener("input", (e) => {
    $("reset-confirmar").disabled = e.target.value.trim().toUpperCase() !== "RESETAR";
  });
  $("reset-confirmar").addEventListener("click", confirmarReset);
  $("btn-patentes").addEventListener("click", abrirPatentes);
  $("modal-patentes-fechar").addEventListener("click", () => $("modal-patentes").close());

  $("form-atributo").addEventListener("submit", criarAtributo);
  $("btn-excluir-atributo").addEventListener("click", removerAtributo);

  // Adição rápida
  $("quick-add").addEventListener("submit", criarQuestRapida);
  $("quick-dificuldade").addEventListener("click", (e) => {
    const b = e.target.closest("button[data-dif]");
    if (!b) return;
    state.dificuldadeRapida = b.dataset.dif;
    marcarSegmented($("quick-dificuldade"), b.dataset.dif);
    atualizarPreviewRapido();
  });

  $("form-recompensa").addEventListener("submit", criarRecompensa);
  ["quick-dificuldade", "drawer-dificuldade"].forEach((id) => {
    $(id).addEventListener("keydown", (e) => navegarSegmented($(id), e));
  });
  marcarSegmented($("quick-dificuldade"), state.dificuldadeRapida);

  // Drawer
  $("drawer-form").addEventListener("submit", salvarQuest);
  $("drawer-fechar").addEventListener("click", fecharDrawer);
  $("drawer-excluir").addEventListener("click", () => {
    if (state.questAberta !== null) removerQuest(state.questAberta);
  });
  $("drawer-check").addEventListener("click", () => {
    if (state.questAberta !== null) concluirQuest(state.questAberta);
  });
  $("drawer-dificuldade").addEventListener("click", (e) => {
    const b = e.target.closest("button[data-dif]");
    if (!b || b.disabled) return;
    const q = state.quests.find((x) => x.id === state.questAberta);
    const anterior = RECOMPENSAS_PADRAO[drawerDificuldade];
    const nova = RECOMPENSAS_PADRAO[b.dataset.dif];
    // Se XP/créditos ainda estão no padrão da dificuldade anterior (ou no valor original), acompanham a nova
    const xpInput = $("drawer-xp");
    const credInput = $("drawer-creditos");
    if (q && (Number(xpInput.value) === anterior.xp || Number(xpInput.value) === q.recompensa_xp)) {
      xpInput.value = nova.xp;
    }
    if (q && (Number(credInput.value) === anterior.creditos || Number(credInput.value) === q.recompensa_creditos)) {
      credInput.value = nova.creditos;
    }
    drawerDificuldade = b.dataset.dif;
    marcarSegmented($("drawer-dificuldade"), drawerDificuldade);
  });

  document.addEventListener("keydown", (e) => {
    if (e.key !== "Escape") return;
    if ($("modal-patentes").open || $("modal-reset").open) return; // o <dialog> fecha sozinho
    if (document.body.classList.contains("login-ativo")) return;
    if (!$("drawer").hidden) fecharDrawer();
    else if ($("app").classList.contains("sidebar-open")) abrirSidebar(false);
  });
}

// Inicialização
document.addEventListener("DOMContentLoaded", async () => {
  aplicarTema(document.documentElement.dataset.theme || "light");
  try {
    state.view = localStorage.getItem("quest-view") || "todas";
  } catch (e) {
    state.view = "todas";
  }

  setupEventos();
  atualizarPreviewRapido();

  try {
    await apiFetch("/api/auth/me");
  } catch (err) {
    if (!err.naoAutenticado) {
      document.body.classList.remove("iniciando");
      showToast(`Falha ao verificar a sessão: ${err.message}`, "error");
    }
    return; // 401: a tela de login já está visível
  }

  try {
    await recarregar({ loja: true });
  } catch (err) {
    if (!err.naoAutenticado) showToast(`Falha ao carregar dados: ${err.message}`, "error");
  } finally {
    document.body.classList.remove("iniciando");
  }
});
