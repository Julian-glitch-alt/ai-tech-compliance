// Evidence Check app: a five-part workspace over one shared evidence run.
// Runs can be recorded platform modules or a live check on the user's own documents.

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
import * as store from "./store.js";

const DEMO_REVIEWS_KEY = "evidence-check:reviews:v1";
const NAME_KEY = "evidence-check:reviewer";
const LIVE_RUN_KEY = "evidence-check:live-run:v1";
const ACTIVE_KEY = "evidence-check:active-run";
const reduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

let DEMO = null; // customer questionnaire module, normalized
let VENDOR = null; // vendor review module, only when its data file loads
let LIVE = null; // the active saved project as a run, when one is open
let LIVE_FILES = null; // the File objects behind a just-finished live run, while this tab keeps them
let PROJECTS = []; // saved live projects (full records, newest first)
let LIBRARY = []; // approved-answer library entries
let TRAIL = []; // review trail of the active live project
let RUN = null; // active run
let ITEMS = [];
let BY_ID = {};
let SECTIONS = new Map();
let reviews = {};
let rechecks = {};
let running = false;
let liveAbort = null;
let liveJob = null; // a batched live run in progress, or one that stopped early and can be retried
let xlsxBusy = false;
const BATCH_SIZE = 25;
const MAX_RUN_QUESTIONS = 300;
const picked = { docs: [], questionnaire: null };
const state = { filter: "all", reviewed: "all", source: "demo", selectedId: "", libQuery: "" };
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

const reviewsKey = (run) => (run.kind === "demo" && run.id === "kestrel" ? DEMO_REVIEWS_KEY : `evidence-check:reviews:${run.id}`);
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
    if (name) localStorage.setItem(NAME_KEY, name);
    else localStorage.removeItem(NAME_KEY);
  } catch {
    /* ignore */
  }
}

function formatDate(value) {
  const d = new Date(value);
  if (Number.isNaN(d.getTime())) return String(value || "");
  return d.toLocaleDateString("en-GB", { day: "2-digit", month: "short", year: "numeric" });
}

function newId() {
  return `${Date.now().toString(36)}-${Math.random().toString(36).slice(2, 8)}`;
}

/* ---------- saved projects, review trail, approved-answer library ---------- */

const TRAIL_LABELS = {
  approve: "Approved",
  edit: "Edited the draft",
  reject: "Rejected",
  reopen: "Sent back to review",
  confirm: "Human confirmation recorded",
  restore: "Verdict restored",
};

function addTrail(event) {
  if (!RUN || RUN.kind !== "live") return null;
  const e = { id: newId(), at: new Date().toISOString(), by: getReviewerName() || "Unknown", ...event };
  TRAIL.push(e);
  return e;
}

function projectRecord() {
  return {
    id: RUN.id,
    name: RUN.name,
    createdAt: RUN.createdAt || new Date().toISOString(),
    updatedAt: new Date().toISOString(),
    items: RUN.items,
    sections: RUN.sections,
    today: RUN.today,
    model: RUN.model,
    docCount: RUN.docCount,
    docNames: RUN.docNames || [],
    documentDates: RUN.documentDates || {},
    customerContext: RUN.customerContext || "",
    usage: RUN.usage || null,
    questionnaire: RUN.questionnaire || null,
    reviews,
    rechecks,
    trail: TRAIL,
    imported: RUN.imported || null,
  };
}

function projectRun(p) {
  return {
    id: p.id,
    kind: "live",
    name: p.name,
    items: p.items,
    sections: p.sections,
    today: p.today,
    model: p.model,
    docCount: p.docCount,
    docNames: p.docNames || [],
    documentDates: p.documentDates || {},
    customerContext: p.customerContext || "",
    usage: p.usage || null,
    questionnaire: p.questionnaire || null,
    createdAt: p.createdAt,
    updatedAt: p.updatedAt,
    imported: p.imported || null,
  };
}

/** Write the active project (run, decisions, confirmations, trail) to IndexedDB. */
async function persistActive() {
  if (!RUN || RUN.kind !== "live") return;
  const rec = projectRecord();
  await store.put("projects", rec);
  RUN.updatedAt = rec.updatedAt;
  const i = PROJECTS.findIndex((p) => p.id === rec.id);
  if (i >= 0) PROJECTS[i] = rec;
  else PROJECTS.unshift(rec);
  PROJECTS.sort((a, b) => String(b.updatedAt || "").localeCompare(String(a.updatedAt || "")));
}

async function createProject(run) {
  const rec = {
    id: run.id,
    name: run.name,
    createdAt: new Date().toISOString(),
    updatedAt: new Date().toISOString(),
    items: run.items,
    sections: run.sections,
    today: run.today,
    model: run.model,
    docCount: run.docCount,
    docNames: run.docNames || [],
    documentDates: run.documentDates || {},
    customerContext: run.customerContext || "",
    usage: run.usage || null,
    questionnaire: run.questionnaire || null,
    reviews: {},
    rechecks: {},
    trail: [],
  };
  await store.put("projects", rec);
  PROJECTS = [rec, ...PROJECTS.filter((p) => p.id !== rec.id)];
  return rec;
}

async function renameProject(id, name) {
  const p = PROJECTS.find((x) => x.id === id);
  if (!p) return;
  p.name = name;
  p.updatedAt = new Date().toISOString();
  await store.put("projects", p);
  if (RUN?.kind === "live" && RUN.id === id) RUN.name = name;
  // Keep library references in step with the new project name.
  for (const e of LIBRARY.filter((x) => x.sourceProjectId === id && x.sourceProject !== name)) {
    e.sourceProject = name;
    try { await store.put("library", e); } catch (err) { console.warn("Evidence Check: could not update library entry", err); }
  }
}

async function deleteProject(id) {
  await store.del("projects", id);
  PROJECTS = PROJECTS.filter((p) => p.id !== id);
  if (RUN?.kind === "live" && RUN.id === id) {
    LIVE = null;
    activate(DEMO);
    state.source = "demo";
  }
}

async function libraryUpsertFromApproval(it, entry) {
  if (RUN.kind !== "live") return;
  const rec = store.buildLibraryEntry(RUN, it, entry);
  await store.put("library", rec);
  const i = LIBRARY.findIndex((e) => e.id === rec.id);
  if (i >= 0) LIBRARY[i] = rec;
  else LIBRARY.unshift(rec);
}

/** Withdraw the library entry that came from a given approval (send back, reject, or edit after approving). */
async function libraryRemoveForApproval(projectId, itemId, approvalTimestamp) {
  const approvalId = `${projectId}|${itemId}|${approvalTimestamp}`;
  const gone = LIBRARY.filter((e) => e.approvalId === approvalId);
  for (const e of gone) {
    try { await store.del("library", e.id); } catch (err) { console.warn("Evidence Check: could not remove library entry", err); }
  }
  if (gone.length) LIBRARY = LIBRARY.filter((e) => !gone.some((g) => g.id === e.id));
}

async function loadLocalData() {
  try {
    PROJECTS = (await store.all("projects")).filter((p) => p && Array.isArray(p.items) && Array.isArray(p.sections));
    LIBRARY = (await store.all("library")).filter((e) => e && typeof e.question === "string" && typeof e.answer === "string");
  } catch (err) {
    console.warn("Evidence Check: local storage unavailable", err);
    PROJECTS = [];
    LIBRARY = [];
  }
  PROJECTS.sort((a, b) => String(b.updatedAt || "").localeCompare(String(a.updatedAt || "")));
  await migrateLegacyLiveRun();
}

/** Move a live run saved by the previous version (localStorage) into the project store. */
async function migrateLegacyLiveRun() {
  const legacy = readJson(LIVE_RUN_KEY, null);
  if (!legacy || !Array.isArray(legacy.items) || !Array.isArray(legacy.sections)) return;
  if (PROJECTS.some((p) => p.id === legacy.id)) {
    try { localStorage.removeItem(LIVE_RUN_KEY); } catch { /* ignore */ }
    return;
  }
  const oldReviews = readJson(`evidence-check:reviews:${legacy.id}`, {});
  const oldRechecks = readJson(`evidence-check:rechecks:${legacy.id}`, {});
  const trail = [];
  Object.entries(oldReviews).forEach(([itemId, list]) =>
    (Array.isArray(list) ? list : []).forEach((e) =>
      trail.push({
        id: newId(),
        at: e.timestamp || new Date().toISOString(),
        by: e.reviewer || "Unknown",
        type: e.human_action === "ACCEPT" ? "approve" : String(e.human_action || "").toLowerCase(),
        itemId,
        detail: e.final_answer || (e.human_action === "REJECT" ? "No answer will be sent." : ""),
        level: e.agent_level || "",
      })
    )
  );
  trail.sort((a, b) => a.at.localeCompare(b.at));
  const rec = {
    ...legacy,
    name: legacy.name || "Your documents",
    createdAt: legacy.createdAt || new Date().toISOString(),
    updatedAt: new Date().toISOString(),
    reviews: oldReviews,
    rechecks: oldRechecks,
    trail,
  };
  try {
    await store.put("projects", rec);
    PROJECTS.push(rec);
    localStorage.removeItem(LIVE_RUN_KEY);
    localStorage.removeItem(`evidence-check:reviews:${legacy.id}`);
    localStorage.removeItem(`evidence-check:rechecks:${legacy.id}`);
  } catch (err) {
    console.warn("Evidence Check: could not migrate the old live run", err);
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

function normalizeDemo(data, module = "questionnaire") {
  const vendor = module === "vendor";
  return {
    id: vendor ? "vendor" : "kestrel",
    kind: "demo",
    module,
    moduleName: vendor ? "Vendor review" : "Customer questionnaire",
    name: data.dataset.name,
    items: data.items,
    sections: data.sections,
    today: data.run.today,
    model: data.run.model,
    docCount: data.dataset.doc_count,
    customerContext: data.datasets[0].customer_context_default,
  };
}

async function loadVendorModule() {
  const params = new URLSearchParams(location.search);
  const testUrl = params.get("vendor");
  try {
    const res = await fetch(testUrl || "data/vendor.json");
    if (!res.ok) return null;
    const data = await res.json();
    if (!Array.isArray(data.items) || !Array.isArray(data.sections) || !data.dataset || !data.run) return null;
    return normalizeDemo(data, "vendor");
  } catch {
    return null;
  }
}

function activate(run) {
  RUN = run;
  if (run.kind === "live") {
    const p = PROJECTS.find((x) => x.id === run.id);
    reviews = p && p.reviews && typeof p.reviews === "object" ? p.reviews : {};
    rechecks = p && p.rechecks && typeof p.rechecks === "object" ? p.rechecks : {};
    TRAIL = p && Array.isArray(p.trail) ? p.trail : [];
    LIVE = run;
  } else {
    reviews = readJson(reviewsKey(run), {});
    rechecks = readJson(rechecksKey(run), {});
    TRAIL = [];
  }
  ITEMS = run.items.map((it) => rechecks[it.id]?.item || it);
  BY_ID = Object.fromEntries(ITEMS.map((it) => [it.id, it]));
  SECTIONS = new Map(run.sections.map((s) => [`${s.doc_id}|${s.section_id}`, s]));
  state.filter = "all";
  state.reviewed = "all";
  state.selectedId = ITEMS[0]?.id || "";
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

async function copyText(text) {
  try {
    await navigator.clipboard.writeText(text);
    return true;
  } catch {
    const area = document.createElement("textarea");
    area.value = text;
    area.style.cssText = "position:fixed;left:-9999px;top:0";
    document.body.appendChild(area);
    area.select();
    const ok = document.execCommand("copy");
    area.remove();
    return ok;
  }
}

/* ---------- modal, reviewer name, local data ---------- */

/** Small accessible modal. onConfirm may return false to keep it open; any other value resolves it. */
function openModal({ title, body, confirmLabel = "Save", cancelLabel = "Cancel", danger = false, onConfirm }) {
  return new Promise((resolve) => {
    const root = document.getElementById("modal-root");
    if (!root) return resolve(null);
    const prevFocus = document.activeElement;
    root.hidden = false;
    root.innerHTML = `<div class="modal-backdrop" data-modal-backdrop></div>
      <div class="modal" role="dialog" aria-modal="true" aria-labelledby="modal-title">
        <h2 class="modal-title" id="modal-title">${esc(title)}</h2>
        <div class="modal-body">${body}</div>
        <div class="form-error" id="modal-error" role="alert" hidden></div>
        <div class="modal-actions">
          <button type="button" class="btn btn-quiet btn-sm" data-modal-cancel>${esc(cancelLabel)}</button>
          <button type="button" class="btn ${danger ? "btn-danger" : "btn-primary"} btn-sm" data-modal-ok>${esc(confirmLabel)}</button>
        </div>
      </div>`;
    const modal = root.querySelector(".modal");
    const field = modal.querySelector("input[type=text], textarea");
    const errEl = modal.querySelector("#modal-error");
    let done = false;
    const finish = (value) => {
      if (done) return;
      done = true;
      document.removeEventListener("keydown", onKey, true);
      root.hidden = true;
      root.innerHTML = "";
      if (prevFocus && document.body.contains(prevFocus)) prevFocus.focus?.();
      resolve(value);
    };
    const submit = async () => {
      errEl.hidden = true;
      let value;
      try {
        value = onConfirm ? await onConfirm(modal) : true;
      } catch (err) {
        errEl.hidden = false;
        errEl.textContent = err.message || "Something went wrong.";
        return;
      }
      if (value === false || value === null || value === undefined) return;
      finish(value);
    };
    const onKey = (e) => {
      if (e.key === "Escape") {
        e.preventDefault();
        e.stopPropagation();
        finish(null);
      } else if (e.key === "Enter" && e.target && e.target.tagName === "INPUT" && !e.isComposing) {
        e.preventDefault();
        submit();
      } else if (e.key === "Tab") {
        const items = [...modal.querySelectorAll("button, input, textarea")].filter((el) => !el.disabled);
        if (!items.length) return;
        const first = items[0];
        const last = items[items.length - 1];
        if (e.shiftKey && document.activeElement === first) {
          e.preventDefault();
          last.focus();
        } else if (!e.shiftKey && document.activeElement === last) {
          e.preventDefault();
          first.focus();
        }
      }
    };
    root.querySelector("[data-modal-backdrop]").addEventListener("click", () => finish(null));
    modal.querySelectorAll("[data-modal-cancel]").forEach((el) => el.addEventListener("click", () => finish(null)));
    modal.querySelector("[data-modal-ok]").addEventListener("click", submit);
    document.addEventListener("keydown", onKey, true);
    requestAnimationFrame(() => (field || modal.querySelector("[data-modal-ok]"))?.focus());
  });
}

function confirmModal({ title, text, confirmLabel = "Confirm", danger = false }) {
  return openModal({
    title,
    body: `<p class="modal-text">${esc(text)}</p>`,
    confirmLabel,
    danger,
    onConfirm: () => true,
  }).then((v) => v === true);
}

function askReviewerName(reason = "") {
  const has = !!getReviewerName().trim();
  return openModal({
    title: has ? "Edit your name" : "Who is reviewing?",
    body: `<p class="modal-text">${esc(reason || "Your name is recorded on every decision you make and saved in this browser only.")}</p>
      <label class="field-label" for="modal-name">Your name</label>
      <input type="text" id="modal-name" maxlength="60" autocomplete="name" placeholder="e.g. An Nguyen" value="${esc(getReviewerName())}">`,
    confirmLabel: "Save name",
    onConfirm: (modal) => {
      const name = modal.querySelector("#modal-name").value.trim();
      const err = modal.querySelector("#modal-error");
      if (!name) {
        err.hidden = false;
        err.textContent = "Add your name so every decision says who made it.";
        modal.querySelector("#modal-name").focus();
        return false;
      }
      setReviewerName(name);
      return name;
    },
  });
}

/** The reviewer's name: typed inline, else stored, else asked once in a modal. Empty string if cancelled. */
async function requireReviewer() {
  const inline = document.getElementById("reviewer-name");
  const typed = inline ? inline.value.trim() : "";
  if (typed) {
    setReviewerName(typed);
    return typed;
  }
  const stored = getReviewerName().trim();
  if (stored) return stored;
  const name = await askReviewerName("Your name is saved in this browser and recorded on every decision you make.");
  return name || "";
}

function syncReviewerUi() {
  const inline = document.getElementById("reviewer-name");
  if (inline) inline.value = getReviewerName();
  renderSideFoot();
}

function renderSideFoot() {
  const el = document.getElementById("side-user");
  if (!el) return;
  const name = getReviewerName().trim();
  el.innerHTML = `<span class="side-user-label">Reviewing as</span><button type="button" class="side-user-btn" id="edit-reviewer" title="Change your name">${name ? esc(name) : "Set your name"}${icon("edit")}</button>`;
  document.getElementById("edit-reviewer")?.addEventListener("click", async () => {
    const next = await askReviewerName();
    if (next) {
      syncReviewerUi();
      toast(`Reviewing as ${next}`);
    }
  });
}

async function clearAllLocalData() {
  try { await store.clearAllData(); } catch (err) { console.warn("Evidence Check: could not clear IndexedDB", err); }
  PROJECTS = [];
  LIBRARY = [];
  TRAIL = [];
  LIVE = null;
  LIVE_FILES = null;
  try {
    const keys = [];
    for (let i = 0; i < localStorage.length; i++) {
      const k = localStorage.key(i);
      if (k && k.startsWith("evidence-check:")) keys.push(k);
    }
    keys.forEach((k) => localStorage.removeItem(k));
  } catch { /* ignore */ }
}

async function openLocalDataModal() {
  const nProjects = PROJECTS.length;
  const nEntries = LIBRARY.length;
  const name = getReviewerName().trim();
  const ok = await openModal({
    title: "Local data",
    body: `<p class="modal-text">Evidence Check has no accounts and no server storage. Your saved projects, review trail, approved-answer library${name ? `, and reviewer name (“${esc(name)}”)` : ""} live only in this browser on this device.</p>
      <ul class="modal-list">
        <li><strong>${nProjects}</strong> saved project${nProjects === 1 ? "" : "s"}</li>
        <li><strong>${nEntries}</strong> approved library entr${nEntries === 1 ? "y" : "ies"}</li>
        <li>Demo decisions and the reviewer name kept in this browser</li>
      </ul>
      <p class="modal-text">Another browser or device will not see any of it, and clearing browser data removes it. Export the library as JSON from the Approved library page to keep a copy.</p>`,
    confirmLabel: "Clear all local data",
    danger: true,
    onConfirm: async () => {
      await clearAllLocalData();
      return true;
    },
  });
  if (ok) {
    activate(DEMO);
    state.source = "demo";
    location.hash = "#/overview";
    render();
    toast("Cleared all local data from this browser");
  }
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
  <div class="page page-narrow">
    <header class="page-head">
      <h1 class="page-title">Run a check</h1>
      <p class="page-sub">${live ? "Live run on your documents" : `Recorded run · ${esc(shortModel(DEMO.model))} · ${esc(DEMO.today)}`}</p>
    </header>
    <div class="start-grid">
      <section class="card setup" aria-label="Check setup">
        <fieldset class="field">
          <legend class="field-label">What to check</legend>
          <label class="option">
            <input type="radio" name="source" value="demo"${live ? "" : " checked"}>
            <span class="option-body">
              <span class="option-name">${esc(ds.name)}</span>
              <span class="option-desc">${esc(ds.description)}</span>
              <span class="option-meta">Recorded run · ${d.item_count} questions · ${d.doc_count} sources · no API needed</span>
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
            <div class="field-label">Documents</div>
            <label class="drop" id="doc-drop">
              <input type="file" id="doc-input" multiple accept=".pdf,.docx,.md,.markdown,.txt,.json" class="sr-only">
              <span class="drop-main">Drop PDF, DOCX, Markdown, text or JSON files, or <span class="link">choose files</span></span>
              <span class="drop-sub">Up to 120 documents · 5 MB each · 12 MB per run</span>
            </label>
            <ul class="files" id="doc-list"></ul>
            <p class="hint">Dates matter: evidence older than 12 months is flagged. Add a date where the file has none.</p>
          </div>
          <div class="field">
            <div class="field-label">Questions</div>
            <div class="q-pick">
              <label class="btn btn-quiet btn-sm file-btn">
                <input type="file" id="q-input" accept=".xlsx,.csv" class="sr-only">Choose a questionnaire (XLSX or CSV)
              </label>
              <span class="muted small" id="q-name">or type them below, one per line</span>
            </div>
            <textarea id="q-text" rows="4" placeholder="Is customer data encrypted at rest?&#10;Do you red-team your AI features?"></textarea>
            <p class="hint" id="q-count">Up to ${MAX_RUN_QUESTIONS} questions per run, checked in batches of ${BATCH_SIZE}.</p>
          </div>
        </div>

        <div class="field">
          <label class="field-label" for="customer-context">Who is asking?</label>
          <textarea id="customer-context" rows="2" placeholder="e.g. EU bank, procurement review">${esc(live ? LIVE?.customerContext || PROJECTS[0]?.customerContext || "" : ds.customer_context_default)}</textarea>
          <p class="hint">Goes into the model prompt so drafts fit the customer. It never changes what code verifies.</p>
        </div>
        <div class="start-actions">
          <button class="btn btn-primary" id="run-btn" type="button">${live ? "Run live check" : "Run check"}</button>
          ${
            live
              ? `<button class="btn btn-quiet btn-sm" type="button" id="retry-btn" hidden>Retry</button><button class="link" type="button" id="cancel-btn" hidden>Cancel</button>${PROJECTS.length ? `<a class="link" href="#/projects">Open a saved project (${PROJECTS.length})</a>` : ""}`
              : `<a class="link" href="#/overview" data-open-run="demo">Skip to the recorded results</a>`
          }
        </div>
        <div class="run-progress" id="run-progress" hidden>
          <span class="progress-line" aria-hidden="true"><span id="run-progress-fill"></span></span>
          <span class="progress-text" id="run-progress-text" role="status" aria-live="polite"></span>
        </div>
        <div class="form-error" id="run-error" role="alert" hidden></div>
      </section>

      <aside class="start-side" aria-label="What happens when you run">
        <div class="card side-card">
          <div class="side-card-title">What happens when you run</div>
          <ol class="stages" id="stages">
            ${STAGES.map(
              ([name, desc], i) => `<li class="stage" data-step>
                <span class="stage-n mono">0${i + 1}</span>
                <div><div class="stage-name">${esc(name)}</div><div class="stage-desc">${esc(desc)}</div></div>
                <span class="stage-state">Waiting</span>
              </li>`
            ).join("")}
          </ol>
        </div>
        <p class="footnote">${
          live
            ? "Your files go to the live API only for this check. The check is saved as a project in this browser, without your original files."
            : "This hosted demo replays a run the Python engine recorded against the Kestrel Cloud dataset."
        }</p>
      </aside>
    </div>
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
    qCount.textContent = n
      ? `${n} question${n === 1 ? "" : "s"} typed · up to ${MAX_RUN_QUESTIONS} per run.`
      : `Up to ${MAX_RUN_QUESTIONS} questions per run, checked in batches of ${BATCH_SIZE}.`;
  });
  document.getElementById("retry-btn")?.addEventListener("click", () => retryLive());
  syncJobUi();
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
  location.hash = "#/overview";
}

function showRunError(msg) {
  const el = document.getElementById("run-error");
  if (!el) return;
  el.hidden = !msg;
  el.textContent = msg || "";
}

function defaultProjectName(today) {
  const fromFile = picked.questionnaire?.name?.replace(/\.[^.]+$/, "").trim();
  if (fromFile) return fromFile.slice(0, 80);
  const ctx = (document.getElementById("customer-context")?.value || "").trim();
  if (ctx) return `${ctx.slice(0, 55)} · ${today}`;
  return `Documents check · ${today}`;
}

function setProgress(done, total, { checking = false } = {}) {
  const box = document.getElementById("run-progress");
  if (!box) return;
  box.hidden = false;
  const text = document.getElementById("run-progress-text");
  const fill = document.getElementById("run-progress-fill");
  const shown = checking ? Math.min(total, done + BATCH_SIZE) : done;
  if (text) text.textContent = checking ? `Checking ${shown} of ${total}` : `Checked ${done} of ${total}`;
  if (fill) fill.style.transform = `scaleX(${total ? done / total : 0})`;
}

function addUsage(total, delta) {
  if (!delta || typeof delta !== "object") return;
  ["calls", "prompt_tokens", "completion_tokens"].forEach((k) => {
    total[k] += Number(delta[k]) || 0;
  });
  total.est_cost_usd = Math.round((total.est_cost_usd + (Number(delta.est_cost_usd) || 0)) * 1e6) / 1e6;
}

function syncJobUi() {
  const retry = document.getElementById("retry-btn");
  if (!retry) return;
  const remaining = liveJob ? liveJob.items.length - liveJob.results.length : 0;
  retry.hidden = running || !liveJob || remaining <= 0;
  if (!retry.hidden) retry.textContent = `Retry remaining ${remaining} question${remaining === 1 ? "" : "s"}`;
  if (liveJob && liveJob.results.length && !running) setProgress(liveJob.results.length, liveJob.items.length);
}

function finishRunUi(btn, btnBase, cancel) {
  running = false;
  liveAbort = null;
  if (btn && document.body.contains(btn)) {
    btn.disabled = false;
    btn.textContent = btnBase;
  }
  if (cancel) cancel.hidden = true;
  syncApiUi();
  syncJobUi();
}

/** Save the completed prefix of a batched job as one project (first time) or update it (after a retry). */
async function saveJobProject(job) {
  const meta = job.meta;
  const existing = job.savedProjectId ? PROJECTS.find((p) => p.id === job.savedProjectId) : null;
  let rec;
  if (existing) {
    rec = { ...existing, name: meta.name, items: job.results, sections: job.sections, usage: job.usage, updatedAt: new Date().toISOString() };
    await store.put("projects", rec);
    const i = PROJECTS.findIndex((p) => p.id === rec.id);
    if (i >= 0) PROJECTS[i] = rec;
    else PROJECTS.unshift(rec);
    PROJECTS.sort((a, b) => String(b.updatedAt || "").localeCompare(String(a.updatedAt || "")));
  } else {
    rec = await createProject({
      id: `live-${Date.now()}`,
      name: meta.name,
      items: job.results,
      sections: job.sections,
      today: meta.today,
      model: meta.model,
      docCount: meta.docCount,
      docNames: meta.docNames,
      documentDates: meta.documentDates,
      customerContext: meta.customerContext,
      usage: job.usage,
      questionnaire: meta.questionnaire,
    });
  }
  job.savedProjectId = rec.id;
  return rec;
}

/**
 * Check the remaining questions of a job, BATCH_SIZE at a time. Each finished batch is kept in
 * job.results, so a failure, a rate limit or Cancel keeps what is done and Retry continues from there.
 */
async function continueJob(btn, job, ctrl, steps, btnBase) {
  const total = job.items.length;
  try {
    while (job.results.length < total) {
      const start = job.results.length;
      const batch = job.items.slice(start, start + BATCH_SIZE);
      setProgress(start, total, { checking: true });
      btn.innerHTML = `<span class="spinner" aria-hidden="true"></span>Checking ${Math.min(total, start + BATCH_SIZE)} of ${total}…`;
      setStepState(steps[2], "active", `${Math.min(total, start + BATCH_SIZE)} of ${total}`);
      const res = await api.checkBatch(
        {
          sections: job.sections,
          items: batch,
          customer_context: job.meta.customerContext || null,
          today: job.meta.today,
        },
        ctrl.signal
      );
      if (!res || !Array.isArray(res.items) || res.items.length !== batch.length) {
        throw new Error(`The live API returned ${res && Array.isArray(res.items) ? res.items.length : 0} results for a batch of ${batch.length}.`);
      }
      job.results.push(...res.items);
      addUsage(job.usage, res.usage);
      setProgress(job.results.length, total);
    }
    const rec = await saveJobProject(job);
    // The original files stay in this tab only, so the questionnaire can be filled in and downloaded.
    LIVE_FILES = { runId: rec.id, docs: job.files.docs, questionnaire: job.files.questionnaire };
    liveJob = null;
    setStepState(steps[2], "done");
    setStepState(steps[3], "done");
    setProgress(total, total);
    activate(projectRun(rec));
    const c = summarize(ITEMS);
    toast(`Live check complete and saved as a project: ${c.ANSWER} supported, ${c.REVIEW} ${c.REVIEW === 1 ? "needs" : "need"} review, ${c.CANNOT_CLAIM} can't claim`);
    location.hash = "#/overview";
  } catch (err) {
    const done = job.results.length;
    const cancelled = ctrl.signal.aborted;
    let saved = false;
    if (done > 0) {
      try {
        await saveJobProject(job);
        saved = true;
      } catch (e) {
        console.warn("Evidence Check: could not save the partial project", e);
      }
    }
    steps.forEach((el) => setStepState(el, "waiting"));
    setProgress(done, total);
    const base = cancelled
      ? `Cancelled after ${done} of ${total} question${total === 1 ? "" : "s"}.`
      : `${err.message} Checked ${done} of ${total}.`;
    showRunError(
      saved
        ? `${base} Completed results are saved as a project. Use Retry to check the remaining ${total - done}.`
        : done
          ? `${base} The completed results could not be saved in this browser.`
          : base
    );
  }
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
  if (picked.docs.length > 120) return showRunError("At most 120 documents per run.");
  if (!picked.questionnaire && !lines.length) return showRunError("Add a questionnaire file or type at least one question.");
  if (lines.length > MAX_RUN_QUESTIONS) return showRunError(`At most ${MAX_RUN_QUESTIONS} questions per run.`);

  const context = document.getElementById("customer-context").value.trim();
  const dates = Object.fromEntries(picked.docs.filter((d) => d.date).map((d) => [d.file.name, d.date]));
  const qFile = picked.questionnaire;
  const qExt = qFile ? (qFile.name.match(/\.[^.]+$/) || [""])[0].toLowerCase() : "";
  const form = new FormData();
  picked.docs.forEach((d) => form.append("documents", d.file, d.file.name));
  if (qFile) form.append("questionnaire", qFile, qFile.name);
  if (lines.length) form.append("questions", lines.join("\n"));
  if (Object.keys(dates).length) form.append("document_dates", JSON.stringify(dates));

  const today = api.todayIso();
  const meta = {
    name: defaultProjectName(today),
    today,
    model: API.model,
    docCount: picked.docs.length,
    docNames: picked.docs.map((d) => d.file.name),
    documentDates: dates,
    customerContext: context,
    questionnaire: qFile ? { name: qFile.name, xlsx: qExt === ".xlsx" || qExt === ".xlsm" } : null,
  };
  const files = { docs: picked.docs.map((d) => d.file), questionnaire: qFile || null };

  liveJob = null;
  const ctrl = new AbortController();
  running = true;
  syncApiUi();
  liveAbort = ctrl;
  const cancel = document.getElementById("cancel-btn");
  if (cancel) {
    cancel.hidden = false;
    cancel.onclick = () => ctrl.abort();
  }
  const steps = [...document.querySelectorAll("#stages .stage")];
  const btnBase = "Run live check";
  btn.disabled = true;
  btn.innerHTML = `<span class="spinner" aria-hidden="true"></span>Reading documents and questions…`;
  setStepState(steps[0], "active", "Reading");
  syncJobUi();

  try {
    const prep = await api.prepare(form, ctrl.signal);
    if (!prep || !Array.isArray(prep.items) || !prep.items.length || !Array.isArray(prep.sections) || !prep.sections.length) {
      throw new Error("The live API returned no questions or no sections.");
    }
    setStepState(steps[0], "done");
    setStepState(steps[1], "done");
    liveJob = {
      items: prep.items,
      sections: prep.sections,
      results: [],
      usage: { calls: 0, prompt_tokens: 0, completion_tokens: 0, est_cost_usd: 0 },
      meta,
      files,
      savedProjectId: null,
    };
    setProgress(0, prep.items.length, { checking: true });
    await continueJob(btn, liveJob, ctrl, steps, btnBase);
  } catch (err) {
    steps.forEach((el) => setStepState(el, "waiting"));
    showRunError(
      ctrl.signal.aborted
        ? "Cancelled before any question finished. Nothing was saved."
        : err.message
    );
  } finally {
    finishRunUi(btn, btnBase, cancel);
  }
}

async function retryLive() {
  if (running || !liveJob) return;
  if (API.status !== "up") {
    showRunError("The live API isn't reachable right now. Completed results are still saved as a project.");
    return;
  }
  showRunError("");
  const job = liveJob;
  const btn = document.getElementById("run-btn");
  const cancel = document.getElementById("cancel-btn");
  const steps = [...document.querySelectorAll("#stages .stage")];
  const ctrl = new AbortController();
  running = true;
  syncApiUi();
  liveAbort = ctrl;
  if (cancel) {
    cancel.hidden = false;
    cancel.onclick = () => ctrl.abort();
  }
  if (btn) btn.disabled = true;
  setStepState(steps[0], "done");
  setStepState(steps[1], "done");
  syncJobUi();
  try {
    await continueJob(btn, job, ctrl, steps, "Run live check");
  } finally {
    finishRunUi(btn, "Run live check", cancel);
  }
}

/* ---------- shared page helpers ---------- */

function runMeta() {
  const n = ITEMS.length;
  const module = RUN.moduleName ? `${RUN.moduleName} · ` : "Saved project · ";
  const cost = RUN.usage?.est_cost_usd;
  return `${esc(module)}${esc(RUN.name)} · ${n} question${n === 1 ? "" : "s"} · ${RUN.sections.length} sections · ${esc(shortModel(RUN.model))} · ${esc(RUN.today)}${
    typeof cost === "number" ? ` · $${cost.toFixed(3)}` : ""
  }`;
}

function pageHead(title, extra = "", action = "") {
  return `<header class="page-head page-head-row">
    <div>
      <h1 class="page-title">${title}</h1>
      <p class="page-sub">${extra || runMeta()}</p>
    </div>
    ${action ? `<div class="page-head-side">${action}</div>` : ""}
  </header>`;
}

function isReviewed(id) {
  return !!(reviews[id] && reviews[id].length);
}

function readyItems() {
  return ITEMS.filter((it) => latestReview(it.id)?.human_action === "ACCEPT");
}

function bindPageActions() {
  document.querySelectorAll("[data-export-project]").forEach((el) =>
    el.addEventListener("click", () => exportProjectFile(el.dataset.exportProject))
  );
  document.querySelectorAll("[data-review-filter]").forEach((el) => {
    el.addEventListener("click", () => {
      state.filter = el.dataset.reviewFilter || "all";
      state.reviewed = el.dataset.reviewed || "all";
      state.selectedId = "";
    });
  });
}

/* ---------- overview ---------- */

function overviewHtml() {
  const c = summarize(ITEMS);
  const reviewed = reviewedIds().length;
  const unreviewed = ITEMS.length - reviewed;
  const blocked = c.CANNOT_CLAIM;
  const ready = readyItems().length;
  const next = ITEMS.find((it) => !isReviewed(it.id));
  let pointer;
  if (blocked) {
    pointer = `<strong>${blocked} claim${blocked === 1 ? " is" : "s are"} blocked.</strong><span>Review these first so no unsupported claim reaches the customer.</span>`;
  } else if (unreviewed) {
    pointer = `<strong>${unreviewed} answer${unreviewed === 1 ? " needs" : "s need"} your decision.</strong><span>Work through the inbox, then export the approved answers.</span>`;
  } else {
    pointer = `<strong>Review is complete.</strong><span>${ready} approved answer${ready === 1 ? " is" : "s are"} ready to send.</span>`;
  }
  const exportBtn = RUN.kind === "live" ? `<button class="btn btn-quiet btn-sm" type="button" data-export-project="${esc(RUN.id)}" title="Download this project as one file to share with a colleague">${icon("download")}Export project</button>` : "";
  return `<div class="page overview-page">
    ${pageHead("Overview", runMeta(), `${exportBtn}<a class="btn btn-primary" href="#/review${next ? `/${encodeURIComponent(next.id)}` : ""}">${unreviewed ? "Continue review" : "Open review"}${icon("chevron-right")}</a>`)}
    ${importNoticeHtml()}
    <section class="next-step" aria-label="What to do first">
      <span class="next-step-icon" aria-hidden="true">${icon(blocked ? "alert" : "check")}</span>
      <div><span class="eyebrow">What to do first</span><p>${pointer}</p></div>
      <a class="btn btn-quiet btn-sm" href="#/review" data-review-filter="${blocked ? "CANNOT_CLAIM" : "all"}" data-reviewed="${blocked ? "all" : "unreviewed"}">${blocked ? "Review blocked claims" : unreviewed ? "Open unreviewed" : "View answers"}</a>
    </section>
    <div class="overview-stats" aria-label="Verdict summary">
      ${[
        ["ANSWER", "Supported", "Verified quotes back the draft", "ok"],
        ["REVIEW", "Needs review", "A person must decide", "warn"],
        ["CANNOT_CLAIM", "Can't claim", "Blocked by the evidence", "stop"],
      ].map(([level, label, sub, cls]) => `<a class="overview-stat stat-${cls}" href="#/review" data-review-filter="${level}">
        <span class="stat-label"><span class="status-dot" aria-hidden="true"></span>${label}</span>
        <strong>${c[level]}</strong><span class="stat-sub">${sub}</span><span class="stat-link">View questions ${icon("chevron-right")}</span>
      </a>`).join("")}
    </div>
    <div class="overview-lower">
      <section class="overview-panel progress-panel">
        <div class="panel-head"><h2>Review progress</h2><span>${Math.round((reviewed / Math.max(1, ITEMS.length)) * 100)}%</span></div>
        <div class="big-progress" aria-label="${reviewed} of ${ITEMS.length} questions reviewed"><span style="transform:scaleX(${reviewed / Math.max(1, ITEMS.length)})"></span></div>
        <div class="progress-numbers"><strong>${reviewed} reviewed</strong><span>${unreviewed} remaining</span></div>
        <p>${ready} approved and ready to export. Approving a question moves you to the next open item.</p>
        <a class="text-link" href="#/export">Go to export ${icon("chevron-right")}</a>
      </section>
      <section class="overview-panel run-panel">
        <div class="panel-head"><h2>This check</h2><span class="run-kind">${RUN.kind === "live" ? "Live run" : "Recorded run"}</span></div>
        <dl class="run-facts">
          ${RUN.kind === "live" ? `<div><dt>Project</dt><dd>${esc(RUN.name)}</dd></div>` : `<div><dt>Module</dt><dd>${esc(RUN.moduleName || "Customer questionnaire")}</dd></div>`}
          <div><dt>Customer context</dt><dd>${esc(RUN.customerContext || "Not provided")}</dd></div>
          <div><dt>Evidence</dt><dd>${RUN.docCount || new Set(RUN.sections.map((s) => s.doc_id)).size} documents · ${RUN.sections.length} sections</dd></div>
          <div><dt>Checked on</dt><dd>${esc(RUN.today)}</dd></div>
        </dl>
        <a class="text-link" href="#/documents">Inspect source documents ${icon("chevron-right")}</a>
      </section>
    </div>
    ${RUN.kind === "live" ? activityHtml() : ""}
  </div>`;
}

function importNoticeHtml() {
  const imp = RUN?.kind === "live" ? RUN.imported : null;
  if (!imp) return "";
  return `<section class="import-notice" role="note">
    <span class="import-notice-ico" aria-hidden="true">${icon("upload")}</span>
    <div><strong>Imported project</strong>
      <p>Exported by ${esc(imp.from || "Unknown")} on ${esc(formatWhen(imp.exportedAt))} · imported by ${esc(imp.by || "Unknown")} on ${esc(formatWhen(imp.at))}. Verdicts and quotes were checked again against the sections in the file. Approvals from the file did not enter your approved-answer library.</p>
    </div>
  </section>`;
}

function activityHtml() {
  const list = TRAIL.slice(-6).reverse();
  return `<section class="overview-panel overview-activity" aria-label="Recent activity">
    <div class="panel-head"><h2>Recent activity</h2><span>${TRAIL.length} trail event${TRAIL.length === 1 ? "" : "s"} in this project</span></div>
    ${
      list.length
        ? `<ul class="activity-list">${list
            .map(
              (e) => `<li><span class="trail-dot t-${esc(e.type)}" aria-hidden="true"></span><div><div class="activity-top"><strong>${esc(TRAIL_LABELS[e.type] || e.type)}</strong><a class="mono" href="#/review/${encodeURIComponent(e.itemId)}">${esc(e.itemId)}</a></div><div class="activity-meta">${esc(e.by || "Unknown")} · ${esc(formatWhen(e.at))}${e.meta ? ` · ${esc(e.meta)}` : ""}</div></div></li>`
            )
            .join("")}</ul>`
        : `<p class="muted small activity-empty">No decisions yet. Approvals, edits, confirmations and restores appear here with who made them and when.</p>`
    }
  </section>`;
}

/* ---------- review inbox ---------- */

function filteredItems() {
  return ITEMS.filter((it) => {
    if (state.filter !== "all" && it.level !== state.filter) return false;
    if (state.reviewed === "unreviewed" && isReviewed(it.id)) return false;
    if (state.reviewed === "reviewed" && !isReviewed(it.id)) return false;
    return true;
  });
}

function reviewListItem(it, selected) {
  const rev = latestReview(it.id);
  return `<a class="inbox-row v-${VERDICTS[it.level]?.cls || ""}${selected ? " is-selected" : ""}" href="#/review/${encodeURIComponent(it.id)}"${selected ? ' aria-current="true"' : ""}>
    <span class="inbox-row-top"><span class="mono">${esc(it.id)}</span>${rev ? `<span class="review-state is-${ACTION_CLASS[rev.human_action]}">${esc(ACTION_LABELS[rev.human_action])}</span>` : `<span class="unread-dot"><span class="sr-only">Unreviewed</span></span>`}</span>
    <span class="inbox-question">${esc(it.text)}</span>
    <span class="inbox-row-bottom">${verdict(it.level)}${rechecks[it.id] ? `<span class="recheck-mini">Re-checked</span>` : ""}</span>
  </a>`;
}

function sourcesHtml(it) {
  const map = sectionsFor(it);
  const groups = citationGroups(it);
  const body = groups.length
    ? `<div class="src-list" id="src-list">${groups.map((g) => sourceDocHtml(g, map)).join("")}</div>`
    : `<div class="src-list" id="src-list"><div class="srcbox-empty"><strong>No source section is cited.</strong> Nothing in the documents backs this item, so it was routed to a person instead of answered.</div></div>`;
  return `<aside class="sources-pane" aria-label="Evidence for ${esc(it.id)}">
    <div class="srcbox">
      <div class="srcbox-head"><h2>Evidence</h2><span class="srcbox-count">${groups.length} section${groups.length === 1 ? "" : "s"}</span></div>
      ${body}
      ${groups.length ? `<p class="srcbox-note">Highlights are exact quotes, matched word for word by code.</p>` : ""}
    </div>
  </aside>`;
}

function historyHtml(id) {
  const list = (reviews[id] || []).slice().reverse();
  if (!list.length) return `<p class="muted small">No decisions recorded yet.</p>`;
  return `<ul class="history">${list.map((e) => `<li class="h-${ACTION_CLASS[e.human_action] || "edit"}">
    <div class="h-top"><span class="h-act">${esc(ACTION_LABELS[e.human_action] || e.human_action)}</span><span class="mono muted">${esc(e.reviewer)} · ${esc(formatWhen(e.timestamp))}</span></div>
    <div class="h-answer">${e.final_answer ? esc(e.final_answer) : e.human_action === "REOPEN" ? "Approval withdrawn. Sent back for review." : "Rejected. No answer will be sent."}</div>
  </li>`).join("")}</ul>`;
}

function clip(text, max) {
  const s = String(text ?? "");
  return s.length > max ? `${s.slice(0, max - 1)}…` : s;
}

/** The review trail for one item in a saved project: every decision, confirmation and restore, with who and when. */
function trailHtml(itemId) {
  const list = TRAIL.filter((e) => e.itemId === itemId).slice().reverse();
  if (!list.length) return `<p class="muted small">No decisions recorded yet. Every approval, edit, rejection, confirmation and restore will be listed here with who made it and when.</p>`;
  return `<ol class="trail">${list
    .map(
      (e) => `<li class="trail-row">
        <span class="trail-dot t-${esc(e.type)}" aria-hidden="true"></span>
        <div class="trail-main">
          <div class="trail-top"><span class="trail-act">${esc(TRAIL_LABELS[e.type] || e.type)}</span><span class="trail-who">${esc(e.by || "Unknown")} · ${esc(formatWhen(e.at))}</span></div>
          ${e.meta ? `<div class="trail-meta">${esc(e.meta)}</div>` : ""}
          ${e.detail ? `<div class="trail-detail">${esc(e.detail)}</div>` : ""}
        </div>
      </li>`
    )
    .join("")}</ol>`;
}

/**
 * Reference card for a previously approved answer that closely matches this question.
 * Reference only: it never changes or upgrades the verdict this run produced.
 */
function libraryRefHtml(it) {
  if (RUN.kind !== "live") return "";
  const m = store.findLibraryMatch(it.text, LIBRARY, { excludeProjectId: RUN.id, excludeItemId: it.id });
  if (!m) return "";
  const e = m.entry;
  const stale = store.isOlderThan12Months(e.approvedAt);
  const different = e.level && e.level !== it.level;
  const cites = (e.citations || []).slice(0, 3);
  return `<section class="lib-ref${stale ? " is-stale" : ""}" aria-label="Previously approved answer">
    <div class="lib-ref-head">
      <span class="lib-ref-tag">${icon("library")}Previously approved</span>
      <span class="lib-ref-when">on ${esc(formatDate(e.approvedAt))} by <strong>${esc(e.approvedBy || "Unknown")}</strong></span>
    </div>
    ${stale ? `<p class="lib-ref-warn">${icon("clock")}<span>Approved more than 12 months ago. The evidence may have changed; check it again before reusing it.</span></p>` : ""}
    ${different ? `<p class="lib-ref-warn">${icon("alert")}<span>This run's verdict is different (${esc(VERDICTS[it.level]?.label || it.level)}). Treat the earlier answer as unverified until you review it.</span></p>` : ""}
    <p class="lib-ref-answer">${esc(e.answer)}</p>
    ${cites.length ? `<div class="lib-ref-cites">${cites.map((c) => `<div class="lib-ref-cite"><span class="mono">${esc(c.doc_id)} ${esc(c.section_id)}</span><span>“${esc(clip(c.quote, 180))}”</span></div>`).join("")}</div>` : ""}
    <p class="lib-ref-note">Reference only, from “${esc(e.sourceProject || "a saved project")}”. The verdict above comes from this run's documents and is not changed by the library.</p>
  </section>`;
}

function aloneContent(it) {
  const base = it.baseline || {};
  if (!base.level) return "";
  const same = base.level === it.level;
  return `<div class="model-alone"><h3>Model alone said ${verdict(base.level)}</h3>
    <p class="muted small">Same model and question, without code checks. ${same ? "It reached the same verdict." : "The evidence harness changed this verdict."}</p>
    <p class="alone-text">${esc(base.draft_answer || "")}</p></div>`;
}

function recheckBanner(it) {
  const rc = rechecks[it.id];
  if (!rc) return "";
  const a = rc.attestation;
  const attestCites = it.citations.filter((c) => /^ATTEST-/.test(c.doc_id)).length;
  const only = attestCites > 0 && attestCites === it.citations.length;
  const rests = attestCites === 0
    ? `The confirmation from <strong>${esc(a.attested_by)}</strong> was not enough to change what the documents show.`
    : `This result rests ${only ? "on" : "partly on"} the word of <strong>${esc(a.attested_by)}</strong>, given ${esc(a.date)}. Keep their confirmation with the deal file.`;
  return `<div class="recheck-banner"><div class="rb-top"><span class="rb-label">Re-checked with a confirmation</span><span class="rb-change">${verdict(rc.before.level)}<span aria-hidden="true">→</span>${verdict(it.level)}</span></div><p>${rests}</p><button type="button" class="link" id="undo-recheck">Restore original verdict</button></div>`;
}

function confirmHtml(it) {
  const original = RUN.items.find((x) => x.id === it.id) || it;
  if (original.level === "ANSWER" || !(original.ask_whom || original.ask_what)) return "";
  const who = original.ask_whom || "the owner";
  const prev = rechecks[it.id]?.attestation;
  return `<details class="confirm"><summary><span class="alone-chev" aria-hidden="true">${icon("chevron-right")}</span><span>${prev ? "Change confirmation and re-check" : `Got an answer from ${esc(who)}? Record it and re-check`}</span></summary>
    <div class="confirm-body"><p class="muted small">The same documents and this statement are checked again. Code verifies the quote and date, not whether the statement is true.</p>
      <label class="field-label" for="att-text">What they confirmed</label>
      <textarea id="att-text" rows="3" placeholder="${esc(original.ask_what ? "Answering: " + original.ask_what : "Their confirmation, in their words")}">${esc(prev?.text || "")}</textarea>
      <div class="confirm-row"><label><span class="field-label">Confirmed by</span><input type="text" id="att-by" placeholder="Name, role" value="${esc(prev?.attested_by || "")}" maxlength="80"></label><label><span class="field-label">On</span><input type="date" id="att-date" value="${esc(prev?.date || api.todayIso())}"></label></div>
      <div class="confirm-actions"><button class="btn btn-quiet btn-sm" type="button" id="recheck-btn" data-needs-api>Re-check ${esc(it.id)}</button><span class="small api-status" data-api-status></span></div>
      <div class="form-error" id="recheck-error" role="alert" hidden></div>
    </div></details>`;
}

const TOPIC_WORDS = { ai: "AI", mfa: "MFA", soc2: "SOC 2", dpa: "DPA" };
function topicLabel(topic) {
  return String(topic || "").split(/[-_\s]+/).filter(Boolean).map((w, i) => TOPIC_WORDS[w.toLowerCase()] || (i === 0 ? w.charAt(0).toUpperCase() + w.slice(1) : w)).join(" ");
}

function itemDetailHtml(it) {
  const v = VERDICTS[it.level] || { cls: "" };
  const { prose } = splitReason(it.reason);
  const attest = it.citations.filter((c) => /^ATTEST-/.test(c.doc_id)).length;
  const byPerson = rechecks[it.id] && attest > 0 && attest === it.citations.length;
  const who = rechecks[it.id]?.attestation.attested_by;
  const meaningText = byPerson && it.level === "ANSWER" ? `Supported by a confirmation from ${who}, not by a document. Approve only if you accept their word.` : "";
  const rev = latestReview(it.id);
  const checks = checkRows(it, sectionsFor(it));
  return `<div class="review-detail-inner">
    <header class="detail-head">
      <div class="item-chips"><span class="chip mono">${esc(it.id)}</span>${it.topic ? `<span class="chip">${esc(topicLabel(it.topic))}</span>` : ""}${rev ? `<span class="chip decision-chip">${esc(ACTION_LABELS[rev.human_action])} by ${esc(rev.reviewer)}</span>` : ""}</div>
      <h2 class="item-q">${esc(it.text)}</h2>
    </header>
    <div class="review-columns">
      <div class="answer-pane">
        ${recheckBanner(it)}
        <div class="vcard v-${v.cls}"><div class="vcard-body">${verdict(it.level, { meaning: true, meaningText })}</div></div>
        ${libraryRefHtml(it)}
        <section class="why-block"><h3>Why this verdict</h3><p>${esc(prose)}</p></section>
        <section class="answer-editor" aria-labelledby="reply-label">
          <div class="answer-editor-head"><div><h3 id="reply-label">Draft reply</h3><p>Edit the wording if needed, then approve.</p></div><button type="button" class="reply-copy" data-copy-reply>${icon("copy")}<span>Copy</span></button></div>
          <textarea id="final-answer" rows="8" spellcheck="true" aria-label="Final answer">${esc(rev?.final_answer ?? it.draft_answer ?? "")}</textarea>
          <div class="reviewer-line"><label for="reviewer-name">Reviewer</label><input type="text" id="reviewer-name" placeholder="Your name" value="${esc(getReviewerName())}" autocomplete="name" maxlength="60"><span>Saved in this browser</span></div>
          <div class="decision-actions">${
            rev?.human_action === "ACCEPT"
              ? `<button class="btn btn-quiet" type="button" data-action="EDIT">Save edit</button><button class="btn btn-quiet" type="button" data-action="REOPEN">${icon("undo")}Send back to review</button><button class="btn btn-reject" type="button" data-action="REJECT">Reject</button><span class="approved-inline">${icon("check")}Approved by ${esc(rev.reviewer)} · ${esc(formatWhen(rev.timestamp))}</span>`
              : `<button class="btn btn-approve" type="button" data-action="ACCEPT">Approve &amp; next <kbd>A</kbd></button><button class="btn btn-quiet" type="button" data-action="EDIT">Save edit</button><button class="btn btn-reject" type="button" data-action="REJECT">Reject</button>`
          }</div>
          <div id="review-flash" aria-live="polite"></div>
        </section>
        ${askHtml(it)}
        ${confirmHtml(it)}
        <details class="secondary-details"><summary><span class="alone-chev" aria-hidden="true">${icon("chevron-right")}</span><span>Code checks${it.flags.length ? ` and ${it.flags.length} flag${it.flags.length === 1 ? "" : "s"}` : ""}</span><span class="secondary-count">${checks.length}</span></summary><div class="secondary-body">
          ${checksHtml(checks)}
          ${it.flags.length ? `<ul class="flags">${it.flags.map((f) => `<li><span class="flag-ico" aria-hidden="true">${icon("alert")}</span><div><div class="flag-top"><span class="flag-name">${esc(FLAGS[f]?.label || f)}</span><code>${esc(f)}</code></div><div class="flag-desc">${esc(FLAGS[f]?.desc || "")}</div></div></li>`).join("")}</ul>` : ""}
          ${aloneContent(it)}
        </div></details>
        ${
          RUN.kind === "live"
            ? `<details class="secondary-details history-details trail-details" open><summary><span class="alone-chev" aria-hidden="true">${icon("chevron-right")}</span><span>Review trail</span><span class="secondary-count">${TRAIL.filter((e) => e.itemId === it.id).length}</span></summary><div class="secondary-body" id="review-trail">${trailHtml(it.id)}</div></details>`
            : `<details class="secondary-details history-details"><summary><span class="alone-chev" aria-hidden="true">${icon("chevron-right")}</span><span>Review history</span><span class="secondary-count">${(reviews[it.id] || []).length}</span></summary><div class="secondary-body" id="review-history">${historyHtml(it.id)}</div></details>`
        }
      </div>
      ${sourcesHtml(it)}
    </div>
  </div>`;
}

function reviewHtml(route) {
  const list = filteredItems();
  let selected = BY_ID[route.id] || BY_ID[state.selectedId];
  if (!selected || !list.some((it) => it.id === selected.id)) selected = list[0] || null;
  if (selected) state.selectedId = selected.id;
  const unreviewed = ITEMS.length - reviewedIds().length;
  return `<div class="review-page">
    <header class="review-titlebar"><div><h1 class="page-title">Review questions</h1><p>${unreviewed} unreviewed · ${readyItems().length} approved</p></div><span class="keyboard-note"><kbd>J</kbd><kbd>K</kbd> move <span>·</span> <kbd>A</kbd> approve <span>·</span> <kbd>E</kbd> edit</span></header>
    <div class="inbox">
      <aside class="inbox-list" aria-label="Question inbox">
        <div class="inbox-filters">
          <label><span class="sr-only">Filter by verdict</span><select id="verdict-filter"><option value="all">All verdicts</option><option value="REVIEW"${state.filter === "REVIEW" ? " selected" : ""}>Needs review</option><option value="CANNOT_CLAIM"${state.filter === "CANNOT_CLAIM" ? " selected" : ""}>Can't claim</option><option value="ANSWER"${state.filter === "ANSWER" ? " selected" : ""}>Supported</option></select></label>
          <label><span class="sr-only">Filter by reviewed state</span><select id="reviewed-filter"><option value="all">All states</option><option value="unreviewed"${state.reviewed === "unreviewed" ? " selected" : ""}>Unreviewed</option><option value="reviewed"${state.reviewed === "reviewed" ? " selected" : ""}>Reviewed</option></select></label>
        </div>
        <div class="inbox-count"><span>${list.length} question${list.length === 1 ? "" : "s"}</span><span>${unreviewed} open</span></div>
        <div class="inbox-rows">${list.length ? list.map((it) => reviewListItem(it, selected?.id === it.id)).join("") : `<div class="inbox-empty"><strong>No questions match.</strong><span>Change the filters to see more of this run.</span><button class="link" id="clear-filters" type="button">Clear filters</button></div>`}</div>
      </aside>
      <section class="review-detail" aria-label="Selected question">${selected ? itemDetailHtml(selected) : `<div class="detail-empty"><span>${icon("inbox")}</span><h2>Nothing to review here</h2><p>Clear the filters or choose another question.</p></div>`}</section>
    </div>
  </div>`;
}

function bindReview(it) {
  document.getElementById("verdict-filter")?.addEventListener("change", (e) => {
    state.filter = e.target.value;
    state.selectedId = "";
    location.hash = "#/review";
    render();
  });
  document.getElementById("reviewed-filter")?.addEventListener("change", (e) => {
    state.reviewed = e.target.value;
    state.selectedId = "";
    location.hash = "#/review";
    render();
  });
  document.getElementById("clear-filters")?.addEventListener("click", () => {
    state.filter = "all";
    state.reviewed = "all";
    state.selectedId = "";
    render();
  });
  if (!it) return;
  document.querySelectorAll(".decision-actions [data-action]").forEach((btn) => btn.addEventListener("click", () => doAction(btn.dataset.action, it)));
  const nameInput = document.getElementById("reviewer-name");
  nameInput?.addEventListener("change", () => {
    setReviewerName(nameInput.value.trim());
    renderSideFoot();
  });
  document.getElementById("recheck-btn")?.addEventListener("click", () => doRecheck(it));
  document.getElementById("undo-recheck")?.addEventListener("click", async () => {
    const reviewer = await requireReviewer();
    if (!reviewer) return;
    const rc = rechecks[it.id];
    const beforeLevel = it.level;
    delete rechecks[it.id];
    const original = RUN.items.find((x) => x.id === it.id) || it;
    ITEMS = ITEMS.map((x) => (x.id === it.id ? original : x));
    BY_ID[it.id] = original;
    if (RUN.kind === "live") {
      addTrail({
        type: "restore",
        itemId: it.id,
        by: reviewer,
        detail: `Verdict restored to ${VERDICTS[original.level]?.label || original.level} (was ${VERDICTS[beforeLevel]?.label || beforeLevel}).`,
        level: original.level,
        meta: rc?.attestation ? `Confirmation from ${rc.attestation.attested_by} on ${rc.attestation.date} withdrawn` : "",
      });
      try { await persistActive(); } catch (err) { console.warn("Evidence Check: save failed", err); }
    } else {
      writeJson(rechecksKey(RUN), rechecks);
    }
    toast(`Restored the original verdict for ${it.id}`);
    render();
  });
  document.querySelector("[data-copy-reply]")?.addEventListener("click", async (e) => {
    const btn = e.currentTarget;
    try {
      if (!(await copyText(document.getElementById("final-answer")?.value || it.draft_answer || ""))) throw new Error("copy failed");
      btn.classList.add("is-done");
      btn.querySelector("span").textContent = "Copied";
      toast("Reply copied");
      setTimeout(() => { if (document.body.contains(btn)) { btn.classList.remove("is-done"); btn.querySelector("span").textContent = "Copy"; } }, 1600);
    } catch { toast("Couldn't copy. Select the reply text and copy it.", false); }
  });
  syncApiUi();
}

async function doRecheck(it) {
  const errEl = document.getElementById("recheck-error");
  const showErr = (m) => { errEl.hidden = !m; errEl.textContent = m || ""; };
  showErr("");
  const text = document.getElementById("att-text").value.trim();
  const by = document.getElementById("att-by").value.trim();
  const date = document.getElementById("att-date").value;
  if (!text) return showErr("Paste what they confirmed.");
  if (!by) return showErr("Add who confirmed it. A confirmation without a name can't be relied on.");
  if (!/^\d{4}-\d{2}-\d{2}$/.test(date)) return showErr("Add the date they confirmed it.");
  const reviewer = await requireReviewer();
  if (!reviewer) return;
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
      result = await api.recheck({ documents: api.documentsFromSections(RUN.sections), question, customer_context: RUN.customerContext || null, attestation: { text, attested_by: by, date }, today: RUN.today });
    }
    const updated = { ...original, ...result };
    rechecks[it.id] = { item: updated, attestation: { text, attested_by: by, date }, before: { level: original.level, reason: original.reason }, at: new Date().toISOString() };
    if (RUN.kind === "live") {
      addTrail({
        type: "confirm",
        itemId: it.id,
        by: reviewer,
        detail: `Confirmed by ${by} on ${date}: “${clip(text, 400)}”`,
        meta: `Verdict ${VERDICTS[original.level]?.label || original.level} → ${VERDICTS[updated.level]?.label || updated.level}`,
        level: updated.level,
      });
      try { await persistActive(); } catch (err) { console.warn("Evidence Check: save failed", err); }
    } else {
      writeJson(rechecksKey(RUN), rechecks);
    }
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

async function doAction(action, it) {
  const reviewer = await requireReviewer();
  if (!reviewer) return;
  syncReviewerUi();
  const answerEl = document.getElementById("final-answer");
  const text = (answerEl?.value || "").trim();
  let final = null;
  if (action === "ACCEPT") final = text || it.draft_answer || null;
  if (action === "EDIT") {
    if (!text) { answerEl?.focus(); toast("Write the final answer, then press Save edit.", false); return; }
    final = text;
  }
  const entry = { item_id: it.id, agent_level: it.level, human_action: action, final_answer: final, reviewer, timestamp: new Date().toISOString() };
  const priorAccept = [...(reviews[it.id] || [])].reverse().find((e) => e.human_action === "ACCEPT") || null;
  reviews[it.id] = [...(reviews[it.id] || []), entry];

  if (RUN.kind === "live") {
    const detail =
      action === "ACCEPT" || action === "EDIT"
        ? final || ""
        : action === "REJECT"
          ? "No answer will be sent."
          : "Approval withdrawn. The answer is no longer ready to send.";
    addTrail({ type: action === "ACCEPT" ? "approve" : action.toLowerCase(), itemId: it.id, by: reviewer, at: entry.timestamp, detail, level: it.level });
    try {
      if (action === "ACCEPT") await libraryUpsertFromApproval(it, entry);
      else if (priorAccept) await libraryRemoveForApproval(RUN.id, it.id, priorAccept.timestamp);
      await persistActive();
    } catch (err) {
      console.warn("Evidence Check: save failed", err);
      toast("Couldn't save this decision to this browser's storage.", false);
    }
  } else {
    writeJson(reviewsKey(RUN), reviews);
  }

  const messages = {
    ACCEPT: `Approved ${it.id}. Ready to send.`,
    EDIT: `Edit saved for ${it.id}. Approve it when ready.`,
    REJECT: `Rejected ${it.id}. It will not be sent.`,
    REOPEN: `Sent ${it.id} back to review. Its approval was withdrawn.`,
  };
  toast(messages[action]);
  if (action === "ACCEPT") {
    const currentList = filteredItems();
    const idx = currentList.findIndex((x) => x.id === it.id);
    const next = [...currentList.slice(idx + 1), ...currentList.slice(0, idx)].find((x) => x.id !== it.id && !isReviewed(x.id));
    state.selectedId = next?.id || "";
    location.hash = next ? `#/review/${encodeURIComponent(next.id)}` : "#/review";
    render();
  } else {
    render();
  }
}

/* ---------- people to ask ---------- */

function peopleGroups() {
  const map = new Map();
  ITEMS.filter((it) => it.level !== "ANSWER" && !isReviewed(it.id)).forEach((it) => {
    const who = it.ask_whom || "Owner not assigned";
    if (!map.has(who)) map.set(who, []);
    map.get(who).push(it);
  });
  return [...map.entries()].map(([who, items]) => ({ who, items })).sort((a, b) => b.items.length - a.items.length || a.who.localeCompare(b.who));
}

function gapTags(it) {
  const tags = [...new Set([it.gap_type, ...(it.flags || [])].filter((f) => f === "MISSING_DOC" || f === "MISSING_CONTROL"))];
  return tags.map((f) => `<span class="gap-tag">${esc(FLAGS[f]?.label || f)}</span>`).join("");
}

function personCopyText(group) {
  return [`Questions for ${group.who}`, "", ...group.items.flatMap((it) => [`${it.id} — ${it.text}`, `Ask: ${it.ask_what || "Review this question and provide the missing evidence."}`, ""])].join("\n");
}

function peopleHtml() {
  const groups = peopleGroups();
  const open = groups.reduce((n, g) => n + g.items.length, 0);
  return `<div class="page people-page">
    ${pageHead("People to ask", `${groups.length} ${groups.length === 1 ? "person or team" : "people or teams"} · ${open} open item${open === 1 ? "" : "s"}`)}
    <p class="page-lede">Each person gets one focused list. Copy it into email or Slack, then record their answer on the question when it comes back.</p>
    <div class="people-grid">${groups.length ? groups.map((g, i) => {
      const initials = g.who.split(/\s+/).filter((w) => !["and", "the"].includes(w.toLowerCase())).slice(0, 2).map((w) => w[0]).join("").toUpperCase();
      return `<section class="person-card"><header class="person-head"><span class="person-avatar" aria-hidden="true">${esc(initials || "?")}</span><div><h2>${esc(g.who)}</h2><p>${g.items.length} open item${g.items.length === 1 ? "" : "s"}</p></div><button class="btn btn-quiet btn-sm" type="button" data-copy-person="${i}">${icon("copy")}Copy list</button></header><div class="person-items">${g.items.map((it) => `<article class="person-item"><div class="person-item-meta"><a class="mono" href="#/review/${encodeURIComponent(it.id)}">${esc(it.id)}</a>${gapTags(it)}${verdict(it.level)}</div><h3>${esc(it.text)}</h3><p>${esc(it.ask_what || "Review this question and provide the missing evidence.")}</p><a class="text-link" href="#/review/${encodeURIComponent(it.id)}">Open question ${icon("chevron-right")}</a></article>`).join("")}</div></section>`;
    }).join("") : `<div class="state empty-all"><strong>No one is waiting on you.</strong> Every open follow-up has been reviewed.</div>`}</div>
  </div>`;
}

function bindPeople() {
  document.querySelectorAll("[data-copy-person]").forEach((btn) => btn.addEventListener("click", async () => {
    const group = peopleGroups()[Number(btn.dataset.copyPerson)];
    try {
      if (!(await copyText(personCopyText(group)))) throw new Error("copy failed");
      btn.classList.add("is-copied");
      btn.innerHTML = `${icon("check")}Copied`;
      toast(`Copied ${group.items.length} question${group.items.length === 1 ? "" : "s"} for ${group.who}`);
    } catch { toast("Couldn't copy. Select the questions and copy them.", false); }
  }));
}

/* ---------- documents ---------- */

function documentGroups() {
  const map = new Map();
  RUN.sections.forEach((s) => {
    if (!map.has(s.doc_id)) map.set(s.doc_id, []);
    map.get(s.doc_id).push(s);
  });
  return [...map.entries()].map(([id, sections]) => {
    const first = sections[0];
    const title = String(first.title || id).split(" — ")[0];
    const dates = [...new Set(sections.map((s) => s.doc_date).filter(Boolean))].sort();
    const reviews = [...new Set(sections.map((s) => s.last_reviewed).filter(Boolean))].sort();
    return { id, sections, title, date: dates[dates.length - 1] || "", dateRange: dates.length > 1 ? `${dates[0]} – ${dates[dates.length - 1]}` : dates[0] || "Not recorded", lastReviewed: reviews[reviews.length - 1] || "", sourceType: first.source_type || "DOC" };
  }).sort((a, b) => a.title.localeCompare(b.title));
}

function olderThan12Months(date) {
  if (!date || !RUN.today) return false;
  const d = new Date(`${date}T00:00:00Z`);
  const today = new Date(`${RUN.today}T00:00:00Z`);
  if (Number.isNaN(d.getTime()) || Number.isNaN(today.getTime())) return false;
  const cutoff = new Date(today);
  cutoff.setUTCFullYear(cutoff.getUTCFullYear() - 1);
  return d < cutoff;
}

function sourceTypeLabel(type) {
  return { CONFIG: "Live configuration", HUMAN_ATTESTATION: "Human confirmation", DOC: "Document" }[type] || type;
}

function documentsHtml() {
  const docs = documentGroups();
  const old = docs.filter((d) => olderThan12Months(d.date)).length;
  const overdue = docs.filter((d) => olderThan12Months(d.lastReviewed)).length;
  return `<div class="page documents-page">
    ${pageHead("Documents", `${docs.length} source${docs.length === 1 ? "" : "s"} · ${RUN.sections.length} sections · ${old} older than 12 months`)}
    <div class="document-notice">${icon("clock")}<p><strong>Dates are part of the evidence.</strong> Documents older than 12 months are marked. A missing review date stays “Not recorded” rather than being assumed current.</p></div>
    <div class="document-table"><div class="document-table-head"><span>Source</span><span>Sections</span><span>Document date</span><span>Last reviewed</span><span></span></div>
      ${docs.map((d) => `<details class="document-row"><summary><span class="doc-name"><span class="doc-icon">${icon(d.sourceType === "CONFIG" ? "results" : "documents")}</span><span><strong title="${esc(d.title)}">${esc(d.title)}</strong><small>${esc(d.id)} · ${esc(sourceTypeLabel(d.sourceType))}</small></span></span><span class="doc-sections">${d.sections.length}</span><span class="doc-date">${esc(d.dateRange)}${olderThan12Months(d.date) ? `<span class="date-flag">Older than 12 months</span>` : ""}</span><span class="doc-date">${esc(d.lastReviewed || "Not recorded")}${olderThan12Months(d.lastReviewed) ? `<span class="date-flag">Review overdue</span>` : ""}</span><span class="doc-chevron">${icon("chevron-right")}</span></summary><div class="section-list">${d.sections.map((s) => `<div class="section-row"><span class="mono">${esc(s.section_id)}</span><span>${esc(String(s.title).split(" — ").slice(1).join(" — ") || s.title)}</span><span>${esc(s.doc_date || "No date")}</span><span>${esc(s.last_reviewed || "Not recorded")}</span></div>`).join("")}</div></details>`).join("")}
    </div>
    ${overdue ? `<p class="footnote">${overdue} document${overdue === 1 ? " has" : "s have"} a review date older than 12 months.</p>` : ""}
  </div>`;
}

/* ---------- export ---------- */

function exportCsv(approvedOnly = false) {
  if (!RUN) return;
  const source = approvedOnly ? readyItems() : ITEMS;
  if (approvedOnly && !source.length) return;
  const head = ["id", "question", "level", "final_answer", "citations", "flags", "ask_whom", "ask_what", "confirmed_by", "approved_by", "approved_at"];
  const rows = source.map((it) => {
    const rev = latestReview(it.id);
    const approved = rev && rev.human_action === "ACCEPT" ? rev : null;
    return [it.id, it.text, it.level, approvedOnly ? rev?.final_answer || "" : rev?.final_answer ?? it.draft_answer ?? "", it.citations.map((c) => `${c.doc_id} ${c.section_id}: ${c.quote}`).join(" | "), it.flags.join("; "), it.ask_whom || "", it.ask_what || "", rev ? `${rev.reviewer} (${rev.timestamp})` : rechecks[it.id] ? `${rechecks[it.id].attestation.attested_by} (${rechecks[it.id].attestation.date})` : "", approved ? approved.reviewer : "", approved ? approved.timestamp : ""];
  });
  const csv = [head, ...rows].map((r) => r.map((cell) => `"${String(cell).replaceAll('"', '""')}"`).join(",")).join("\r\n");
  const blob = new Blob(["\uFEFF" + csv], { type: "text/csv;charset=utf-8" });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = approvedOnly ? `evidence-check-approved-${RUN.today}.csv` : RUN.kind === "demo" ? `evidence-check-${RUN.id}-review.csv` : `evidence-check-${RUN.today}-review.csv`;
  document.body.appendChild(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
  toast(`Exported ${source.length} ${approvedOnly ? "approved" : "review"} item${source.length === 1 ? "" : "s"} to CSV`);
}

/* Filled questionnaire: the customer's own uploaded XLSX, with Status / Answer / Evidence / Ask
   written in beside the questions. The browser keeps the original file and posts it back with
   the results, so the API stores nothing. */

function xlsxExportState() {
  if (!RUN || RUN.kind !== "live") {
    return { ok: false, reason: "Available on a live run that used an uploaded XLSX questionnaire. The recorded demo exports CSV only." };
  }
  const q = RUN.questionnaire;
  if (!q || !q.name) return { ok: false, reason: "This live run used typed questions, not an uploaded questionnaire, so there is no workbook to fill in." };
  if (!q.xlsx) return { ok: false, reason: `The uploaded questionnaire (${q.name}) is not an XLSX file. Use the CSV export above.` };
  if (!LIVE_FILES || LIVE_FILES.runId !== RUN.id || !LIVE_FILES.questionnaire) {
    return { ok: false, reason: `The original ${q.name} was uploaded in an earlier browser session and is not kept on the server. Upload it again and re-run the check to download it filled in.` };
  }
  if (API.status !== "up") return { ok: false, reason: "The live API is not reachable, so the workbook cannot be filled in right now." };
  return { ok: true, name: q.name, reason: "" };
}

function exportRows() {
  return ITEMS.map((it) => {
    const rev = latestReview(it.id);
    return {
      id: it.id,
      level: it.level,
      draft_answer: it.draft_answer || "",
      citations: (it.citations || []).map((c) => ({ doc_id: c.doc_id, section_id: c.section_id, quote: c.quote })),
      ask_whom: it.ask_whom || "",
      ask_what: it.ask_what || "",
      review: rev ? { action: rev.human_action, final_answer: rev.final_answer || "", reviewer: rev.reviewer || "" } : null,
    };
  });
}

function xlsxExportHtml(ready) {
  const s = xlsxExportState();
  const title = s.ok ? esc(s.name) : "Filled questionnaire (.xlsx)";
  const body = s.ok
    ? `<p>The customer's own workbook with four columns added beside the questions: <strong>Status</strong> (Answer, Needs review, Cannot claim), <strong>Answer</strong>, <strong>Evidence</strong> (document, section and quote) and <strong>Ask</strong> (who to ask). Sheets, styles and other columns stay as the customer sent them; rows the check did not process stay blank. Approved answers are written as Answer; everything else is labelled, never sent as an unapproved claim.</p>`
    : `<p>${esc(s.reason)}</p>`;
  const btn = s.ok
    ? `<button class="btn btn-primary" id="export-xlsx-approved" type="button"${ready.length && !xlsxBusy ? "" : " disabled"}>${icon("download")}Download filled questionnaire (.xlsx)</button>`
    : "";
  return `<section class="export-hero export-xlsx${s.ok ? "" : " is-off"}" aria-label="Filled questionnaire">
    <div class="export-hero-top"><span class="export-icon export-icon-quiet">${icon("documents")}</span><div><span class="eyebrow">Customer's own questionnaire</span><h2>${title}</h2>${body}</div></div>
    ${btn}
  </section>`;
}

async function exportXlsx(mode) {
  const s = xlsxExportState();
  if (!s.ok || xlsxBusy) return;
  const file = LIVE_FILES.questionnaire;
  const form = new FormData();
  form.append("questionnaire", file, file.name);
  form.append("mode", mode);
  form.append("results", JSON.stringify(exportRows()));
  xlsxBusy = true;
  render();
  try {
    const blob = await api.exportXlsx(form);
    const ext = /\.xlsm$/i.test(file.name) ? ".xlsm" : ".xlsx";
    const download = `${file.name.replace(/\.[^.]+$/, "")} - Evidence Check${ext}`;
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = download;
    document.body.appendChild(a);
    a.click();
    a.remove();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
    toast(`Downloaded ${download}`);
  } catch (err) {
    toast(err.message, false);
  } finally {
    xlsxBusy = false;
    if (parseRoute().view === "export") render();
  }
}

function exportHtml() {
  const ready = readyItems();
  const unreviewed = ITEMS.length - reviewedIds().length;
  const rejected = ITEMS.filter((it) => latestReview(it.id)?.human_action === "REJECT").length;
  const xlsx = xlsxExportState();
  return `<div class="page export-page">
    ${pageHead("Export", "Only answers you approved are ready to send to the customer.")}
    <section class="export-hero"><div class="export-hero-top"><span class="export-icon">${icon("export")}</span><div><span class="eyebrow">Customer-ready file</span><h2>${ready.length} approved answer${ready.length === 1 ? "" : "s"}</h2><p>${unreviewed ? `${unreviewed} question${unreviewed === 1 ? " is" : "s are"} still unreviewed and will not be included.` : "Every question has a recorded decision."}${rejected ? ` ${rejected} rejected item${rejected === 1 ? " is" : "s are"} excluded.` : ""}</p></div></div><button class="btn btn-primary" id="export-approved" type="button"${ready.length ? "" : " disabled"}>${icon("download")}Export approved CSV</button></section>
    ${xlsxExportHtml(ready)}
    <div class="export-preview"><div class="panel-head"><h2>Ready to send</h2><span>${ready.length} of ${ITEMS.length}</span></div>${ready.length ? ready.map((it) => `<a class="export-row" href="#/review/${encodeURIComponent(it.id)}"><span class="mono">${esc(it.id)}</span><span><strong>${esc(it.text)}</strong><small>${esc(latestReview(it.id)?.final_answer || "")}</small></span><span class="approved-mark">${icon("check")}Approved</span></a>`).join("") : `<div class="export-empty"><span>${icon("inbox")}</span><h3>No approved answers yet</h3><p>Review a question and choose “Approve & next”. It will appear here, ready for the customer.</p><a class="btn btn-quiet" href="#/review">Open review</a></div>`}</div>
    <details class="audit-export"><summary><span class="alone-chev">${icon("chevron-right")}</span><span>Need the full working file?</span></summary><div><p>Export every verdict, draft, citation, flag, and review decision for internal audit. This file includes unapproved drafts and is not ready to send.</p><button class="btn btn-quiet btn-sm" id="export-all" type="button">${icon("download")}Export full review CSV</button>${
      xlsx.ok
        ? `<button class="btn btn-quiet btn-sm export-xlsx-all" id="export-xlsx-all" type="button"${xlsxBusy ? " disabled" : ""}>${icon("download")}Download filled questionnaire with all results</button><p class="export-xlsx-note">Same workbook, but every processed row is filled: approved answers as Answer, drafts as Needs review, blocked claims as Cannot claim. Not ready to send.</p>`
        : ""
    }</div></details>
  </div>`;
}

function bindExport() {
  document.getElementById("export-approved")?.addEventListener("click", () => exportCsv(true));
  document.getElementById("export-all")?.addEventListener("click", () => exportCsv(false));
  document.getElementById("export-xlsx-approved")?.addEventListener("click", () => exportXlsx("approved"));
  document.getElementById("export-xlsx-all")?.addEventListener("click", () => exportXlsx("all"));
}

/* ---------- projects (saved live runs) ---------- */

function projectCounts(p) {
  const items = (p.items || []).map((it) => p.rechecks?.[it.id]?.item || it);
  const revs = p.reviews || {};
  const reviewed = Object.keys(revs).filter((id) => Array.isArray(revs[id]) && revs[id].length).length;
  const approved = items.filter((it) => {
    const list = revs[it.id] || [];
    return list.length && list[list.length - 1].human_action === "ACCEPT";
  }).length;
  return { total: items.length, reviewed, approved };
}

function projectRowHtml(p) {
  const c = projectCounts(p);
  const active = RUN?.kind === "live" && RUN.id === p.id;
  const docs = p.docCount || new Set((p.sections || []).map((s) => s.doc_id)).size;
  const pct = Math.max(0, Math.min(1, c.total ? c.reviewed / c.total : 0));
  return `<article class="project-row${active ? " is-active" : ""}" data-project="${esc(p.id)}">
    <div class="project-main">
      <div class="project-name-row"><h2 class="project-name">${esc(p.name || "Untitled project")}</h2>${active ? `<span class="project-badge">Open now</span>` : ""}${p.imported ? `<span class="project-badge project-badge-imported">Imported</span>` : ""}</div>
      <p class="project-meta">${c.total} question${c.total === 1 ? "" : "s"} · ${docs} document${docs === 1 ? "" : "s"} · ${esc(shortModel(p.model || "") || "model not recorded")} · created ${esc(formatDate(p.createdAt || p.today))} · updated ${esc(formatWhen(p.updatedAt || p.createdAt || p.today))}${p.imported ? ` · imported from ${esc(p.imported.from || "Unknown")} on ${esc(formatWhen(p.imported.at))}` : ""}</p>
      <div class="project-progress">
        <span class="project-bar" aria-hidden="true"><span style="transform:scaleX(${pct})"></span></span>
        <span class="project-progress-text">${c.reviewed} of ${c.total} reviewed · ${c.approved} approved</span>
      </div>
    </div>
    <div class="project-actions">
      <button class="btn ${active ? "btn-quiet" : "btn-primary"} btn-sm" type="button" data-project-open="${esc(p.id)}">Open</button>
      <button class="icon-btn" type="button" data-project-export="${esc(p.id)}" aria-label="Export ${esc(p.name || "project")} as a file" title="Export project (includes document text)">${icon("download")}</button>
      <button class="icon-btn" type="button" data-project-rename="${esc(p.id)}" aria-label="Rename ${esc(p.name || "project")}" title="Rename">${icon("edit")}</button>
      <button class="icon-btn" type="button" data-project-delete="${esc(p.id)}" aria-label="Delete ${esc(p.name || "project")}" title="Delete">${icon("trash")}</button>
    </div>
  </article>`;
}

function projectsHtml() {
  return `<div class="page projects-page">
    ${pageHead("Projects", `${PROJECTS.length} saved project${PROJECTS.length === 1 ? "" : "s"} · stored only in this browser`, `<label class="btn btn-quiet btn-sm file-btn">${icon("upload")}Import project<input type="file" id="project-import" accept=".json,application/json" class="sr-only"></label><a class="btn btn-primary btn-sm" href="#/start" data-source="live">${icon("plus")}New check</a>`)}
    <p class="page-lede">Every live check is saved here with its answers, decisions, confirmations and review trail. Reopen one to pick up where you left off, or rename and delete it. To hand a project to a colleague (for example Legal), export it as a file; they import it in their browser and continue the review with the trail intact.</p>
    <div class="form-error" id="projects-error" role="alert" hidden></div>
    <div class="project-list">${
      PROJECTS.length
        ? PROJECTS.map(projectRowHtml).join("")
        : `<div class="state empty-card"><strong>No saved projects yet.</strong><span>Run a live check on your own documents and it is saved here automatically, with your progress. The recorded demos below stay available in the workspace switcher and are never saved as projects.</span><a class="btn btn-quiet btn-sm" href="#/start" data-source="live">Start a live check</a></div>`
    }</div>
    <p class="footnote">Projects live in this browser only. Uploaded files are not stored: a project keeps the extracted sections, answers, decisions and trail, so reopening it does not need the original files. An exported project file contains your document text, answers, decisions and review trail, so share it only with people who may see those documents. Importing a project never adds its approvals to your approved-answer library.</p>
  </div>`;
}

function bindProjects() {
  document.querySelectorAll("[data-project-open]").forEach((b) =>
    b.addEventListener("click", () => {
      const p = PROJECTS.find((x) => x.id === b.dataset.projectOpen);
      if (p) openRun(projectRun(p));
    })
  );
  document.querySelectorAll("[data-project-rename]").forEach((b) => b.addEventListener("click", () => renameProjectModal(b.dataset.projectRename)));
  document.querySelectorAll("[data-project-delete]").forEach((b) => b.addEventListener("click", () => deleteProjectModal(b.dataset.projectDelete)));
  document.querySelectorAll("[data-project-export]").forEach((b) => b.addEventListener("click", () => exportProjectFile(b.dataset.projectExport)));
  document.getElementById("project-import")?.addEventListener("change", (e) => importProjectFile(e.target.files?.[0], e.target));
}

function projectFileName(name) {
  const base = String(name || "project")
    .trim()
    .replace(/[\\/:*?"<>|\u0000-\u001f]+/g, "-")
    .replace(/\s+/g, " ")
    .replace(/^[.\s-]+|[.\s-]+$/g, "")
    .slice(0, 80);
  return `${base || "project"}.evidence-check.json`;
}

/** Download one project as a single file: items, sections, decisions, confirmations and trail. */
function exportProjectFile(id) {
  const rec = RUN?.kind === "live" && RUN.id === id ? projectRecord() : PROJECTS.find((p) => p.id === id);
  if (!rec) return;
  downloadJson(projectFileName(rec.name), store.projectExport(rec, getReviewerName().trim()));
  toast("Exported project file. It contains your document text, answers, decisions and trail.");
}

async function importProjectFile(file, inputEl) {
  const showErr = (m) => {
    const el = document.getElementById("projects-error");
    if (el) {
      el.hidden = !m;
      el.textContent = m || "";
    }
  };
  showErr("");
  try {
    if (!file) return;
    if (file.size > store.PROJECT_IMPORT_MAX_BYTES) {
      throw new Error(`That file is larger than ${store.PROJECT_IMPORT_MAX_BYTES / (1024 * 1024)} MB, which is more than a project file can be.`);
    }
    const text = await file.text();
    let data;
    try {
      data = JSON.parse(text);
    } catch {
      throw new Error("That file is not valid JSON.");
    }
    const importer = (await requireReviewer()) || getReviewerName().trim();
    const { project } = store.validateProjectImport(data, { importedBy: importer || "Unknown" });
    await store.put("projects", project);
    PROJECTS = [project, ...PROJECTS.filter((p) => p.id !== project.id)];
    PROJECTS.sort((a, b) => String(b.updatedAt || "").localeCompare(String(a.updatedAt || "")));
    render();
    toast(`Imported “${project.name}” from ${project.imported.from}. Approvals from the file stay out of your approved-answer library.`);
  } catch (err) {
    showErr(err.message || "Could not import that project file.");
    toast("Could not import that project file", false);
  } finally {
    if (inputEl) inputEl.value = "";
  }
}

async function renameProjectModal(id) {
  const p = PROJECTS.find((x) => x.id === id);
  if (!p) return;
  const next = await openModal({
    title: "Rename project",
    body: `<label class="field-label" for="modal-project-name">Project name</label><input type="text" id="modal-project-name" maxlength="80" value="${esc(p.name || "")}">`,
    confirmLabel: "Save name",
    onConfirm: async (modal) => {
      const name = modal.querySelector("#modal-project-name").value.trim();
      const err = modal.querySelector("#modal-error");
      if (!name) {
        err.hidden = false;
        err.textContent = "Give the project a name.";
        return false;
      }
      try {
        await renameProject(id, name);
      } catch (err2) {
        err.hidden = false;
        err.textContent = "Couldn't save the new name in this browser.";
        return false;
      }
      return name;
    },
  });
  if (next) {
    render();
    toast(`Renamed to “${next}”`);
  }
}

async function deleteProjectModal(id) {
  const p = PROJECTS.find((x) => x.id === id);
  if (!p) return;
  const ok = await confirmModal({
    title: "Delete project?",
    text: `“${p.name}” and its answers, decisions, confirmations and review trail will be removed from this browser. Answers already in the approved library are kept. This cannot be undone.`,
    confirmLabel: "Delete project",
    danger: true,
  });
  if (!ok) return;
  try {
    await deleteProject(id);
  } catch (err) {
    toast("Couldn't delete the project from this browser's storage.", false);
    return;
  }
  render();
  toast(`Deleted “${p.name}”`);
}

/* ---------- approved-answer library ---------- */

function libSorted() {
  return LIBRARY.slice().sort((a, b) => String(b.approvedAt || "").localeCompare(String(a.approvedAt || "")));
}

function libFiltered(query) {
  const q = String(query || "").trim().toLowerCase();
  const list = libSorted();
  if (!q) return list;
  return list.filter((e) =>
    [e.question, e.answer, e.approvedBy, e.sourceProject, ...(e.citations || []).map((c) => `${c.doc_id} ${c.section_id} ${c.quote}`)]
      .join(" ")
      .toLowerCase()
      .includes(q)
  );
}

function libCardHtml(e) {
  const stale = store.isOlderThan12Months(e.approvedAt);
  const cites = e.citations || [];
  return `<article class="lib-card" data-lib-id="${esc(e.id)}">
    <div class="lib-card-head">
      <h2 class="lib-q">${esc(e.question)}</h2>
      <button type="button" class="icon-btn lib-del" data-lib-del="${esc(e.id)}" aria-label="Delete this library entry" title="Delete">${icon("trash")}</button>
    </div>
    <div class="lib-meta">
      <span>Approved ${esc(formatWhen(e.approvedAt))} by <strong>${esc(e.approvedBy || "Unknown")}</strong></span>
      <span class="lib-src">${esc(e.sourceProject || "Imported")}</span>
      ${stale ? `<span class="lib-stale">${icon("clock")}Older than 12 months</span>` : ""}
      ${e.imported ? `<span class="lib-imported">Imported</span>` : ""}
    </div>
    <p class="lib-answer">${esc(e.answer)}</p>
    ${cites.length ? `<div class="lib-cites">${cites.map((c) => `<div class="lib-cite"><span class="mono">${esc(c.doc_id)} ${esc(c.section_id)}</span><span>“${esc(c.quote)}”</span></div>`).join("")}</div>` : `<p class="muted small">No citations recorded for this entry.</p>`}
  </article>`;
}

function libraryHtml() {
  const stale = LIBRARY.filter((e) => store.isOlderThan12Months(e.approvedAt)).length;
  return `<div class="page lib-page">
    ${pageHead(
      "Approved library",
      `${LIBRARY.length} approved answer${LIBRARY.length === 1 ? "" : "s"}${stale ? ` · ${stale} older than 12 months` : ""} · saved only in this browser`,
      `<button class="btn btn-quiet btn-sm" type="button" id="lib-export"${LIBRARY.length ? "" : " disabled"}>${icon("download")}Export JSON</button><label class="btn btn-quiet btn-sm file-btn">${icon("upload")}Import JSON<input type="file" id="lib-import" accept=".json,application/json" class="sr-only"></label>`
    )}
    <p class="page-lede">Answers you approved in saved projects. When a new check asks a close match, the earlier answer appears beside the new verdict as a reference. It never overrides the verdict, because the evidence may have changed since.</p>
    <div class="lib-toolbar">
      <div class="lib-search-wrap">${icon("search")}<input type="text" id="lib-search" placeholder="Search questions, answers, people, documents" value="${esc(state.libQuery || "")}" autocomplete="off" aria-label="Search the approved library"></div>
      <span class="lib-count" id="lib-count"></span>
    </div>
    <div class="form-error" id="lib-error" role="alert" hidden></div>
    <div class="lib-list" id="lib-list"></div>
  </div>`;
}

function renderLibList() {
  const listEl = document.getElementById("lib-list");
  if (!listEl) return;
  const list = libFiltered(state.libQuery);
  const count = document.getElementById("lib-count");
  if (count) count.textContent = `${list.length} of ${LIBRARY.length}`;
  listEl.innerHTML = list.length
    ? list.map(libCardHtml).join("")
    : LIBRARY.length
      ? `<div class="state empty-card"><strong>No entry matches “${esc(state.libQuery)}”.</strong><span>Try another word or clear the search.</span></div>`
      : `<div class="state empty-card"><strong>No approved answers yet.</strong><span>Approve a question in a saved live project and it appears here. Approvals made in the recorded demos stay out of the library.</span></div>`;
  listEl.querySelectorAll("[data-lib-del]").forEach((btn) => btn.addEventListener("click", () => deleteLibraryEntry(btn.dataset.libDel)));
}

function downloadJson(filename, value) {
  const blob = new Blob([JSON.stringify(value, null, 2)], { type: "application/json" });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

function exportLibrary() {
  if (!LIBRARY.length) return;
  const entries = libSorted().map((e) => ({
    id: e.id,
    question: e.question,
    answer: e.answer,
    citations: e.citations || [],
    approvedBy: e.approvedBy || "",
    approvedAt: e.approvedAt || "",
    sourceProject: e.sourceProject || "",
    itemId: e.itemId || "",
    level: e.level || "",
  }));
  downloadJson(`evidence-check-library-${api.todayIso()}.json`, store.libraryExport(entries));
  toast(`Exported ${entries.length} library entr${entries.length === 1 ? "y" : "ies"}`);
}

async function importLibraryFile(file, inputEl) {
  if (!file) return;
  const showErr = (m) => {
    const el = document.getElementById("lib-error");
    if (el) {
      el.hidden = !m;
      el.textContent = m || "";
    }
  };
  showErr("");
  try {
    if (file.size > 5 * 1024 * 1024) throw new Error("That file is larger than 5 MB, which is more than the library accepts.");
    const text = await file.text();
    let data;
    try {
      data = JSON.parse(text);
    } catch {
      throw new Error("That file is not valid JSON.");
    }
    const { entries, skipped, errors } = store.validateLibraryImport(data);
    let added = 0;
    let updated = 0;
    for (const entry of entries) {
      const existing = LIBRARY.find(
        (e) => e.questionNorm === entry.questionNorm && e.approvedAt === entry.approvedAt && e.approvedBy === entry.approvedBy && (e.sourceProject || "") === entry.sourceProject
      );
      const rec = existing ? { ...entry, id: existing.id, importedAt: existing.importedAt || entry.importedAt } : entry;
      await store.put("library", rec);
      if (existing) {
        LIBRARY[LIBRARY.indexOf(existing)] = rec;
        updated++;
      } else {
        LIBRARY.push(rec);
        added++;
      }
    }
    render();
    const total = added + updated;
    toast(`Imported ${total} entr${total === 1 ? "y" : "ies"}${skipped ? ` · ${skipped} skipped` : ""}`, total > 0 || !skipped);
    if (skipped) showErr(`Skipped ${skipped} invalid entr${skipped === 1 ? "y" : "ies"}${errors.length ? `: ${errors[0]}` : "."}`);
  } catch (err) {
    showErr(err.message || "Could not import that file.");
  } finally {
    if (inputEl) inputEl.value = "";
  }
}

async function deleteLibraryEntry(id) {
  const e = LIBRARY.find((x) => x.id === id);
  if (!e) return;
  const ok = await confirmModal({
    title: "Delete library entry?",
    text: `“${e.question}” approved by ${e.approvedBy || "Unknown"} will be removed from the library. Saved projects are not changed.`,
    confirmLabel: "Delete entry",
    danger: true,
  });
  if (!ok) return;
  try {
    await store.del("library", id);
  } catch (err) {
    toast("Couldn't delete the entry from this browser's storage.", false);
    return;
  }
  LIBRARY = LIBRARY.filter((x) => x.id !== id);
  render();
  toast("Deleted library entry");
}

function bindLibrary() {
  const search = document.getElementById("lib-search");
  search?.addEventListener("input", () => {
    state.libQuery = search.value;
    renderLibList();
  });
  document.getElementById("lib-export")?.addEventListener("click", exportLibrary);
  document.getElementById("lib-import")?.addEventListener("change", (e) => importLibraryFile(e.target.files?.[0], e.target));
  renderLibList();
}

/* ---------- workspace shell ---------- */

const VIEW_NAMES = { overview: "Overview", review: "Review", people: "People to ask", documents: "Documents", export: "Export", projects: "Projects", library: "Approved library", start: "New check" };
function crumbsHtml(route) {
  if (route.view === "review" && route.id) return `<a class="crumb-link" href="#/review">Review</a><span class="crumb-sep">/</span><span class="crumb-cur">${esc(route.id)}</span>`;
  if (route.view === "projects" || route.view === "library") return `<span class="crumb-cur">${VIEW_NAMES[route.view]}</span>`;
  return `<span class="crumb-cur">${VIEW_NAMES[route.view] || "Overview"}</span><span class="crumb-meta">${esc(RUN.name)}</span>`;
}

function reviewSequence() {
  const list = filteredItems();
  return list.length ? list : ITEMS;
}

function topItemNavHtml(route) {
  if (route.view !== "review") return "";
  const list = reviewSequence();
  const selected = BY_ID[route.id] || BY_ID[state.selectedId] || list[0];
  const idx = list.findIndex((x) => x.id === selected?.id);
  if (idx < 0) return "";
  return `<button class="icon-btn" type="button" data-step="-1" aria-label="Previous question" title="Previous question (K)"${idx > 0 ? "" : " disabled"}>${icon("chevron-left")}</button><span class="item-pos">${idx + 1} of ${list.length}</span><button class="icon-btn" type="button" data-step="1" aria-label="Next question" title="Next question (J)"${idx < list.length - 1 ? "" : " disabled"}>${icon("chevron-right")}</button>`;
}

function stepItem(dir) {
  const route = parseRoute();
  if (route.view !== "review") return;
  const list = reviewSequence();
  const selected = BY_ID[route.id] || BY_ID[state.selectedId] || list[0];
  const idx = list.findIndex((x) => x.id === selected?.id);
  const target = list[Math.max(0, Math.min(list.length - 1, idx + dir))];
  if (target && target.id !== selected?.id) {
    state.selectedId = target.id;
    location.hash = `#/review/${encodeURIComponent(target.id)}`;
  }
}

function availableRuns() {
  return [DEMO, VENDOR, ...PROJECTS.map(projectRun)].filter(Boolean);
}

function openRun(run) {
  activate(run);
  state.source = run.kind === "live" ? "live" : "demo";
  location.hash = "#/overview";
  render();
}

function renderRunCard() {
  const el = document.getElementById("side-run");
  if (!el || !RUN) return;
  const demos = [DEMO, VENDOR].filter(Boolean);
  const projects = PROJECTS.map(projectRun);
  const opt = (r) => `<option value="${esc(r.id)}"${r.id === RUN.id ? " selected" : ""}>${esc(r.kind === "live" ? r.name : `${r.moduleName} · ${r.name}`)}</option>`;
  const options = [
    `<optgroup label="Recorded demos">${demos.map(opt).join("")}</optgroup>`,
    projects.length ? `<optgroup label="Saved projects">${projects.map(opt).join("")}</optgroup>` : "",
  ].join("");
  const avatar = RUN.kind === "live" ? (String(RUN.name || "").trim().charAt(0).toUpperCase() || "P") : RUN.module === "vendor" ? "V" : "C";
  el.innerHTML = `<label class="workspace-label" for="run-switcher">Workspace</label><div class="run-select-wrap"><span class="run-avatar" aria-hidden="true">${esc(avatar)}</span><select id="run-switcher" aria-label="Switch workspace">${options}</select>${icon("chevron-right")}</div><div class="run-card-meta"><span>${RUN.kind === "live" ? "Saved project" : "Recorded run"}</span><span>${ITEMS.length} questions</span></div>`;
  document.getElementById("run-switcher")?.addEventListener("change", (e) => {
    const next = availableRuns().find((r) => r.id === e.target.value);
    if (!next || next.id === RUN.id) return;
    openRun(next);
  });
}

function renderChrome(route) {
  renderRunCard();
  renderSideFoot();
  document.getElementById("crumbs").innerHTML = crumbsHtml(route);
  const nav = document.getElementById("top-itemnav");
  nav.innerHTML = topItemNavHtml(route);
  nav.querySelectorAll("[data-step]").forEach((b) => b.addEventListener("click", () => stepItem(Number(b.dataset.step))));
  const unreviewed = ITEMS.length - reviewedIds().length;
  const reviewEl = document.getElementById("nav-review");
  reviewEl.hidden = !unreviewed;
  reviewEl.textContent = String(unreviewed);
  const people = peopleGroups().length;
  const peopleEl = document.getElementById("nav-people");
  peopleEl.hidden = !people;
  peopleEl.textContent = String(people);
  const ready = readyItems().length;
  const exportEl = document.getElementById("nav-export");
  exportEl.hidden = !ready;
  exportEl.textContent = String(ready);
  const projectsEl = document.getElementById("nav-projects");
  if (projectsEl) {
    projectsEl.hidden = !PROJECTS.length;
    projectsEl.textContent = String(PROJECTS.length);
  }
  const libraryEl = document.getElementById("nav-library");
  if (libraryEl) {
    libraryEl.hidden = !LIBRARY.length;
    libraryEl.textContent = String(LIBRARY.length);
  }
  document.title = `${route.view === "review" && route.id ? route.id : VIEW_NAMES[route.view] || "Overview"} · Evidence Check`;
}

/* ---------- router ---------- */

function parseRoute() {
  const raw = location.hash.replace(/^#\/?/, "");
  const [view, ...rest] = raw.split("/");
  const id = rest.length ? decodeURIComponent(rest.join("/")) : "";
  if (view === "overview" || view === "results") return { view: "overview" };
  if (view === "review") return { view: "review", id };
  if (view === "item" && id) return { view: "review", id };
  if (view === "people" || view === "gaps") return { view: "people" };
  if (view === "documents" || view === "export" || view === "projects" || view === "library") return { view };
  return { view: "start" };
}

function updateProgress() {
  const n = reviewedIds().length;
  const total = ITEMS.length;
  document.getElementById("progress-text").textContent = `${n} / ${total} reviewed`;
  document.getElementById("progress-fill").style.transform = `scaleX(${total ? n / total : 0})`;
}

function updateChrome(route) {
  const active = route.view;
  document.querySelectorAll("[data-nav]").forEach((a) => {
    if (a.dataset.nav === active) a.setAttribute("aria-current", "page");
    else a.removeAttribute("aria-current");
  });
  updateProgress();
}

function scrollFirstMark() {
  const list = document.getElementById("src-list");
  const mark = list?.querySelector("mark");
  if (!mark) return;
  const card = mark.closest(".src") || mark;
  const top = card.getBoundingClientRect().top - list.getBoundingClientRect().top + list.scrollTop - 11;
  if (top > 2) list.scrollTo({ top, behavior: "auto" });
}

let lastView = "";
function render() {
  const route = parseRoute();
  const root = document.getElementById("view");
  if (!root || !RUN) return;
  renderChrome(route);
  if (route.view === "overview") root.innerHTML = overviewHtml();
  else if (route.view === "review") {
    root.innerHTML = reviewHtml(route);
    const list = filteredItems();
    const it = BY_ID[route.id] || BY_ID[state.selectedId] || list[0];
    bindReview(it && list.some((x) => x.id === it.id) ? it : null);
  } else if (route.view === "people") {
    root.innerHTML = peopleHtml();
    bindPeople();
  } else if (route.view === "documents") root.innerHTML = documentsHtml();
  else if (route.view === "export") {
    root.innerHTML = exportHtml();
    bindExport();
  } else if (route.view === "projects") {
    root.innerHTML = projectsHtml();
    bindProjects();
  } else if (route.view === "library") {
    root.innerHTML = libraryHtml();
    bindLibrary();
  } else {
    root.innerHTML = startHtml();
    bindStart();
  }
  bindPageActions();
  const main = document.getElementById("main");
  if (main && route.view !== "review") main.scrollTop = 0;
  if (route.view !== lastView) {
    root.classList.remove("is-in");
    void root.offsetWidth;
    root.classList.add("is-in");
  }
  lastView = route.view;
  updateChrome(route);
  if (route.view === "review") requestAnimationFrame(scrollFirstMark);
}

function setMenu(open) {
  const shell = document.getElementById("shell");
  const scrim = document.getElementById("side-scrim");
  if (!shell || !scrim) return;
  shell.classList.toggle("is-menu", open);
  if (open) {
    scrim.hidden = false;
    requestAnimationFrame(() => scrim.classList.add("is-on"));
  } else {
    scrim.classList.remove("is-on");
    setTimeout(() => { if (!shell.classList.contains("is-menu")) scrim.hidden = true; }, 200);
  }
}

async function init() {
  document.getElementById("side-open")?.addEventListener("click", () => setMenu(true));
  document.getElementById("side-close")?.addEventListener("click", () => setMenu(false));
  document.getElementById("side-scrim")?.addEventListener("click", () => setMenu(false));
  document.querySelectorAll(".side-nav").forEach((nav) => nav.addEventListener("click", (e) => { if (e.target.closest("a")) setMenu(false); }));
  document.getElementById("open-local-data")?.addEventListener("click", openLocalDataModal);
  // Links that pre-select "Your documents" on the New check page.
  document.addEventListener("click", (e) => {
    const a = e.target.closest("[data-source]");
    if (a) state.source = a.dataset.source;
  });
  const root = document.getElementById("view");
  try {
    const [data, vendor] = await Promise.all([loadDemo(), loadVendorModule(), loadLocalData()]);
    DEMO = normalizeDemo(data);
    DEMO.raw = data;
    VENDOR = vendor;
  } catch (err) {
    root.innerHTML = `<div class="state"><strong>Could not load the demo data.</strong> ${esc(err.message)}. Open this page through a web server (for example <span class="mono">python -m http.server</span>) and reload.</div>`;
    return;
  }
  let activeId = "";
  try { activeId = localStorage.getItem(ACTIVE_KEY) || ""; } catch { /* ignore */ }
  activate(availableRuns().find((r) => r.id === activeId) || DEMO);
  state.source = RUN.kind === "live" ? "live" : "demo";
  if (!location.hash) history.replaceState(null, "", "#/start");
  window.addEventListener("hashchange", render);
  window.addEventListener("keydown", (e) => {
    const route = parseRoute();
    const typing = !!e.target.closest("input, textarea, select, [contenteditable='true']");
    if (e.key === "Escape") {
      if (document.getElementById("shell")?.classList.contains("is-menu")) return setMenu(false);
      if (route.view === "review" && route.id && !typing) location.hash = "#/review";
      return;
    }
    if (typing || e.metaKey || e.ctrlKey || e.altKey || route.view !== "review") return;
    if (["j", "k", "ArrowDown", "ArrowUp", "ArrowRight", "ArrowLeft"].includes(e.key)) {
      e.preventDefault();
      stepItem(["j", "ArrowDown", "ArrowRight"].includes(e.key) ? 1 : -1);
    } else if (e.key.toLowerCase() === "a") {
      e.preventDefault();
      const list = filteredItems();
      const it = BY_ID[route.id] || BY_ID[state.selectedId] || list[0];
      if (it) doAction("ACCEPT", it);
    } else if (e.key.toLowerCase() === "e") {
      e.preventDefault();
      document.getElementById("final-answer")?.focus();
    }
  });
  render();
  probeApi();
}

init();
