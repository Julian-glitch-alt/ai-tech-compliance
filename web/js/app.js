// Evidence Check app: hash-routed views (start, results, item, gaps) over one active run.
// A run is either the recorded Kestrel demo or a live run on the user's own documents.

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
  replyHtml,
} from "./shared.js";
import * as api from "./api.js";

const DEMO_REVIEWS_KEY = "evidence-check:reviews:v1";
const NAME_KEY = "evidence-check:reviewer";
const LIVE_RUN_KEY = "evidence-check:live-run:v1";
const ACTIVE_KEY = "evidence-check:active-run";
const reduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

let DEMO = null; // recorded run, normalized
let LIVE = null; // last live run, normalized (persisted without its files)
let LIVE_FILES = null; // the File objects behind LIVE, while this tab keeps them
let RUN = null; // active run
let ITEMS = [];
let BY_ID = {};
let SECTIONS = new Map();
let reviews = {};
let rechecks = {};
let running = false;
let liveAbort = null;
const picked = { docs: [], questionnaire: null };
const state = { filter: "all", source: "demo" };
const API = { base: "", status: "off", model: "" };

/* ---------- storage ---------- */

function readJson(key, fallback) {
  try {
    const raw = JSON.parse(localStorage.getItem(key) || "null");
    return raw && typeof raw === "object" ? raw : fallback;
  } catch {
    return fallback;
  }
}

function writeJson(key, value) {
  try {
    if (value === null) localStorage.removeItem(key);
    else localStorage.setItem(key, JSON.stringify(value));
  } catch {
    /* storage unavailable or full: keep the in-memory copy */
  }
}

const reviewsKey = (run) => (run.kind === "demo" ? DEMO_REVIEWS_KEY : `evidence-check:reviews:${run.id}`);
const rechecksKey = (run) => `evidence-check:rechecks:${run.id}`;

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

/* ---------- runs ---------- */

function summarize(items) {
  const s = { ANSWER: 0, REVIEW: 0, CANNOT_CLAIM: 0 };
  items.forEach((it) => {
    if (it.level in s) s[it.level] += 1;
  });
  return s;
}

function normalizeDemo(data) {
  return {
    id: "kestrel",
    kind: "demo",
    name: data.dataset.name,
    items: data.items,
    sections: data.sections,
    today: data.run.today,
    model: data.run.model,
    docCount: data.dataset.doc_count,
    customerContext: data.datasets[0].customer_context_default,
  };
}

function activate(run) {
  RUN = run;
  reviews = readJson(reviewsKey(run), {});
  rechecks = readJson(rechecksKey(run), {});
  ITEMS = run.items.map((it) => rechecks[it.id]?.item || it);
  BY_ID = Object.fromEntries(ITEMS.map((it) => [it.id, it]));
  SECTIONS = new Map(run.sections.map((s) => [`${s.doc_id}|${s.section_id}`, s]));
  state.filter = "all";
  try {
    localStorage.setItem(ACTIVE_KEY, run.id);
  } catch {
    /* ignore */
  }
}

/** Sections for one item, including the confirmation it was re-checked with. */
function sectionsFor(it) {
  const rc = rechecks[it.id];
  if (!rc) return SECTIONS;
  const map = new Map(SECTIONS);
  (rc.item.citations || [])
    .filter((c) => /^ATTEST-/.test(c.doc_id))
    .forEach((c) => {
      map.set(`${c.doc_id}|${c.section_id}`, {
        doc_id: c.doc_id,
        section_id: c.section_id,
        title: `Confirmation from ${rc.attestation.attested_by}`,
        text: rc.attestation.text,
        doc_date: rc.attestation.date,
        source_type: "HUMAN_ATTESTATION",
        attested_by: rc.attestation.attested_by,
      });
    });
  return map;
}

/* ---------- live API status ---------- */

async function probeApi() {
  API.base = api.apiBase();
  if (!API.base) {
    API.status = "off";
    syncApiUi();
    return;
  }
  API.status = "checking";
  syncApiUi();
  try {
    const h = await api.health();
    API.status = h && h.ok ? "up" : "down";
    API.model = (h && h.model) || "";
  } catch {
    API.status = "down";
  }
  syncApiUi();
}

function apiStatusText() {
  if (API.status === "up") return `Live API online · ${esc(shortModel(API.model))}`;
  if (API.status === "checking") return "Checking the live API…";
  if (API.status === "down") return `The live API at ${esc(API.base)} isn't responding. The recorded demo still works.`;
  return "No live API is configured for this site, so only the recorded demo runs. Set <span class=\"mono\">API_BASE</span> in <span class=\"mono\">js/config.js</span>.";
}

function syncApiUi() {
  document.querySelectorAll("[data-api-status]").forEach((el) => {
    el.innerHTML = apiStatusText();
    el.dataset.state = API.status;
  });
  document.querySelectorAll("[data-needs-api]").forEach((el) => {
    el.disabled = API.status !== "up" || running;
  });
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
  }, 3600);
}

/* ---------- start view ---------- */

const STAGES = [
  ["Read the documents", "Every document becomes dated sections the model can quote."],
  ["Draft answers with quotes", "The model answers each question and must cite the exact sentence it relied on."],
  ["Verify quotes and apply rules", "Code checks every quote word for word, then flags stale, narrow, or conflicting evidence."],
  ["Sort into three verdicts", "Only answers a person must decide come to you, with who to ask and what to ask."],
];

function startHtml() {
  const ds = DEMO.raw.datasets[0];
  const d = DEMO.raw.dataset;
  const live = state.source === "live";
  return `
  <div class="start">
    <header class="page-head">
      <h1 class="page-title">Run an evidence check</h1>
      <p class="page-meta mono">${live ? "Live run on your documents" : `Recorded run · ${esc(shortModel(DEMO.model))} · ${esc(DEMO.today)}`}</p>
    </header>
    <section class="panel" aria-label="Check setup">
      <fieldset class="field">
        <legend class="field-label mono">01 What to check</legend>
        <label class="option">
          <input type="radio" name="source" value="demo"${live ? "" : " checked"}>
          <span class="option-body">
            <span class="option-name">${esc(ds.name)}</span>
            <span class="option-desc">${esc(ds.description)}</span>
            <span class="option-meta mono">Recorded run · ${d.item_count} questions · ${d.doc_count} sources · no API needed</span>
          </span>
        </label>
        <label class="option">
          <input type="radio" name="source" value="live"${live ? " checked" : ""}>
          <span class="option-body">
            <span class="option-name">Your documents</span>
            <span class="option-desc">Upload your policies and a questionnaire. The model drafts from them and code checks every quote, live.</span>
            <span class="option-meta api-status" data-api-status></span>
          </span>
        </label>
      </fieldset>

      <div class="live-only"${live ? "" : " hidden"}>
        <div class="field">
          <div class="field-label mono">02 Documents</div>
          <label class="drop" id="doc-drop">
            <input type="file" id="doc-input" multiple accept=".pdf,.docx,.md,.markdown,.txt" class="sr-only">
            <span class="drop-main">Drop PDF, DOCX, Markdown or text files, or <span class="link">choose files</span></span>
            <span class="drop-sub mono">Up to 12 documents · 5 MB each · 12 MB per run</span>
          </label>
          <ul class="files" id="doc-list"></ul>
          <p class="hint">Dates matter: evidence older than 12 months is flagged. Add a date where the file has none.</p>
        </div>
        <div class="field">
          <div class="field-label mono">03 Questions</div>
          <div class="q-pick">
            <label class="btn btn-quiet btn-sm file-btn">
              <input type="file" id="q-input" accept=".xlsx,.csv" class="sr-only">Choose a questionnaire (XLSX or CSV)
            </label>
            <span class="muted small" id="q-name">or type them below, one per line</span>
          </div>
          <textarea id="q-text" rows="4" placeholder="Is customer data encrypted at rest?&#10;Do you red-team your AI features?"></textarea>
          <p class="hint" id="q-count">Up to 25 questions per run.</p>
        </div>
      </div>

      <div class="field">
        <label class="field-label mono" for="customer-context">${live ? "04" : "02"} Who is asking?</label>
        <textarea id="customer-context" rows="2" placeholder="e.g. EU bank, procurement review">${esc(live ? LIVE?.customerContext || "" : ds.customer_context_default)}</textarea>
        <p class="hint">Goes into the model prompt so drafts fit the customer. It never changes what code verifies.</p>
      </div>
      <div class="start-actions">
        <button class="btn btn-primary" id="run-btn" type="button">${live ? "Run live check" : "Run check"}</button>
        ${
          live
            ? `<button class="link" type="button" id="cancel-btn" hidden>Cancel</button>${LIVE ? `<a class="link" href="#/results" data-open-run="live">Open your last live run</a>` : ""}`
            : `<a class="link" href="#/results" data-open-run="demo">Skip to the recorded results</a>`
        }
      </div>
      <div class="form-error" id="run-error" role="alert" hidden></div>
    </section>
    <ol class="stages" id="stages" aria-label="What happens when you run">
      ${STAGES.map(
        ([name, desc], i) => `<li class="stage" data-step>
          <span class="stage-n mono">0${i + 1}</span>
          <div><div class="stage-name">${esc(name)}</div><div class="stage-desc">${esc(desc)}</div></div>
          <span class="stage-state mono">Waiting</span>
        </li>`
      ).join("")}
    </ol>
    <p class="footnote">${
      live
        ? "Your files go to the live API only for this check. Results stay in this browser."
        : "This hosted demo replays a run the Python engine recorded against the Kestrel Cloud dataset."
    }</p>
  </div>`;
}

function setStepState(el, step, note) {
  const stateEl = el.querySelector(".stage-state");
  el.classList.toggle("is-active", step === "active");
  el.classList.toggle("is-done", step === "done");
  stateEl.innerHTML =
    step === "active" ? `<span class="spinner" aria-hidden="true"></span>${esc(note || "Running")}` : step === "done" ? "Done" : "Waiting";
}

function fmtSize(bytes) {
  return bytes > 1024 * 1024 ? `${(bytes / 1024 / 1024).toFixed(1)} MB` : `${Math.max(1, Math.round(bytes / 1024))} KB`;
}

function renderDocList() {
  const list = document.getElementById("doc-list");
  if (!list) return;
  list.innerHTML = picked.docs
    .map(
      (d, i) => `<li class="file">
        <span class="file-name">${esc(d.file.name)}</span>
        <span class="mono muted">${fmtSize(d.file.size)}</span>
        <label class="file-date"><span class="sr-only">Date for ${esc(d.file.name)}</span>
          <input type="date" data-date="${i}" value="${esc(d.date)}" title="Document date (optional)">
        </label>
        <button type="button" class="file-remove" data-remove="${i}" aria-label="Remove ${esc(d.file.name)}">${icon("x")}</button>
      </li>`
    )
    .join("");
  list.querySelectorAll("[data-remove]").forEach((b) =>
    b.addEventListener("click", () => {
      picked.docs.splice(Number(b.dataset.remove), 1);
      renderDocList();
    })
  );
  list.querySelectorAll("[data-date]").forEach((inp) =>
    inp.addEventListener("change", () => {
      picked.docs[Number(inp.dataset.date)].date = inp.value;
    })
  );
}

function addDocs(files) {
  [...files].forEach((file) => {
    if (!picked.docs.some((d) => d.file.name === file.name && d.file.size === file.size)) picked.docs.push({ file, date: "" });
  });
  renderDocList();
}

function questionLines() {
  const el = document.getElementById("q-text");
  return el ? el.value.split("\n").map((s) => s.trim()).filter(Boolean) : [];
}

function bindStart() {
  document.querySelectorAll('input[name="source"]').forEach((r) =>
    r.addEventListener("change", () => {
      state.source = r.value;
      render();
    })
  );
  document.querySelectorAll("[data-open-run]").forEach((a) =>
    a.addEventListener("click", () => activate(a.dataset.openRun === "live" ? LIVE : DEMO))
  );
  const btn = document.getElementById("run-btn");
  if (btn) btn.addEventListener("click", () => (state.source === "live" ? runLive(btn) : runDemo(btn)));
  syncApiUi();
  if (state.source !== "live") return;

  const input = document.getElementById("doc-input");
  const drop = document.getElementById("doc-drop");
  input.addEventListener("change", () => {
    addDocs(input.files);
    input.value = "";
  });
  ["dragenter", "dragover"].forEach((ev) =>
    drop.addEventListener(ev, (e) => {
      e.preventDefault();
      drop.classList.add("is-over");
    })
  );
  ["dragleave", "drop"].forEach((ev) => drop.addEventListener(ev, () => drop.classList.remove("is-over")));
  drop.addEventListener("drop", (e) => {
    e.preventDefault();
    if (e.dataTransfer?.files?.length) addDocs(e.dataTransfer.files);
  });
  renderDocList();

  const qInput = document.getElementById("q-input");
  const qName = document.getElementById("q-name");
  const showQ = () => {
    qName.innerHTML = picked.questionnaire
      ? `${esc(picked.questionnaire.name)} <button type="button" class="link" id="q-clear">Remove</button>`
      : "or type them below, one per line";
    document.getElementById("q-clear")?.addEventListener("click", () => {
      picked.questionnaire = null;
      showQ();
    });
  };
  qInput.addEventListener("change", () => {
    picked.questionnaire = qInput.files[0] || null;
    qInput.value = "";
    showQ();
  });
  showQ();
  const qText = document.getElementById("q-text");
  const qCount = document.getElementById("q-count");
  qText.addEventListener("input", () => {
    const n = questionLines().length;
    qCount.textContent = n ? `${n} question${n === 1 ? "" : "s"} typed · up to 25 per run.` : "Up to 25 questions per run.";
  });
}

async function runDemo(btn) {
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
  activate(DEMO);
  const c = summarize(ITEMS);
  toast(`Check complete: ${c.ANSWER} supported, ${c.REVIEW} ${c.REVIEW === 1 ? "needs" : "need"} review, ${c.CANNOT_CLAIM} can't claim`);
  location.hash = "#/results";
}

function showRunError(msg) {
  const el = document.getElementById("run-error");
  if (!el) return;
  el.hidden = !msg;
  el.textContent = msg || "";
}

async function runLive(btn) {
  if (running) return;
  showRunError("");
  if (API.status !== "up") {
    showRunError(
      API.status === "off"
        ? "Live checks need the live API, and none is configured for this site. The recorded Kestrel demo still works."
        : "The live API isn't reachable right now. The recorded Kestrel demo still works."
    );
    return;
  }
  const lines = questionLines();
  if (!picked.docs.length) return showRunError("Add at least one document.");
  if (picked.docs.length > 12) return showRunError("At most 12 documents per run.");
  if (!picked.questionnaire && !lines.length) return showRunError("Add a questionnaire file or type at least one question.");
  if (lines.length > 25) return showRunError("At most 25 questions per run.");

  const context = document.getElementById("customer-context").value.trim();
  const dates = Object.fromEntries(picked.docs.filter((d) => d.date).map((d) => [d.file.name, d.date]));
  const form = new FormData();
  picked.docs.forEach((d) => form.append("documents", d.file, d.file.name));
  if (picked.questionnaire) form.append("questionnaire", picked.questionnaire, picked.questionnaire.name);
  if (lines.length) form.append("questions", lines.join("\n"));
  if (Object.keys(dates).length) form.append("document_dates", JSON.stringify(dates));
  if (context) form.append("customer_context", context);

  running = true;
  syncApiUi();
  liveAbort = new AbortController();
  const cancel = document.getElementById("cancel-btn");
  cancel.hidden = false;
  cancel.onclick = () => liveAbort?.abort();
  const steps = [...document.querySelectorAll("#stages .stage")];
  const started = performance.now();
  btn.disabled = true;
  const tick = setInterval(() => {
    const s = Math.round((performance.now() - started) / 1000);
    btn.innerHTML = `<span class="spinner" aria-hidden="true"></span>Running live check… ${s}s`;
  }, 500);
  btn.innerHTML = `<span class="spinner" aria-hidden="true"></span>Running live check…`;
  setStepState(steps[0], "active", "Reading");
  const stageTimer = setTimeout(() => {
    setStepState(steps[0], "done");
    setStepState(steps[1], "active", "Drafting");
  }, 1200);

  try {
    const res = await api.checkFiles(form, liveAbort.signal);
    clearTimeout(stageTimer);
    steps.slice(0, 2).forEach((el) => setStepState(el, "done"));
    setStepState(steps[2], "active", "Verifying");
    await sleep(reduced ? 80 : 350);
    setStepState(steps[2], "done");
    setStepState(steps[3], "done");
    LIVE = {
      id: `live-${Date.now()}`,
      kind: "live",
      name: "Your documents",
      items: res.items,
      sections: res.sections,
      today: api.todayIso(),
      model: API.model,
      docCount: picked.docs.length,
      docNames: picked.docs.map((d) => d.file.name),
      documentDates: dates,
      customerContext: context,
      usage: res.usage,
    };
    LIVE_FILES = { runId: LIVE.id, docs: picked.docs.map((d) => d.file) };
    writeJson(LIVE_RUN_KEY, LIVE);
    activate(LIVE);
    const c = summarize(ITEMS);
    toast(`Live check complete: ${c.ANSWER} supported, ${c.REVIEW} ${c.REVIEW === 1 ? "needs" : "need"} review, ${c.CANNOT_CLAIM} can't claim`);
    location.hash = "#/results";
  } catch (err) {
    clearTimeout(stageTimer);
    steps.forEach((el) => setStepState(el, "waiting"));
    showRunError(err.message);
  } finally {
    clearInterval(tick);
    running = false;
    liveAbort = null;
    if (document.body.contains(btn)) {
      btn.disabled = false;
      btn.textContent = "Run live check";
      cancel.hidden = true;
    }
    syncApiUi();
  }
}

/* ---------- results view ---------- */

function runMeta() {
  const n = ITEMS.length;
  if (RUN.kind === "demo") {
    return `${esc(RUN.name)} · ${n} questions · ${RUN.sections.length} sections · ${esc(shortModel(RUN.model))} · ${esc(RUN.today)}`;
  }
  const cost = RUN.usage?.est_cost_usd;
  return `Live run · ${n} question${n === 1 ? "" : "s"} · ${RUN.sections.length} sections from ${RUN.docCount} document${RUN.docCount === 1 ? "" : "s"} · ${esc(shortModel(RUN.model))} · ${esc(RUN.today)}${
    typeof cost === "number" ? ` · $${cost.toFixed(3)}` : ""
  }`;
}

function runSwitch() {
  if (RUN.kind === "live") return `<a class="link" href="#/results" data-switch="demo">View the Kestrel demo instead</a>`;
  if (LIVE) return `<a class="link" href="#/results" data-switch="live">Back to your live run</a>`;
  return `<a class="link" href="#/start" data-source="live">Check your own documents</a>`;
}

function pageHead(title, extra = "") {
  return `<header class="page-head page-head-row">
    <div>
      <h1 class="page-title">${title}</h1>
      <p class="page-meta mono">${extra || runMeta()}</p>
    </div>
    <div class="page-head-side">${runSwitch()}</div>
  </header>`;
}

function bindSwitch() {
  document.querySelectorAll("[data-switch]").forEach((a) =>
    a.addEventListener("click", (e) => {
      e.preventDefault();
      activate(a.dataset.switch === "live" ? LIVE : DEMO);
      render();
    })
  );
  document.querySelectorAll("[data-source]").forEach((a) =>
    a.addEventListener("click", () => {
      state.source = a.dataset.source;
    })
  );
}

function resultsHtml() {
  const c = summarize(ITEMS);
  const total = ITEMS.length;
  const attention = total - c.ANSWER;
  const tile = (lvl, sub) => `
    <button class="tile" type="button" data-level="${lvl}" aria-pressed="false">
      ${verdict(lvl)}
      <span class="tile-num">${c[lvl]}</span>
      <span class="tile-sub">${sub}</span>
    </button>`;
  return `
  ${pageHead("Results")}
  <div class="tiles" role="group" aria-label="Filter by verdict">
    ${tile("ANSWER", "Cleared to send")}
    ${tile("REVIEW", "A person decides first")}
    ${tile("CANNOT_CLAIM", "Claim blocked")}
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
          const v = VERDICTS[it.level] || { cls: "" };
          return `<a class="tr row v-${v.cls}" role="row" href="#/item/${encodeURIComponent(it.id)}">
          <span class="td-id mono" role="cell">${esc(it.id)}</span>
          <span class="td-q" role="cell">${esc(it.text)}${rechecks[it.id] ? `<span class="reviewed mono">Re-checked</span>` : ""}${
            rev ? `<span class="reviewed mono">${esc(ACTION_LABELS[rev.human_action])}</span>` : ""
          }</span>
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
  if (!RUN) return;
  const head = ["id", "question", "level", "draft_answer", "citations", "flags", "ask_whom", "ask_what", "confirmed_by"];
  const rows = ITEMS.map((it) => [
    it.id,
    it.text,
    it.level,
    it.draft_answer || "",
    it.citations.map((c) => `${c.doc_id} ${c.section_id}: ${c.quote}`).join(" | "),
    it.flags.join("; "),
    it.ask_whom || "",
    it.ask_what || "",
    rechecks[it.id] ? `${rechecks[it.id].attestation.attested_by} (${rechecks[it.id].attestation.date})` : "",
  ]);
  const csv = [head, ...rows]
    .map((r) => r.map((cell) => `"${String(cell).replaceAll('"', '""')}"`).join(","))
    .join("\r\n");
  const blob = new Blob(["\uFEFF" + csv], { type: "text/csv;charset=utf-8" });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = RUN.kind === "demo" ? "evidence-check-kestrel.csv" : `evidence-check-${RUN.today}.csv`;
  document.body.appendChild(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
  toast(`Exported ${ITEMS.length} items to CSV`);
}

/* ---------- item view ---------- */

function sourcesHtml(it) {
  const map = sectionsFor(it);
  const groups = citationGroups(it);
  const body = groups.length
    ? `<div class="src-list">${groups.map((g) => sourceDocHtml(g, map)).join("")}</div>`
    : `<div class="src-empty"><strong>No source section is cited.</strong> Nothing in the documents backs this item, so it was routed to a person instead of answered.</div>`;
  return `<aside class="sources" aria-label="Source documents">
    <div class="block-head"><h2 class="block-title">Sources</h2><span class="mono muted">${groups.length} cited section${groups.length === 1 ? "" : "s"}</span></div>
    ${body}
    <p class="footnote">Highlighted text is the model's quote. Code matched each quote word for word against the stored text before setting the badge.</p>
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

function recheckBanner(it) {
  const rc = rechecks[it.id];
  if (!rc) return "";
  const a = rc.attestation;
  const attestCites = it.citations.filter((c) => /^ATTEST-/.test(c.doc_id)).length;
  const only = attestCites > 0 && attestCites === it.citations.length;
  const rests =
    attestCites === 0
      ? `The confirmation from <strong>${esc(a.attested_by)}</strong> was not enough to change what the documents show.`
      : `This result rests ${only ? "on" : "partly on"} the word of <strong>${esc(a.attested_by)}</strong>, given ${esc(a.date)}, ${
          only ? "not on a document" : "as well as on your documents"
        }. Keep their confirmation with the deal file.`;
  return `<div class="recheck-banner">
    <div class="rb-top">
      <span class="rb-label">Re-checked with a confirmation</span>
      <span class="rb-change">${verdict(rc.before.level)}<span class="rb-arrow" aria-hidden="true">→</span><span class="sr-only">now</span>${verdict(it.level)}</span>
    </div>
    <p>${rests}</p>
    <button type="button" class="link" id="undo-recheck">Restore the original verdict</button>
  </div>`;
}

function confirmHtml(it) {
  const original = RUN.items.find((x) => x.id === it.id) || it;
  if (original.level === "ANSWER") return "";
  if (!(original.ask_whom || original.ask_what)) return "";
  const who = original.ask_whom || "the owner";
  const prev = rechecks[it.id]?.attestation;
  return `<details class="confirm">
    <summary><span class="alone-chev" aria-hidden="true">${icon("chevron-right")}</span><span>${
      prev ? "Change the confirmation and re-check" : `Got an answer from ${esc(who)}? Record it and re-check`
    }</span></summary>
    <div class="confirm-body">
      <p class="muted small">Paste what they confirmed, with their name and the date. ${esc(it.id)} is checked again against the same documents plus this statement. If it passes, the result says it rests on their word.</p>
      <label class="field-label mono" for="att-text">What they confirmed</label>
      <textarea id="att-text" rows="3" placeholder="${esc(original.ask_what ? "Answering: " + original.ask_what : "Their confirmation, in their words")}">${esc(prev?.text || "")}</textarea>
      <div class="confirm-row">
        <label><span class="field-label mono">Confirmed by</span><input type="text" id="att-by" placeholder="Name, role" value="${esc(prev?.attested_by || "")}" maxlength="80"></label>
        <label><span class="field-label mono">On</span><input type="date" id="att-date" value="${esc(prev?.date || api.todayIso())}"></label>
      </div>
      <div class="confirm-actions">
        <button class="btn btn-quiet btn-sm" type="button" id="recheck-btn" data-needs-api>Re-check ${esc(it.id)}</button>
        <span class="small api-status" data-api-status></span>
      </div>
      <div class="form-error" id="recheck-error" role="alert" hidden></div>
    </div>
  </details>`;
}

function itemHtml(it) {
  const v = VERDICTS[it.level] || { cls: "" };
  const { prose } = splitReason(it.reason);
  const attest = it.citations.filter((c) => /^ATTEST-/.test(c.doc_id)).length;
  const byPerson = rechecks[it.id] && attest > 0 && attest === it.citations.length;
  const who = rechecks[it.id]?.attestation.attested_by;
  const meaningText =
    byPerson && it.level === "ANSWER" ? `Supported by a confirmation from ${who}, not by a document. Cleared to send if you accept their word.` : "";
  const replyNote = byPerson && it.level === "ANSWER" ? `Rests on the confirmation from ${who}, matched word for word. No document backs it yet.` : "";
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
        <p class="item-meta mono">${esc(it.id)} · ${esc(it.topic)}${it.trap ? ` · trap ${esc(it.trap)}` : ""}${it.holdout ? " · holdout" : ""}${RUN.kind === "live" ? " · live run" : ""}</p>
        <h1 class="item-q">${esc(it.text)}</h1>
        ${recheckBanner(it)}
        <div class="item-verdict">${verdict(it.level, { meaning: true, meaningText })}</div>

        <section class="block">
          <h2 class="block-title">Why</h2>
          <p class="reason">${esc(prose)}</p>
        </section>

        <section class="block">
          <h2 class="block-title">Code checks</h2>
          ${checksHtml(checkRows(it, sectionsFor(it)))}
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

        <section class="block">${replyHtml(it, { note: replyNote })}</section>

        ${askHtml(it)}
        ${confirmHtml(it)}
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
  return `<div class="state"><strong>No question called “${esc(id)}”.</strong> This item is not in the ${RUN.kind === "demo" ? "recorded" : "live"} run. <a class="link" href="#/results">Back to results</a></div>`;
}

function bindItem(it) {
  document.querySelectorAll(".decision-actions [data-action]").forEach((btn) => {
    btn.addEventListener("click", () => doAction(btn.dataset.action, it));
  });
  const nameInput = document.getElementById("reviewer-name");
  if (nameInput) nameInput.addEventListener("change", () => setReviewerName(nameInput.value.trim()));
  document.getElementById("recheck-btn")?.addEventListener("click", () => doRecheck(it));
  document.getElementById("undo-recheck")?.addEventListener("click", () => {
    delete rechecks[it.id];
    writeJson(rechecksKey(RUN), rechecks);
    const original = RUN.items.find((x) => x.id === it.id);
    ITEMS = ITEMS.map((x) => (x.id === it.id ? original : x));
    BY_ID[it.id] = original;
    toast(`Restored the original verdict for ${it.id}`);
    render();
  });
  syncApiUi();
}

async function doRecheck(it) {
  const errEl = document.getElementById("recheck-error");
  const showErr = (m) => {
    errEl.hidden = !m;
    errEl.textContent = m || "";
  };
  showErr("");
  const text = document.getElementById("att-text").value.trim();
  const by = document.getElementById("att-by").value.trim();
  const date = document.getElementById("att-date").value;
  if (!text) return showErr("Paste what they confirmed.");
  if (!by) return showErr("Add who confirmed it. A confirmation without a name can't be relied on.");
  if (!/^\d{4}-\d{2}-\d{2}$/.test(date)) return showErr("Add the date they confirmed it.");

  const btn = document.getElementById("recheck-btn");
  const original = RUN.items.find((x) => x.id === it.id) || it;
  const question = { id: original.id, text: original.text, topic: original.topic };
  running = true;
  syncApiUi();
  btn.innerHTML = `<span class="spinner" aria-hidden="true"></span>Re-checking ${esc(it.id)}…`;
  try {
    let result;
    if (RUN.kind === "live" && LIVE_FILES && LIVE_FILES.runId === RUN.id) {
      const form = new FormData();
      LIVE_FILES.docs.forEach((f) => form.append("documents", f, f.name));
      form.append("question", JSON.stringify(question));
      form.append("attestation_text", text);
      form.append("attested_by", by);
      form.append("attestation_date", date);
      if (RUN.documentDates && Object.keys(RUN.documentDates).length) form.append("document_dates", JSON.stringify(RUN.documentDates));
      if (RUN.customerContext) form.append("customer_context", RUN.customerContext);
      form.append("today", RUN.today);
      result = await api.recheckFiles(form);
    } else {
      result = await api.recheck({
        documents: api.documentsFromSections(RUN.sections),
        question,
        customer_context: RUN.customerContext || null,
        attestation: { text, attested_by: by, date },
        today: RUN.today,
      });
    }
    // Keep fields the API doesn't return (trap ids, the model-alone comparison) from the original item.
    const updated = { ...original, ...result };
    rechecks[it.id] = {
      item: updated,
      attestation: { text, attested_by: by, date },
      before: { level: original.level, reason: original.reason },
      at: new Date().toISOString(),
    };
    writeJson(rechecksKey(RUN), rechecks);
    ITEMS = ITEMS.map((x) => (x.id === it.id ? updated : x));
    BY_ID[it.id] = updated;
    running = false;
    toast(`${it.id} re-checked: ${VERDICTS[updated.level]?.label || updated.level}`);
    render();
  } catch (err) {
    running = false;
    btn.textContent = `Re-check ${it.id}`;
    syncApiUi();
    showErr(err.message);
  }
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
  writeJson(reviewsKey(RUN), reviews);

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
  ${pageHead("Gaps", `${groups.length} gap${groups.length === 1 ? "" : "s"} · ${blocked} of ${ITEMS.length} items can't be sent as drafted`)}
  <p class="page-lede">Sorted by how many answers each gap blocks, so fixing the top one unblocks the most. Each fix says who to ask and what to ask.</p>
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
  if (!root || !RUN) return;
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
  bindSwitch();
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
    const data = await loadDemo();
    DEMO = normalizeDemo(data);
    DEMO.raw = data;
  } catch (err) {
    root.innerHTML = `<div class="state"><strong>Could not load the demo data.</strong> ${esc(err.message)}. Open this page through a web server (for example <span class="mono">python -m http.server</span>) and reload.</div>`;
    return;
  }
  LIVE = readJson(LIVE_RUN_KEY, null);
  if (LIVE && !Array.isArray(LIVE.items)) LIVE = null;
  let activeId = "";
  try {
    activeId = localStorage.getItem(ACTIVE_KEY) || "";
  } catch {
    /* ignore */
  }
  activate(LIVE && activeId === LIVE.id ? LIVE : DEMO);
  state.source = RUN.kind === "live" ? "live" : "demo";
  if (!location.hash) history.replaceState(null, "", "#/start");
  window.addEventListener("hashchange", render);
  window.addEventListener("keydown", (e) => {
    if (e.key === "Escape" && parseRoute().view === "item" && !e.target.closest("input, textarea")) location.hash = "#/results";
  });
  render();
  probeApi();
}

init();
