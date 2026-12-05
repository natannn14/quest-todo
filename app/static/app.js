// Estado global simples da interface
const state = {
  perfil: null,
  atributos: [],
  quests: [],
  recompensas: [],
  ranking: null,
  historico: [],
};

// Helper genérico para requisições JSON na mesma origem (sem CORS)
async function apiFetch(url, options = {}) {
  const config = {
    headers: { "Content-Type": "application/json", ...(options.headers || {}) },
    ...options,
  };

  const response = await fetch(url, config);
  if (response.status === 204) {
    return null;
  }

  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    throw new Error(data.detail || `Erro HTTP ${response.status}`);
  }
  return data;
}

// Notificações Toast
function showToast(mensagem, tipo = "success") {
  const container = document.getElementById("toast-container");
  const toast = document.createElement("div");
  toast.className = `toast ${tipo}`;
  toast.textContent = mensagem;
  container.appendChild(toast);

  setTimeout(() => {
    toast.remove();
  }, 4000);
}

// Navegação por abas
function setupTabs() {
  const buttons = document.querySelectorAll(".tab-btn");
  const panels = document.querySelectorAll(".tab-panel");

  buttons.forEach((btn) => {
    btn.addEventListener("click", () => {
      const target = btn.dataset.tab;
      buttons.forEach((b) => b.classList.toggle("active", b === btn));
      panels.forEach((p) => p.classList.toggle("active", p.id === `tab-${target}`));

      if (target === "historico") {
        carregarHistorico();
      } else if (target === "atributos") {
        carregarRanking();
      }
    });
  });
}

// Renderização do HUD do Personagem
function renderHUD() {
  const p = state.perfil;
  if (!p) return;

  document.getElementById("hud-nome").textContent = p.nome;
  document.getElementById("hud-nivel-badge").textContent = `Nv. ${p.nivel}`;
  document.getElementById("hud-patente").textContent = p.patente_atual;
  document.getElementById("hud-creditos").textContent = p.creditos_lazer;
  document.getElementById("loja-saldo").textContent = p.creditos_lazer;

  const proxEl = document.getElementById("hud-proxima-patente");
  if (p.proxima_patente) {
    proxEl.textContent = `Faltam ${p.xp_para_proxima_patente} XP para ${p.proxima_patente}`;
  } else {
    proxEl.textContent = "Patente máxima alcançada!";
  }

  const xpNoNivel = p.xp_total % 100;
  document.getElementById("hud-xp-texto").textContent = `${p.xp_total} XP total`;
  document.getElementById("hud-xp-nivel").textContent = `${xpNoNivel} / 100 XP no nível`;
  document.getElementById("hud-xp-barra").style.width = `${xpNoNivel}%`;
}

// Popula selects de atributos (formulário de quest e filtro)
function renderSelectAtributos() {
  const selectForm = document.getElementById("quest-atributo");
  const selectFiltro = document.getElementById("filtro-atributo");
  const filtroAtual = selectFiltro.value;

  selectForm.innerHTML = "";
  selectFiltro.innerHTML = '<option value="">Todos os atributos</option>';

  state.atributos.forEach((attr) => {
    const opt1 = document.createElement("option");
    opt1.value = attr.id;
    opt1.textContent = `${attr.nome} (Nv. ${attr.nivel})`;
    selectForm.appendChild(opt1);

    const opt2 = document.createElement("option");
    opt2.value = attr.id;
    opt2.textContent = attr.nome;
    selectFiltro.appendChild(opt2);
  });

  selectFiltro.value = filtroAtual;
}

function renderQuests() {
  const container = document.getElementById("lista-quests");
  container.innerHTML = "";

  if (!state.quests.length) {
    const empty = document.createElement("div");
    empty.className = "empty-state";
    empty.textContent = "Nenhuma quest encontrada para os filtros selecionados.";
    container.appendChild(empty);
    return;
  }

  state.quests.forEach((q) => {
    const card = document.createElement("article");
    card.className = `quest-item ${q.status === "concluída" ? "concluida" : ""}`;

    const top = document.createElement("div");
    top.className = "item-top";

    const info = document.createElement("div");
    const title = document.createElement("div");
    title.className = "item-title";
    title.textContent = q.titulo;
    info.appendChild(title);

    if (q.descricao) {
      const desc = document.createElement("p");
      desc.className = "item-desc";
      desc.textContent = q.descricao;
      info.appendChild(desc);
    }

    top.appendChild(info);
    card.appendChild(top);

    const badges = document.createElement("div");
    badges.className = "badges-row";

    const diffClass =
      q.dificuldade === "Fácil"
        ? "badge-facil"
        : q.dificuldade === "Média"
        ? "badge-media"
        : "badge-dificil";

    const badgeItems = [
      { text: q.dificuldade, cls: diffClass },
      { text: q.atributo_nome, cls: "" },
      { text: `+${q.recompensa_xp} XP`, cls: "" },
      { text: `+${q.recompensa_creditos} Créd.`, cls: "" },
      { text: q.status === "concluída" ? "Concluída" : "Pendente", cls: "" },
    ];

    badgeItems.forEach((b) => {
      const span = document.createElement("span");
      span.className = `badge ${b.cls}`;
      span.textContent = b.text;
      badges.appendChild(span);
    });

    card.appendChild(badges);

    const actions = document.createElement("div");
    actions.className = "item-actions";

    if (q.status === "pendente") {
      const btnDone = document.createElement("button");
      btnDone.type = "button";
      btnDone.className = "btn btn-success";
      btnDone.textContent = "✓ Concluir Quest";
      btnDone.addEventListener("click", () => concluirQuest(q.id));
      actions.appendChild(btnDone);
    }

    const btnDel = document.createElement("button");
    btnDel.type = "button";
    btnDel.className = "btn btn-danger";
    btnDel.textContent = "Excluir";
    btnDel.addEventListener("click", () => removerQuest(q.id));
    actions.appendChild(btnDel);

    card.appendChild(actions);
    container.appendChild(card);
  });
}

function renderAtributos() {
  const container = document.getElementById("lista-atributos");
  container.innerHTML = "";

  state.atributos.forEach((attr) => {
    const card = document.createElement("div");
    card.className = "attr-item";

    const top = document.createElement("div");
    top.className = "item-top";

    const title = document.createElement("div");
    title.className = "item-title";
    title.textContent = `${attr.nome} • Nível ${attr.nivel}`;
    top.appendChild(title);

    const btnDel = document.createElement("button");
    btnDel.type = "button";
    btnDel.className = "btn-icon";
    btnDel.title = "Remover atributo";
    btnDel.textContent = "🗑️";
    btnDel.addEventListener("click", () => removerAtributo(attr.id));
    top.appendChild(btnDel);

    card.appendChild(top);

    const xpNoNivel = attr.xp % 100;
    const labels = document.createElement("div");
    labels.className = "xp-bar-labels";
    labels.style.marginTop = "0.5rem";
    labels.innerHTML = `<span>${attr.xp} XP total</span><span>${xpNoNivel} / 100 XP</span>`;
    card.appendChild(labels);

    const track = document.createElement("div");
    track.className = "progress-track";
    const fill = document.createElement("div");
    fill.className = "progress-fill";
    fill.style.width = `${xpNoNivel}%`;
    track.appendChild(fill);
    card.appendChild(track);

    container.appendChild(card);
  });
}

function renderRanking() {
  const container = document.getElementById("lista-ranking");
  container.innerHTML = "";
  if (!state.ranking) return;

  state.ranking.patentes.forEach((pat) => {
    const row = document.createElement("div");
    const isAtual = pat.titulo === state.ranking.patente_atual;
    row.className = `rank-item ${isAtual ? "atual" : ""}`;

    const left = document.createElement("div");
    const strong = document.createElement("strong");
    strong.textContent = pat.titulo;
    const spanNivel = document.createElement("span");
    spanNivel.className = "muted-text";
    spanNivel.textContent = ` (Nível ${pat.nivel})`;
    left.appendChild(strong);
    left.appendChild(spanNivel);

    const right = document.createElement("span");
    right.className = "badge";
    right.textContent = `${pat.xp_minimo} XP`;

    row.appendChild(left);
    row.appendChild(right);
    container.appendChild(row);
  });
}

function renderRecompensas() {
  const container = document.getElementById("lista-recompensas");
  container.innerHTML = "";

  if (!state.recompensas.length) {
    const empty = document.createElement("div");
    empty.className = "empty-state";
    empty.textContent = "Nenhuma recompensa cadastrada na loja.";
    container.appendChild(empty);
    return;
  }

  const saldo = state.perfil ? state.perfil.creditos_lazer : 0;

  state.recompensas.forEach((rec) => {
    const card = document.createElement("div");
    card.className = "reward-item";

    const top = document.createElement("div");
    top.className = "item-top";

    const info = document.createElement("div");
    const title = document.createElement("div");
    title.className = "item-title";
    title.textContent = rec.titulo;
    info.appendChild(title);

    if (rec.descricao) {
      const desc = document.createElement("p");
      desc.className = "item-desc";
      desc.textContent = rec.descricao;
      info.appendChild(desc);
    }
    top.appendChild(info);

    const custo = document.createElement("span");
    custo.className = "patente-pill";
    custo.textContent = `${rec.custo_creditos} Créd.`;
    top.appendChild(custo);
    card.appendChild(top);

    const meta = document.createElement("p");
    meta.className = "muted-text";
    meta.style.marginTop = "0.4rem";
    meta.textContent = `Resgatada ${rec.vezes_resgatada}x`;
    card.appendChild(meta);

    const actions = document.createElement("div");
    actions.className = "item-actions";

    const podeResgatar = saldo >= rec.custo_creditos;
    const btnBuy = document.createElement("button");
    btnBuy.type = "button";
    btnBuy.className = `btn ${podeResgatar ? "btn-primary" : "btn-disabled"}`;
    btnBuy.textContent = podeResgatar ? "Resgatar Recompensa" : "Saldo Insuficiente";
    btnBuy.addEventListener("click", () => resgatarRecompensa(rec.id));
    actions.appendChild(btnBuy);

    const btnDel = document.createElement("button");
    btnDel.type = "button";
    btnDel.className = "btn btn-danger";
    btnDel.textContent = "Excluir";
    btnDel.addEventListener("click", () => removerRecompensa(rec.id));
    actions.appendChild(btnDel);

    card.appendChild(actions);
    container.appendChild(card);
  });
}

function renderHistorico() {
  const container = document.getElementById("lista-historico");
  container.innerHTML = "";

  if (!state.historico.length) {
    const empty = document.createElement("div");
    empty.className = "empty-state";
    empty.textContent = "Nenhum ganho de XP registrado ainda. Conclua sua primeira quest!";
    container.appendChild(empty);
    return;
  }

  state.historico.forEach((h) => {
    const item = document.createElement("div");
    item.className = "hist-item";

    const top = document.createElement("div");
    top.className = "item-top";

    const desc = document.createElement("div");
    desc.className = "item-title";
    desc.style.fontSize = "0.95rem";
    desc.textContent = h.descricao;

    const badges = document.createElement("div");
    badges.className = "badges-row";
    badges.style.marginTop = "0";
    badges.innerHTML = `<span class="badge badge-facil">+${h.xp_ganho} XP</span><span class="badge badge-media">+${h.creditos_ganhos} Créd.</span>`;

    top.appendChild(desc);
    top.appendChild(badges);
    item.appendChild(top);

    const data = document.createElement("div");
    data.className = "muted-text";
    data.style.marginTop = "0.35rem";
    data.textContent = new Date(h.criado_em).toLocaleString("pt-BR");
    item.appendChild(data);

    container.appendChild(item);
  });
}

// Carregamentos da API
async function carregarPerfilEAtributos() {
  const perfil = await apiFetch("/api/perfil");
  state.perfil = perfil;
  state.atributos = perfil.atributos;
  renderHUD();
  renderSelectAtributos();
  renderAtributos();
  renderRecompensas();
}

async function carregarQuests() {
  const status = document.getElementById("filtro-status").value;
  const atributoId = document.getElementById("filtro-atributo").value;
  const params = new URLSearchParams();
  if (status) params.append("status", status);
  if (atributoId) params.append("atributo_id", atributoId);

  const query = params.toString() ? `?${params.toString()}` : "";
  state.quests = await apiFetch(`/api/quests${query}`);
  renderQuests();
}

async function carregarRecompensas() {
  state.recompensas = await apiFetch("/api/recompensas");
  renderRecompensas();
}

async function carregarRanking() {
  state.ranking = await apiFetch("/api/ranking");
  renderRanking();
}

async function carregarHistorico() {
  state.historico = await apiFetch("/api/historico?limit=30");
  renderHistorico();
}

// Ações do Usuário
async function concluirQuest(questId) {
  try {
    const res = await apiFetch(`/api/quests/${questId}/concluir`, { method: "PATCH" });
    let msg = `+${res.xp_ganho} XP e +${res.creditos_ganhos} créditos!`;
    if (res.subiu_nivel_usuario) {
      msg += ` 🎉 Subiu para o Nível ${res.novo_nivel_usuario}!`;
    }
    showToast(msg, "success");
    await Promise.all([carregarPerfilEAtributos(), carregarQuests()]);
  } catch (err) {
    showToast(err.message, "error");
  }
}

async function removerQuest(questId) {
  try {
    await apiFetch(`/api/quests/${questId}`, { method: "DELETE" });
    showToast("Quest removida.", "success");
    await carregarQuests();
  } catch (err) {
    showToast(err.message, "error");
  }
}

async function removerAtributo(attrId) {
  try {
    await apiFetch(`/api/atributos/${attrId}`, { method: "DELETE" });
    showToast("Atributo removido.", "success");
    await carregarPerfilEAtributos();
  } catch (err) {
    showToast(err.message, "error");
  }
}

async function resgatarRecompensa(recId) {
  try {
    const res = await apiFetch(`/api/recompensas/${recId}/resgatar`, { method: "POST" });
    showToast(res.mensagem, "success");
    await Promise.all([carregarPerfilEAtributos(), carregarRecompensas()]);
  } catch (err) {
    showToast(err.message, "error");
  }
}

async function removerRecompensa(recId) {
  try {
    await apiFetch(`/api/recompensas/${recId}`, { method: "DELETE" });
    showToast("Recompensa removida da loja.", "success");
    await carregarRecompensas();
  } catch (err) {
    showToast(err.message, "error");
  }
}

// Eventos de Formulário
function setupForms() {
  document.getElementById("btn-editar-nome").addEventListener("click", async () => {
    const atual = state.perfil ? state.perfil.nome : "Aventureiro";
    const novoNome = prompt("Digite o novo nome do personagem:", atual);
    if (!novoNome || novoNome.trim().length < 2) return;

    try {
      await apiFetch("/api/perfil", {
        method: "PATCH",
        body: JSON.stringify({ nome: novoNome.trim() }),
      });
      showToast("Nome atualizado!", "success");
      await carregarPerfilEAtributos();
    } catch (err) {
      showToast(err.message, "error");
    }
  });

  document.getElementById("form-quest").addEventListener("submit", async (e) => {
    e.preventDefault();
    const xpVal = document.getElementById("quest-xp").value;
    const credVal = document.getElementById("quest-creditos").value;

    const payload = {
      titulo: document.getElementById("quest-titulo").value.trim(),
      descricao: document.getElementById("quest-descricao").value.trim() || null,
      atributo_id: Number(document.getElementById("quest-atributo").value),
      dificuldade: document.getElementById("quest-dificuldade").value,
      recompensa_xp: xpVal ? Number(xpVal) : null,
      recompensa_creditos: credVal ? Number(credVal) : null,
    };

    try {
      await apiFetch("/api/quests", {
        method: "POST",
        body: JSON.stringify(payload),
      });
      e.target.reset();
      showToast("Nova quest adicionada ao quadro!", "success");
      await carregarQuests();
    } catch (err) {
      showToast(err.message, "error");
    }
  });

  document.getElementById("form-atributo").addEventListener("submit", async (e) => {
    e.preventDefault();
    const nome = document.getElementById("atributo-nome").value.trim();
    try {
      await apiFetch("/api/atributos", {
        method: "POST",
        body: JSON.stringify({ nome }),
      });
      e.target.reset();
      showToast("Atributo criado!", "success");
      await carregarPerfilEAtributos();
    } catch (err) {
      showToast(err.message, "error");
    }
  });

  document.getElementById("form-recompensa").addEventListener("submit", async (e) => {
    e.preventDefault();
    const payload = {
      titulo: document.getElementById("recompensa-titulo").value.trim(),
      custo_creditos: Number(document.getElementById("recompensa-custo").value),
      descricao: document.getElementById("recompensa-descricao").value.trim() || null,
    };

    try {
      await apiFetch("/api/recompensas", {
        method: "POST",
        body: JSON.stringify(payload),
      });
      e.target.reset();
      showToast("Item adicionado à Loja de Lazer!", "success");
      await carregarRecompensas();
    } catch (err) {
      showToast(err.message, "error");
    }
  });

  document.getElementById("filtro-status").addEventListener("change", carregarQuests);
  document.getElementById("filtro-atributo").addEventListener("change", carregarQuests);
}

// Inicialização
document.addEventListener("DOMContentLoaded", async () => {
  setupTabs();
  setupForms();
  try {
    await Promise.all([
      carregarPerfilEAtributos(),
      carregarQuests(),
      carregarRecompensas(),
      carregarRanking(),
    ]);
  } catch (err) {
    showToast(`Falha ao carregar dados: ${err.message}`, "error");
  }
});
