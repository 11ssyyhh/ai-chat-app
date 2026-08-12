const SKILL_LABELS = {
  labor: "劳动纠纷",
  marriage: "婚姻家事",
  rental: "租房纠纷",
  traffic: "交通事故",
  debt: "欠款纠纷",
};

const SKILL_OPTIONS = [
  { value: "", label: "未分类" },
  { value: "labor", label: "劳动纠纷" },
  { value: "marriage", label: "婚姻家事" },
  { value: "rental", label: "租房纠纷" },
  { value: "traffic", label: "交通事故" },
  { value: "debt", label: "欠款纠纷" },
];

const CASE_STAGES = ["描述中", "分析中", "证据收集", "文书生成", "已归档"];

const state = {
  tab: "workbench",
  token: localStorage.getItem("myLegalToken") || "",
  user: null,
  role: "guest",
  chats: [],
  currentChatId: null,
  messages: [],
  chatImages: [],
  chatCaseId: null,
  cases: [],
  currentCaseId: null,
  currentCase: null,
  evidence: [],
  evidenceError: "",
  summaryUpdated: false,
  knowledge: [],
  skills: [],
  process: null,
  documents: [],
  tickets: [],
  feedback: [],
  auditReport: null,
  lifecycle: null,
  evidenceAnalysis: null,
  proofread: null,
  analysisReports: null,
  analysisOpenReportId: null,
  teamMembers: [],
  teamTasks: [],
  taskComments: {},
  taskCommentsOpen: null,
  knowledgeArticles: [],
  knowledgeVersions: [],
  knowledgeVersionArticle: null,
  knowledgeEditId: null,
  teamAgentRun: null,
  teamAgentLoading: false,
  teamAgentCatalog: [],
  teamAgentReveal: 0,
  teamAgentRevealTimer: null,
  moduleOverview: null,
  clients: [],
  researchNotes: [],
  researchResults: null,
  timeEntries: [],
  billingReport: null,
  currentDocId: null,
  currentDocOpen: false,
  sending: false,
  voiceRecording: false,
  mediaRecorder: null,
  audioChunks: [],
  voiceReply: true,
  multimodalStatus: { vision: false, audio: false, tts: false },
};

const HTML_ESCAPES = {
  "&": "&amp;",
  "<": "&lt;",
  ">": "&gt;",
  '"': "&quot;",
  "'": "&#39;",
};

function escapeHtml(value) {
  return String(value ?? "").replace(/[&<>"']/g, (char) => HTML_ESCAPES[char]);
}

function escapeAttr(value) {
  return escapeHtml(value);
}

async function api(path, options = {}) {
  const headers = {
    ...(options.headers || {}),
  };
  if (!(options.body instanceof FormData)) {
    headers["Content-Type"] = "application/json";
  }
  if (state.token) {
    headers.Authorization = `Bearer ${state.token}`;
  }
  const response = await fetch(path, {
    headers,
    ...options,
  });
  if (!response.ok) {
    if (response.status === 401 && !path.startsWith("/api/auth/")) {
      clearSession();
      showAuth();
    }
    const payload = await response.json().catch(() => ({}));
    const message =
      typeof payload.detail === "object" && payload.detail !== null
        ? JSON.stringify(payload.detail)
        : payload.detail || `请求失败：${response.status}`;
    throw new Error(message);
  }
  if (response.status === 204) return null;
  return response.json();
}

async function apiRaw(path, options = {}) {
  const headers = {
    ...(options.headers || {}),
  };
  if (state.token) {
    headers.Authorization = `Bearer ${state.token}`;
  }
  const response = await fetch(path, {
    headers,
    ...options,
  });
  if (!response.ok) {
    throw new Error(`请求失败：${response.status}`);
  }
  return response;
}

function refreshIcons() {
  decorateViews();
  if (window.lucide) {
    window.lucide.createIcons();
  }
}

function decorateViews() {
  const panelIcons = {
    "客户档案": "users",
    "法律检索与研究备忘": "search",
    "计时与计费": "clock-3",
    "成员管理": "user-cog",
    "任务协同": "list-todo",
    "内部知识库": "book-open",
    "智能协作": "bot",
    "智能协作指挥台": "bot",
    "案件全周期": "git-branch",
  };
  const statIcons = {
    "全部案件": "folder-open",
    "进行中": "activity",
    "已归档": "archive",
    "逾期期限": "alert-triangle",
    "紧急期限": "bell-ring",
    "客户": "users",
    "研究备忘": "notebook-pen",
    "工时记录": "timer",
    "证据项": "file-stack",
    "文书稿": "file-text",
    "成员": "users",
    "全部任务": "list-todo",
    "已通过": "badge-check",
    "知识条目": "book-open",
    "已沉淀案例": "layers",
    "总工时": "timer",
    "计费金额": "wallet",
    "费用构成": "pie-chart",
  };

  document.querySelectorAll(".panel-head h2").forEach((heading) => {
    if (heading.dataset.decoratedIcon) return;
    const iconName = panelIcons[heading.textContent.trim()];
    if (!iconName) return;
    heading.innerHTML = `<i data-lucide="${iconName}"></i><span>${escapeHtml(
      heading.textContent.trim()
    )}</span>`;
    heading.dataset.decoratedIcon = "1";
  });

  document.querySelectorAll(".stat-card").forEach((card) => {
    if (card.dataset.decoratedIcon) return;
    const label = card.querySelector(".stat-label");
    const iconName = label ? statIcons[label.textContent.trim()] : "";
    if (!iconName) return;
    card.dataset.decoratedIcon = "1";
    card.classList.add("stat-card-with-icon");
    const icon = document.createElement("i");
    icon.dataset.lucide = iconName;
    card.prepend(icon);
  });

  document.querySelectorAll(".module-item").forEach((item) => {
    if (item.dataset.decorated) return;
    item.dataset.decorated = "1";
    const titleEl = item.querySelector(".module-item-title");
    if (titleEl) {
      const avatar = document.createElement("span");
      avatar.className = "item-avatar";
      avatar.textContent = (titleEl.textContent || "").trim().slice(0, 1) || "案";
      item.prepend(avatar);
    }
    const meta = item.querySelector(".module-item-meta");
    if (meta) {
      const text = meta.textContent || "";
      if (text.includes("高") || text.includes("高优先级")) item.classList.add("priority-high");
      if (text.includes("审批：已通过")) item.classList.add("approval-approved");
      if (text.includes("审批：已驳回")) item.classList.add("approval-rejected");
      if (text.includes("已完成")) item.classList.add("status-done");
    }
  });
}

function clearSession() {
  state.token = "";
  state.user = null;
  state.role = "guest";
  localStorage.removeItem("myLegalToken");
}

function showAuth() {
  document.getElementById("authOverlay").classList.add("visible");
}

function hideAuth() {
  document.getElementById("authOverlay").classList.remove("visible");
}

function renderUserArea() {
  const label = document.getElementById("userLabel");
  const logout = document.getElementById("logoutBtn");
  if (state.user) {
    label.textContent = `${state.user.phone} · ${state.user.trust_level}`;
    logout.style.display = "";
  } else {
    label.textContent = state.role === "guest" ? "访客模式" : "未登录";
    logout.style.display = "none";
  }
  refreshIcons();
}

async function phoneLogin() {
  const phone = document.getElementById("authPhone").value.trim();
  const hint = document.getElementById("authHint");
  if (!/^1[3-9]\d{9}$/.test(phone)) {
    hint.textContent = "请输入正确的 11 位手机号";
    return;
  }
  try {
    const data = await api("/api/auth/phone-login", {
      method: "POST",
      body: JSON.stringify({ phone }),
    });
    state.token = data.token;
    state.user = data.user;
    state.role = "user";
    localStorage.setItem("myLegalToken", data.token);
    hideAuth();
    renderUserArea();
    await loadAllData();
  } catch (error) {
    hint.textContent = error.message;
  }
}

async function enterGuest() {
  try {
    const data = await api("/api/auth/guest", { method: "POST" });
    state.token = data.token;
    state.role = "guest";
    localStorage.setItem("myLegalToken", data.token);
    hideAuth();
    renderUserArea();
    await loadAllData();
  } catch (error) {
    alert(error.message);
  }
}

function logout() {
  clearSession();
  state.chats = [];
  state.cases = [];
  state.currentChatId = null;
  state.currentCaseId = null;
  state.messages = [];
  renderChatList();
  renderCaseRail();
  renderWorkbench();
  showAuth();
  renderUserArea();
}

function inlineMarkdown(text) {
  return escapeHtml(text)
    .replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>")
    .replace(/`([^`]+)`/g, "<code>$1</code>");
}

function renderMarkdown(text) {
  const rawLines = String(text || "").split(/\r?\n/);
  let html = "";
  let inCode = false;
  let codeLines = [];
  let listType = null;
  let tableLines = [];

  const closeList = () => {
    if (listType) {
      html += `</${listType}>`;
      listType = null;
    }
  };

  const isTableRow = (line) => {
    const trimmed = line.trim();
    return trimmed.startsWith("|") || (tableLines.length > 0 && trimmed.includes("|"));
  };

  const flushTable = () => {
    if (!tableLines.length) return;
    const rows = tableLines.map((line) => {
      const cells = line
        .trim()
        .replace(/^\|/, "")
        .replace(/\|$/, "")
        .split("|");
      return cells.map((cell) => cell.trim());
    });
    tableLines = [];
    if (rows.length < 2) return;
    const [headerRow, ...restRows] = rows;
    const isSeparator = (row) =>
      row.length > 0 && row.every((cell) => /^:?-{2,}:?$/.test(cell));
    const bodyRows = restRows.filter((row) => !isSeparator(row));
    if (!bodyRows.length) return;
    const thead = `<thead><tr>${headerRow
      .map((cell) => `<th>${inlineMarkdown(cell)}</th>`)
      .join("")}</tr></thead>`;
    const tbody = `<tbody>${bodyRows
      .map(
        (row) =>
          `<tr>${row
            .map((cell) => `<td>${inlineMarkdown(cell)}</td>`)
            .join("")}</tr>`
      )
      .join("")}</tbody>`;
    html += `<div class="table-wrap"><table>${thead}${tbody}</table></div>`;
  };

  for (const raw of rawLines) {
    const trimmed = raw.trim();
    if (trimmed.startsWith("```")) {
      if (inCode) {
        html += `<pre><code>${escapeHtml(codeLines.join("\n"))}</code></pre>`;
        codeLines = [];
        inCode = false;
      } else {
        closeList();
        flushTable();
        inCode = true;
      }
      continue;
    }
    if (inCode) {
      codeLines.push(raw);
      continue;
    }
    if (!trimmed) {
      closeList();
      flushTable();
      continue;
    }
    if (isTableRow(trimmed)) {
      tableLines.push(raw);
      continue;
    }
    if (tableLines.length) flushTable();
    if (/^-{3,}$/.test(trimmed)) {
      closeList();
      html += "<hr>";
      continue;
    }
    const heading = trimmed.match(/^(#{1,4})\s+(.*)/);
    if (heading) {
      closeList();
      const level = Math.min(heading[1].length, 4);
      html += `<h${level}>${inlineMarkdown(heading[2])}</h${level}>`;
      continue;
    }
    if (trimmed.startsWith("> ")) {
      closeList();
      html += `<blockquote>${inlineMarkdown(trimmed.slice(2))}</blockquote>`;
      continue;
    }
    if (trimmed.startsWith("- ")) {
      if (listType !== "ul") {
        closeList();
        html += "<ul>";
        listType = "ul";
      }
      html += `<li>${inlineMarkdown(trimmed.slice(2))}</li>`;
      continue;
    }
    const ordered = trimmed.match(/^(\d+)\.\s+(.*)/);
    if (ordered) {
      if (listType !== "ol") {
        closeList();
        html += "<ol>";
        listType = "ol";
      }
      html += `<li>${inlineMarkdown(ordered[2])}</li>`;
      continue;
    }
    closeList();
    html += `<p>${inlineMarkdown(trimmed)}</p>`;
  }
  if (inCode) {
    html += `<pre><code>${escapeHtml(codeLines.join("\n"))}</code></pre>`;
  }
  closeList();
  flushTable();
  return html;
}

function selectOptions(options, current) {
  return options
    .map((option) => {
      const value = typeof option === "string" ? option : option.value;
      const label = typeof option === "string" ? option : option.label;
      return `<option value="${escapeAttr(value)}" ${value === current ? "selected" : ""}>${escapeHtml(label)}</option>`;
    })
    .join("");
}

function getSkillLabel(skillId) {
  const skill = state.skills.find((item) => item.id === skillId);
  return skill ? skill.name : SKILL_LABELS[skillId] || "未分类";
}

function skillOptions() {
  const source = state.skills.length
    ? state.skills.filter((item) => item.enabled)
    : SKILL_OPTIONS;
  return [
    { value: "", label: "未分类" },
    ...source.map((item) => ({ value: item.id, label: item.name })),
  ];
}

async function loadSkills() {
  const data = await api("/api/skills");
  state.skills = data.skills || [];
}

function renderSkills() {
  const container = document.getElementById("skillList");
  if (!container) return;
  container.innerHTML = state.skills
    .map(
      (skill) => `
        <div class="skill-card">
          <div class="skill-main">
            <div class="skill-title">
              <span>${escapeHtml(skill.name)}</span>
              <span class="toggle-pill ${skill.enabled ? "toggle-on" : "toggle-off"}">${skill.enabled ? "已启用" : "已停用"}</span>
            </div>
            <div class="skill-meta">
              <span>v${escapeHtml(skill.version)}</span>
              <span>${escapeHtml(skill.source)}</span>
              ${skill.tenant_override ? `<span class="required-mark">租户覆盖</span>` : ""}
            </div>
            <p class="skill-desc">${escapeHtml(skill.description)}</p>
          </div>
          <button class="secondary-btn skill-toggle" type="button" data-skill-toggle="${escapeAttr(skill.id)}">
            ${skill.enabled ? "停用" : "启用"}
          </button>
        </div>
      `
    )
    .join("");
  refreshIcons();
}

async function toggleSkill(skillId) {
  const skill = state.skills.find((item) => item.id === skillId);
  if (!skill) return;
  try {
    const updated = await api(`/api/skills/${encodeURIComponent(skillId)}`, {
      method: "PUT",
      body: JSON.stringify({ enabled: !skill.enabled }),
    });
    state.skills = state.skills.map((item) => (item.id === skillId ? updated : item));
    renderSkills();
    await loadCases();
  } catch (error) {
    alert(error.message);
  }
}

function renderTicketCaseOptions() {
  const select = document.getElementById("ticketCaseId");
  if (!select) return;
  select.innerHTML = `<option value="">不关联案件</option>${state.cases
    .map((item) => `<option value="${escapeAttr(item.id)}">${escapeHtml(item.title)}</option>`)
    .join("")}`;
}

async function loadTickets() {
  const data = await api("/api/support/tickets");
  state.tickets = data.tickets || [];
}

function renderTickets() {
  const container = document.getElementById("ticketList");
  if (!container) return;
  if (!state.tickets.length) {
    container.innerHTML = `<div class="empty-state">暂无工单</div>`;
    return;
  }
  container.innerHTML = state.tickets
    .map(
      (ticket) => `
        <div class="ticket-card">
          <div class="ticket-main">
            <div class="ticket-title">
              <span>${escapeHtml(ticket.subject)}</span>
              <span class="toggle-pill ${ticket.status === "resolved" || ticket.status === "closed" ? "toggle-on" : "toggle-off"}">${escapeHtml(ticket.status)}</span>
            </div>
            <div class="ticket-meta">
              <span>${escapeHtml(ticket.priority)}</span>
              <span>${escapeHtml(ticket.created_at)}</span>
            </div>
            <p class="ticket-desc">${escapeHtml(ticket.description)}</p>
            ${ticket.resolution ? `<p class="ticket-desc">处理结果：${escapeHtml(ticket.resolution)}</p>` : ""}
          </div>
          ${ticket.status === "open" || ticket.status === "responding" ? `<button class="secondary-btn" type="button" data-ticket-action="resolve" data-ticket-id="${escapeAttr(ticket.id)}">标记已解决</button>` : ""}
        </div>
      `
    )
    .join("");
  refreshIcons();
}

async function createTicket(event) {
  event.preventDefault();
  const subject = document.getElementById("ticketSubject").value.trim();
  const description = document.getElementById("ticketDescription").value.trim();
  if (!subject || !description) return;
  try {
    await api("/api/support/tickets", {
      method: "POST",
      body: JSON.stringify({
        subject,
        description,
        case_id: document.getElementById("ticketCaseId").value || null,
        priority: document.getElementById("ticketPriority").value,
      }),
    });
    document.getElementById("ticketForm").reset();
    await loadServices();
  } catch (error) {
    alert(error.message);
  }
}

async function resolveTicket(ticketId) {
  try {
    await api(`/api/support/tickets/${encodeURIComponent(ticketId)}`, {
      method: "PUT",
      body: JSON.stringify({ status: "resolved", resolution: "已由人工坐席跟进处理" }),
    });
    await loadServices();
  } catch (error) {
    alert(error.message);
  }
}

async function loadFeedback() {
  const data = await api("/api/feedback");
  state.feedback = data.feedback || [];
}

function renderFeedback() {
  const container = document.getElementById("feedbackList");
  if (!container) return;
  if (!state.feedback.length) {
    container.innerHTML = `<div class="empty-state">暂无反馈</div>`;
    return;
  }
  container.innerHTML = state.feedback
    .map(
      (item) => `
        <div class="feedback-card">
          <div class="feedback-main">
            <div class="ticket-title">
              <span>${escapeHtml(item.target_type)}</span>
              <span class="toggle-pill toggle-on">${item.rating}/5</span>
              ${item.category ? `<span class="toggle-pill toggle-on">${escapeHtml(item.category)}</span>` : ""}
            </div>
            <p class="feedback-comment">${escapeHtml(item.comment || "无补充意见")}</p>
          </div>
        </div>
      `
    )
    .join("");
  refreshIcons();
}

async function submitFeedback(event) {
  event.preventDefault();
  try {
    await api("/api/feedback", {
      method: "POST",
      body: JSON.stringify({
        target_type: document.getElementById("feedbackTargetType").value,
        target_id: document.getElementById("feedbackTargetId").value.trim() || null,
        rating: Number(document.getElementById("feedbackRating").value),
        category: document.getElementById("feedbackTargetType").selectedOptions[0].text,
        comment: document.getElementById("feedbackComment").value.trim(),
      }),
    });
    document.getElementById("feedbackForm").reset();
    await loadServices();
  } catch (error) {
    alert(error.message);
  }
}

async function loadAuditReport() {
  const data = await api("/api/audit/report");
  state.auditReport = data;
}

function renderAuditReport() {
  const container = document.getElementById("auditReport");
  if (!container) return;
  const report = state.auditReport;
  if (!report) {
    container.innerHTML = `<div class="empty-state">暂无报表</div>`;
    return;
  }
  const documentPending = report.documents.by_status.pending_review || 0;
  const ticketTotal = Object.values(report.support.by_status).reduce((sum, value) => sum + value, 0);
  const auditTotal = Object.values(report.case_audits).reduce((sum, value) => sum + value, 0);
  const metrics = [
    { label: "案件", value: report.cases.total },
    { label: "文书待审", value: documentPending },
    { label: "工单", value: ticketTotal },
    { label: "反馈均分", value: report.feedback.avg_rating },
    { label: "审计动作", value: auditTotal },
    { label: "技能变更", value: Object.values(report.skills).reduce((sum, value) => sum + value, 0) },
  ];
  container.innerHTML = metrics
    .map(
      (metric) => `
        <div class="audit-metric">
          <strong>${escapeHtml(metric.value)}</strong>
          <span>${escapeHtml(metric.label)}</span>
        </div>
      `
    )
    .join("");
}

async function loadServices() {
  if (state.role !== "user") return;
  renderTicketCaseOptions();
  await Promise.all([loadSkills(), loadTickets(), loadFeedback(), loadAuditReport()]);
  renderSkills();
  renderTickets();
  renderFeedback();
  renderAuditReport();
}

async function loadProcess(caseId) {
  try {
    const data = await api(`/api/cases/${encodeURIComponent(caseId)}/progress`);
    if (state.currentCaseId !== caseId) return;
    state.process = data;
  } catch (error) {
    if (state.currentCaseId === caseId) state.process = null;
  }
  renderProcessPanel();
}

function renderProcessPanel() {
  const container = document.getElementById("processPanel");
  if (!container) return;
  const process = state.process;
  if (!process) {
    container.innerHTML = "";
    return;
  }
  const nodeHtml = (process.nodes || [])
    .map((node) => {
      const statusClass = node.status === "completed" ? "completed" : "";
      const actions =
        node.status === "pending"
          ? `
            <button class="secondary-btn" type="button" data-process-action="complete" data-node-id="${escapeAttr(node.id)}">完成</button>
            <button class="secondary-btn" type="button" data-process-action="skip" data-node-id="${escapeAttr(node.id)}">跳过</button>
          `
          : `<button class="secondary-btn" type="button" data-process-action="reopen" data-node-id="${escapeAttr(node.id)}">重开</button>`;
      return `
        <div class="process-node ${statusClass}">
          <div class="process-node-main">
            <div class="process-node-title">
              <span>${escapeHtml(node.title)}</span>
              <span class="toggle-pill ${node.status === "completed" ? "toggle-on" : "toggle-off"}">${escapeHtml(node.status)}</span>
            </div>
            <div class="process-node-meta">${escapeHtml(node.description)}</div>
            <div class="process-node-meta">截止 ${escapeHtml(node.deadline_at || "未设置")}</div>
            ${node.materials && node.materials.length ? `<p class="process-materials">材料：${node.materials.map((item) => escapeHtml(item)).join(" · ")}</p>` : ""}
          </div>
          <div class="process-actions">${actions}</div>
        </div>
      `;
    })
    .join("");
  const reminders = (process.reminders || [])
    .map(
      (item) => `
        <div class="reminder-row ${escapeAttr(item.kind)}">
          <span>${escapeHtml(item.title)}</span>
          <span>${escapeHtml(item.kind)} · ${escapeHtml(item.deadline_at)}</span>
        </div>
      `
    )
    .join("");
  container.innerHTML = `
    <div class="report-panel process-panel">
      <div class="report-tabs">
        <span class="report-tab active">流程引导</span>
        <span class="report-tab">${process.progress}%</span>
      </div>
      <div class="process-track">
        <div class="progress-bar"><span style="width:${process.progress}%"></span></div>
        <strong>${process.progress}%</strong>
      </div>
      <div class="process-list">${nodeHtml}</div>
      ${reminders ? `<div class="reminder-list">${reminders}</div>` : ""}
    </div>
  `;
  refreshIcons();
}

async function processNodeAction(nodeId, action) {
  if (!state.currentCaseId || !nodeId) return;
  try {
    await api(`/api/cases/${encodeURIComponent(state.currentCaseId)}/progress/${encodeURIComponent(nodeId)}/${action}`, {
      method: "POST",
    });
    await loadProcess(state.currentCaseId);
    await loadCases();
    const detail = await api(`/api/cases/${state.currentCaseId}`);
    state.currentCase = detail;
    renderCaseDetail(detail);
  } catch (error) {
    alert(error.message);
  }
}

function intakeFieldHtml(field) {
  const key = escapeAttr(field.key);
  const label = escapeHtml(field.label);
  if (field.type === "bool") {
    return `
      <label class="doc-check full">
        <input type="checkbox" data-intake-key="${key}">
        <span>${label}</span>
      </label>
    `;
  }
  if (field.type === "multi") {
    const options = (field.options || [])
      .map((option) => `<option value="${escapeAttr(option)}">${escapeHtml(option)}</option>`)
      .join("");
    return `
      <label>
        <span>${label}</span>
        <select multiple data-intake-key="${key}">${options}</select>
      </label>
    `;
  }
  const inputType = field.type === "number" ? "number" : field.type === "date" ? "date" : "text";
  return `
    <label>
      <span>${label}${field.required ? " *" : ""}</span>
      <input type="${inputType}" data-intake-key="${key}">
    </label>
  `;
}

async function loadDocuments(caseId) {
  try {
    const data = await api(`/api/cases/${encodeURIComponent(caseId)}/documents`);
    if (state.currentCaseId !== caseId) return;
    state.documents = data.documents || [];
  } catch (error) {
    if (state.currentCaseId === caseId) state.documents = [];
  }
  renderDocumentsPanel();
}

function renderDocumentsPanel() {
  const container = document.getElementById("documentsPanel");
  if (!container) return;
  const caseItem = state.currentCase || {};
  const skill = state.skills.find((item) => item.id === caseItem.skill_id) || {};
  const docTypes = skill.doc_types || [];
  const intakeFields = skill.intake_fields || [];
  if (!docTypes.length) {
    container.innerHTML = `
      <div class="report-panel">
        <div class="report-tabs"><span class="report-tab active">文书草稿</span></div>
        <div class="empty-state">该案件未配置文书类型</div>
      </div>
    `;
    return;
  }
  const docTypeOptions = docTypes
    .map((item) => {
      const value = item.name || item.id;
      const label = item.name || item.id;
      return `<option value="${escapeAttr(value)}">${escapeHtml(label)}</option>`;
    })
    .join("");
  const intakeHtml = intakeFields.map(intakeFieldHtml).join("");
  const draftsHtml = state.documents
    .map((draft) => {
      const isOpen = state.currentDocId === draft.id && state.currentDocOpen;
      return `
        <div class="doc-item">
          <div class="doc-item-main">
            <div class="doc-item-title">
              <span>${escapeHtml(draft.title)}</span>
              <span class="toggle-pill ${draft.status === "approved" ? "toggle-on" : "toggle-off"}">${escapeHtml(draft.status)}</span>
            </div>
            <div class="doc-item-meta">${escapeHtml(draft.doc_type)} · ${escapeHtml(draft.created_at)}</div>
            ${draft.feedback ? `<p class="doc-feedback">审核意见：${escapeHtml(draft.feedback)}</p>` : ""}
          </div>
          <div class="doc-actions">
            <button class="secondary-btn" type="button" data-doc-action="open" data-doc-id="${escapeAttr(draft.id)}">查看</button>
            ${draft.status === "pending_review" ? `<button class="secondary-btn" type="button" data-doc-action="approve" data-doc-id="${escapeAttr(draft.id)}">通过</button><button class="danger-btn" type="button" data-doc-action="reject" data-doc-id="${escapeAttr(draft.id)}">驳回</button>` : ""}
            <button class="danger-btn" type="button" data-doc-action="delete" data-doc-id="${escapeAttr(draft.id)}">删除</button>
          </div>
        </div>
        ${isOpen ? renderDocumentEditor(draft) : ""}
      `;
    })
    .join("");
  container.innerHTML = `
    <div class="report-panel">
      <div class="report-tabs"><span class="report-tab active">文书草稿</span></div>
      <form id="docGenerateForm" class="doc-form">
        <label>
          <span>文书类型</span>
          <select id="docTypeSelect">${docTypeOptions}</select>
        </label>
        <label>
          <span>生成方式</span>
          <select id="docForceSelect">
            <option value="false">完整性校验</option>
            <option value="true">允许缺项生成</option>
          </select>
        </label>
        ${intakeHtml}
        <div id="docCompleteness" class="completeness-note" hidden></div>
        <button class="primary-btn full" type="button" data-doc-action="generate">
          <i data-lucide="file-plus-2"></i><span>生成草稿</span>
        </button>
      </form>
      <div class="doc-list">${draftsHtml}</div>
    </div>
  `;
  refreshIcons();
}

function renderDocumentEditor(draft) {
  return `
    <div class="report-panel">
      <div class="report-tabs"><span class="report-tab active">${escapeHtml(draft.title)}</span></div>
      <textarea id="docEditorContent" class="doc-editor">${escapeHtml(draft.content)}</textarea>
      <div class="doc-actions" style="margin-top:10px;">
        <button class="primary-btn" type="button" data-doc-action="save" data-doc-id="${escapeAttr(draft.id)}">保存修改</button>
        <button class="secondary-btn" type="button" data-doc-action="proofread" data-doc-id="${escapeAttr(draft.id)}">
          <i data-lucide="scan-search"></i><span>校对</span>
        </button>
        <button class="secondary-btn" type="button" data-doc-action="cancel">收起</button>
      </div>
      <div id="proofreadOutput"></div>
    </div>
  `;
}

function renderProofreadOutput() {
  const container = document.getElementById("proofreadOutput");
  if (!container) return;
  const result = state.proofread;
  if (!result) {
    container.innerHTML = "";
    return;
  }
  const issuesHtml = (result.issues || [])
    .map(
      (issue) => `
        <div class="proofread-issue ${escapeAttr(issue.severity)}">
          <strong>${escapeHtml(issue.type)}</strong>
          <span>${escapeHtml(issue.message)}</span>
          ${issue.context ? `<code>${escapeHtml(issue.context)}</code>` : ""}
        </div>
      `
    )
    .join("");
  container.innerHTML = `
    <div class="report-output proofread-output">
      <div class="report-tabs">
        <span class="report-tab active">校对结果</span>
        <span class="report-tab">错误 ${result.summary.error || 0}</span>
        <span class="report-tab">警告 ${result.summary.warning || 0}</span>
      </div>
      ${issuesHtml || `<p>未发现明显问题，仍需律师人工复核。</p>`}
      <p class="analysis-note">校对为规则引擎初稿，不替代人工复核。</p>
    </div>
  `;
}

async function proofreadDocument(documentId) {
  if (!state.currentCaseId || !documentId) return;
  try {
    const data = await api(`/api/cases/${encodeURIComponent(state.currentCaseId)}/documents/${encodeURIComponent(documentId)}/proofread`, {
      method: "POST",
    });
    state.proofread = data;
  } catch (error) {
    state.proofread = null;
    alert(error.message);
  }
  renderProofreadOutput();
}

function readIntakeFields() {
  const intake = {};
  document.querySelectorAll("[data-intake-key]").forEach((field) => {
    const key = field.dataset.intakeKey;
    if (field.type === "checkbox") {
      intake[key] = field.checked;
    } else if (field.multiple) {
      intake[key] = Array.from(field.selectedOptions).map((option) => option.value);
    } else if (field.value.trim()) {
      intake[key] = field.value.trim();
    }
  });
  return intake;
}

async function generateDocument() {
  if (!state.currentCaseId) return;
  try {
    const data = await api(`/api/cases/${encodeURIComponent(state.currentCaseId)}/documents`, {
      method: "POST",
      body: JSON.stringify({
        doc_type: document.getElementById("docTypeSelect").value,
        intake: readIntakeFields(),
        force: document.getElementById("docForceSelect").value === "true",
      }),
    });
    state.currentDocId = null;
    state.currentDocOpen = false;
    await loadDocuments(state.currentCaseId);
    const note = document.getElementById("docCompleteness");
    if (note) {
      note.hidden = true;
    }
  } catch (error) {
    const note = document.getElementById("docCompleteness");
    if (note && error.message && error.message.startsWith("{")) {
      try {
        const detail = JSON.parse(error.message);
        const missing = detail.completeness.missing || [];
        note.hidden = false;
        note.textContent = `缺少必填信息：${missing.map((item) => item.label).join("、")}`;
        return;
      } catch {
        // fall through to alert
      }
    }
    alert(error.message);
  }
}

function openDocument(documentId) {
  state.currentDocId = documentId;
  state.currentDocOpen = true;
  state.proofread = null;
  renderDocumentsPanel();
}

function closeDocumentEditor() {
  state.currentDocId = null;
  state.currentDocOpen = false;
  renderDocumentsPanel();
}

async function saveDocumentEdit(documentId) {
  const content = document.getElementById("docEditorContent").value;
  if (!content.trim()) return;
  try {
    await api(`/api/cases/${encodeURIComponent(state.currentCaseId)}/documents/${encodeURIComponent(documentId)}`, {
      method: "PUT",
      body: JSON.stringify({ content }),
    });
    await loadDocuments(state.currentCaseId);
  } catch (error) {
    alert(error.message);
  }
}

async function reviewDocument(documentId, decision) {
  let feedback = "";
  if (decision === "rejected") {
    feedback = window.prompt("驳回原因");
    if (feedback === null) return;
    feedback = feedback.trim();
  }
  try {
    await api(`/api/cases/${encodeURIComponent(state.currentCaseId)}/documents/${encodeURIComponent(documentId)}/review`, {
      method: "POST",
      body: JSON.stringify({ decision, feedback }),
    });
    await loadDocuments(state.currentCaseId);
  } catch (error) {
    alert(error.message);
  }
}

async function deleteDocument(documentId) {
  if (!window.confirm("确认删除这份文书草稿吗？")) return;
  try {
    await api(`/api/cases/${encodeURIComponent(state.currentCaseId)}/documents/${encodeURIComponent(documentId)}`, {
      method: "DELETE",
    });
    if (state.currentDocId === documentId) {
      state.currentDocId = null;
      state.currentDocOpen = false;
    }
    await loadDocuments(state.currentCaseId);
  } catch (error) {
    alert(error.message);
  }
}

function switchTab(tab) {
  if ((tab === "cases" || tab === "services" || tab === "modules" || tab === "team") && state.role !== "user") {
    showAuth();
    return;
  }
  state.tab = tab;
  document.querySelectorAll(".tab").forEach((button) => {
    button.classList.toggle("active", button.dataset.tab === tab);
  });
  document.querySelectorAll(".view").forEach((view) => {
    view.classList.toggle("active", view.id === `view-${tab}`);
  });
  if (tab === "workbench") {
    renderWorkbench();
  } else if (tab === "cases") {
    if (state.currentCaseId) {
      renderCaseDetail(state.currentCase);
    } else if (state.cases.length) {
      selectCase(state.cases[0].id);
      return;
    } else {
      renderCaseDetail(null);
    }
  } else if (tab === "chat") {
    renderChatContext();
    renderMessages();
  } else if (tab === "knowledge") {
    renderKnowledge(document.getElementById("knowledgeSearch").value);
  } else if (tab === "services") {
    loadServices();
  } else if (tab === "modules") {
    loadModuleCenter();
  } else if (tab === "team") {
    loadTeamCenter();
  }
  refreshIcons();
}

async function loadChats() {
  const data = await api("/api/chats");
  state.chats = data.chats || [];
  renderChatList();
}

function renderChatList() {
  const container = document.getElementById("chatList");
  container.innerHTML = state.chats
    .map(
      (chat) => `
        <button class="rail-item ${chat.id === state.currentChatId ? "active" : ""}" data-chat-id="${chat.id}">
          <span class="rail-dot"></span>
          <span class="rail-label">${escapeHtml(chat.title)}</span>
        </button>
      `
    )
    .join("");
}

async function createChat() {
  const chat = await api("/api/chats", {
    method: "POST",
    body: JSON.stringify({ title: "新会话" }),
  });
  state.chats.unshift(chat);
  state.currentChatId = chat.id;
  state.messages = [];
  state.summaryUpdated = false;
  renderChatList();
  renderMessages();
  return chat;
}

async function openChat(chatId) {
  state.currentChatId = chatId;
  const data = await api(`/api/chats/${chatId}/messages`);
  state.messages = data.messages || [];
  state.summaryUpdated = false;
  renderChatList();
  renderMessages();
  switchTab("chat");
}

function renderMessage(message) {
  const meta = message.meta || {};
  const images = Array.isArray(meta.images) ? meta.images : [];
  if (message.role === "user") {
    const imageHtml = images.length
      ? `<div class="chat-images">${images
          .map(
            (image, index) =>
              `<img class="chat-image" data-chat-id="${escapeAttr(
                state.currentChatId
              )}" data-message-id="${escapeAttr(message.id)}" data-index="${index}" alt="${escapeAttr(
                image.file_name || "图片"
              )}" loading="lazy">`
          )
          .join("")}</div>`
      : "";
    return `<div class="message user"><div class="bubble">${imageHtml}<div class="user-text">${escapeHtml(
      message.content
    )}</div></div></div>`;
  }
  const trace = Array.isArray(meta.agent_trace) ? meta.agent_trace : [];
  const citations = Array.isArray(meta.citations) ? meta.citations : [];
  const retrievedSources = Array.isArray(meta.retrieved_sources)
    ? meta.retrieved_sources
    : [];
  const risk = meta.risk_level || "";
  const caseTitle = meta.case_id
    ? (state.cases.find((item) => item.id === meta.case_id) || {}).title
    : "";
  const aiChip = `<span class="chip ai-chip">AI 生成</span>`;
  const ttsHtml = message.id
    ? `<button type="button" class="tts-btn" data-tts-message="${escapeAttr(String(message.id))}" aria-label="播放语音"><i data-lucide="volume-2"></i></button>`
    : "";
  const traceHtml = trace
    .map((item) => `<span class="chip">${escapeHtml(item.agent)}</span>`)
    .join("");
  return `
    <div class="message assistant">
      <div class="bubble">
        <div class="trace-row">${aiChip}${ttsHtml}${traceHtml}${risk ? `<span class="chip risk-chip">风险 ${escapeHtml(risk)}</span>` : ""}${caseTitle ? `<span class="chip case-chip">案件 ${escapeHtml(caseTitle)}</span>` : ""}</div>
        <div class="markdown">${meta.streaming && !message.content ? `<div class="streaming-hint">正在生成…</div>` : renderMarkdown(message.content)}</div>
        ${
          citations.length
            ? `<div class="citation-row">引用：${citations.map((item) => escapeHtml(item)).join("；")}</div>`
            : ""
        }
        ${
          retrievedSources.length
            ? `<div class="citation-row">知识库来源：${retrievedSources
                .map(
                  (item) =>
                    `${escapeHtml(item.title || item.law || item.source)}${item.article ? ` 第${escapeHtml(String(item.article))}条` : ""}`
                )
                .join("；")}</div>`
            : ""
        }
        <div class="legal-note"><i data-lucide="shield-alert"></i><span>AI 生成内容仅供流程参考，不构成正式法律意见。</span></div>
      </div>
    </div>
  `;
}

function renderMessages() {
  const container = document.getElementById("chatMessages");
  if (!state.messages.length) {
    container.innerHTML = `
      <div class="empty-chat">
        <div class="empty-mark"><i data-lucide="scale"></i></div>
        <h2>智能问答</h2>
        <p class="muted">围绕劳动、婚姻、租房、交通、欠款五类场景提问</p>
        <div class="starter-grid">
          <button class="starter" data-question="公司拖欠我两个月工资，我该怎么办？">公司拖欠我两个月工资，我该怎么办？</button>
          <button class="starter" data-question="房东不退押金，我可以怎么维权？">房东不退押金，我可以怎么维权？</button>
          <button class="starter" data-question="对方一直不还钱，我有哪些步骤？">对方一直不还钱，我有哪些步骤？</button>
        </div>
      </div>
    `;
    container.querySelectorAll(".starter").forEach((button) => {
      button.addEventListener("click", () => {
        document.getElementById("messageInput").value = button.dataset.question;
        sendMessage();
      });
    });
    refreshIcons();
    return;
  }
  container.innerHTML = `<div class="messages-wrap">${state.messages
    .map(renderMessage)
    .join("")}${state.summaryUpdated ? `<div class="summary-notice"><i data-lucide="check-circle-2"></i><span>案情摘要已更新</span></div>` : ""}</div>`;
  container.scrollTop = container.scrollHeight;
  refreshIcons();
  loadChatImages();
}

async function loadChatImages() {
  const images = Array.from(document.querySelectorAll(".chat-image[data-chat-id]"));
  for (const img of images) {
    if (img.dataset.loaded) continue;
    const url = `/api/chats/${img.dataset.chatId}/messages/${img.dataset.messageId}/image/${img.dataset.index}`;
    try {
      const response = await apiRaw(url);
      const blob = await response.blob();
      img.src = URL.createObjectURL(blob);
      img.dataset.loaded = "1";
    } catch (error) {
      img.alt = "图片加载失败";
      img.dataset.loaded = "1";
    }
  }
}

function renderChatContext() {
  const el = document.getElementById("chatContext");
  if (state.role !== "user") {
    el.innerHTML = `
      <div class="context-card">
        <h3>案件上下文</h3>
        <p>登录后可关联案件，问答结果会随会话保留。</p>
        <button class="secondary-btn" id="contextLoginBtn"><i data-lucide="log-in"></i><span>登录</span></button>
      </div>
    `;
    const button = document.getElementById("contextLoginBtn");
    if (button) button.addEventListener("click", showAuth);
    refreshIcons();
    return;
  }
  const current = state.cases.find((item) => item.id === state.chatCaseId) || null;
  el.innerHTML = `
    <div class="context-card">
      <h3>案件上下文</h3>
      <select id="chatCaseSelect">
        <option value="">不关联案件</option>
        ${state.cases
          .map(
            (item) =>
              `<option value="${item.id}" ${item.id === state.chatCaseId ? "selected" : ""}>${escapeHtml(item.title)}</option>`
          )
          .join("")}
      </select>
      ${
        current
          ? `<div class="context-summary">
              <span class="status-pill">${escapeHtml(current.stage)}</span>
              <p>${escapeHtml(JSON.stringify(current.summary || {}))}</p>
            </div>`
          : ""
      }
    </div>
    <div id="contextRisk" class="context-card">
      <h3>AI 边界</h3>
      <p>AI 输出仅供流程参考，不构成正式法律意见；涉及重大权益时请由执业律师复核。</p>
      <p class="context-note">高风险、未核验引用与文书草稿默认进入人工审核。</p>
    </div>
  `;
  document.getElementById("chatCaseSelect").addEventListener("change", (event) => {
    state.chatCaseId = event.target.value || null;
    renderChatContext();
  });
  refreshIcons();
}

function setSendingState(isSending) {
  state.sending = isSending;
  const button = document.getElementById("sendBtn");
  button.disabled = isSending;
  button.style.opacity = isSending ? "0.65" : "1";
}

function addChatImages(files) {
  if (!files || !files.length) return;
  const imageTypes = ["image/png", "image/jpeg", "image/webp", "image/gif"];
  for (const file of files) {
    if (!imageTypes.includes(file.type)) {
      alert("仅支持 png/jpg/webp/gif 图片");
      continue;
    }
    if (file.size > 10 * 1024 * 1024) {
      alert("单张图片不能超过 10MB");
      continue;
    }
    state.chatImages.push(file);
  }
  renderChatImagePreviews();
}

function renderChatImagePreviews() {
  const container = document.getElementById("chatImagePreviews");
  if (!container) return;
  container.hidden = state.chatImages.length === 0;
  container.innerHTML = state.chatImages
    .map((file, index) => {
      const previewUrl = URL.createObjectURL(file);
      return `
        <div class="chat-image-preview">
          <img src="${previewUrl}" alt="待发送图片">
          <button type="button" class="chat-image-remove" data-image-index="${index}" aria-label="移除图片">
            <i data-lucide="x"></i>
          </button>
        </div>
      `;
    })
    .join("");
  refreshIcons();
}

function removeChatImage(index) {
  state.chatImages.splice(index, 1);
  renderChatImagePreviews();
}

async function streamChatMessage(chatId, content, caseId, onDelta) {
  const headers = { "Content-Type": "application/json" };
  if (state.token) {
    headers.Authorization = `Bearer ${state.token}`;
  }
  const response = await fetch(`/api/chats/${chatId}/messages/stream`, {
    method: "POST",
    headers,
    body: JSON.stringify({ content, ...(caseId ? { case_id: caseId } : {}) }),
  });
  if (!response.ok || !response.body) {
    const payload = await response.json().catch(() => ({}));
    throw new Error(payload.detail || `请求失败：${response.status}`);
  }
  const reader = response.body.getReader();
  const decoder = new TextDecoder("utf-8");
  let buffer = "";
  let finalData = null;
  while (true) {
    const { done, value } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });
    const frames = buffer.split("\n\n");
    buffer = frames.pop() || "";
    for (const frame of frames) {
      const line = frame.split("\n").find((item) => item.startsWith("data:"));
      if (!line) continue;
      try {
        const event = JSON.parse(line.slice(5).trim());
        if (event.type === "delta") onDelta(event.content || "");
        if (event.type === "done") finalData = event.answer || event;
      } catch (error) {
        // ignore partial or malformed frames
      }
    }
  }
  if (!finalData) throw new Error("流式响应未完成");
  return finalData;
}

async function loadMultimodalStatus() {
  try {
    const data = await api("/api/multimodal/status");
    state.multimodalStatus = data;
  } catch (error) {
    state.multimodalStatus = { vision: false, audio: false, tts: false };
  }
  const browserSpeech = browserSpeechAvailable();
  const ttsAvailable = state.multimodalStatus.tts || browserSpeech;
  const voiceInputBtn = document.getElementById("voiceInputBtn");
  const voiceReplyBtn = document.getElementById("voiceReplyBtn");
  if (voiceInputBtn) {
    voiceInputBtn.disabled = !state.multimodalStatus.audio;
    voiceInputBtn.title = state.multimodalStatus.audio
      ? "语音输入"
      : "语音转写未启用";
  }
  if (voiceReplyBtn) {
    voiceReplyBtn.disabled = !ttsAvailable;
    voiceReplyBtn.title = ttsAvailable
      ? "语音回复（自动朗读）"
      : "浏览器与服务器均不支持语音合成";
    voiceReplyBtn.classList.toggle("active", state.voiceReply && ttsAvailable);
    if (!ttsAvailable) state.voiceReply = false;
  }
}

function browserSpeechAvailable() {
  return Boolean(
    typeof window !== "undefined" &&
      "speechSynthesis" in window &&
      typeof SpeechSynthesisUtterance !== "undefined"
  );
}

function speakWithBrowser(text) {
  if (!browserSpeechAvailable()) return false;
  try {
    window.speechSynthesis.cancel();
    const utterance = new SpeechSynthesisUtterance(text.slice(0, 3000));
    utterance.lang = "zh-CN";
    utterance.rate = 1;
    utterance.pitch = 1;
    const voices = window.speechSynthesis.getVoices();
    const chineseVoice = voices.find(
      (voice) => voice.lang && voice.lang.toLowerCase().startsWith("zh")
    );
    if (chineseVoice) utterance.voice = chineseVoice;
    window.speechSynthesis.speak(utterance);
    return true;
  } catch (error) {
    return false;
  }
}

async function playMessageSpeech(message) {
  if (!message || !message.content) return;
  try {
    const response = await apiRaw("/api/multimodal/tts", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text: message.content }),
    });
    const blob = await response.blob();
    const url = URL.createObjectURL(blob);
    const audio = new Audio(url);
    audio.play();
  } catch (error) {
    const spoke = speakWithBrowser(message.content);
    if (!spoke) alert(error.message);
  }
}

async function toggleVoiceRecording() {
  const button = document.getElementById("voiceInputBtn");
  if (state.voiceRecording) {
    state.voiceRecording = false;
    if (state.mediaRecorder && state.mediaRecorder.state !== "inactive") {
      state.mediaRecorder.stop();
    }
    if (button) button.classList.remove("recording");
    return;
  }
  if (!state.multimodalStatus.audio) {
    alert("语音转写未启用");
    return;
  }
  if (window.isSecureContext === false) {
    alert("当前页面不是安全上下文，请使用 localhost 或 HTTPS 访问后重试麦克风录音。");
    return;
  }
  if (
    !navigator.mediaDevices ||
    !navigator.mediaDevices.getUserMedia ||
    typeof MediaRecorder === "undefined"
  ) {
    alert("当前浏览器不支持麦克风录音，请使用 Chrome/Edge 并通过 localhost 或 HTTPS 访问。");
    return;
  }
  try {
    const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    state.audioChunks = [];
    const recorder = new MediaRecorder(stream);
    state.mediaRecorder = recorder;
    recorder.ondataavailable = (event) => {
      if (event.data && event.data.size) state.audioChunks.push(event.data);
    };
    recorder.onstop = async () => {
      stream.getTracks().forEach((track) => track.stop());
      const blob = new Blob(state.audioChunks, {
        type: recorder.mimeType || "audio/webm",
      });
      state.audioChunks = [];
      if (!blob.size) return;
      const formData = new FormData();
      const extension = blob.type.includes("ogg")
        ? ".ogg"
        : blob.type.includes("mp4")
          ? ".m4a"
          : ".webm";
      formData.append("file", blob, `voice-${Date.now()}${extension}`);
      try {
        const data = await api("/api/multimodal/audio/transcribe", {
          method: "POST",
          body: formData,
        });
        const text = data.text || "";
        if (!text || data.source === "disabled" || data.source === "error") {
          alert(text || "语音转写失败");
          return;
        }
        const input = document.getElementById("messageInput");
        input.value = (input.value ? input.value + " " : "") + text;
        input.focus();
        sendMessage();
      } catch (error) {
        alert(error.message);
      }
    };
    recorder.start();
    state.voiceRecording = true;
    if (button) button.classList.add("recording");
  } catch (error) {
    const name = error && error.name;
    if (name === "NotAllowedError" || name === "PermissionDeniedError") {
      alert("麦克风权限被拒绝，请在浏览器地址栏允许麦克风访问后重试。");
    } else if (name === "NotFoundError") {
      alert("未检测到麦克风设备，请检查系统录音设备。");
    } else {
      alert("无法访问麦克风：" + error.message);
    }
  }
}

function toggleVoiceReply() {
  if (!state.multimodalStatus.tts && !browserSpeechAvailable()) {
    alert("浏览器与服务器均不支持语音合成");
    return;
  }
  state.voiceReply = !state.voiceReply;
  const button = document.getElementById("voiceReplyBtn");
  if (button) button.classList.toggle("active", state.voiceReply);
}

async function sendMessage() {
  const input = document.getElementById("messageInput");
  const content = input.value.trim();
  if ((!content && !state.chatImages.length) || state.sending) return;
  if (!state.currentChatId) {
    await createChat();
  }
  setSendingState(true);
  const finishSend = async (data) => {
    state.messages.push(data.user_message, data.assistant_message);
    input.value = "";
    state.chatImages = [];
    renderChatImagePreviews();
    const caseSummary = extractCaseSummary(data);
    const summaryCaseId =
      data.case_id ||
      (data.assistant_message &&
        data.assistant_message.meta &&
        data.assistant_message.meta.case_id) ||
      state.chatCaseId;
    const hasLinkedSummary = Boolean(caseSummary && summaryCaseId);
    state.summaryUpdated = hasLinkedSummary;
    if (hasLinkedSummary) applyCaseSummary(summaryCaseId, caseSummary);
    renderMessages();
    await loadChats();
    if (state.voiceReply) {
      playMessageSpeech(data.assistant_message);
    }
  };
  try {
    if (!state.chatImages.length) {
      const pendingUser = { role: "user", content };
      const pendingAssistant = {
        role: "assistant",
        meta: { streaming: true },
        content: "",
      };
      state.messages.push(pendingUser, pendingAssistant);
      input.value = "";
      renderMessages();
      const chatContainer = document.getElementById("chatMessages");
      const updateBubble = (text) => {
        pendingAssistant.content = text;
        const bubbles = chatContainer.querySelectorAll(
          ".message.assistant .markdown"
        );
        const bubble = bubbles[bubbles.length - 1];
        if (bubble) {
          bubble.innerHTML = renderMarkdown(text);
          chatContainer.scrollTop = chatContainer.scrollHeight;
          refreshIcons();
        }
      };
      let data;
      try {
        data = await streamChatMessage(
          state.currentChatId,
          content,
          state.role === "user" ? state.chatCaseId : null,
          updateBubble
        );
        state.messages.splice(-2, 2);
      } catch (streamError) {
        state.messages.splice(-2, 2);
        const payload = { content };
        if (state.role === "user" && state.chatCaseId) {
          payload.case_id = state.chatCaseId;
        }
        data = await api(`/api/chats/${state.currentChatId}/messages`, {
          method: "POST",
          body: JSON.stringify(payload),
        });
      }
      await finishSend(data);
      return;
    }
    const formData = new FormData();
    formData.append("content", content || "请查看我上传的图片");
    if (state.role === "user" && state.chatCaseId) {
      formData.append("case_id", state.chatCaseId);
    }
    state.chatImages.forEach((file) => formData.append("images", file));
    const data = await api(
      `/api/chats/${state.currentChatId}/messages/multipart`,
      {
        method: "POST",
        body: formData,
      }
    );
    await finishSend(data);
  } catch (error) {
    alert(error.message);
  } finally {
    setSendingState(false);
    input.focus();
  }
}

async function loadCases() {
  if (state.role !== "user") return;
  const data = await api("/api/cases");
  state.cases = data.cases || [];
  renderCaseRail();
  renderCaseCards();
}

function renderCaseRail() {
  const container = document.getElementById("caseRailList");
  container.innerHTML = state.cases
    .map(
      (item) => `
        <button class="rail-item ${item.id === state.currentCaseId ? "active" : ""}" data-case-id="${item.id}">
          <span class="rail-dot"></span>
          <span class="rail-label">${escapeHtml(item.title)}</span>
        </button>
      `
    )
    .join("");
}

function renderCaseCards() {
  const container = document.getElementById("caseCards");
  container.innerHTML = state.cases
    .map(
      (item) => `
        <button class="case-card ${item.id === state.currentCaseId ? "active" : ""}" data-case-id="${item.id}">
          <span class="case-card-title">${escapeHtml(item.title)}</span>
          <span class="case-card-meta">
            <span class="status-pill ${item.status === "archived" ? "done" : ""}">${escapeHtml(item.status === "archived" ? "已归档" : item.stage)}</span>
            <span>${escapeHtml(getSkillLabel(item.skill_id))}</span>
          </span>
        </button>
      `
    )
    .join("");
}

function createNewCase() {
  state.currentCaseId = null;
  state.currentCase = null;
  renderCaseDetail(null);
  switchTab("cases");
}

function hasSummaryValue(value) {
  if (value === undefined || value === null || value === "") return false;
  return !(Array.isArray(value) && value.length === 0);
}

function renderSummaryValue(value) {
  if (Array.isArray(value)) {
    return `<ul>${value
      .map((entry) => `<li>${escapeHtml(typeof entry === "string" ? entry : JSON.stringify(entry, null, 2))}</li>`)
      .join("")}</ul>`;
  }
  if (value && typeof value === "object") {
    return `<pre>${escapeHtml(JSON.stringify(value, null, 2))}</pre>`;
  }
  return `<p>${escapeHtml(String(value))}</p>`;
}

function renderSummaryPanel(summary) {
  if (!summary || typeof summary !== "object" || Array.isArray(summary)) return "";
  const rows = [
    { key: "facts", label: "事实要点" },
    { key: "evidence", label: "证据情况" },
    { key: "missing_info", label: "待补充信息" },
    { key: "next_steps", label: "下一步行动" },
    { key: "citations", label: "引用依据" },
  ];
  const fields = rows
    .filter((row) => hasSummaryValue(summary[row.key]))
    .map(
      (row) => `
        <div class="summary-field">
          <span class="summary-label">${row.label}</span>
          <div class="summary-value">${renderSummaryValue(summary[row.key])}</div>
        </div>
      `
    )
    .join("");
  const risk = hasSummaryValue(summary.risk_level) ? summary.risk_level : "";
  if (!fields && !risk) return "";
  return `
    <div class="report-panel summary-panel">
      <div class="report-tabs"><span class="report-tab active">案情摘要</span></div>
      <div class="summary-grid">
        ${risk ? `<div class="summary-field summary-risk"><span class="summary-label">风险等级</span><div class="summary-value">${riskBadge(risk)}</div></div>` : ""}
        ${fields}
      </div>
    </div>
  `;
}

function lifecycleKindClass(kind) {
  if (kind === "overdue") return "overdue";
  if (kind === "urgent") return "urgent";
  if (kind === "upcoming") return "upcoming";
  if (kind === "done") return "done";
  return "";
}

function lifecycleKindLabel(kind, daysLeft) {
  if (kind === "done") return "已完成";
  if (kind === "overdue") return `逾期 ${Math.abs(daysLeft)} 天`;
  if (kind === "urgent") return `剩余 ${daysLeft} 天`;
  if (kind === "upcoming") return `${daysLeft} 天后`;
  return daysLeft === null || daysLeft === undefined ? "未设置" : `${daysLeft} 天后`;
}

function renderLifecyclePanel() {
  const container = document.getElementById("lifecyclePanel");
  if (!container) return;
  const lifecycle = state.lifecycle;
  if (!lifecycle) {
    container.innerHTML = `<div class="empty-state">全周期信息暂不可用</div>`;
    return;
  }
  const profile = lifecycle.profile || {};
  const currentIndex = lifecycle.current_index ?? 0;
  const stageHtml = (lifecycle.stages || [])
    .map((stage, index) => {
      const stateClass = index < currentIndex ? "done" : index === currentIndex ? "current" : "";
      const icon = index < currentIndex ? '<i data-lucide="check"></i>' : "";
      return `
        <div class="lifecycle-stage ${stateClass}">
          ${icon}<span>${escapeHtml(stage)}</span>
        </div>
      `;
    })
    .join("");

  const partiesHtml = (lifecycle.parties || [])
    .map(
      (party) => `
        <div class="lifecycle-item">
          <div class="lifecycle-item-main">
            <strong>${escapeHtml(party.name)}</strong>
            <span class="lifecycle-chip">${escapeHtml(party.role)}</span>
            ${party.contact ? `<span>${escapeHtml(party.contact)}</span>` : ""}
          </div>
          <button class="danger-btn" type="button" data-lifecycle-action="delete-party" data-party-id="${escapeAttr(party.id)}">
            <i data-lucide="trash-2"></i><span>删除</span>
          </button>
        </div>
      `
    )
    .join("");

  const deadlinesHtml = (lifecycle.deadlines || [])
    .map(
      (item) => `
        <div class="lifecycle-item">
          <div class="lifecycle-item-main">
            <strong>${escapeHtml(item.title)}</strong>
            <span class="lifecycle-chip">${escapeHtml(item.deadline_type)}</span>
            <span class="lifecycle-kind ${lifecycleKindClass(item.kind)}">${escapeHtml(lifecycleKindLabel(item.kind, item.days_left))}</span>
            <span>${escapeHtml(item.due_at || "")}</span>
          </div>
          <div class="lifecycle-actions">
            ${item.status !== "done" ? `<button class="secondary-btn" type="button" data-lifecycle-action="complete-deadline" data-deadline-id="${escapeAttr(item.id)}">完成</button>` : ""}
            <button class="danger-btn" type="button" data-lifecycle-action="delete-deadline" data-deadline-id="${escapeAttr(item.id)}">
              <i data-lucide="trash-2"></i>
            </button>
          </div>
        </div>
      `
    )
    .join("");

  const milestonesHtml = (lifecycle.milestones || [])
    .map(
      (item) => `
        <div class="lifecycle-item">
          <div class="lifecycle-item-main">
            <strong>${escapeHtml(item.title)}</strong>
            <span class="lifecycle-chip">${escapeHtml(item.milestone_type)}</span>
            <span class="lifecycle-kind ${lifecycleKindClass(item.kind)}">${escapeHtml(lifecycleKindLabel(item.kind, item.days_left))}</span>
            <span>${escapeHtml(item.due_at || "")}</span>
            ${item.note ? `<p>${escapeHtml(item.note)}</p>` : ""}
          </div>
          <div class="lifecycle-actions">
            ${item.status !== "done" ? `<button class="secondary-btn" type="button" data-lifecycle-action="complete-milestone" data-milestone-id="${escapeAttr(item.id)}">完成</button>` : ""}
            <button class="danger-btn" type="button" data-lifecycle-action="delete-milestone" data-milestone-id="${escapeAttr(item.id)}">
              <i data-lucide="trash-2"></i>
            </button>
          </div>
        </div>
      `
    )
    .join("");

  const closureHtml = lifecycle.closure
    ? `
      <div class="lifecycle-closure done">
        <span class="lifecycle-chip">${escapeHtml(lifecycle.closure.result)}</span>
        <p>${escapeHtml(lifecycle.closure.report || "无结案报告")}</p>
        <ul>${(lifecycle.closure.archived_checklist || []).map((item) => `<li>${escapeHtml(item)}</li>`).join("")}</ul>
      </div>
    `
    : `
      <form id="closureForm" class="lifecycle-form">
        <label><span>结案结果</span><select id="closureResult">
          <option value="胜诉">胜诉</option>
          <option value="败诉">败诉</option>
          <option value="调解">调解</option>
          <option value="撤诉">撤诉</option>
          <option value="执行中">执行中</option>
          <option value="其他">其他</option>
        </select></label>
        <label class="full"><span>结案报告</span><textarea id="closureReport" rows="3" placeholder="结案报告内容"></textarea></label>
        <label class="full"><span>归档检查项（每行一项）</span><textarea id="closureChecklist" rows="2" placeholder="卷宗已归档&#10;结案报告已上传"></textarea></label>
        <button class="primary-btn full" type="submit"><i data-lucide="archive"></i><span>结案归档</span></button>
      </form>
    `;

  const tasksHtml = (lifecycle.tasks || [])
    .map(
      (task) => `
        <div class="lifecycle-task ${lifecycleKindClass(task.kind)}">
          <span>${escapeHtml(task.title)}</span>
          <span>${escapeHtml(task.type)} · ${escapeHtml(lifecycleKindLabel(task.kind, task.days_left))}</span>
        </div>
      `
    )
    .join("");

  container.innerHTML = `
    <div class="report-panel lifecycle-panel">
      <div class="report-tabs">
        <span class="report-tab active">案件全周期</span>
        <span class="report-tab">${escapeHtml(lifecycle.current_stage || "")}</span>
      </div>
      <div class="lifecycle-stage-row">${stageHtml}</div>
      <div class="lifecycle-toolbar">
        <button class="secondary-btn" type="button" data-lifecycle-action="advance">
          <i data-lucide="arrow-right"></i><span>推进到下一阶段</span>
        </button>
        <button class="secondary-btn" type="button" data-lifecycle-action="save-profile">
          <i data-lucide="save"></i><span>保存档案</span>
        </button>
      </div>
      <form id="lifecycleForm" class="lifecycle-form">
        <label><span>案由</span><input id="lifecycleCause" type="text" value="${escapeAttr(profile.cause || "")}"></label>
        <label><span>标的额</span><input id="lifecycleAmount" type="text" value="${escapeAttr(profile.amount || "")}"></label>
        <label><span>管辖</span><input id="lifecycleJurisdiction" type="text" value="${escapeAttr(profile.jurisdiction || "")}"></label>
        <label><span>承办律师</span><input id="lifecycleLawyer" type="text" value="${escapeAttr(profile.assigned_lawyer || "")}"></label>
      </form>
      <div class="lifecycle-grid">
        <section class="lifecycle-section">
          <h3>当事人</h3>
          <form id="partyForm" class="lifecycle-form compact">
            <label><span>角色</span><select id="partyRole">
              <option value="原告">原告</option>
              <option value="被告">被告</option>
              <option value="申请人">申请人</option>
              <option value="被申请人">被申请人</option>
              <option value="第三人">第三人</option>
            </select></label>
            <label><span>姓名/名称</span><input id="partyName" type="text" required></label>
            <label class="full"><span>联系方式</span><input id="partyContact" type="text"></label>
            <button class="primary-btn full" type="submit"><i data-lucide="user-plus"></i><span>添加当事人</span></button>
          </form>
          <div class="lifecycle-list">${partiesHtml || `<div class="empty-state">暂无当事人</div>`}</div>
        </section>
        <section class="lifecycle-section">
          <h3>期限</h3>
          <form id="deadlineForm" class="lifecycle-form compact">
            <label><span>类型</span><select id="deadlineType">
              <option value="举证期限">举证期限</option>
              <option value="上诉期限">上诉期限</option>
              <option value="诉讼时效">诉讼时效</option>
              <option value="续封期限">续封期限</option>
              <option value="其他">其他</option>
            </select></label>
            <label><span>事项</span><input id="deadlineTitle" type="text" required></label>
            <label><span>截止时间</span><input id="deadlineDue" type="datetime-local" required></label>
            <label><span>提前提醒天数</span><input id="deadlineRemind" type="number" min="0" max="90" value="7"></label>
            <button class="primary-btn full" type="submit"><i data-lucide="plus"></i><span>添加期限</span></button>
          </form>
          <div class="lifecycle-list">${deadlinesHtml || `<div class="empty-state">暂无期限</div>`}</div>
        </section>
        <section class="lifecycle-section">
          <h3>里程碑</h3>
          <form id="milestoneForm" class="lifecycle-form compact">
            <label><span>类型</span><select id="milestoneType">
              <option value="开庭">开庭</option>
              <option value="调解">调解</option>
              <option value="续期">续期</option>
              <option value="续费">续费</option>
              <option value="结案">结案</option>
              <option value="其他">其他</option>
            </select></label>
            <label><span>事项</span><input id="milestoneTitle" type="text" required></label>
            <label><span>时间</span><input id="milestoneDue" type="datetime-local" required></label>
            <label class="full"><span>备注</span><input id="milestoneNote" type="text"></label>
            <button class="primary-btn full" type="submit"><i data-lucide="flag"></i><span>添加里程碑</span></button>
          </form>
          <div class="lifecycle-list">${milestonesHtml || `<div class="empty-state">暂无里程碑</div>`}</div>
        </section>
        <section class="lifecycle-section">
          <h3>结案</h3>
          ${closureHtml}
        </section>
      </div>
      ${tasksHtml ? `<div class="lifecycle-tasks"><h3>待办与提醒</h3>${tasksHtml}</div>` : ""}
    </div>
  `;
  refreshIcons();
}

async function loadLifecycle(caseId) {
  if (!caseId) {
    state.lifecycle = null;
    renderLifecyclePanel();
    return;
  }
  try {
    const data = await api(`/api/cases/${encodeURIComponent(caseId)}/lifecycle`);
    if (state.currentCaseId !== caseId) return;
    state.lifecycle = data;
  } catch (error) {
    if (state.currentCaseId === caseId) state.lifecycle = null;
  }
  renderLifecyclePanel();
}

function analysisValueText(value) {
  if (value === null || value === undefined) return "";
  if (Array.isArray(value)) return value.map(analysisValueText).join("；");
  if (typeof value === "object") return JSON.stringify(value);
  return String(value);
}

function renderAnalysisPayload(content) {
  if (!content || typeof content !== "object") {
    return `<p>${escapeHtml(analysisValueText(content))}</p>`;
  }
  const keys = Object.keys(content).filter(
    (key) => !["source", "needs_human_review", "case_id"].includes(key)
  );
  if (!keys.length) return `<p>暂无内容</p>`;
  return keys
    .map((key) => {
      const value = content[key];
      const label = escapeHtml(key);
      if (Array.isArray(value)) {
        if (!value.length) return "";
        if (value.every((item) => typeof item === "string")) {
          return `<div class="analysis-block"><h4>${label}</h4><ul>${value
            .map((item) => `<li>${escapeHtml(item)}</li>`)
            .join("")}</ul></div>`;
        }
        return `<div class="analysis-block"><h4>${label}</h4>${value
          .map((item) => `<div class="analysis-item">${renderAnalysisPayload(item)}</div>`)
          .join("")}</div>`;
      }
      if (value && typeof value === "object") {
        const inner = Object.entries(value)
          .map(
            ([innerKey, innerValue]) =>
              `<div class="analysis-kv"><span>${escapeHtml(innerKey)}</span><span>${escapeHtml(
                analysisValueText(innerValue)
              )}</span></div>`
          )
          .join("");
        return `<div class="analysis-block"><h4>${label}</h4>${inner}</div>`;
      }
      return `<div class="analysis-block"><h4>${label}</h4><p>${escapeHtml(
        analysisValueText(value)
      )}</p></div>`;
    })
    .join("");
}

function renderAnalysisPanel() {
  const container = document.getElementById("analysisPanel");
  if (!container) return;
  const reports = state.analysisReports || [];
  const reportsHtml = reports
    .map((report) => {
      const open = state.analysisOpenReportId === report.id;
      return `
        <div class="analysis-report">
          <button class="analysis-report-head" type="button" data-analysis-action="open" data-report-id="${escapeAttr(
            report.id
          )}">
            <span class="analysis-report-title">${escapeHtml(report.title)}</span>
            <span class="analysis-report-meta">${escapeHtml(report.report_type)} · ${escapeHtml(
              report.created_at
            )}</span>
          </button>
          ${open ? `<div class="analysis-report-body">${renderAnalysisPayload(report.content)}</div>` : ""}
        </div>
      `;
    })
    .join("");
  container.innerHTML = `
    <div class="report-panel analysis-panel">
      <div class="report-tabs"><span class="report-tab active">案情分析与庭审辅助</span></div>
      <div class="analysis-toolbar">
        <button class="primary-btn" type="button" data-analysis-action="strategy">
          <i data-lucide="scale"></i><span>策略分析</span>
        </button>
        <button class="secondary-btn" type="button" data-analysis-action="outline">
          <i data-lucide="list-checks"></i><span>庭审提纲</span>
        </button>
        <button class="secondary-btn" type="button" data-analysis-action="opponent">
          <i data-lucide="users"></i><span>对手质证</span>
        </button>
      </div>
      <div class="analysis-forms">
        <form id="hearingSummaryForm" class="lifecycle-form compact">
          <h3>庭审小结</h3>
          <label><span>庭审日期</span><input id="hearingDate" type="text" placeholder="YYYY-MM-DD"></label>
          <label class="full"><span>庭审情况</span><textarea id="hearingSummaryText" rows="4" placeholder="庭审经过、双方陈述与举证质证情况"></textarea></label>
          <label class="full"><span>争议焦点</span><textarea id="hearingFocus" rows="3" placeholder="每行一个"></textarea></label>
          <label class="full"><span>补充意见</span><textarea id="hearingSupplement" rows="3" placeholder="每行一个"></textarea></label>
          <label class="full"><span>判决预判</span><textarea id="hearingPrediction" rows="2"></textarea></label>
          <button class="primary-btn full" type="submit"><i data-lucide="save"></i><span>保存庭审小结</span></button>
        </form>
        <form id="postJudgmentForm" class="lifecycle-form compact">
          <h3>判后分析</h3>
          <label><span>判决日期</span><input id="judgmentDate" type="text" placeholder="YYYY-MM-DD"></label>
          <label><span>裁判结果</span><select id="judgmentResult"><option>胜诉</option><option>败诉</option><option>调解</option><option>其他</option></select></label>
          <label class="full"><span>上诉评估</span><textarea id="judgmentAppeal" rows="4" placeholder="改判空间、程序问题、法律适用"></textarea></label>
          <label class="full"><span>执行安排</span><textarea id="judgmentExecution" rows="3" placeholder="财产线索、续封续冻、执行申请"></textarea></label>
          <button class="primary-btn full" type="submit"><i data-lucide="save"></i><span>保存判后分析</span></button>
        </form>
      </div>
      <div class="analysis-list">${reportsHtml || `<div class="empty-state">暂无分析报告</div>`}</div>
    </div>
  `;
  refreshIcons();
}

async function loadAnalysis(caseId) {
  try {
    const data = await api(`/api/cases/${encodeURIComponent(caseId)}/analysis`);
    if (state.currentCaseId !== caseId) return;
    state.analysisReports = data.reports || [];
  } catch (error) {
    if (state.currentCaseId === caseId) state.analysisReports = [];
  }
  renderAnalysisPanel();
}

async function generateAnalysis(kind) {
  if (!state.currentCaseId) return;
  const pathMap = {
    strategy: "analysis/strategy",
    outline: "analysis/hearing-outline",
    opponent: "analysis/opponent",
  };
  try {
    await api(`/api/cases/${encodeURIComponent(state.currentCaseId)}/${pathMap[kind]}`, {
      method: "POST",
    });
    await loadAnalysis(state.currentCaseId);
  } catch (error) {
    alert(error.message);
  }
}

function splitTextareaLines(id) {
  return document
    .getElementById(id)
    .value.split("\n")
    .map((item) => item.trim())
    .filter(Boolean);
}

async function saveHearingSummary(event) {
  event.preventDefault();
  if (!state.currentCaseId) return;
  try {
    await api(`/api/cases/${encodeURIComponent(state.currentCaseId)}/analysis/hearing-summary`, {
      method: "POST",
      body: JSON.stringify({
        hearing_date: document.getElementById("hearingDate").value.trim(),
        summary: document.getElementById("hearingSummaryText").value.trim(),
        focus_points: splitTextareaLines("hearingFocus"),
        supplementary_opinions: splitTextareaLines("hearingSupplement"),
        judgment_prediction: document.getElementById("hearingPrediction").value.trim(),
      }),
    });
    document.getElementById("hearingSummaryForm").reset();
    await loadAnalysis(state.currentCaseId);
  } catch (error) {
    alert(error.message);
  }
}

async function savePostJudgment(event) {
  event.preventDefault();
  if (!state.currentCaseId) return;
  try {
    await api(`/api/cases/${encodeURIComponent(state.currentCaseId)}/analysis/post-judgment`, {
      method: "POST",
      body: JSON.stringify({
        judgment_date: document.getElementById("judgmentDate").value.trim(),
        result: document.getElementById("judgmentResult").value,
        appeal_notes: document.getElementById("judgmentAppeal").value.trim(),
        execution_notes: document.getElementById("judgmentExecution").value.trim(),
      }),
    });
    document.getElementById("postJudgmentForm").reset();
    await loadAnalysis(state.currentCaseId);
  } catch (error) {
    alert(error.message);
  }
}

function toggleAnalysisReport(reportId) {
  state.analysisOpenReportId = state.analysisOpenReportId === reportId ? null : reportId;
  renderAnalysisPanel();
}

async function saveLifecycleProfile() {
  if (!state.currentCaseId) return;
  const payload = {
    cause: document.getElementById("lifecycleCause").value.trim(),
    amount: document.getElementById("lifecycleAmount").value.trim(),
    jurisdiction: document.getElementById("lifecycleJurisdiction").value.trim(),
    assigned_lawyer: document.getElementById("lifecycleLawyer").value.trim(),
  };
  try {
    await api(`/api/cases/${encodeURIComponent(state.currentCaseId)}/lifecycle`, {
      method: "PUT",
      body: JSON.stringify(payload),
    });
    await loadLifecycle(state.currentCaseId);
    const detail = await api(`/api/cases/${state.currentCaseId}`);
    state.currentCase = detail;
  } catch (error) {
    alert(error.message);
  }
}

async function advanceLifecycle() {
  if (!state.currentCaseId) return;
  try {
    await api(`/api/cases/${encodeURIComponent(state.currentCaseId)}/lifecycle/advance`, {
      method: "POST",
    });
    await loadLifecycle(state.currentCaseId);
    await loadCases();
    const detail = await api(`/api/cases/${state.currentCaseId}`);
    state.currentCase = detail;
    renderCaseDetail(detail);
  } catch (error) {
    alert(error.message);
  }
}

async function addParty(event) {
  event.preventDefault();
  if (!state.currentCaseId) return;
  const payload = {
    role: document.getElementById("partyRole").value,
    name: document.getElementById("partyName").value.trim(),
    contact: document.getElementById("partyContact").value.trim(),
  };
  if (!payload.name) return;
  try {
    await api(`/api/cases/${encodeURIComponent(state.currentCaseId)}/parties`, {
      method: "POST",
      body: JSON.stringify(payload),
    });
    document.getElementById("partyForm").reset();
  } catch (error) {
    if (error.message.startsWith("{")) {
      try {
        const detail = JSON.parse(error.message);
        const lines = (detail.conflicts || [])
          .map((conflict) => `${conflict.name}（${conflict.role}）@ ${conflict.case_title}`)
          .join("\n");
        if (window.confirm(`检测到潜在利益冲突：\n${lines}\n\n确认继续添加？`)) {
          payload.confirm_conflict = true;
          await api(`/api/cases/${encodeURIComponent(state.currentCaseId)}/parties`, {
            method: "POST",
            body: JSON.stringify(payload),
          });
          document.getElementById("partyForm").reset();
        }
      } catch {
        alert(error.message);
      }
    } else {
      alert(error.message);
    }
  }
  await loadLifecycle(state.currentCaseId);
}

async function deleteParty(partyId) {
  if (!state.currentCaseId || !partyId) return;
  if (!window.confirm("确认删除该当事人？")) return;
  try {
    await api(`/api/cases/${encodeURIComponent(state.currentCaseId)}/parties/${encodeURIComponent(partyId)}`, {
      method: "DELETE",
    });
    await loadLifecycle(state.currentCaseId);
  } catch (error) {
    alert(error.message);
  }
}

async function addDeadline(event) {
  event.preventDefault();
  if (!state.currentCaseId) return;
  const payload = {
    deadline_type: document.getElementById("deadlineType").value,
    title: document.getElementById("deadlineTitle").value.trim(),
    due_at: document.getElementById("deadlineDue").value,
    remind_days_before: Number(document.getElementById("deadlineRemind").value || 7),
  };
  if (!payload.title || !payload.due_at) return;
  try {
    await api(`/api/cases/${encodeURIComponent(state.currentCaseId)}/deadlines`, {
      method: "POST",
      body: JSON.stringify(payload),
    });
    document.getElementById("deadlineForm").reset();
    await loadLifecycle(state.currentCaseId);
  } catch (error) {
    alert(error.message);
  }
}

async function completeDeadline(deadlineId) {
  if (!state.currentCaseId || !deadlineId) return;
  try {
    await api(`/api/cases/${encodeURIComponent(state.currentCaseId)}/deadlines/${encodeURIComponent(deadlineId)}/complete`, {
      method: "POST",
    });
    await loadLifecycle(state.currentCaseId);
  } catch (error) {
    alert(error.message);
  }
}

async function deleteDeadline(deadlineId) {
  if (!state.currentCaseId || !deadlineId) return;
  if (!window.confirm("确认删除该期限？")) return;
  try {
    await api(`/api/cases/${encodeURIComponent(state.currentCaseId)}/deadlines/${encodeURIComponent(deadlineId)}`, {
      method: "DELETE",
    });
    await loadLifecycle(state.currentCaseId);
  } catch (error) {
    alert(error.message);
  }
}

async function addMilestone(event) {
  event.preventDefault();
  if (!state.currentCaseId) return;
  const payload = {
    milestone_type: document.getElementById("milestoneType").value,
    title: document.getElementById("milestoneTitle").value.trim(),
    due_at: document.getElementById("milestoneDue").value,
    note: document.getElementById("milestoneNote").value.trim(),
  };
  if (!payload.title || !payload.due_at) return;
  try {
    await api(`/api/cases/${encodeURIComponent(state.currentCaseId)}/milestones`, {
      method: "POST",
      body: JSON.stringify(payload),
    });
    document.getElementById("milestoneForm").reset();
    await loadLifecycle(state.currentCaseId);
  } catch (error) {
    alert(error.message);
  }
}

async function completeMilestone(milestoneId) {
  if (!state.currentCaseId || !milestoneId) return;
  try {
    await api(`/api/cases/${encodeURIComponent(state.currentCaseId)}/milestones/${encodeURIComponent(milestoneId)}/complete`, {
      method: "POST",
    });
    await loadLifecycle(state.currentCaseId);
  } catch (error) {
    alert(error.message);
  }
}

async function deleteMilestone(milestoneId) {
  if (!state.currentCaseId || !milestoneId) return;
  if (!window.confirm("确认删除该里程碑？")) return;
  try {
    await api(`/api/cases/${encodeURIComponent(state.currentCaseId)}/milestones/${encodeURIComponent(milestoneId)}`, {
      method: "DELETE",
    });
    await loadLifecycle(state.currentCaseId);
  } catch (error) {
    alert(error.message);
  }
}

async function closeCaseRecord(event) {
  event.preventDefault();
  if (!state.currentCaseId) return;
  if (!window.confirm("确认结案并归档？结案后将进入归档阶段。")) return;
  const checklist = document
    .getElementById("closureChecklist")
    .value.split("\n")
    .map((line) => line.trim())
    .filter(Boolean);
  const payload = {
    result: document.getElementById("closureResult").value,
    report: document.getElementById("closureReport").value.trim(),
    archived_checklist: checklist,
  };
  try {
    await api(`/api/cases/${encodeURIComponent(state.currentCaseId)}/closure`, {
      method: "POST",
      body: JSON.stringify(payload),
    });
    await loadCases();
    const detail = await api(`/api/cases/${state.currentCaseId}`);
    state.currentCase = detail;
    renderCaseDetail(detail);
  } catch (error) {
    alert(error.message);
  }
}

function renderEvidencePanel() {
  return `
    <div class="report-panel evidence-panel">
      <div class="report-tabs evidence-tabs">
        <span class="report-tab active">证据清单</span>
        <button type="button" class="report-tab evidence-export-btn" data-evidence-action="analyze">
          <i data-lucide="scan-search"></i><span>证据链分析</span>
        </button>
        <button type="button" class="report-tab evidence-export-btn" data-evidence-action="export">
          <i data-lucide="file-down"></i><span>导出清单</span>
        </button>
      </div>
      <form id="evidenceForm" class="evidence-form">
        <label>
          <span>名称</span>
          <input id="evidenceName" type="text" placeholder="如：劳动合同" required>
        </label>
        <label>
          <span>分类</span>
          <input id="evidenceCategory" type="text" placeholder="如：合同文件">
        </label>
        <label class="evidence-required-field">
          <input id="evidenceRequired" type="checkbox">
          <span>必填</span>
        </label>
        <button class="primary-btn evidence-add-btn" type="submit">
          <i data-lucide="plus"></i><span>添加证据</span>
        </button>
      </form>
      <div id="evidenceList" class="evidence-list"></div>
      <div id="evidenceExportOutput" class="evidence-export" hidden></div>
      <div id="evidenceAnalysisOutput"></div>
    </div>
  `;
}

function renderEvidence() {
  const container = document.getElementById("evidenceList");
  if (!container) return;
  if (state.evidenceError) {
    container.innerHTML = `<div class="empty-state">${escapeHtml(state.evidenceError)}</div>`;
    return;
  }
  if (!state.evidence.length) {
    container.innerHTML = `<div class="empty-state">暂无证据，先添加一项</div>`;
    return;
  }
  container.innerHTML = state.evidence
    .map((item) => {
      const uploaded = Boolean(item.file_name) || ["uploaded", "已上传"].includes(String(item.status || "").toLowerCase());
      const statusClass = uploaded ? "done" : "";
      const statusLabel = uploaded ? "已上传" : "待上传";
      return `
        <div class="evidence-item">
          <div class="evidence-main">
            <div class="evidence-title">
              <span>${escapeHtml(item.name)}</span>
              ${item.required ? `<span class="required-mark">必填</span>` : ""}
            </div>
            <div class="evidence-meta">
              <span class="status-pill ${statusClass}">${statusLabel}</span>
              ${item.category ? `<span>${escapeHtml(item.category)}</span>` : ""}
              ${item.file_name ? `<span class="evidence-file">${escapeHtml(item.file_name)}</span>` : ""}
            </div>
            ${item.note ? `<p class="evidence-note">${escapeHtml(item.note)}</p>` : ""}
          </div>
          <div class="evidence-actions">
            <label class="secondary-btn evidence-upload">
              <i data-lucide="upload"></i><span>上传</span>
              <input type="file" class="evidence-file-input" data-evidence-id="${escapeAttr(item.id)}">
            </label>
            <button type="button" class="secondary-btn" data-evidence-action="analyze-file" data-evidence-id="${escapeAttr(item.id)}">
              <i data-lucide="eye"></i><span>AI 分析</span>
            </button>
            <button type="button" class="danger-btn" data-evidence-action="delete" data-evidence-id="${escapeAttr(item.id)}">
              <i data-lucide="trash-2"></i><span>删除</span>
            </button>
          </div>
        </div>
      `;
    })
    .join("");
  refreshIcons();
}

async function loadEvidence(caseId) {
  if (!caseId) {
    state.evidence = [];
    state.evidenceError = "";
    renderEvidence();
    return;
  }
  try {
    const data = await api(`/api/cases/${encodeURIComponent(caseId)}/evidence`);
    if (state.currentCaseId !== caseId) return;
    state.evidence = data.evidence || [];
    state.evidenceError = "";
  } catch (error) {
    if (state.currentCaseId !== caseId) return;
    state.evidence = [];
    state.evidenceError = "证据清单暂不可用";
  }
  renderEvidence();
}

async function addEvidence(event) {
  event.preventDefault();
  if (!state.currentCaseId) return;
  const name = document.getElementById("evidenceName").value.trim();
  const category = document.getElementById("evidenceCategory").value.trim();
  const required = document.getElementById("evidenceRequired").checked;
  if (!name) return;
  try {
    await api(`/api/cases/${encodeURIComponent(state.currentCaseId)}/evidence`, {
      method: "POST",
      body: JSON.stringify({ name, category, required }),
    });
    document.getElementById("evidenceForm").reset();
    await loadEvidence(state.currentCaseId);
  } catch (error) {
    alert(error.message);
  }
}

async function deleteEvidence(id) {
  if (!state.currentCaseId || !id) return;
  if (!window.confirm("确认删除这条证据吗？")) return;
  try {
    await api(`/api/cases/${encodeURIComponent(state.currentCaseId)}/evidence/${encodeURIComponent(id)}`, {
      method: "DELETE",
    });
    await loadEvidence(state.currentCaseId);
  } catch (error) {
    alert(error.message);
  }
}

async function uploadEvidenceFile(id, file) {
  if (!state.currentCaseId || !id || !file) return;
  const formData = new FormData();
  formData.append("file", file);
  try {
    await api(`/api/cases/${encodeURIComponent(state.currentCaseId)}/evidence/${encodeURIComponent(id)}/file`, {
      method: "POST",
      body: formData,
    });
    await loadEvidence(state.currentCaseId);
  } catch (error) {
    alert(error.message);
  }
}

async function analyzeEvidenceFile(id) {
  if (!state.currentCaseId || !id) return;
  try {
    await api(
      `/api/cases/${encodeURIComponent(state.currentCaseId)}/evidence/${encodeURIComponent(id)}/analyze`,
      { method: "POST" }
    );
    await loadEvidence(state.currentCaseId);
  } catch (error) {
    alert(error.message);
  }
}

async function exportEvidence() {
  if (!state.currentCaseId) return;
  try {
    const data = await api(`/api/cases/${encodeURIComponent(state.currentCaseId)}/evidence/export`, {
      method: "POST",
    });
    const content = data.content || "";
    const output = document.getElementById("evidenceExportOutput");
    if (output) {
      output.hidden = false;
      output.textContent = content;
    }
    if (content) {
      const blob = new Blob([content], { type: "text/markdown;charset=utf-8" });
      const url = URL.createObjectURL(blob);
      const anchor = document.createElement("a");
      anchor.href = url;
      anchor.download = `case-${state.currentCaseId}-evidence.md`;
      document.body.appendChild(anchor);
      anchor.click();
      anchor.remove();
      URL.revokeObjectURL(url);
    }
  } catch (error) {
    alert(error.message);
  }
}

function renderEvidenceAnalysis() {
  const container = document.getElementById("evidenceAnalysisOutput");
  if (!container) return;
  const analysis = state.evidenceAnalysis;
  if (!analysis) {
    container.innerHTML = "";
    return;
  }
  const missingHtml = (analysis.missing || [])
    .map((item) => `<li>${escapeHtml(item.category)}：${escapeHtml(item.purpose)}</li>`)
    .join("");
  const timelineHtml = (analysis.timeline || [])
    .map(
      (item) => `
        <div class="lifecycle-item">
          <div class="lifecycle-item-main">
            <strong>${escapeHtml(item.name)}</strong>
            <span class="lifecycle-chip">${escapeHtml(item.category || "未分类")}</span>
            <span class="lifecycle-kind ${item.file_name ? "done" : ""}">${item.file_name ? "已上传" : "待上传"}</span>
          </div>
        </div>
      `
    )
    .join("");
  const cross = analysis.cross_examination || {};
  const crossHtml = Object.entries(cross)
    .map(
      ([key, value]) => `
        <div class="summary-field">
          <span class="summary-label">${escapeHtml(key)}</span>
          <div class="summary-value">${escapeHtml(value)}</div>
        </div>
      `
    )
    .join("");
  container.innerHTML = `
    <div class="report-output evidence-analysis">
      <div class="analysis-block">
        <h3>缺失证据</h3>
        ${missingHtml ? `<ul>${missingHtml}</ul>` : `<p>暂无缺失项</p>`}
      </div>
      <div class="analysis-block">
        <h3>证据时间线</h3>
        <div class="lifecycle-list">${timelineHtml || `<div class="empty-state">暂无证据</div>`}</div>
      </div>
      ${(analysis.weaknesses || []).length ? `
        <div class="analysis-block">
          <h3>证明力弱项</h3>
          <ul>${analysis.weaknesses.map((item) => `<li>${escapeHtml(item.name)}：${escapeHtml(item.issue)}</li>`).join("")}</ul>
        </div>
      ` : ""}
      <div class="analysis-block">
        <h3>三性质证意见（AI 初稿）</h3>
        <div class="summary-grid">${crossHtml}</div>
        <p class="analysis-note">以上内容为规则引擎初稿，需由承办律师核对原件与案件事实后使用。</p>
      </div>
    </div>
  `;
  refreshIcons();
}

async function loadEvidenceAnalysis(caseId) {
  if (!caseId) return;
  try {
    const data = await api(`/api/cases/${encodeURIComponent(caseId)}/evidence/analysis`, {
      method: "POST",
    });
    if (state.currentCaseId !== caseId) return;
    state.evidenceAnalysis = data;
  } catch (error) {
    if (state.currentCaseId === caseId) state.evidenceAnalysis = null;
    alert(error.message);
  }
  renderEvidenceAnalysis();
}

function extractCaseSummary(payload) {
  const candidates = [
    payload && payload.case_summary,
    payload && payload.assistant_message && payload.assistant_message.case_summary,
    payload && payload.assistant_message && payload.assistant_message.meta && payload.assistant_message.meta.case_summary,
    payload && payload.assistant_message && payload.assistant_message.meta && payload.assistant_message.meta.summary,
    payload && payload.meta && payload.meta.case_summary,
  ];
  const found = candidates.find((value) => value !== undefined && value !== null && value !== "");
  if (!found) return null;
  if (typeof found === "string") {
    try {
      return JSON.parse(found);
    } catch {
      return { raw: found };
    }
  }
  return found;
}

function applyCaseSummary(caseId, summary) {
  if (!caseId || !summary) return;
  const caseItem = state.cases.find((item) => item.id === caseId);
  if (caseItem) caseItem.summary = summary;
  if (caseId === state.currentCaseId) {
    state.currentCase = { ...(state.currentCase || {}), summary };
    renderCaseDetail(state.currentCase);
  }
}

function renderCaseDetail(caseItem) {
  const detail = document.getElementById("caseDetail");
  const item = caseItem || {};
  const summaryText = item.summary ? JSON.stringify(item.summary, null, 2) : "";
  const audits = Array.isArray(item.audits) ? item.audits : [];
  const summaryPanel = renderSummaryPanel(item.summary);
  const evidencePanel = item.id ? renderEvidencePanel() : "";
  detail.innerHTML = `
    <div class="detail-head">
      <div class="head-copy">
        <h2>${escapeHtml(item.title || "新建案件")}</h2>
        <span class="status-pill ${item.status === "archived" ? "done" : ""}">${escapeHtml(item.status === "archived" ? "已归档" : item.stage || "描述中")}</span>
      </div>
      ${item.id ? `<button class="secondary-btn" data-case-action="archive"><i data-lucide="archive"></i><span>归档</span></button>` : ""}
    </div>
    <form id="caseForm" class="form-grid">
      <label><span>案件标题</span><input type="text" name="title" value="${escapeAttr(item.title || "")}" required></label>
      <label><span>案件类型</span><select name="skill_id">${selectOptions(skillOptions(), item.skill_id || "")}</select></label>
      <label><span>案件阶段</span><select name="stage">${selectOptions(CASE_STAGES, item.stage || "描述中")}</select></label>
      <label><span>状态</span><select name="status">${selectOptions(["active", "archived"], item.status || "active")}</select></label>
      <label class="full"><span>案情摘要 JSON</span><textarea name="summary" rows="10">${escapeHtml(summaryText)}</textarea></label>
    </form>
    <div class="form-actions">
      <button class="primary-btn" data-case-action="save"><i data-lucide="save"></i><span>保存案件</span></button>
      ${item.id ? `<button class="secondary-btn" data-case-action="delete"><i data-lucide="trash-2"></i><span>删除</span></button>` : ""}
    </div>
    ${item.id ? `<div id="lifecyclePanel"></div><div id="analysisPanel"></div>` : ""}
    ${summaryPanel}
    ${evidencePanel}
    ${item.id ? `<div id="processPanel"></div><div id="taskPanel"></div><div id="documentsPanel"></div>` : ""}
    ${
      audits.length
        ? `
          <div class="report-panel">
            <div class="report-tabs"><span class="report-tab active">操作记录</span></div>
            <div class="report-output audit-list">
              ${audits
                .map(
                  (audit) => `
                    <div class="audit-row">
                      <span>${escapeHtml(audit.action)}</span>
                      <span>${escapeHtml(audit.created_at)}</span>
                    </div>
                  `
                )
                .join("")}
            </div>
          </div>
        `
        : ""
    }
  `;
  refreshIcons();
  if (item.id) {
    loadLifecycle(item.id);
    loadEvidence(item.id);
    loadProcess(item.id);
    loadCaseTasks(item.id);
    loadDocuments(item.id);
    loadAnalysis(item.id);
  }
}

function readCaseForm() {
  const form = document.getElementById("caseForm");
  const formData = new FormData(form);
  let summary = {};
  try {
    summary = formData.get("summary") ? JSON.parse(formData.get("summary")) : {};
  } catch {
    summary = { _parse_error: "摘要不是合法 JSON，已按空对象保存" };
  }
  return {
    title: String(formData.get("title") || "").trim(),
    skill_id: String(formData.get("skill_id") || ""),
    stage: String(formData.get("stage") || "描述中"),
    status: String(formData.get("status") || "active"),
    summary,
  };
}

async function saveCase() {
  const payload = readCaseForm();
  if (!payload.title) return;
  const path = state.currentCaseId ? `/api/cases/${state.currentCaseId}` : "/api/cases";
  const method = state.currentCaseId ? "PUT" : "POST";
  try {
    const saved = await api(path, { method, body: JSON.stringify(payload) });
    state.currentCaseId = saved.id;
    state.currentCase = saved;
    await loadCases();
    renderCaseDetail(saved);
  } catch (error) {
    alert(error.message);
  }
}

async function selectCase(caseId) {
  try {
    const item = await api(`/api/cases/${caseId}`);
    state.currentCaseId = caseId;
    state.currentCase = item;
    renderCaseRail();
    renderCaseCards();
    renderCaseDetail(item);
    switchTab("cases");
  } catch (error) {
    alert(error.message);
  }
}

async function archiveCase() {
  if (!state.currentCaseId) return;
  try {
    const saved = await api(`/api/cases/${state.currentCaseId}/archive`, { method: "POST" });
    state.currentCase = saved;
    await loadCases();
    renderCaseDetail(saved);
  } catch (error) {
    alert(error.message);
  }
}

async function deleteCase() {
  if (!state.currentCaseId) return;
  if (!window.confirm("确认删除该案件？删除后不可恢复。")) return;
  try {
    await api(`/api/cases/${state.currentCaseId}`, { method: "DELETE" });
    state.currentCaseId = null;
    state.currentCase = null;
    await loadCases();
    renderCaseDetail(null);
  } catch (error) {
    alert(error.message);
  }
}

function renderWorkbench() {
  const total = state.cases.length;
  const active = state.cases.filter((item) => item.status === "active").length;
  const archived = state.cases.filter((item) => item.status === "archived").length;
  document.getElementById("statTotal").textContent = total;
  document.getElementById("statActive").textContent = active;
  document.getElementById("statArchived").textContent = archived;
  document.getElementById("statTrust").textContent = state.user ? state.user.trust_level : (state.role === "user" ? "实名" : "访客");

  const recent = document.getElementById("recentCases");
  if (state.role !== "user") {
    recent.innerHTML = `<div class="empty-state">登录后查看最近案件</div>`;
    return;
  }
  if (!state.cases.length) {
    recent.innerHTML = `<div class="empty-state">还没有案件，先新建一个</div>`;
    return;
  }
  recent.innerHTML = state.cases
    .slice(0, 5)
    .map(
      (item) => `
        <button class="recent-item" data-case-id="${item.id}">
          <span class="recent-title">${escapeHtml(item.title)}</span>
          <span class="status-pill ${item.status === "archived" ? "done" : ""}">${escapeHtml(item.stage)}</span>
        </button>
      `
    )
    .join("");
  refreshIcons();
}

async function loadKnowledge() {
  const data = await api("/api/knowledge");
  state.knowledge = data.topics || [];
  renderKnowledge("");
}

function riskBadge(level) {
  const cls = level === "高" || level === "中高" ? "risk-high" : "risk-mid";
  return `<span class="risk-badge ${cls}">${escapeHtml(level)}</span>`;
}

function renderKnowledge(filter) {
  const query = String(filter || "").toLowerCase();
  const items = state.knowledge.filter((topic) => {
    const haystack = [
      topic.title,
      topic.summary,
      ...(topic.laws || []),
      ...(topic.keywords || []),
    ]
      .join(" ")
      .toLowerCase();
    return haystack.includes(query);
  });
  document.getElementById("knowledgeList").innerHTML = items
    .map(
      (topic) => `
        <details class="knowledge-card">
          <summary>
            <div class="knowledge-title">
              <span>${escapeHtml(topic.title)}</span>
              ${riskBadge(topic.risk_level)}
            </div>
            <div class="knowledge-laws">${(topic.laws || []).map((law) => escapeHtml(law)).join(" · ")}</div>
          </summary>
          <div class="knowledge-body">
            <p>${escapeHtml(topic.summary)}</p>
            <strong>维权步骤</strong>
            <ul>${(topic.steps || []).map((step) => `<li>${escapeHtml(step)}</li>`).join("")}</ul>
            <strong>材料准备</strong>
            <ul>${(topic.materials || []).map((item) => `<li>${escapeHtml(item)}</li>`).join("")}</ul>
          </div>
        </details>
      `
    )
    .join("");
  refreshIcons();
}

function moduleStatCard(label, value) {
  return `<div class="stat-card"><span class="stat-label">${escapeHtml(label)}</span><strong>${escapeHtml(
    value
  )}</strong></div>`;
}

function renderModuleCenter() {
  const container = document.getElementById("modulesContent");
  if (!container) return;
  const overview = state.moduleOverview || {};
  const clients = state.clients || [];
  const notes = state.researchNotes || [];
  const entries = state.timeEntries || [];
  const billing = state.billingReport || {};
  const feeTypeLabels = { hourly: "按小时", fixed: "按件", risk: "风险收费" };

  const stats = [
    moduleStatCard("全部案件", overview.total_cases || 0),
    moduleStatCard("进行中", overview.active_cases || 0),
    moduleStatCard("已归档", overview.archived_cases || 0),
    moduleStatCard("逾期期限", overview.overdue_deadlines || 0),
    moduleStatCard("紧急期限", overview.urgent_deadlines || 0),
    moduleStatCard("客户", overview.clients_total || 0),
    moduleStatCard("研究备忘", overview.research_notes_total || 0),
    moduleStatCard("工时记录", overview.timesheet_total || 0),
    moduleStatCard("证据项", overview.evidence_total || 0),
    moduleStatCard("文书稿", overview.documents_total || 0),
  ].join("");

  const clientItems = clients
    .map(
      (client) => `
        <div class="module-item">
          <div class="module-item-main">
            <div class="module-item-title">${escapeHtml(client.name)}</div>
            <div class="module-item-meta">${escapeHtml(
              [client.contact, client.company, client.source].filter(Boolean).join(" · ")
            )}</div>
          </div>
          <button class="danger-btn" type="button" data-module-action="delete-client" data-client-id="${escapeAttr(
            client.id
          )}">删除</button>
        </div>
      `
    )
    .join("");

  const noteItems = notes
    .map(
      (note) => `
        <div class="module-item">
          <div class="module-item-main">
            <div class="module-item-title">${escapeHtml(note.title)}</div>
            <div class="module-item-meta">${escapeHtml(note.created_at)}${
              (note.tags || []).length ? ` · ${escapeHtml(note.tags.join("、"))}` : ""
            }</div>
          </div>
          <button class="danger-btn" type="button" data-module-action="delete-note" data-note-id="${escapeAttr(
            note.id
          )}">删除</button>
        </div>
      `
    )
    .join("");

  const timeItems = entries
    .map(
      (entry) => `
        <div class="module-item">
          <div class="module-item-main">
            <div class="module-item-title">${escapeHtml(entry.entry_date)} · ${escapeHtml(
              feeTypeLabels[entry.fee_type] || entry.fee_type
            )}</div>
            <div class="module-item-meta">${escapeHtml(entry.hours)} 小时 · 费率 ${escapeHtml(
              entry.rate
            )}${entry.note ? ` · ${escapeHtml(entry.note)}` : ""}</div>
          </div>
          <button class="danger-btn" type="button" data-module-action="delete-time" data-entry-id="${escapeAttr(
            entry.id
          )}">删除</button>
        </div>
      `
    )
    .join("");

  const caseOptions = state.cases
    .map(
      (item) =>
        `<option value="${escapeAttr(item.id)}">${escapeHtml(item.title)}</option>`
    )
    .join("");
  const feeTypeRows = Object.entries(billing.by_fee_type || {})
    .map(
      ([key, value]) =>
        `<div class="billing-row"><span>${escapeHtml(feeTypeLabels[key] || key)}</span><strong>${escapeHtml(
          value
        )}</strong></div>`
    )
    .join("");

  const researchResults = state.researchResults;
  const researchResultsHtml = researchResults
    ? researchResults
        .slice(0, 8)
        .map(
          (topic) => `
            <div class="module-item">
              <div class="module-item-main">
                <div class="module-item-title">${escapeHtml(topic.title)}</div>
                <div class="module-item-meta">${escapeHtml(topic.summary || "")}</div>
                <div class="module-item-meta">${(topic.laws || [])
                  .map((law) => escapeHtml(law))
                  .join(" · ")}</div>
              </div>
            </div>
          `
        )
        .join("")
    : "";

  container.innerHTML = `
    <div class="hero-row">
      <div class="hero-copy">
        <h1>模块中心</h1>
        <p>客户档案、法律检索、研究备忘、计时计费与全所数据总览</p>
      </div>
    </div>
    <div class="module-stat-grid">${stats}</div>
    <div class="module-grid">
      <section class="panel module-panel">
        <div class="panel-head"><h2>客户档案</h2></div>
        <form id="moduleClientForm" class="module-form">
          <input id="clientName" placeholder="客户名称" required>
          <input id="clientContact" placeholder="联系方式">
          <input id="clientCompany" placeholder="单位/公司">
          <select id="clientSource">
            <option value="">来源</option>
            <option>咨询</option>
            <option>转介绍</option>
            <option>线上</option>
            <option>其他</option>
          </select>
          <button class="primary-btn" type="submit">新增客户</button>
        </form>
        <div class="module-list">${clientItems || `<div class="empty-state">暂无客户</div>`}</div>
      </section>
      <section class="panel module-panel">
        <div class="panel-head"><h2>法律检索与研究备忘</h2></div>
        <form id="moduleResearchForm" class="module-form">
          <input id="researchTitle" placeholder="备忘标题" required>
          <textarea id="researchContent" placeholder="研究内容"></textarea>
          <input id="researchTags" placeholder="标签，逗号分隔">
          <button class="primary-btn" type="submit">保存备忘</button>
        </form>
        <div class="module-search-row">
          <input id="researchQuery" placeholder="检索法规、判例主题">
          <button class="secondary-btn" type="button" data-module-action="search">检索</button>
        </div>
        ${researchResultsHtml ? `<div class="module-list">${researchResultsHtml}</div>` : ""}
        <div class="module-list">${noteItems || `<div class="empty-state">暂无研究备忘</div>`}</div>
      </section>
      <section class="panel module-panel">
        <div class="panel-head"><h2>计时与计费</h2></div>
        <div class="billing-summary">
          <div class="stat-card"><span class="stat-label">总工时</span><strong>${escapeHtml(
            billing.total_hours || 0
          )}</strong></div>
          <div class="stat-card"><span class="stat-label">计费金额</span><strong>${escapeHtml(
            billing.total_amount || 0
          )}</strong></div>
          <div class="stat-card"><span class="stat-label">费用构成</span><div class="fee-type-list">${
            feeTypeRows || `<span class="muted">暂无</span>`
          }</div></div>
        </div>
        <form id="moduleTimeForm" class="module-form">
          <select id="timeCaseId"><option value="">未关联案件</option>${caseOptions}</select>
          <input id="timeDate" type="date" value="${new Date().toISOString().slice(0, 10)}">
          <input id="timeHours" type="number" min="0" step="0.5" placeholder="工时" required>
          <input id="timeRate" type="number" min="0" step="0.01" placeholder="费率">
          <select id="timeFeeType">
            <option value="hourly">按小时</option>
            <option value="fixed">按件</option>
            <option value="risk">风险收费</option>
          </select>
          <input id="timeNote" placeholder="工作说明">
          <button class="primary-btn" type="submit">记录工时</button>
        </form>
        <div class="module-list">${timeItems || `<div class="empty-state">暂无工时记录</div>`}</div>
      </section>
    </div>
  `;
  refreshIcons();
}

async function loadModuleCenter() {
  const container = document.getElementById("modulesContent");
  if (!container) return;
  if (state.role !== "user") {
    container.innerHTML = `<div class="empty-state">登录后查看模块中心</div>`;
    return;
  }
  container.innerHTML = `<div class="empty-state">模块数据加载中...</div>`;
  try {
    const [overview, clients, notes, entries, billing] = await Promise.all([
      api("/api/modules/overview"),
      api("/api/clients"),
      api("/api/research/notes"),
      api("/api/billing/timesheets"),
      api("/api/billing/report"),
    ]);
    state.moduleOverview = overview;
    state.clients = clients.clients || [];
    state.researchNotes = notes.notes || [];
    state.timeEntries = entries.entries || [];
    state.billingReport = billing;
    state.researchResults = null;
  } catch (error) {
    container.innerHTML = `<div class="empty-state">加载失败：${escapeHtml(error.message)}</div>`;
    return;
  }
  renderModuleCenter();
}

async function addModuleClient(event) {
  event.preventDefault();
  const name = document.getElementById("clientName").value.trim();
  if (!name) return;
  try {
    await api("/api/clients", {
      method: "POST",
      body: JSON.stringify({
        name,
        contact: document.getElementById("clientContact").value.trim(),
        company: document.getElementById("clientCompany").value.trim(),
        source: document.getElementById("clientSource").value,
      }),
    });
    await loadModuleCenter();
  } catch (error) {
    alert(error.message);
  }
}

async function deleteModuleClient(clientId) {
  if (!window.confirm("确认删除该客户？")) return;
  try {
    await api(`/api/clients/${clientId}`, { method: "DELETE" });
    await loadModuleCenter();
  } catch (error) {
    alert(error.message);
  }
}

async function addModuleResearchNote(event) {
  event.preventDefault();
  const title = document.getElementById("researchTitle").value.trim();
  if (!title) return;
  const tags = document
    .getElementById("researchTags")
    .value.split(/[,，]/)
    .map((item) => item.trim())
    .filter(Boolean);
  try {
    await api("/api/research/notes", {
      method: "POST",
      body: JSON.stringify({
        title,
        content: document.getElementById("researchContent").value.trim(),
        tags,
      }),
    });
    await loadModuleCenter();
  } catch (error) {
    alert(error.message);
  }
}

async function deleteModuleResearchNote(noteId) {
  if (!window.confirm("确认删除该研究备忘？")) return;
  try {
    await api(`/api/research/notes/${noteId}`, { method: "DELETE" });
    await loadModuleCenter();
  } catch (error) {
    alert(error.message);
  }
}

async function searchResearch() {
  const query = document.getElementById("researchQuery").value.trim();
  try {
    const data = await api(`/api/research/search?q=${encodeURIComponent(query)}`);
    state.researchResults = data.results || [];
    renderModuleCenter();
  } catch (error) {
    alert(error.message);
  }
}

async function addModuleTimeEntry(event) {
  event.preventDefault();
  const hours = Number(document.getElementById("timeHours").value);
  if (!hours) return;
  try {
    await api("/api/billing/timesheets", {
      method: "POST",
      body: JSON.stringify({
        case_id: document.getElementById("timeCaseId").value || null,
        entry_date: document.getElementById("timeDate").value,
        hours,
        rate: Number(document.getElementById("timeRate").value || 0),
        fee_type: document.getElementById("timeFeeType").value,
        note: document.getElementById("timeNote").value.trim(),
      }),
    });
    await loadModuleCenter();
  } catch (error) {
    alert(error.message);
  }
}

async function deleteModuleTimeEntry(entryId) {
  if (!window.confirm("确认删除该工时记录？")) return;
  try {
    await api(`/api/billing/timesheets/${entryId}`, { method: "DELETE" });
    await loadModuleCenter();
  } catch (error) {
    alert(error.message);
  }
}

const TEAM_ROLES = ["主办律师", "协办律师", "助理", "行政", "外部专家"];
const TEAM_AGENT_DEFAULTS = [
  {
    id: "lead",
    role: "主办律师",
    name: "主办律师智能客服",
    description: "理解命令、拆解任务、制定策略并终审复核。",
    icon: "scale",
    tone: "teal",
    capabilities: ["命令拆解", "任务分配", "终审复核"],
    quick_commands: ["拆分这个命令并制定协作计划", "复核团队方案并给出终审意见", "判断当前命令的风险等级"],
  },
  {
    id: "associate",
    role: "协办律师",
    name: "协办律师智能客服",
    description: "负责法律检索、法条核对、文书要点与论证结构。",
    icon: "file-search",
    tone: "blue",
    capabilities: ["法条检索", "引用核对", "文书要点"],
    quick_commands: ["检索劳动仲裁的法律依据", "起草劳动仲裁申请书要点", "核对法条引用是否可核验"],
  },
  {
    id: "assistant",
    role: "助理",
    name: "助理智能客服",
    description: "整理事实、证据清单、待补信息与时间线。",
    icon: "clipboard-list",
    tone: "amber",
    capabilities: ["事实梳理", "证据清单", "缺口识别"],
    quick_commands: ["整理事实与证据清单", "列出还需要的待补信息", "梳理案件时间线"],
  },
  {
    id: "admin",
    role: "行政",
    name: "行政智能客服",
    description: "负责程序排期、期限提醒、材料提交与归档安排。",
    icon: "calendar-clock",
    tone: "violet",
    capabilities: ["程序排期", "期限提醒", "材料提交"],
    quick_commands: ["安排仲裁申请提交计划", "列出近期期限提醒", "整理立案材料清单"],
  },
  {
    id: "expert",
    role: "外部专家",
    name: "外部专家智能客服",
    description: "独立复核、风险评估、证据质证与胜诉预判。",
    icon: "shield-check",
    tone: "rose",
    capabilities: ["独立复核", "风险评估", "质证预判"],
    quick_commands: ["复核当前维权方案的风险", "评估胜诉可能性", "给出证据质证要点"],
  },
];
const KNOWLEDGE_CATEGORIES = ["标准模板", "胜诉案例", "法院口径", "办案指引", "案例沉淀", "其他"];
const KNOWLEDGE_STATUSES = ["draft", "published", "archived"];

function priorityLabel(priority) {
  return { low: "低", normal: "中", high: "高" }[priority] || priority || "中";
}

function taskStatusLabel(status) {
  return { open: "进行中", in_progress: "处理中", completed: "已完成" }[status] || status || "进行中";
}

function approvalLabel(status) {
  return { none: "未审批", pending: "待审批", approved: "已通过", rejected: "已驳回" }[status] || status || "未审批";
}

function renderTaskComments(taskId) {
  const comments = state.taskComments[taskId] || [];
  const items = comments
    .map(
      (comment) => `
        <div class="task-comment">
          <strong>${escapeHtml(comment.name || "成员")}</strong>
          <span>${escapeHtml(comment.content)}</span>
        </div>
      `
    )
    .join("");
  return `
    <div class="task-comments">
      ${items || `<div class="empty-state">暂无评论</div>`}
      <form class="taskCommentForm" data-task-id="${escapeAttr(taskId)}">
        <textarea name="content" placeholder="写评论，@成员提醒"></textarea>
        <button class="primary-btn" type="submit">发表评论</button>
      </form>
    </div>
  `;
}

function renderTaskItem(task) {
  const commentsOpen = state.taskCommentsOpen === task.id;
  return `
    <div class="module-item">
      <div class="module-item-main">
        <div class="module-item-title">${escapeHtml(task.title)}</div>
        <div class="module-item-meta">${escapeHtml(priorityLabel(task.priority))} · ${escapeHtml(
          taskStatusLabel(task.status)
        )} · 审批：${escapeHtml(approvalLabel(task.approval_status))} · 指派：${escapeHtml(
          task.assignee_name || "未指派"
        )}${task.due_at ? ` · 截止 ${escapeHtml(task.due_at)}` : ""}</div>
        ${task.description ? `<div class="module-item-meta">${escapeHtml(task.description)}</div>` : ""}
        <div class="task-actions">
          ${
            task.status !== "completed"
              ? `<button class="secondary-btn" type="button" data-task-action="complete" data-task-id="${escapeAttr(
                  task.id
                )}">完成</button>`
              : `<button class="secondary-btn" type="button" data-task-action="reopen" data-task-id="${escapeAttr(
                  task.id
                )}">重开</button>`
          }
          <button class="secondary-btn" type="button" data-task-action="approve" data-task-id="${escapeAttr(
            task.id
          )}">通过</button>
          <button class="secondary-btn" type="button" data-task-action="reject" data-task-id="${escapeAttr(
            task.id
          )}">驳回</button>
          <button class="secondary-btn" type="button" data-task-action="comments" data-task-id="${escapeAttr(
            task.id
          )}">评论</button>
          <button class="secondary-btn" type="button" data-task-action="export" data-task-id="${escapeAttr(
            task.id
          )}">导出</button>
          <button class="danger-btn" type="button" data-task-action="delete" data-task-id="${escapeAttr(
            task.id
          )}">删除</button>
        </div>
      </div>
    </div>
    ${commentsOpen ? renderTaskComments(task.id) : ""}
  `;
}

function renderKnowledgeVersions() {
  const versions = state.knowledgeVersions || [];
  return `
    <div class="knowledge-versions">
      <div class="report-tabs"><span class="report-tab active">版本记录</span></div>
      ${versions
        .map(
          (version) => `
            <div class="module-item">
              <div class="module-item-main">
                <div class="module-item-title">v${escapeHtml(version.version)}</div>
                <div class="module-item-meta">${escapeHtml(version.created_at)} · ${escapeHtml(
                  version.title
                )}</div>
              </div>
            </div>
          `
        )
        .join("") || `<div class="empty-state">暂无历史版本</div>`}
      <button class="secondary-btn" type="button" data-team-action="close-versions">收起版本</button>
    </div>
  `;
}

function renderAgentRun(data) {
  const run = data.run || {};
  const persisted = data.persisted || {};
  const trace = run.trace || [];
  const reveal =
    state.teamAgentReveal === 0 ? 0 : state.teamAgentReveal || trace.length + 1;
  const showFinal = reveal > trace.length;
  const pipelineItems = (run.plan || [])
    .map(
      (step, index) =>
        `<span class="agent-pipeline-step ${index < reveal ? "done" : ""}">${escapeHtml(
          step.role
        )}</span>`
    )
    .join("");
  const traceItems = trace
    .map((item, index) => {
      if (index >= reveal) {
        return `
          <div class="agent-trace-item pending">
            <span class="agent-dot"></span>
            <div class="agent-trace-body">
              <div class="agent-trace-head">
                <strong>${escapeHtml(item.agent)}</strong>
                <span class="agent-role">${escapeHtml(item.role || "")}</span>
              </div>
              <span class="agent-typing"><i></i><i></i><i></i> 正在协作</span>
            </div>
          </div>
        `;
      }
      return `
        <div class="agent-trace-item done risk-${escapeAttr(item.risk_level || "低")}">
          <span class="agent-dot"></span>
          <div class="agent-trace-body">
            <div class="agent-trace-head">
              <strong>${escapeHtml(item.agent)}</strong>
              <span class="agent-role">${escapeHtml(item.role || "")}</span>
              <span class="agent-risk">风险：${escapeHtml(item.risk_level || "低")}</span>
            </div>
            <p>${escapeHtml(item.summary || "")}</p>
            ${
              (item.citations || []).length
                ? `<div class="agent-citations">引用：${item.citations
                    .map((citation) => `<code>${escapeHtml(citation)}</code>`)
                    .join("")}</div>`
                : ""
            }
          </div>
        </div>
      `;
    })
    .join("");
  const taskItems = (persisted.tasks || [])
    .map((task) => `<li>${escapeHtml(task.title)} · ${escapeHtml(task.status)}</li>`)
    .join("");
  const articleItems = (persisted.knowledge_articles || [])
    .map(
      (article) =>
        `<li>${escapeHtml(article.title)} · ${escapeHtml(article.category)}</li>`
    )
    .join("");
  return `
    <div class="agent-result">
      <div class="agent-result-head">
        <strong>${showFinal ? "协作完成" : "协作进行中"}</strong>
        <span class="agent-risk-pill">综合风险：${escapeHtml(run.risk_level || "低")}</span>
      </div>
      ${pipelineItems ? `<div class="agent-pipeline">${pipelineItems}</div>` : ""}
      <div class="agent-trace">${traceItems || `<div class="empty-state">暂无协作记录</div>`}</div>
      ${
        taskItems || articleItems
          ? `
            <div class="agent-artifacts">
              ${
                taskItems
                  ? `<div><strong>已写入任务</strong><ul>${taskItems}</ul></div>`
                  : ""
              }
              ${
                articleItems
                  ? `<div><strong>已写入知识库</strong><ul>${articleItems}</ul></div>`
                  : ""
              }
            </div>`
          : ""
      }
      ${
        showFinal
          ? `<div class="agent-final"><div class="markdown">${renderMarkdown(
              run.final_answer
            )}</div></div>`
          : `<div class="agent-final agent-final-loading"><span class="agent-typing"><i></i><i></i><i></i> 汇总最终结论</span></div>`
      }
    </div>
  `;
}

function agentDef(role) {
  const catalog = state.teamAgentCatalog || [];
  return (
    catalog.find((item) => item.role === role) ||
    TEAM_AGENT_DEFAULTS.find((item) => item.role === role) || {
      id: role,
      role,
      name: `${role}智能客服`,
      icon: "bot",
      tone: "teal",
      capabilities: [],
      quick_commands: [],
    }
  );
}

function renderAgentDeck(members) {
  const defs = TEAM_AGENT_DEFAULTS.map((def) => {
    const catalog = (state.teamAgentCatalog || []).find((item) => item.id === def.id) || def;
    const member = (members || []).find((item) => item.role === catalog.role);
    const displayName = member
      ? `${member.name || member.phone} · ${catalog.role}`
      : catalog.name;
    const statusText = member ? "成员已接入" : "AI 在线";
    const caps = (catalog.capabilities || [])
      .map((cap) => `<span class="agent-cap">${escapeHtml(cap)}</span>`)
      .join("");
    const quickButtons = (catalog.quick_commands || [])
      .slice(0, 2)
      .map(
        (command) => `
          <button class="agent-quick-btn" type="button" data-agent-action="quick"
            data-agent-id="${escapeAttr(catalog.id)}"
            data-agent-prompt="${escapeAttr(command)}">${escapeHtml(command)}</button>
        `
      )
      .join("");
    return `
      <div class="agent-card tone-${escapeAttr(catalog.tone || "teal")}">
        <div class="agent-card-head">
          <span class="agent-avatar"><i data-lucide="${escapeAttr(
            catalog.icon || "bot"
          )}"></i></span>
          <div>
            <strong>${escapeHtml(displayName)}</strong>
            <span class="agent-status"><span class="status-dot"></span>${escapeHtml(
              statusText
            )}</span>
          </div>
        </div>
        <p>${escapeHtml(catalog.description || "")}</p>
        <div class="agent-caps">${caps}</div>
        <div class="agent-quick-row">
          ${quickButtons}
          <button class="secondary-btn" type="button" data-agent-action="single"
            data-agent-id="${escapeAttr(catalog.id)}">单独对话</button>
        </div>
      </div>
    `;
  }).join("");
  return `<div class="agent-deck">${defs}</div>`;
}

function renderAgentQuickPrompts() {
  const chips = TEAM_AGENT_DEFAULTS.flatMap((def) => {
    const catalog = (state.teamAgentCatalog || []).find((item) => item.id === def.id) || def;
    return (catalog.quick_commands || []).slice(0, 2).map(
      (command) => `
        <button class="agent-prompt-chip" type="button" data-agent-action="quick"
          data-agent-id="${escapeAttr(catalog.id)}"
          data-agent-prompt="${escapeAttr(command)}">${escapeHtml(command)}</button>
      `
    );
  }).join("");
  return chips;
}

function startAgentReveal(data) {
  if (state.teamAgentRevealTimer) clearInterval(state.teamAgentRevealTimer);
  state.teamAgentRun = data;
  state.teamAgentReveal = 0;
  renderTeamCenter();
  const total = ((data.run || {}).trace || []).length;
  if (!total) {
    state.teamAgentReveal = 1;
    state.teamAgentLoading = false;
    renderTeamCenter();
    return;
  }
  state.teamAgentRevealTimer = setInterval(() => {
    state.teamAgentReveal += 1;
    if (state.teamAgentReveal > total) {
      clearInterval(state.teamAgentRevealTimer);
      state.teamAgentRevealTimer = null;
      state.teamAgentLoading = false;
      loadTeamCenter();
    } else {
      renderTeamCenter();
    }
  }, 420);
}

async function runSingleAgent(agentId, prompt) {
  if (state.teamAgentLoading) return;
  const command =
    (prompt || "").trim() ||
    ((document.getElementById("teamAgentCommand") || {}).value || "").trim();
  if (!command) {
    alert("请先输入命令或使用快捷指令");
    return;
  }
  state.teamAgentLoading = true;
  try {
    const data = await api(`/api/team/agents/${agentId}/run`, {
      method: "POST",
      body: JSON.stringify({ command, persist: false }),
    });
    startAgentReveal(data);
  } catch (error) {
    alert(error.message);
    state.teamAgentLoading = false;
  }
}

function renderTeamCenter() {
  const container = document.getElementById("teamContent");
  if (!container) return;
  const members = state.teamMembers || [];
  const tasks = state.teamTasks || [];
  const articles = state.knowledgeArticles || [];
  const roleOptions = TEAM_ROLES.map((role) => `<option>${role}</option>`).join("");
  const memberItems = members
    .map(
      (member) => `
        <div class="module-item">
          <div class="module-item-main">
            <div class="module-item-title">${escapeHtml(member.name || member.phone)}</div>
            <div class="module-item-meta">${escapeHtml(member.phone)}${
              member.user_id === (state.user || {}).id ? " · 当前账号" : ""
            }</div>
          </div>
          <select class="memberRoleSelect" data-member-id="${escapeAttr(member.user_id)}">
            ${TEAM_ROLES.map((role) => `<option ${member.role === role ? "selected" : ""}>${role}</option>`).join("")}
          </select>
        </div>
      `
    )
    .join("");
  const assigneeOptions = members
    .map(
      (member) =>
        `<option value="${escapeAttr(member.user_id)}">${escapeHtml(member.name || member.phone)}</option>`
    )
    .join("");
  const caseOptions = state.cases
    .map((item) => `<option value="${escapeAttr(item.id)}">${escapeHtml(item.title)}</option>`)
    .join("");
  const agentDeck = renderAgentDeck(members);
  const quickPrompts = renderAgentQuickPrompts();
  const taskItems = tasks.map((task) => renderTaskItem(task)).join("");
  const knowledgeItems = articles
    .map(
      (article) => {
        const fileInfo = article.file_name
          ? `<div class="module-item-meta">附件：${escapeHtml(article.file_name)}</div>`
          : "";
        return `
        <div class="module-item">
          <div class="module-item-main">
            <div class="module-item-title">${escapeHtml(article.title)}</div>
            <div class="module-item-meta">${escapeHtml(article.category)} · v${escapeHtml(
              article.version
            )} · ${escapeHtml(article.status)}${
              (article.tags || []).length ? ` · ${escapeHtml(article.tags.join("、"))}` : ""
            }</div>
            ${fileInfo}
            <div class="task-actions">
              <button class="secondary-btn" type="button" data-team-action="edit-knowledge" data-article-id="${escapeAttr(
                article.id
              )}">编辑</button>
              <button class="secondary-btn" type="button" data-team-action="versions" data-article-id="${escapeAttr(
                article.id
              )}">版本</button>
              ${
                article.file_name
                  ? `<button class="secondary-btn" type="button" data-team-action="download-file" data-article-id="${escapeAttr(
                      article.id
                    )}">下载文件</button>`
                  : ""
              }
              <button class="danger-btn" type="button" data-team-action="delete-knowledge" data-article-id="${escapeAttr(
                article.id
              )}">删除</button>
            </div>
          </div>
        </div>
        ${state.knowledgeVersionArticle === article.id ? renderKnowledgeVersions() : ""}
      `;
      }
    )
    .join("");
  const editArticle = articles.find((article) => article.id === state.knowledgeEditId);
  const editForm = editArticle
    ? `
        <form id="knowledgeEditForm" class="module-form">
          <input id="knowledgeEditTitle" value="${escapeAttr(editArticle.title)}" placeholder="标题" required>
          <select id="knowledgeEditCategory">${KNOWLEDGE_CATEGORIES.map((category) => `<option ${
            editArticle.category === category ? "selected" : ""
          }>${category}</option>`).join("")}</select>
          <input id="knowledgeEditTags" value="${escapeAttr((editArticle.tags || []).join(", "))}" placeholder="标签，逗号分隔">
          <select id="knowledgeEditStatus">${KNOWLEDGE_STATUSES.map((status) => `<option ${
            editArticle.status === status ? "selected" : ""
          }>${status}</option>`).join("")}</select>
          <textarea id="knowledgeEditContent" rows="6" placeholder="知识内容">${escapeHtml(
            editArticle.content
          )}</textarea>
          <label class="file-picker">
            <span>知识文件</span>
            <input id="knowledgeEditFile" type="file" accept=".txt,.md,.pdf,.docx">
            <span class="file-name">${editArticle.file_name ? escapeHtml(editArticle.file_name) : "上传文件替换附件"}</span>
          </label>
          <button class="primary-btn" type="submit">保存版本</button>
          <button class="secondary-btn" type="button" data-team-action="cancel-knowledge-edit">取消</button>
        </form>
      `
    : "";
  container.innerHTML = `
    <div class="hero-row">
      <div class="hero-copy">
        <h1>团队协作</h1>
        <p>成员管理、任务协同、审批流、智能客服协作与内部知识库</p>
      </div>
    </div>
    <div class="module-stat-grid">
      ${moduleStatCard("成员", members.length)}
      ${moduleStatCard("全部任务", tasks.length)}
      ${moduleStatCard("进行中", tasks.filter((item) => item.status !== "completed").length)}
      ${moduleStatCard("已通过", tasks.filter((item) => item.approval_status === "approved").length)}
      ${moduleStatCard("知识条目", articles.length)}
      ${moduleStatCard("已沉淀案例", articles.filter((item) => item.source_case_id).length)}
    </div>
    <section class="panel module-panel agent-command-panel">
      <div class="panel-head">
        <h2>智能协作指挥台</h2>
        <span class="live-badge"><span class="status-dot"></span>AI 在线</span>
      </div>
      <div class="agent-command-grid">
        <div class="agent-composer">
          <form id="teamAgentForm" class="module-form agent-form">
            <textarea id="teamAgentCommand" rows="4" placeholder="下达协作命令，例如：客户被拖欠工资3个月，整理证据并起草劳动仲裁申请书，安排下周提交"></textarea>
            <select id="teamAgentCase"><option value="">未关联案件</option>${caseOptions}</select>
            <label class="agent-persist-label"><input id="teamAgentPersist" type="checkbox" checked> 写回任务/知识库</label>
            <button class="primary-btn" id="teamAgentRunBtn" type="submit">全员智能协作</button>
          </form>
          <div class="agent-prompt-row">${quickPrompts}</div>
        </div>
        <div class="agent-live">
          <div class="agent-live-head">
            <strong>协作现场</strong>
            <span>${state.teamAgentRun ? "协作记录已生成" : "等待命令"}</span>
          </div>
          <div id="teamAgentResult">${
            state.teamAgentRun
              ? renderAgentRun(state.teamAgentRun)
              : `<div class="agent-idle"><i data-lucide="radio"></i><p>输入命令后，5 位智能客服将自动分工、接力协作</p></div>`
          }</div>
        </div>
      </div>
      <div class="agent-deck-wrap">
        <h3>团队成员 · 智能客服</h3>
        ${agentDeck}
      </div>
    </section>
    <div class="module-grid">
      <section class="panel module-panel">
        <div class="panel-head"><h2>成员管理</h2></div>
        <form id="teamMemberForm" class="module-form">
          <input id="teamMemberPhone" placeholder="手机号" required>
          <input id="teamMemberName" placeholder="姓名">
          <select id="teamMemberRole">${roleOptions}</select>
          <button class="primary-btn" type="submit">添加成员</button>
        </form>
        <div class="module-list">${memberItems || `<div class="empty-state">暂无成员</div>`}</div>
      </section>
      <section class="panel module-panel">
        <div class="panel-head"><h2>任务协同</h2></div>
        <form id="teamTaskForm" class="module-form">
          <input id="teamTaskTitle" placeholder="任务标题" required>
          <input id="teamTaskDescription" placeholder="任务说明">
          <select id="teamTaskAssignee"><option value="">未指派</option>${assigneeOptions}</select>
          <select id="teamTaskCase"><option value="">未关联案件</option>${caseOptions}</select>
          <select id="teamTaskPriority"><option value="normal">中优先级</option><option value="high">高优先级</option><option value="low">低优先级</option></select>
          <input id="teamTaskDue" placeholder="截止时间">
          <button class="primary-btn" type="submit">创建任务</button>
        </form>
        <div class="module-list">${taskItems || `<div class="empty-state">暂无任务</div>`}</div>
      </section>
      <section class="panel module-panel">
        <div class="panel-head"><h2>内部知识库</h2></div>
        <div class="module-search-row">
          <input id="knowledgeQuery" placeholder="检索模板、案例、口径、指引">
          <button class="secondary-btn" type="button" data-team-action="search-knowledge">检索</button>
        </div>
        <form id="knowledgeForm" class="module-form">
          <input id="knowledgeTitle" placeholder="知识标题" required>
          <select id="knowledgeCategory">${KNOWLEDGE_CATEGORIES.map((category) => `<option>${category}</option>`).join("")}</select>
          <input id="knowledgeTags" placeholder="标签，逗号分隔">
          <select id="knowledgeStatus"><option value="published">已发布</option><option value="draft">草稿</option><option value="archived">已归档</option></select>
          <textarea id="knowledgeContent" rows="5" placeholder="知识内容"></textarea>
          <label class="file-picker">
            <span>知识文件</span>
            <input id="knowledgeFile" type="file" accept=".txt,.md,.pdf,.docx">
            <span class="file-name">支持 txt/md/pdf/docx</span>
          </label>
          <button class="primary-btn" type="submit">保存知识</button>
        </form>
        ${editForm}
        <div class="module-list">${knowledgeItems || `<div class="empty-state">暂无知识条目</div>`}</div>
      </section>
    </div>
  `;
  refreshIcons();
}

async function loadTeamMembers() {
  try {
    const data = await api("/api/team/members");
    state.teamMembers = data.members || [];
  } catch (error) {
    state.teamMembers = [];
  }
}

async function loadTeamCenter() {
  const container = document.getElementById("teamContent");
  if (!container) return;
  if (state.role !== "user") {
    container.innerHTML = `<div class="empty-state">登录后查看团队协作</div>`;
    return;
  }
  container.innerHTML = `<div class="empty-state">团队数据加载中...</div>`;
  try {
    const [members, tasks, knowledge, agents] = await Promise.all([
      api("/api/team/members"),
      api("/api/team/tasks"),
      api("/api/team/knowledge"),
      api("/api/team/agents"),
    ]);
    state.teamMembers = members.members || [];
    state.teamTasks = tasks.tasks || [];
    state.knowledgeArticles = knowledge.articles || [];
    state.teamAgentCatalog = agents.agents || [];
  } catch (error) {
    container.innerHTML = `<div class="empty-state">加载失败：${escapeHtml(error.message)}</div>`;
    return;
  }
  renderTeamCenter();
}

async function runTeamAgents(event) {
  event.preventDefault();
  const command = document.getElementById("teamAgentCommand").value.trim();
  if (!command || state.teamAgentLoading) return;
  const button = document.getElementById("teamAgentRunBtn");
  button.disabled = true;
  button.innerHTML = `<i data-lucide="loader-circle"></i><span>全员协作中...</span>`;
  refreshIcons();
  state.teamAgentLoading = true;
  try {
    const data = await api("/api/team/agents/run", {
      method: "POST",
      body: JSON.stringify({
        command,
        case_id: document.getElementById("teamAgentCase").value || null,
        persist: document.getElementById("teamAgentPersist").checked,
      }),
    });
    startAgentReveal(data);
  } catch (error) {
    alert(error.message);
    button.disabled = false;
    button.innerHTML = `<i data-lucide="bot"></i><span>全员智能协作</span>`;
    refreshIcons();
    state.teamAgentLoading = false;
  }
}

async function refreshTeamTasks() {
  if (state.tab === "team") {
    await loadTeamCenter();
  } else if (state.currentCaseId) {
    await loadCaseTasks(state.currentCaseId);
  }
}

async function addTeamMember(event) {
  event.preventDefault();
  const phone = document.getElementById("teamMemberPhone").value.trim();
  if (!phone) return;
  try {
    await api("/api/team/members", {
      method: "POST",
      body: JSON.stringify({
        phone,
        name: document.getElementById("teamMemberName").value.trim(),
        role: document.getElementById("teamMemberRole").value,
      }),
    });
    await loadTeamCenter();
  } catch (error) {
    alert(error.message);
  }
}

async function changeTeamMemberRole(memberId, role) {
  if (!memberId) return;
  try {
    await api(`/api/team/members/${memberId}`, {
      method: "PUT",
      body: JSON.stringify({ role }),
    });
    await loadTeamCenter();
  } catch (error) {
    alert(error.message);
  }
}

async function addTeamTask(event) {
  event.preventDefault();
  const title = document.getElementById("teamTaskTitle").value.trim();
  if (!title) return;
  try {
    await api("/api/team/tasks", {
      method: "POST",
      body: JSON.stringify({
        title,
        description: document.getElementById("teamTaskDescription").value.trim(),
        assignee_id: document.getElementById("teamTaskAssignee").value || null,
        case_id: document.getElementById("teamTaskCase").value || null,
        priority: document.getElementById("teamTaskPriority").value,
        due_at: document.getElementById("teamTaskDue").value.trim() || null,
      }),
    });
    await loadTeamCenter();
  } catch (error) {
    alert(error.message);
  }
}

async function completeTeamTask(taskId) {
  try {
    await api(`/api/team/tasks/${taskId}/complete`, { method: "POST" });
    await refreshTeamTasks();
  } catch (error) {
    alert(error.message);
  }
}

async function reopenTeamTask(taskId) {
  try {
    await api(`/api/team/tasks/${taskId}/reopen`, { method: "POST" });
    await refreshTeamTasks();
  } catch (error) {
    alert(error.message);
  }
}

async function approveTeamTask(taskId) {
  try {
    await api(`/api/team/tasks/${taskId}/approve`, { method: "POST" });
    await refreshTeamTasks();
  } catch (error) {
    alert(error.message);
  }
}

async function rejectTeamTask(taskId) {
  try {
    await api(`/api/team/tasks/${taskId}/reject`, { method: "POST" });
    await refreshTeamTasks();
  } catch (error) {
    alert(error.message);
  }
}

async function deleteTeamTask(taskId) {
  if (!window.confirm("确认删除该任务？")) return;
  try {
    await api(`/api/team/tasks/${taskId}`, { method: "DELETE" });
    await refreshTeamTasks();
  } catch (error) {
    alert(error.message);
  }
}

async function toggleTaskComments(taskId) {
  if (state.taskCommentsOpen === taskId) {
    state.taskCommentsOpen = null;
  } else {
    state.taskCommentsOpen = taskId;
    try {
      const data = await api(`/api/team/tasks/${taskId}/comments`);
      state.taskComments[taskId] = data.comments || [];
    } catch (error) {
      state.taskComments[taskId] = [];
    }
  }
  if (state.tab === "team") {
    renderTeamCenter();
  } else {
    renderTaskPanel();
  }
}

async function addTaskComment(event) {
  event.preventDefault();
  const form = event.target;
  const taskId = form.dataset.taskId;
  const content = form.querySelector("textarea").value.trim();
  if (!content || !taskId) return;
  const mentions = [];
  (state.teamMembers || []).forEach((member) => {
    if (
      content.includes(`@${member.name}`) ||
      (member.phone && content.includes(`@${member.phone}`))
    ) {
      mentions.push(member.user_id);
    }
  });
  try {
    await api(`/api/team/tasks/${taskId}/comments`, {
      method: "POST",
      body: JSON.stringify({ content, mentions }),
    });
    const data = await api(`/api/team/tasks/${taskId}/comments`);
    state.taskComments[taskId] = data.comments || [];
  } catch (error) {
    alert(error.message);
  }
  if (state.tab === "team") {
    renderTeamCenter();
  } else {
    renderTaskPanel();
  }
}

async function createKnowledgeArticle(event) {
  event.preventDefault();
  const title = document.getElementById("knowledgeTitle").value.trim();
  if (!title) return;
  const tags = document
    .getElementById("knowledgeTags")
    .value.split(/[,，]/)
    .map((item) => item.trim())
    .filter(Boolean);
  const content = document.getElementById("knowledgeContent").value.trim();
  const fileInput = document.getElementById("knowledgeFile");
  const file = fileInput && fileInput.files[0];
  try {
    if (file) {
      const formData = new FormData();
      formData.append("title", title);
      formData.append("category", document.getElementById("knowledgeCategory").value);
      formData.append("tags", tags.join(","));
      formData.append("status", document.getElementById("knowledgeStatus").value);
      formData.append("content", content);
      formData.append("file", file);
      await api("/api/team/knowledge/upload", {
        method: "POST",
        body: formData,
      });
    } else {
      await api("/api/team/knowledge", {
        method: "POST",
        body: JSON.stringify({
          title,
          category: document.getElementById("knowledgeCategory").value,
          content,
          tags,
          status: document.getElementById("knowledgeStatus").value,
        }),
      });
    }
    await loadTeamCenter();
  } catch (error) {
    alert(error.message);
  }
}

function startKnowledgeEdit(articleId) {
  state.knowledgeEditId = articleId;
  state.knowledgeVersionArticle = null;
  renderTeamCenter();
}

function cancelKnowledgeEdit() {
  state.knowledgeEditId = null;
  renderTeamCenter();
}

async function saveKnowledgeEdit(event) {
  event.preventDefault();
  const articleId = state.knowledgeEditId;
  if (!articleId) return;
  const tags = document
    .getElementById("knowledgeEditTags")
    .value.split(/[,，]/)
    .map((item) => item.trim())
    .filter(Boolean);
  const fileInput = document.getElementById("knowledgeEditFile");
  const file = fileInput && fileInput.files[0];
  try {
    await api(`/api/team/knowledge/${articleId}`, {
      method: "PUT",
      body: JSON.stringify({
        title: document.getElementById("knowledgeEditTitle").value.trim(),
        category: document.getElementById("knowledgeEditCategory").value,
        content: document.getElementById("knowledgeEditContent").value.trim(),
        tags,
        status: document.getElementById("knowledgeEditStatus").value,
      }),
    });
    if (file) {
      const formData = new FormData();
      formData.append("file", file);
      await api(`/api/team/knowledge/${articleId}/file`, {
        method: "POST",
        body: formData,
      });
    }
    state.knowledgeEditId = null;
    await loadTeamCenter();
  } catch (error) {
    alert(error.message);
  }
}

async function downloadKnowledgeFile(articleId) {
  try {
    const response = await apiRaw(`/api/team/knowledge/${articleId}/file`);
    const disposition = response.headers.get("Content-Disposition") || "";
    const match =
      disposition.match(/filename\*=UTF-8''([^;]+)/) ||
      disposition.match(/filename="?([^";]+)"?/);
    const fileName = match
      ? decodeURIComponent(match[1])
      : `knowledge-${articleId}.md`;
    const blob = await response.blob();
    const url = URL.createObjectURL(blob);
    const anchor = document.createElement("a");
    anchor.href = url;
    anchor.download = fileName;
    document.body.appendChild(anchor);
    anchor.click();
    anchor.remove();
    URL.revokeObjectURL(url);
  } catch (error) {
    alert(error.message);
  }
}

async function exportTeamTask(taskId) {
  try {
    const data = await api(`/api/team/tasks/${taskId}/export`, {
      method: "POST",
    });
    const content = data.content || "";
    if (!content) return;
    const blob = new Blob([content], { type: "text/markdown;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const anchor = document.createElement("a");
    anchor.href = url;
    anchor.download = `task-${taskId}.md`;
    document.body.appendChild(anchor);
    anchor.click();
    anchor.remove();
    URL.revokeObjectURL(url);
  } catch (error) {
    alert(error.message);
  }
}

async function deleteKnowledgeArticle(articleId) {
  if (!window.confirm("确认删除该知识条目？")) return;
  try {
    await api(`/api/team/knowledge/${articleId}`, { method: "DELETE" });
    state.knowledgeEditId = null;
    state.knowledgeVersionArticle = null;
    await loadTeamCenter();
  } catch (error) {
    alert(error.message);
  }
}

async function searchKnowledge() {
  const query = document.getElementById("knowledgeQuery").value.trim();
  try {
    const data = await api(`/api/team/knowledge?q=${encodeURIComponent(query)}`);
    state.knowledgeArticles = data.articles || [];
    renderTeamCenter();
  } catch (error) {
    alert(error.message);
  }
}

async function showKnowledgeVersions(articleId) {
  try {
    const data = await api(`/api/team/knowledge/${articleId}/versions`);
    state.knowledgeVersions = data.versions || [];
    state.knowledgeVersionArticle = articleId;
    renderTeamCenter();
  } catch (error) {
    alert(error.message);
  }
}

function closeKnowledgeVersions() {
  state.knowledgeVersionArticle = null;
  state.knowledgeVersions = [];
  renderTeamCenter();
}

async function loadCaseTasks(caseId) {
  if (!caseId) return;
  if (!state.teamMembers.length) await loadTeamMembers();
  try {
    const data = await api(`/api/team/tasks?case_id=${encodeURIComponent(caseId)}`);
    if (state.currentCaseId !== caseId) return;
    state.teamTasks = data.tasks || [];
  } catch (error) {
    if (state.currentCaseId === caseId) state.teamTasks = [];
  }
  renderTaskPanel();
}

function renderTaskPanel() {
  const container = document.getElementById("taskPanel");
  if (!container) return;
  const tasks = state.teamTasks || [];
  const assigneeOptions = (state.teamMembers || [])
    .map(
      (member) =>
        `<option value="${escapeAttr(member.user_id)}">${escapeHtml(member.name || member.phone)}</option>`
    )
    .join("");
  const items = tasks.map((task) => renderTaskItem(task)).join("");
  container.innerHTML = `
    <div class="report-panel">
      <div class="report-tabs"><span class="report-tab active">团队任务</span></div>
      <form id="caseTaskForm" class="lifecycle-form compact">
        <label><span>任务</span><input id="caseTaskTitle" required></label>
        <label><span>指派给</span><select id="caseTaskAssignee"><option value="">未指派</option>${assigneeOptions}</select></label>
        <label><span>截止时间</span><input id="caseTaskDue" type="text" placeholder="YYYY-MM-DD"></label>
        <button class="primary-btn" type="submit">添加任务</button>
      </form>
      <div class="module-list">${items || `<div class="empty-state">暂无任务</div>`}</div>
    </div>
  `;
  refreshIcons();
}

async function addCaseTask(event) {
  event.preventDefault();
  const title = document.getElementById("caseTaskTitle").value.trim();
  if (!title || !state.currentCaseId) return;
  try {
    await api("/api/team/tasks", {
      method: "POST",
      body: JSON.stringify({
        case_id: state.currentCaseId,
        title,
        description: "",
        priority: "normal",
        due_at: document.getElementById("caseTaskDue").value.trim() || null,
        assignee_id: document.getElementById("caseTaskAssignee").value || null,
      }),
    });
    await loadCaseTasks(state.currentCaseId);
  } catch (error) {
    alert(error.message);
  }
}

async function loadAllData() {
  await loadSkills();
  await loadChats();
  if (state.role === "user") {
    await Promise.all([loadCases(), loadKnowledge()]);
  } else {
    state.cases = [];
    renderCaseRail();
    renderCaseCards();
    await loadKnowledge();
  }
  if (!state.chats.length) {
    await createChat();
  } else {
    await openChat(state.chats[0].id);
  }
  renderWorkbench();
}

function openComplianceModal() {
  const modal = document.getElementById("complianceModal");
  if (!modal) return;
  modal.hidden = false;
  const closeButton = document.getElementById("complianceModalClose");
  if (closeButton) closeButton.focus();
}

function closeComplianceModal() {
  const modal = document.getElementById("complianceModal");
  if (modal) modal.hidden = true;
}

function bindEvents() {
  const complianceInfoBtn = document.getElementById("complianceInfoBtn");
  const complianceModal = document.getElementById("complianceModal");
  const complianceModalClose = document.getElementById("complianceModalClose");
  if (complianceInfoBtn) complianceInfoBtn.addEventListener("click", openComplianceModal);
  if (complianceModalClose) complianceModalClose.addEventListener("click", closeComplianceModal);
  if (complianceModal) {
    complianceModal.addEventListener("click", (event) => {
      if (event.target.id === "complianceModal") closeComplianceModal();
    });
  }
  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape") closeComplianceModal();
  });

  document.querySelectorAll(".tab").forEach((button) => {
    button.addEventListener("click", () => switchTab(button.dataset.tab));
  });

  document.getElementById("newChatBtn").addEventListener("click", async () => {
    await createChat();
    switchTab("chat");
  });
  document.getElementById("quickAsk").addEventListener("click", () => switchTab("chat"));
  document.getElementById("quickNewCase").addEventListener("click", () => {
    if (state.role !== "user") {
      showAuth();
      return;
    }
    createNewCase();
  });
  document.querySelectorAll(".quick-item").forEach((button) => {
    button.addEventListener("click", () => {
      const go = button.dataset.go;
      if (go === "cases" && state.role !== "user") {
        showAuth();
        return;
      }
      switchTab(go);
    });
  });

  const modulesContent = document.getElementById("modulesContent");
  if (modulesContent) {
    modulesContent.addEventListener("submit", (event) => {
      if (event.target.id === "moduleClientForm") addModuleClient(event);
      if (event.target.id === "moduleResearchForm") addModuleResearchNote(event);
      if (event.target.id === "moduleTimeForm") addModuleTimeEntry(event);
    });
    modulesContent.addEventListener("click", (event) => {
      const action = event.target.closest("[data-module-action]");
      if (!action) return;
      const name = action.dataset.moduleAction;
      if (name === "delete-client") deleteModuleClient(action.dataset.clientId);
      if (name === "delete-note") deleteModuleResearchNote(action.dataset.noteId);
      if (name === "delete-time") deleteModuleTimeEntry(action.dataset.entryId);
      if (name === "search") searchResearch();
    });
  }

  const teamContent = document.getElementById("teamContent");
  if (teamContent) {
    teamContent.addEventListener("submit", (event) => {
      if (event.target.id === "teamMemberForm") addTeamMember(event);
      if (event.target.id === "teamTaskForm") addTeamTask(event);
      if (event.target.id === "teamAgentForm") runTeamAgents(event);
      if (event.target.id === "knowledgeForm") createKnowledgeArticle(event);
      if (event.target.id === "knowledgeEditForm") saveKnowledgeEdit(event);
      if (event.target.classList.contains("taskCommentForm")) addTaskComment(event);
    });
    teamContent.addEventListener("click", (event) => {
      const agentAction = event.target.closest("[data-agent-action]");
      if (agentAction) {
        const actionName = agentAction.dataset.agentAction;
        const agentId = agentAction.dataset.agentId;
        if (actionName === "single") runSingleAgent(agentId);
        if (actionName === "quick") {
          const prompt = agentAction.dataset.agentPrompt || "";
          const input = document.getElementById("teamAgentCommand");
          if (input) input.value = prompt;
          runSingleAgent(agentId, prompt);
        }
        return;
      }
      const action = event.target.closest("[data-team-action], [data-task-action]");
      if (!action) return;
      const name = action.dataset.teamAction;
      if (name === "edit-knowledge") startKnowledgeEdit(action.dataset.articleId);
      if (name === "cancel-knowledge-edit") cancelKnowledgeEdit();
      if (name === "versions") showKnowledgeVersions(action.dataset.articleId);
      if (name === "close-versions") closeKnowledgeVersions();
      if (name === "delete-knowledge") deleteKnowledgeArticle(action.dataset.articleId);
      if (name === "search-knowledge") searchKnowledge();
      if (name === "download-file") downloadKnowledgeFile(action.dataset.articleId);
      if (action.dataset.taskAction) {
        const taskName = action.dataset.taskAction;
        if (taskName === "complete") completeTeamTask(action.dataset.taskId);
        if (taskName === "reopen") reopenTeamTask(action.dataset.taskId);
        if (taskName === "approve") approveTeamTask(action.dataset.taskId);
        if (taskName === "reject") rejectTeamTask(action.dataset.taskId);
        if (taskName === "delete") deleteTeamTask(action.dataset.taskId);
        if (taskName === "comments") toggleTaskComments(action.dataset.taskId);
        if (taskName === "export") exportTeamTask(action.dataset.taskId);
      }
    });
    teamContent.addEventListener("change", (event) => {
      if (event.target.classList.contains("memberRoleSelect")) {
        changeTeamMemberRole(event.target.dataset.memberId, event.target.value);
      }
    });
  }

  document.getElementById("sendBtn").addEventListener("click", sendMessage);
  document.getElementById("chatImageInput").addEventListener("change", (event) => {
    addChatImages(event.target.files);
    event.target.value = "";
  });
  document.getElementById("chatAudioInput").addEventListener("change", async (event) => {
    const file = event.target.files && event.target.files[0];
    event.target.value = "";
    if (!file) return;
    const formData = new FormData();
    formData.append("file", file);
    try {
      const data = await api("/api/multimodal/audio/transcribe", {
        method: "POST",
        body: formData,
      });
      const text = data.text || "";
      if (!text || data.source === "disabled" || data.source === "error") {
        alert(text || "音频转写未返回内容");
        return;
      }
      const input = document.getElementById("messageInput");
      input.value = (input.value ? input.value + " " : "") + text;
      input.focus();
    } catch (error) {
      alert(error.message);
    }
  });
  const voiceInputBtn = document.getElementById("voiceInputBtn");
  if (voiceInputBtn) {
    voiceInputBtn.addEventListener("click", toggleVoiceRecording);
  }
  const voiceReplyBtn = document.getElementById("voiceReplyBtn");
  if (voiceReplyBtn) {
    voiceReplyBtn.addEventListener("click", toggleVoiceReply);
  }
  document.getElementById("chatMessages").addEventListener("click", async (event) => {
    const button = event.target.closest("[data-tts-message]");
    if (!button) return;
    const messageId = button.dataset.ttsMessage;
    const message = state.messages.find(
      (item) => String(item.id) === String(messageId)
    );
    playMessageSpeech(message);
  });
  document.getElementById("chatImagePreviews").addEventListener("click", (event) => {
    const button = event.target.closest("[data-image-index]");
    if (button) removeChatImage(Number(button.dataset.imageIndex));
  });
  document.getElementById("messageInput").addEventListener("keydown", (event) => {
    if (event.key === "Enter" && !event.shiftKey) {
      event.preventDefault();
      sendMessage();
    }
  });

  document.getElementById("logoutBtn").addEventListener("click", logout);
  document.getElementById("phoneLoginBtn").addEventListener("click", phoneLogin);
  document.getElementById("guestBtn").addEventListener("click", enterGuest);
  document.getElementById("authPhone").addEventListener("keydown", (event) => {
    if (event.key === "Enter") {
      event.preventDefault();
      phoneLogin();
    }
  });

  document.getElementById("chatList").addEventListener("click", (event) => {
    const button = event.target.closest("[data-chat-id]");
    if (button) openChat(button.dataset.chatId);
  });
  document.getElementById("caseRailList").addEventListener("click", (event) => {
    const button = event.target.closest("[data-case-id]");
    if (button) selectCase(button.dataset.caseId);
  });
  document.getElementById("caseCards").addEventListener("click", (event) => {
    const button = event.target.closest("[data-case-id]");
    if (button) selectCase(button.dataset.caseId);
  });
  document.getElementById("recentCases").addEventListener("click", (event) => {
    const button = event.target.closest("[data-case-id]");
    if (button) selectCase(button.dataset.caseId);
  });

  document.getElementById("newCaseBtn").addEventListener("click", createNewCase);
  document.getElementById("caseDetail").addEventListener("submit", (event) => {
    if (event.target.id === "evidenceForm") addEvidence(event);
    if (event.target.id === "lifecycleForm") event.preventDefault();
    if (event.target.id === "partyForm") addParty(event);
    if (event.target.id === "deadlineForm") addDeadline(event);
    if (event.target.id === "milestoneForm") addMilestone(event);
    if (event.target.id === "closureForm") closeCaseRecord(event);
    if (event.target.id === "hearingSummaryForm") saveHearingSummary(event);
    if (event.target.id === "postJudgmentForm") savePostJudgment(event);
    if (event.target.id === "caseTaskForm") addCaseTask(event);
  });
  document.getElementById("caseDetail").addEventListener("change", (event) => {
    const input = event.target.closest(".evidence-file-input");
    if (input && input.files && input.files[0]) {
      uploadEvidenceFile(input.dataset.evidenceId, input.files[0]);
    }
  });
  document.getElementById("caseDetail").addEventListener("click", (event) => {
    const action = event.target.closest(
      "[data-case-action], [data-evidence-action], [data-process-action], [data-doc-action], [data-lifecycle-action], [data-analysis-action], [data-task-action]"
    );
    if (!action) return;
    if (action.dataset.lifecycleAction) {
      const name = action.dataset.lifecycleAction;
      if (name === "advance") advanceLifecycle();
      if (name === "save-profile") saveLifecycleProfile();
      if (name === "delete-party") deleteParty(action.dataset.partyId);
      if (name === "complete-deadline") completeDeadline(action.dataset.deadlineId);
      if (name === "delete-deadline") deleteDeadline(action.dataset.deadlineId);
      if (name === "complete-milestone") completeMilestone(action.dataset.milestoneId);
      if (name === "delete-milestone") deleteMilestone(action.dataset.milestoneId);
      return;
    }
    if (action.dataset.analysisAction) {
      const name = action.dataset.analysisAction;
      if (name === "strategy") generateAnalysis("strategy");
      if (name === "outline") generateAnalysis("outline");
      if (name === "opponent") generateAnalysis("opponent");
      if (name === "open") toggleAnalysisReport(action.dataset.reportId);
      return;
    }
    if (action.dataset.taskAction) {
      const name = action.dataset.taskAction;
      if (name === "complete") completeTeamTask(action.dataset.taskId);
      if (name === "reopen") reopenTeamTask(action.dataset.taskId);
      if (name === "approve") approveTeamTask(action.dataset.taskId);
      if (name === "reject") rejectTeamTask(action.dataset.taskId);
      if (name === "delete") deleteTeamTask(action.dataset.taskId);
      if (name === "comments") toggleTaskComments(action.dataset.taskId);
      if (name === "export") exportTeamTask(action.dataset.taskId);
      return;
    }
    if (action.dataset.caseAction) {
      const name = action.dataset.caseAction;
      if (name === "save") saveCase();
      if (name === "archive") archiveCase();
      if (name === "delete") deleteCase();
      return;
    }
    if (action.dataset.evidenceAction === "delete") deleteEvidence(action.dataset.evidenceId);
    if (action.dataset.evidenceAction === "analyze-file") analyzeEvidenceFile(action.dataset.evidenceId);
    if (action.dataset.evidenceAction === "export") exportEvidence();
    if (action.dataset.evidenceAction === "analyze") loadEvidenceAnalysis(state.currentCaseId);
    if (action.dataset.processAction) {
      processNodeAction(action.dataset.nodeId, action.dataset.processAction);
    }
    if (action.dataset.docAction === "generate") generateDocument();
    if (action.dataset.docAction === "open") openDocument(action.dataset.docId);
    if (action.dataset.docAction === "save") saveDocumentEdit(action.dataset.docId);
    if (action.dataset.docAction === "proofread") proofreadDocument(action.dataset.docId);
    if (action.dataset.docAction === "cancel") closeDocumentEditor();
    if (action.dataset.docAction === "approve") reviewDocument(action.dataset.docId, "approved");
    if (action.dataset.docAction === "reject") reviewDocument(action.dataset.docId, "rejected");
    if (action.dataset.docAction === "delete") deleteDocument(action.dataset.docId);
  });

  document.getElementById("skillList").addEventListener("click", (event) => {
    const button = event.target.closest("[data-skill-toggle]");
    if (button) toggleSkill(button.dataset.skillToggle);
  });
  document.getElementById("ticketList").addEventListener("click", (event) => {
    const button = event.target.closest("[data-ticket-action]");
    if (button && button.dataset.ticketAction === "resolve") {
      resolveTicket(button.dataset.ticketId);
    }
  });
  document.getElementById("ticketForm").addEventListener("submit", createTicket);
  document.getElementById("feedbackForm").addEventListener("submit", submitFeedback);

  document.getElementById("knowledgeSearch").addEventListener("input", (event) => {
    renderKnowledge(event.target.value);
  });
}

async function init() {
  bindEvents();
  await loadMultimodalStatus();
  renderUserArea();
  if (state.token) {
    try {
      const data = await api("/api/auth/me");
      state.user = data.user;
      state.role = "user";
      renderUserArea();
      await loadAllData();
      return;
    } catch (error) {
      clearSession();
    }
  }
  await enterGuest();
}

document.addEventListener("DOMContentLoaded", init);
