const INITIAL_TASKS = [
  { id: 1, nome: "Estudar Google ADK", desc: "Revisar callbacks before_tool e after_tool", due: "2026-12-16", status: "A fazer" },
  { id: 2, nome: "Testar pipeline JSON Hub", desc: "Validar argumentos com JSON Schema", due: "2026-12-15", status: "Em andamento" },
  { id: 3, nome: "Configurar quadro DIO", desc: "Listas A fazer, Em andamento e Concluído", due: "2026-12-14", status: "Concluído" },
];

const TOOLS = [
  { group: "trello", tag: "Trello", name: "get_temporal_context", desc: "Retorna data, hora e fuso atual para abrir a conversa do dia." },
  { group: "trello", tag: "Trello", name: "adicionar_tarefa", desc: "Cria card em A fazer com nome, descrição e data sem erro de fuso." },
  { group: "trello", tag: "Trello", name: "listar_tarefas", desc: "Lista todas as tarefas ou filtra por status." },
  { group: "trello", tag: "Trello", name: "mudar_status_tarefa", desc: "Move cards entre listas aceitando variações como 'conduído' e 'done'." },
  { group: "trello", tag: "Trello", name: "remover_tarefa", desc: "Arquiva o card selecionado no Trello com segurança." },
  { group: "trello", tag: "Trello", name: "listar_quadros", desc: "Lista os quadros disponíveis para fluxo multi-quadro." },
  { group: "hub", tag: "JSON Hub", name: "json_hub_validar", desc: "Valida sintaxe JSON indicando linha e coluna de erros." },
  { group: "hub", tag: "JSON Hub", name: "json_hub_formatar", desc: "Indenta ou minifica payloads JSON." },
  { group: "hub", tag: "JSON Hub", name: "json_hub_consultar", desc: "Extrai valores por caminho, como tarefas[0].nome." },
  { group: "hub", tag: "JSON Hub", name: "json_hub_comparar", desc: "Calcula diff estrutural entre dois objetos JSON." },
  { group: "hub", tag: "JSON Hub", name: "importar_tarefas_json", desc: "Valida lote de tarefas via JSON Schema e cria os cards." },
  { group: "hub", tag: "JSON Hub", name: "exportar_tarefas_json", desc: "Exporta os cards do quadro em JSON padronizado." },
  { group: "net", tag: "TCP/IP Inspector", name: "inspetor_interfaces", desc: "Mostra interfaces de rede, endereços IP e MTU." },
  { group: "net", tag: "TCP/IP Inspector", name: "inspetor_conexoes", desc: "Lista portas em escuta (LISTEN) e conexões TCP ativas." },
  { group: "net", tag: "TCP/IP Inspector", name: "inspetor_conectividade", desc: "Testa DNS, TCP e TLS >= 1.2 com latência em ms." },
  { group: "net", tag: "TCP/IP Inspector", name: "inspetor_varredura_portas", desc: "Varredura limitada (loopback/privada) com confirmação explícita." },
];

let tasks = structuredClone(INITIAL_TASKS);
let nextId = 4;
let auditCount = 0;

function normalizeStatus(raw) {
  const s = raw.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase().trim();
  if (/(a fazer|todo|pendente)/.test(s)) return "A fazer";
  if (/(andamento|doing|fazendo|progresso)/.test(s)) return "Em andamento";
  if (/(concluido|conduido|done|pronto|feito|finalizado)/.test(s)) return "Concluído";
  return null;
}

function renderBoard() {
  const cols = {
    "A fazer": document.getElementById("col-todo"),
    "Em andamento": document.getElementById("col-doing"),
    "Concluído": document.getElementById("col-done"),
  };
  const counts = {
    "A fazer": document.getElementById("count-todo"),
    "Em andamento": document.getElementById("count-doing"),
    "Concluído": document.getElementById("count-done"),
  };

  Object.values(cols).forEach((el) => { el.innerHTML = ""; });

  for (const status of Object.keys(cols)) {
    const items = tasks.filter((t) => t.status === status);
    counts[status].textContent = String(items.length);
    for (const item of items) {
      const card = document.createElement("article");
      card.className = "task-card";
      card.innerHTML = `
        <h4>${escapeHtml(item.nome)}</h4>
        ${item.desc ? `<p>${escapeHtml(item.desc)}</p>` : ""}
        <span class="task-due">${escapeHtml(item.due)}</span>
      `;
      cols[status].appendChild(card);
    }
  }
}

function escapeHtml(text) {
  const div = document.createElement("div");
  div.textContent = text;
  return div.innerHTML;
}

function appendMessage(role, html) {
  const log = document.getElementById("chat-log");
  const el = document.createElement("div");
  el.className = role === "user" ? "msg msg-user" : role === "trace" ? "msg-trace" : "msg msg-agent";
  el.innerHTML = html;
  log.appendChild(el);
  log.scrollTop = log.scrollHeight;
}

function updateAudit(toolName, ms) {
  auditCount += 1;
  document.getElementById("audit-summary").textContent =
    `audit: ${auditCount} chamadas · última: ${toolName} (${ms} ms)`;
}

function runCommand(input) {
  const text = input.trim();
  if (!text) return;
  appendMessage("user", escapeHtml(text));

  const lower = text.toLowerCase();

  if (lower.includes("conectividade") || lower.includes("trello não responde") || lower.includes("dns")) {
    const ms = 38;
    appendMessage("trace", `<span class="trace-ok">before_tool</span> schema ok · <span class="trace-ok">inspetor_conectividade</span> api.trello.com:443 · <span class="trace-ok">after_tool</span> envelope ok (${ms} ms)`);
    appendMessage("agent", "Conectividade com <code>api.trello.com:443</code> normal: DNS 4.2 ms · TCP 31.8 ms · TLSv1.3.");
    updateAudit("inspetor_conectividade", ms);
    return;
  }

  if (lower.includes("exportar") || lower.includes("json")) {
    const ms = 19;
    const sample = JSON.stringify(tasks.map(({ nome, status }) => ({ nome, status })));
    appendMessage("trace", `<span class="trace-ok">before_tool</span> preflight Trello 29 ms · <span class="trace-ok">exportar_tarefas_json</span> · <span class="trace-ok">after_tool</span> JSON Hub ok (${ms} ms)`);
    appendMessage("agent", `Exportei ${tasks.length} tarefas validadas pelo contrato JSON Hub:<br><code>${escapeHtml(sample.slice(0, 140))}${sample.length > 140 ? "…" : ""}</code>`);
    updateAudit("exportar_tarefas_json", ms);
    return;
  }

  if (lower.startsWith("criar") || lower.startsWith("adicionar")) {
    const quoted = text.match(/["“]([^"”]+)["”]/);
    const nome = quoted ? quoted[1] : text.replace(/^(criar|adicionar)\s*(tarefa)?\s*/i, "").trim();
    if (!nome) {
      appendMessage("trace", `<span class="trace-warn">before_tool</span> JSON Hub rejeitou: nome_da_task vazio`);
      appendMessage("agent", "Qual é o nome da tarefa que você quer criar?");
      return;
    }
    const ms = 64;
    tasks.unshift({ id: nextId++, nome, desc: "Criada via simulador do agente", due: "2026-12-16", status: "A fazer" });
    renderBoard();
    appendMessage("trace", `<span class="trace-ok">before_tool</span> JSON Schema ok · preflight Trello 28 ms · <span class="trace-ok">adicionar_tarefa</span> · <span class="trace-ok">after_tool</span> ok (${ms} ms)`);
    appendMessage("agent", `Card <strong>${escapeHtml(nome)}</strong> criado na lista <strong>A fazer</strong>.`);
    updateAudit("adicionar_tarefa", ms);
    return;
  }

  if (/(remover|remova|deletar|delete|apagar|arquivar|esvaziar|limpar)/.test(lower)) {
    const ms = 41;
    const byName = tasks.find((t) => lower.includes(t.nome.toLowerCase()));
    if (byName) {
      tasks = tasks.filter((t) => t.id !== byName.id);
      renderBoard();
      appendMessage("trace", `<span class="trace-ok">before_tool</span> JSON Schema ok · <span class="trace-ok">remover_tarefa</span> · <span class="trace-ok">after_tool</span> ok (${ms} ms)`);
      appendMessage("agent", `Card <strong>${escapeHtml(byName.nome)}</strong> arquivado.`);
      updateAudit("remover_tarefa", ms);
      return;
    }
    const targetStatus = normalizeStatus(text);
    if (targetStatus) {
      const removed = tasks.filter((t) => t.status === targetStatus).length;
      tasks = tasks.filter((t) => t.status !== targetStatus);
      renderBoard();
      appendMessage("trace", `<span class="trace-ok">before_tool</span> preflight Trello ok · <span class="trace-ok">remover_tarefa</span> (${removed}×) · <span class="trace-ok">after_tool</span> ok (${ms} ms)`);
      appendMessage("agent", removed ? `Arquivei <strong>${removed}</strong> tarefa(s) da lista <strong>${targetStatus}</strong>.` : `A lista <strong>${targetStatus}</strong> já estava vazia.`);
      updateAudit("remover_tarefa", ms);
      return;
    }
    const total = tasks.length;
    tasks = [];
    renderBoard();
    appendMessage("trace", `<span class="trace-ok">before_tool</span> preflight Trello ok · <span class="trace-ok">remover_tarefa</span> (${total}×) · <span class="trace-ok">after_tool</span> ok (${ms} ms)`);
    appendMessage("agent", total ? `Arquivei todas as <strong>${total}</strong> tarefas. O quadro está vazio.` : "O quadro já está vazio.");
    updateAudit("remover_tarefa", ms);
    return;
  }

  if (lower.includes("mover") || lower.includes("mova") || lower.includes("marcar") || lower.includes("condu") || lower.includes("conclu")) {
    if (!tasks.length) {
      appendMessage("agent", "O quadro está vazio. Crie uma tarefa primeiro.");
      return;
    }
    const targetStatus = normalizeStatus(text) || "Concluído";
    const found = tasks.find((t) => lower.includes(t.nome.toLowerCase())) || tasks.find((t) => t.status !== targetStatus);
    if (!found) {
      appendMessage("agent", `Todas as tarefas já estão em <strong>${targetStatus}</strong>.`);
      return;
    }
    const prev = found.status;
    found.status = targetStatus;
    renderBoard();
    const ms = 52;
    appendMessage("trace", `<span class="trace-ok">before_tool</span> JSON Schema ok · normalização status → "${targetStatus}" · <span class="trace-ok">mudar_status_tarefa</span> (${ms} ms)`);
    appendMessage("agent", `Movi <strong>${escapeHtml(found.nome)}</strong>: ${prev} → <strong>${targetStatus}</strong>.`);
    updateAudit("mudar_status_tarefa", ms);
    return;
  }

  const ms = 24;
  appendMessage("trace", `<span class="trace-ok">before_tool</span> preflight Trello ok · <span class="trace-ok">listar_tarefas</span> · <span class="trace-ok">after_tool</span> envelope ok (${ms} ms)`);
  appendMessage("agent", `Hoje você tem <strong>${tasks.length} tarefas</strong> no quadro DIO. Experimente criar uma tarefa, mover para <em>conduído</em>, remover ou testar a conectividade.`);
  updateAudit("listar_tarefas", ms);
}

function renderTools(filter = "all") {
  const grid = document.getElementById("tools-grid");
  grid.innerHTML = "";
  const list = filter === "all" ? TOOLS : TOOLS.filter((t) => t.group === filter);
  for (const item of list) {
    const el = document.createElement("article");
    el.className = "tool-item";
    const tagClass = item.group === "trello" ? "tag-trello" : item.group === "hub" ? "tag-hub" : "tag-net";
    el.innerHTML = `
      <span class="tool-tag ${tagClass}">${item.tag}</span>
      <code>${item.name}</code>
      <p>${item.desc}</p>
    `;
    grid.appendChild(el);
  }
}

document.addEventListener("DOMContentLoaded", () => {
  renderBoard();
  renderTools("all");

  document.getElementById("chat-form").addEventListener("submit", (e) => {
    e.preventDefault();
    const input = document.getElementById("chat-input");
    runCommand(input.value);
    input.value = "";
  });

  document.querySelectorAll("[data-preset]").forEach((btn) => {
    btn.addEventListener("click", () => runCommand(btn.getAttribute("data-preset")));
  });

  document.getElementById("reset-sim").addEventListener("click", () => {
    tasks = [];
    auditCount = 0;
    document.getElementById("chat-log").innerHTML = "";
    appendMessage("agent", "Quadro limpo! Quais são as tarefas que você quer criar agora?");
    document.getElementById("audit-summary").textContent = "audit: 0 chamadas · preflight: api.trello.com TLSv1.3";
    renderBoard();
  });

  document.querySelectorAll(".tab-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      document.querySelectorAll(".tab-btn").forEach((b) => b.setAttribute("aria-pressed", "false"));
      btn.setAttribute("aria-pressed", "true");
      renderTools(btn.getAttribute("data-filter"));
    });
  });

  document.getElementById("copy-setup").addEventListener("click", async (e) => {
    const code = document.getElementById("setup-code").textContent;
    await navigator.clipboard.writeText(code);
    e.target.textContent = "Copiado";
    setTimeout(() => { e.target.textContent = "Copiar"; }, 1600);
  });
});
