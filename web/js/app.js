// Evidence Check app: hash-routed views (start, results, item, gaps).

import {
  VERDICTS,
  FLAGS,
  ACTION_LABELS,
  ACTION_CLASS,
  esc,
  icon,
  verdict,
  splitReason,
  oneLine,
  formatWhen,
  shortModel,
  loadDemo,
  checkRows,
  checksHtml,
  citationGroups,
  sourceDocHtml,
  askHtml,
} from "./shared.js";

const STORE_KEY = "evidence-check:reviews:v1";
const NAME_KEY = "evidence-check:reviewer";
const reduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

let DATA = null;
let ITEMS = [];
let BY_ID = {};
let SECTIONS = new Map();
let reviews = loadReviews();
let running = false;
const state = { filter: "all" };

/* ---------- storage ---------- */

function loadReviews() {
  try {
    const raw = JSON.parse(localStorage.getItem(STORE_KEY) || "{}");
    return raw && typeof raw === "object" ? raw : {};
  } catch {
    return {};
  }
}

function saveReviews() {
  try {
    localStorage.setItem(STORE_KEY, JSON.stringify(reviews));
  } catch {
    /* storage unavailable: keep the in-memory copy */
  }
}

function getReviewerName() {
  try {
    return localStorage.getItem(NAME_KEY) || "";
  } catch {
    return "";
  }
}

function setReviewerName(name) {
  try {
    localStorage.setItem(NAME_KEY, name);
  } catch {
    /* ignore */
  }
}

function reviewedIds() {
  return Object.keys(reviews).filter((id) => BY_ID[id] && Array.isArray(reviews[id]) && reviews[id].length);
}

function latestReview(id) {
  const list = reviews[id] || [];
  return list.length ? list[list.length - 1] : null;
}

function sleep(ms) {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

/* ---------- toast ---------- */

function toast(message, ok = true) {
  const wrap = document.getElementById("toasts");
  if (!wrap) return;
  const el = document.createElement("div");
  el.className = `toast${ok ? "" : " is-warn"}`;
  el.setAttribute("role", "status");
  el.innerHTML = `<span class="toast-mark" aria-hidden="true">${ok ? "✓" : "!"}</span><span>${esc(message)}</span>`;
  wrap.appendChild(el);
  requestAnimationFrame(() => el.classList.add("is-in"));
  setTimeout(() => {
    el.classList.remove("is-in");
    setTimeout(() => el.remove(), 220);
  }, 3200);
}

/* ---------- start view ---------- */

function startHtml() {
  const ds = DATA.datasets[0];
  const d = DATA.dataset;
  const stages = [
    ["Read the documents", `${d.section_count} sections from ${d.doc_count} sources: policies, a config export, and prior answers.`],
    ["Draft answers with quotes", `The model answers ${d.item_count} questions and must cite the exact sentence it relied on.`],
    ["Verify quotes and apply rules", "Code checks every quote word for word, then flags stale, narrow, or conflicting evidence."],
    ["Sort into three verdicts", "Only answers a person must decide come to you, with who to ask and what to ask."],
  ];
  return `
  <div class="start">
    <header class="page-head">
      <h1 class="page-title">Run an evidence check</h1>
      <p class="page-meta mono">Recorded run · ${esc(shortModel(DATA.run.model))} · ${esc(DATA.run.today)}</p>
    </header>
    <section class="panel" aria-label="Check setup">
      <div class="field">
        <div class="field-label mono">01 Dataset</div>
        <label class="option">
          <input type="radio" name="dataset" value="${esc(ds.id)}" checked>
          <span class="option-body">
            <span class="option-name">${esc(ds.name)}</span>
            <span class="option-desc">${esc(ds.description)}</span>
            <span class="option-meta mono">${d.item_count} questions · ${d.section_count} sections · ${d.doc_count} sources · ${d.trap_count} traps</span>
          </span>
        </label>
      </div>
      <div class="field">
        <label class="field-label mono" for="customer-context">02 Who is asking?</label>
        <textarea id="customer-context" rows="2" placeholder="e.g. EU bank, procurement review">${esc(ds.customer_context_default)}</textarea>
        <p class="hint">Goes into the model prompt so drafts fit the customer. It never changes what code verifies.</p>
      </div>
      <div class="start-actions">
        <button class="btn btn-primary" id="run-btn" type="button">Run check</button>
        <a class="link" href="#/results">Skip to the recorded results</a>
      </div>
    </section>
    <ol class="stages" id="stages" aria-label="What happens when you run">
      ${stages
        .map(
          ([name, desc], i) => `<li class="stage" data-step>
            <span class="stage-n mono">0${i + 1}</span>
            <div><div class="stage-name">${esc(name)}</div><div class="stage-desc">${esc(desc)}</div></div>
            <span class="stage-state mono">Waiting</span>
          </li>`
        )
        .join("")}
    </ol>
    <p class="footnote">This hosted demo replays a run the Python engine recorded against the Kestrel Cloud dataset. Live runs use the engine directly.</p>
  </div>`;
}

function setStepState(el, step) {
  const stateEl = el.querySelector(".stage-state");
  el.classList.toggle("is-active", step === "active");
  el.classList.toggle("is-done", step === "done");
  stateEl.innerHTML =
    step === "active" ? `<span class="spinner" aria-hidden="true"></span>Running` : step === "done" ? "Done" : "Waiting";
}

function bindStart() {
  const btn = document.getElementById("run-btn");
  if (btn) btn.addEventListener("click", () => runCheck(btn));
}

async function runCheck(btn) {
  if (running) return;
  running = true;
  const steps = [...document.querySelectorAll("#stages .stage")];
  const durations = reduced ? [160, 160, 160, 160] : [650, 900, 750, 600];
  btn.disabled = true;
  btn.innerHTML = `<span class="spinner" aria-hidden="true"></span>Running check…`;

  for (let i = 0; i < steps.length; i++) {
    steps.forEach((el, j) => setStepState(el, j < i ? "done" : j === i ? "active" : "waiting"));
    await sleep(durations[i]);
    if (!document.body.contains(steps[i])) {
      running = false;
      return;
    }
  }
  steps.forEach((el) => setStepState(el, "done"));
  await sleep(reduced ? 100 : 300);
  running = false;
  if (!document.body.contains(btn)) return;
  const c = DATA.summary.harness;
  toast(`Check complete: ${c.ANSWER} supported, ${c.REVIEW} need review, ${c.CANNOT_CLAIM} can't claim`);
  location.hash = "#/results";
}

/* ---------- results view ---------- */

function resultsHtml() {
  const c = DATA.summary.harness;
  const total = ITEMS.length;
  const attention = total - c.ANSWER;
  const tile = (lvl, sub) => `
    <button class="tile" type="button" data-level="${lvl}" aria-pressed="false">
      ${verdict(lvl)}
      <span class="tile-num">${c[lvl]}</span>
      <span class="tile-sub">${sub}</span>
    </button>`;
  return `
  <header class="page-head">
    <h1 class="page-title">Results</h1>
    <p class="page-meta mono">${esc(DATA.dataset.name)} · ${total} questions · ${DATA.dataset.section_count} sections · ${esc(shortModel(DATA.run.model))} · ${esc(DATA.run.today)}</p>
  </header>
  <div class="tiles" role="group" aria-label="Filter by verdict">
    ${tile("ANSWER", "Send as drafted")}
    ${tile("REVIEW", "A person decides first")}
    ${tile("CANNOT_CLAIM", "Don't claim it")}
  </div>
  <div class="toolbar">
    <div class="subtabs" role="group" aria-label="Filter results">
      <button type="button" data-filter="all" aria-pressed="true">All <span class="count">${total}</span></button>
      <button type="button" data-filter="attention" aria-pressed="false">Needs attention <span class="count">${attention}</span></button>
    </div>
    <span class="toolbar-count mono" id="table-count"></span>
  </div>
  <div class="table" role="table" aria-label="Questionnaire results">
    <div class="tr th" role="row"><span role="columnheader">ID</span><span role="columnheader">Question</span><span role="columnheader">Verdict</span><span role="columnheader">Why</span><span aria-hidden="true"></span></div>
    <div id="rows" role="rowgroup"></div>
  </div>`;
}

function filteredItems() {
  if (state.filter === "attention") return ITEMS.filter((it) => it.level !== "ANSWER");
  if (VERDICTS[state.filter]) return ITEMS.filter((it) => it.level === state.filter);
  return ITEMS;
}

function renderRows() {
  const rowsEl = document.getElementById("rows");
  if (!rowsEl) return;
  const list = filteredItems();
  rowsEl.innerHTML = list.length
    ? list
        .map((it) => {
          const rev = latestReview(it.id);
          return `<a class="tr row v-${VERDICTS[it.level].cls}" role="row" href="#/item/${encodeURIComponent(it.id)}">
          <span class="td-id mono" role="cell">${esc(it.id)}</span>
          <span class="td-q" role="cell">${esc(it.text)}${rev ? `<span class="reviewed mono">${esc(ACTION_LABELS[rev.human_action])}</span>` : ""}</span>
          <span class="td-v" role="cell">${verdict(it.level)}</span>
          <span class="td-why" role="cell">${esc(oneLine(it.reason))}</span>
          <span class="td-go" aria-hidden="true">${icon("chevron-right")}</span>
        </a>`;
        })
        .join("")
    : `<div class="state">No items match this filter.</div>`;
  const count = document.getElementById("table-count");
  if (count) count.textContent = `${list.length} of ${ITEMS.length}`;
  syncFilterButtons();
}

function syncFilterButtons() {
  document.querySelectorAll(".subtabs [data-filter]").forEach((b) => {
    b.setAttribute("aria-pressed", String(b.dataset.filter === state.filter));
  });
  document.querySelectorAll(".tile[data-level]").forEach((b) => {
    b.setAttribute("aria-pressed", String(b.dataset.level === state.filter));
  });
}

function bindResults() {
  document.querySelectorAll(".subtabs [data-filter]").forEach((b) => {
    b.addEventListener("click", () => {
      state.filter = b.dataset.filter;
      renderRows();
    });
  });
  document.querySelectorAll(".tile[data-level]").forEach((b) => {
    b.addEventListener("click", () => {
      const lvl = b.dataset.level;
      state.filter = state.filter === lvl ? "all" : lvl;
      renderRows();
    });
  });
  renderRows();
}

function exportCsv() {
  if (!DATA) return;
  const head = ["id", "question", "level", "draft_answer", "citations", "flags", "ask_whom", "ask_what"];
  const rows = ITEMS.map((it) => [
    it.id,
    it.text,
    it.level,
    it.draft_answer || "",
    it.citations.map((c) => `${c.doc_id} ${c.section_id}: ${c.quote}`).join(" | "),
    it.flags.join("; "),
    it.ask_whom || "",
    it.ask_what || "",
  ]);
  const csv = [head, ...rows]
    .map((r) => r.map((cell) => `"${String(cell).replaceAll('"', '""')}"`).join(","))
    .join("\r\n");
  const blob = new Blob(["\uFEFF" + csv], { type: "text/csv;charset=utf-8" });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = "evidence-check-kestrel.csv";
  document.body.appendChild(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
  toast(`Exported ${ITEMS.length} items to CSV`);
}

/* ---------- item view ---------- */

function sourcesHtml(it) {
  const groups = citationGroups(it);
  const body = groups.length
    ? `<div class="src-list">${groups.map((g) => sourceDocHtml(g, SECTIONS)).join("")}</div>`
    : `<div class="src-empty"><strong>No source section is cited.</strong> Nothing in the documents backs this item, so it was routed to a person instead of answered.</div>`;
  return `<aside class="sources" aria-label="Source documents">
    <div class="block-head"><h2 class="block-title">Sources</h2><span class="mono muted">${groups.length} cited section${groups.length === 1 ? "" : "s"}</span></div>
    ${body}
    <p class="footnote">Highlighted text is the model's quote. Code matched each quote word for word against the stored document before setting the badge.</p>
  </aside>`;
}

function historyHtml(id) {
  const list = (reviews[id] || []).slice().reverse();
  if (!list.length) {
    return `<p class="muted small">No reviews yet. Nothing is final until a person approves, edits, or rejects it.</p>`;
  }
  return `<ul class="history">${list
    .map(
      (e) => `<li class="h-${ACTION_CLASS[e.human_action] || "edit"}">
        <div class="h-top"><span class="h-act">${esc(ACTION_LABELS[e.human_action] || e.human_action)}</span><span class="mono muted">${esc(e.reviewer)} · ${esc(formatWhen(e.timestamp))}</span></div>
        <div class="h-answer">${e.final_answer ? esc(e.final_answer) : "Rejected. No answer will be sent."}</div>
      </li>`
    )
    .join("")}</ul>`;
}

function aloneHtml(it) {
  const base = it.baseline || {};
  if (!base.level) return "";
  const same = base.level === it.level;
  return `<details class="alone">
    <summary><span class="alone-chev" aria-hidden="true">${icon("chevron-right")}</span><span>Model alone said</span>${verdict(base.level)}</summary>
    <div class="alone-body">
      <p class="muted small">Same model, same question, plain prompt, no code checks. ${same ? "The harness reached the same verdict." : "The harness changed this verdict."}</p>
      <p class="alone-text">${esc(base.draft_answer || "")}</p>
    </div>
  </details>`;
}

function itemHtml(it) {
  const v = VERDICTS[it.level];
  const blocked = it.level !== "ANSWER";
  const { prose } = splitReason(it.reason);
  const idx = ITEMS.findIndex((x) => x.id === it.id);
  const prev = ITEMS[idx - 1];
  const next = ITEMS[idx + 1];

  return `
  <div class="item-top">
    <a class="link link-back" href="#/results">${icon("arrow-left")}All results</a>
    <div class="item-nav mono">
      ${prev ? `<a href="#/item/${encodeURIComponent(prev.id)}" aria-label="Previous question ${esc(prev.id)}">‹ ${esc(prev.id)}</a>` : `<span></span>`}
      <span class="muted">${idx + 1} of ${ITEMS.length}</span>
      ${next ? `<a href="#/item/${encodeURIComponent(next.id)}" aria-label="Next question ${esc(next.id)}">${esc(next.id)} ›</a>` : `<span></span>`}
    </div>
  </div>
  <div class="item-grid">
    <div class="item-main">
      <article class="item v-${v.cls}">
        <p class="item-meta mono">${esc(it.id)} · ${esc(it.topic)}${it.trap ? ` · trap ${esc(it.trap)}` : ""}${it.holdout ? " · holdout" : ""}</p>
        <h1 class="item-q">${esc(it.text)}</h1>
        <div class="item-verdict">${verdict(it.level, { meaning: true })}</div>

        <section class="block">
          <h2 class="block-title">Why</h2>
          <p class="reason">${esc(prose)}</p>
        </section>

        <section class="block">
          <h2 class="block-title">Code checks</h2>
          ${checksHtml(checkRows(it, SECTIONS))}
        </section>

        ${
          it.flags.length
            ? `<section class="block">
                <h2 class="block-title">Flags</h2>
                <ul class="flags flags-full">${it.flags
                  .map(
                    (f) => `<li><span class="flag-name">${esc(FLAGS[f]?.label || f)}</span><code>${esc(f)}</code><span class="flag-desc">${esc(FLAGS[f]?.desc || "")}</span></li>`
                  )
                  .join("")}</ul>
              </section>`
            : ""
        }

        <section class="block">
          <h2 class="block-title">AI draft <span class="tag ${blocked ? "is-fail" : "is-pass"}">${blocked ? "Not cleared to send as written" : "Verified · ready to send"}</span></h2>
          <p class="draft${blocked ? " is-struck" : ""}">${esc(it.draft_answer || "")}</p>
        </section>

        ${askHtml(it)}
      </article>

      <section class="decision" id="decision" aria-labelledby="decision-h">
        <h2 class="block-title" id="decision-h">Your decision</h2>
        <div class="decision-who">
          <label for="reviewer-name">Reviewer</label>
          <input type="text" id="reviewer-name" placeholder="Your name" value="${esc(getReviewerName())}" autocomplete="name" maxlength="60">
          <span class="muted small">Saved in this browser only.</span>
        </div>
        <label class="field-label mono" for="final-answer">Final answer</label>
        <textarea id="final-answer" rows="5" spellcheck="true">${esc(it.draft_answer || "")}</textarea>
        <div class="decision-actions">
          <button class="btn btn-sm btn-approve" type="button" data-action="ACCEPT">Approve</button>
          <button class="btn btn-sm btn-quiet" type="button" data-action="EDIT">Save edit</button>
          <button class="btn btn-sm btn-reject" type="button" data-action="REJECT">Reject</button>
          <span class="muted small">Approve sends the text above. Save edit records your wording. Reject sends nothing.</span>
        </div>
        <div id="review-flash" aria-live="polite"></div>
        <h3 class="history-title">Review history</h3>
        <div id="review-history">${historyHtml(it.id)}</div>
      </section>

      ${aloneHtml(it)}
    </div>
    ${sourcesHtml(it)}
  </div>`;
}

function missingHtml(id) {
  return `<div class="state"><strong>No question called “${esc(id)}”.</strong> This item is not in the recorded run. <a class="link" href="#/results">Back to results</a></div>`;
}

function bindItem(it) {
  document.querySelectorAll(".decision-actions [data-action]").forEach((btn) => {
    btn.addEventListener("click", () => doAction(btn.dataset.action, it));
  });
  const nameInput = document.getElementById("reviewer-name");
  if (nameInput) nameInput.addEventListener("change", () => setReviewerName(nameInput.value.trim()));
}

function doAction(action, it) {
  const nameInput = document.getElementById("reviewer-name");
  const answerEl = document.getElementById("final-answer");
  const reviewer = (nameInput.value || "").trim();
  if (!reviewer) {
    nameInput.focus();
    toast("Add your name first. Every review records who decided.", false);
    return;
  }
  setReviewerName(reviewer);
  const text = (answerEl.value || "").trim();
  let final = null;
  if (action === "ACCEPT") {
    final = text || it.draft_answer || null;
  } else if (action === "EDIT") {
    if (!text) {
      answerEl.focus();
      toast("Write the final answer, then press Save edit.", false);
      return;
    }
    final = text;
  }
  const entry = {
    item_id: it.id,
    agent_level: it.level,
    human_action: action,
    final_answer: final,
    reviewer,
    timestamp: new Date().toISOString(),
  };
  reviews[it.id] = [...(reviews[it.id] || []), entry];
  saveReviews();

  document.getElementById("review-flash").innerHTML = `<div class="flash h-${ACTION_CLASS[action]}"><span class="mark" aria-hidden="true">${
    action === "REJECT" ? "✗" : "✓"
  }</span>${esc(ACTION_LABELS[action])} by ${esc(reviewer)} · ${esc(formatWhen(entry.timestamp))}</div>`;
  document.getElementById("review-history").innerHTML = historyHtml(it.id);
  updateProgress();

  const messages = {
    ACCEPT: `Approved. ${it.id} is ready to send`,
    EDIT: `Edit saved for ${it.id}`,
    REJECT: `Rejected. ${it.id} will not be sent`,
  };
  toast(messages[action]);
}

/* ---------- gaps view ---------- */

function gapGroups() {
  const map = new Map();
  ITEMS.filter((it) => it.level !== "ANSWER").forEach((it) => {
    let keys = [...new Set(it.flags)];
    if (!keys.length) keys = [it.gap_type && it.gap_type !== "NONE" ? it.gap_type : "CLAIM_NOT_TRUE"];
    keys.forEach((k) => {
      if (!map.has(k)) map.set(k, []);
      map.get(k).push(it);
    });
  });
  return [...map.entries()]
    .map(([key, items]) => ({ key, items, meta: FLAGS[key] || { label: key, desc: "" } }))
    .sort((a, b) => b.items.length - a.items.length || a.meta.label.localeCompare(b.meta.label));
}

function fixEntries(items) {
  const seen = new Set();
  const out = [];
  items.forEach((it) => {
    if (!it.ask_whom && !it.ask_what) return;
    const k = `${it.ask_whom}|${it.ask_what}`;
    if (seen.has(k)) return;
    seen.add(k);
    out.push(`<div class="fix">
      <div class="fix-who">${esc(it.ask_whom || "Owner")} <span class="mono muted">for ${esc(it.id)}</span></div>
      <div class="fix-what">${esc(it.ask_what || "")}</div>
    </div>`);
  });
  return out.length
    ? out.join("")
    : `<div class="fix"><div class="fix-what">No single owner is named. Decide who owns this answer, then fix the source document so the question can be answered.</div></div>`;
}

function gapsHtml() {
  const groups = gapGroups();
  const blocked = ITEMS.filter((it) => it.level !== "ANSWER").length;
  const rows = groups
    .map(
      (g) => `<article class="gap">
        <div class="gap-count"><span class="gap-n">${g.items.length}</span><span class="mono muted">item${g.items.length === 1 ? "" : "s"} blocked</span></div>
        <div class="gap-main">
          <h2 class="gap-title">${esc(g.meta.label)} <code>${esc(g.key)}</code></h2>
          <p class="muted">${esc(g.meta.desc)}</p>
          <ul class="gap-items">
            ${g.items
              .map(
                (it) => `<li><a href="#/item/${encodeURIComponent(it.id)}"><span class="mono">${esc(it.id)}</span><span>${esc(it.text)}</span>${verdict(it.level)}</a></li>`
              )
              .join("")}
          </ul>
        </div>
        <div class="gap-fix">
          <div class="field-label mono">Suggested fix</div>
          ${fixEntries(g.items)}
        </div>
      </article>`
    )
    .join("");
  return `
  <header class="page-head">
    <h1 class="page-title">Gaps</h1>
    <p class="page-meta mono">${groups.length} gaps · ${blocked} of ${ITEMS.length} items can't be sent as drafted</p>
    <p class="page-lede">Sorted by how many answers each gap blocks, so fixing the top one unblocks the most. Each fix says who to ask and what to ask.</p>
  </header>
  <div class="gaps">${rows || `<div class="state">No gaps: every item is supported by a verified quote.</div>`}</div>`;
}

/* ---------- router ---------- */

function parseRoute() {
  const raw = location.hash.replace(/^#\/?/, "");
  const [view, ...rest] = raw.split("/");
  if (view === "results") return { view: "results" };
  if (view === "gaps") return { view: "gaps" };
  if (view === "item" && rest.length) return { view: "item", id: decodeURIComponent(rest.join("/")) };
  return { view: "start" };
}

function updateProgress() {
  const n = reviewedIds().length;
  const total = ITEMS.length;
  document.getElementById("progress-text").textContent = `${n} / ${total} reviewed`;
  document.getElementById("progress-fill").style.transform = `scaleX(${total ? n / total : 0})`;
}

function updateChrome(route) {
  const active = route.view === "item" ? "results" : route.view;
  document.querySelectorAll("[data-nav]").forEach((a) => {
    if (a.dataset.nav === active) a.setAttribute("aria-current", "page");
    else a.removeAttribute("aria-current");
  });
  updateProgress();
}

function render() {
  const route = parseRoute();
  const root = document.getElementById("view");
  if (!root || !DATA) return;
  if (route.view === "results") {
    root.innerHTML = resultsHtml();
    bindResults();
  } else if (route.view === "gaps") {
    root.innerHTML = gapsHtml();
  } else if (route.view === "item") {
    const it = BY_ID[route.id];
    root.innerHTML = it ? itemHtml(it) : missingHtml(route.id);
    if (it) bindItem(it);
  } else {
    root.innerHTML = startHtml();
    bindStart();
  }
  root.classList.remove("is-in");
  void root.offsetWidth;
  root.classList.add("is-in");
  updateChrome(route);
  window.scrollTo(0, 0);
}

async function init() {
  document.getElementById("export-csv").addEventListener("click", exportCsv);
  const root = document.getElementById("view");
  try {
    DATA = await loadDemo();
    ITEMS = DATA.items;
    BY_ID = DATA.byId;
    SECTIONS = DATA.sectionMap;
  } catch (err) {
    root.innerHTML = `<div class="state"><strong>Could not load the demo data.</strong> ${esc(err.message)}. Open this page through a web server (for example <span class="mono">python -m http.server</span>) and reload.</div>`;
    return;
  }
  if (!location.hash) history.replaceState(null, "", "#/start");
  window.addEventListener("hashchange", render);
  window.addEventListener("keydown", (e) => {
    if (e.key === "Escape" && parseRoute().view === "item" && !e.target.closest("input, textarea")) location.hash = "#/results";
  });
  render();
}

init();
