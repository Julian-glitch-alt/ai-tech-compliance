// Evidence Check app: hash-routed views (start, results, item, gaps).

import {
  VERDICTS,
  FLAGS,
  ACTION_LABELS,
  ACTION_CLASS,
  esc,
  icon,
  pill,
  splitReason,
  oneLine,
  formatWhen,
  shortModel,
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
  return Object.keys(reviews).filter((id) => Array.isArray(reviews[id]) && reviews[id].length);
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
  el.className = "toast";
  el.setAttribute("role", "status");
  el.innerHTML = `${icon(ok ? "check-circle" : "info")}<span>${esc(message)}</span>`;
  wrap.appendChild(el);
  setTimeout(() => {
    el.classList.add("out");
    setTimeout(() => el.remove(), 280);
  }, 3200);
}

/* ---------- start view ---------- */

function startHtml() {
  const ds = DATA.datasets[0];
  const stages = [
    {
      icon: "file-text",
      name: "Read the documents",
      desc: `${DATA.dataset.section_count} sections from ${DATA.dataset.doc_count} sources: policies, a config export, and prior answers.`,
    },
    {
      icon: "quote",
      name: "Draft answers with quotes",
      desc: `The model answers ${DATA.dataset.item_count} questions and must cite the exact sentence it relied on.`,
    },
    {
      icon: "code",
      name: "Verify quotes and apply rules",
      desc: "Code checks every quote word for word, then flags stale, narrow, or conflicting evidence.",
    },
    {
      icon: "user",
      name: "Review only what's flagged",
      desc: "Only answers a person must decide come to you, with who to ask and what to ask.",
    },
  ];
  return `
  <div class="page-head">
    <div>
      <h1>Run an evidence check</h1>
      <p class="sub">Pick the documents and questionnaire, then let the engine draft, verify, and sort every answer into one of three verdicts.</p>
    </div>
  </div>
  <div class="start-grid">
    <section class="card start-card" aria-label="Check setup">
      <div class="field">
        <div class="field-label"><span class="step-n">01</span>Dataset</div>
        <label class="dataset-option">
          <input type="radio" name="dataset" value="${esc(ds.id)}" checked>
          <span class="dataset-radio" aria-hidden="true"></span>
          <span>
            <span class="dataset-name">${esc(ds.name)} <span class="chip chip-soft">Only dataset in this demo</span></span>
            <span class="dataset-desc">${esc(ds.description)}</span>
            <span class="dataset-meta">${DATA.dataset.item_count} questions · ${DATA.dataset.section_count} sections · ${DATA.dataset.doc_count} sources · ${DATA.dataset.trap_count} traps</span>
          </span>
        </label>
      </div>
      <div class="field">
        <label class="field-label" for="customer-context"><span class="step-n">02</span>Who is asking?</label>
        <textarea id="customer-context" rows="3" placeholder="e.g. EU bank, procurement review">${esc(ds.customer_context_default)}</textarea>
        <p class="field-hint">This goes into the model prompt so drafts match the customer's context. It never changes what the code will verify.</p>
      </div>
      <div class="start-actions">
        <button class="btn btn-primary" id="run-btn" type="button">${icon("play")}<span>Run check</span></button>
        <a class="link-quiet" href="#/results">Skip to the recorded results</a>
      </div>
      <div class="start-note">
        ${icon("info")}
        <div><strong>Live runs use the Python engine; this hosted demo replays a recorded run.</strong> The verdicts, quotes, and drafts you are about to see were produced by the engine against the Kestrel Cloud dataset and saved in <span class="mono">runs/</span>.</div>
      </div>
    </section>
    <aside class="card pipeline-card" aria-label="Pipeline">
      <h2>What happens when you run</h2>
      <ol class="pipe-list" id="pipe-list">
        ${stages
          .map(
            (s) => `<li class="pipe-step" data-step>
              <span class="p-ico">${icon(s.icon)}</span>
              <div><div class="p-name">${esc(s.name)}</div><div class="p-desc">${esc(s.desc)}</div></div>
              <span class="p-state">Waiting</span>
            </li>`
          )
          .join("")}
      </ol>
      <div class="pipe-progress" aria-hidden="true"><span id="pipe-bar"></span></div>
    </aside>
  </div>`;
}

function setStepState(el, step) {
  const stateEl = el.querySelector(".p-state");
  el.classList.toggle("is-active", step === "active");
  el.classList.toggle("is-done", step === "done");
  if (step === "active") stateEl.innerHTML = `<span class="pipe-spinner" aria-label="Running"></span>`;
  else if (step === "done") stateEl.innerHTML = icon("check");
  else stateEl.textContent = "Waiting";
}

function bindStart() {
  const btn = document.getElementById("run-btn");
  if (!btn) return;
  btn.addEventListener("click", () => runCheck(btn));
}

async function runCheck(btn) {
  if (running) return;
  running = true;
  const steps = [...document.querySelectorAll("#pipe-list .pipe-step")];
  const bar = document.getElementById("pipe-bar");
  const durations = reduced ? [180, 180, 180, 180] : [700, 950, 800, 650];

  btn.disabled = true;
  btn.innerHTML = `<span class="pipe-spinner"></span><span>Running check…</span>`;

  for (let i = 0; i < steps.length; i++) {
    steps.forEach((el, j) => setStepState(el, j < i ? "done" : j === i ? "active" : "waiting"));
    bar.style.width = `${(i / steps.length) * 100}%`;
    await sleep(durations[i]);
    if (!document.body.contains(steps[i])) {
      running = false;
      return;
    }
  }
  steps.forEach((el) => setStepState(el, "done"));
  bar.style.width = "100%";
  await sleep(reduced ? 120 : 420);
  if (!document.body.contains(bar)) {
    running = false;
    return;
  }
  const c = DATA.summary.harness;
  toast(`Check complete: ${c.ANSWER} supported, ${c.REVIEW} need review, ${c.CANNOT_CLAIM} can't claim`);
  running = false;
  location.hash = "#/results";
}

/* ---------- results view ---------- */

function resultsHtml() {
  const c = DATA.summary.harness;
  const total = ITEMS.length;
  const attention = total - c.ANSWER;
  const tile = (lvl, cls, icoName, sub) => `
    <button class="summary-tile t-${cls}" type="button" data-level="${lvl}" aria-pressed="false">
      <span class="t-ico">${icon(icoName)}</span>
      <span class="t-body">
        <span class="t-num">${c[lvl]}</span>
        <span class="t-lbl">${VERDICTS[lvl].label}</span>
        <span class="t-sub">${sub}</span>
      </span>
    </button>`;
  return `
  <div class="page-head">
    <div>
      <h1>Results</h1>
      <p class="sub">${esc(DATA.dataset.name)} · ${total} questions checked against ${DATA.dataset.section_count} document sections. <span class="mono">${esc(shortModel(DATA.run.model))}</span>, recorded ${esc(DATA.run.today)}.</p>
    </div>
    <button class="btn btn-ghost btn-sm" id="export-csv" type="button">${icon("download")}Export CSV</button>
  </div>
  <div class="summary-tiles" role="group" aria-label="Filter by verdict">
    ${tile("ANSWER", "answer", "check-circle", "Send as drafted · ANSWER")}
    ${tile("REVIEW", "review", "alert-triangle", "A person decides · REVIEW")}
    ${tile("CANNOT_CLAIM", "cannot", "x-octagon", "Don't claim it · CANNOT_CLAIM")}
  </div>
  <div class="table-toolbar">
    <div class="filters" role="group" aria-label="Filter results">
      <button type="button" data-filter="all" aria-pressed="true">All <span class="count">${total}</span></button>
      <button type="button" data-filter="attention" aria-pressed="false">Needs attention <span class="count">${attention}</span></button>
    </div>
    <span class="page-head-sub" id="table-count" style="font-size:14px;color:var(--faint)"></span>
  </div>
  <div class="q-table">
    <div class="q-head" aria-hidden="true"><span>ID</span><span>Question</span><span>Verdict</span><span>Why</span><span></span></div>
    <div id="q-rows"></div>
  </div>`;
}

function filteredItems() {
  if (state.filter === "attention") return ITEMS.filter((it) => it.level !== "ANSWER");
  if (VERDICTS[state.filter]) return ITEMS.filter((it) => it.level === state.filter);
  return ITEMS;
}

function renderRows() {
  const rowsEl = document.getElementById("q-rows");
  if (!rowsEl) return;
  const list = filteredItems();
  if (!list.length) {
    rowsEl.innerHTML = `<div class="q-empty">No items match this filter.</div>`;
  } else {
    rowsEl.innerHTML = list
      .map((it, i) => {
        const rev = latestReview(it.id);
        return `<a class="q-row" href="#/item/${encodeURIComponent(it.id)}" style="--i:${i}">
          <span class="q-id">${esc(it.id)}${it.trap ? `<span class="trap">${esc(it.trap)}</span>` : ""}</span>
          <span class="q-text">${esc(it.text)}${rev ? `<span class="reviewed-tag">${icon("check")}${esc(ACTION_LABELS[rev.human_action])}</span>` : ""}</span>
          <span class="q-pill">${pill(it.level)}</span>
          <span class="q-why">${esc(oneLine(it.reason))}</span>
          <span class="q-go">${icon("chevron-right")}</span>
        </a>`;
      })
      .join("");
  }
  const count = document.getElementById("table-count");
  if (count) count.textContent = `Showing ${list.length} of ${ITEMS.length} items`;
  syncFilterButtons();
}

function syncFilterButtons() {
  document.querySelectorAll(".filters [data-filter]").forEach((b) => {
    b.setAttribute("aria-pressed", String(b.dataset.filter === state.filter));
  });
  document.querySelectorAll(".summary-tile[data-level]").forEach((b) => {
    b.setAttribute("aria-pressed", String(b.dataset.level === state.filter));
  });
}

function bindResults() {
  document.querySelectorAll(".filters [data-filter]").forEach((b) => {
    b.addEventListener("click", () => {
      state.filter = b.dataset.filter;
      renderRows();
    });
  });
  document.querySelectorAll(".summary-tile[data-level]").forEach((b) => {
    b.addEventListener("click", () => {
      const lvl = b.dataset.level;
      state.filter = state.filter === lvl ? "all" : lvl;
      renderRows();
    });
  });
  const exportBtn = document.getElementById("export-csv");
  if (exportBtn) exportBtn.addEventListener("click", exportCsv);
  renderRows();
}

function exportCsv() {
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

function sectionHasQuote(c) {
  const s = SECTIONS.get(`${c.doc_id}|${c.section_id}`);
  return !!s && s.text.includes(c.quote);
}

function highlight(text, quotes) {
  const ranges = [];
  const missing = [];
  quotes.forEach((q) => {
    let from = 0;
    let found = false;
    if (q) {
      while ((from = text.indexOf(q, from)) !== -1) {
        ranges.push([from, from + q.length]);
        from += q.length;
        found = true;
      }
    }
    if (!found) missing.push(q);
  });
  ranges.sort((a, b) => a[0] - b[0] || b[1] - a[1]);
  const merged = [];
  for (const r of ranges) {
    const last = merged[merged.length - 1];
    if (last && r[0] <= last[1]) last[1] = Math.max(last[1], r[1]);
    else merged.push([...r]);
  }
  let out = "";
  let pos = 0;
  for (const [a, b] of merged) {
    out += esc(text.slice(pos, a)) + "<mark>" + esc(text.slice(a, b)) + "</mark>";
    pos = b;
  }
  out += esc(text.slice(pos));
  return { html: out, missing };
}

function sourceHtml(it) {
  const groups = new Map();
  it.citations.forEach((c) => {
    const key = `${c.doc_id}|${c.section_id}`;
    if (!groups.has(key)) groups.set(key, { doc_id: c.doc_id, section_id: c.section_id, quotes: [], verified: true });
    const g = groups.get(key);
    g.quotes.push(c.quote);
    g.verified = g.verified && !!c.verified;
  });

  let body;
  if (!groups.size) {
    body = `<div class="source-empty">${icon("file-text")}<strong>No source section is cited</strong>Nothing in the documents backs this item, so it was routed to a person instead of answered.</div>`;
  } else {
    body = `<div class="source-list">${[...groups.values()]
      .map((g) => {
        const s = SECTIONS.get(`${g.doc_id}|${g.section_id}`);
        if (!s) {
          return `<div class="source-doc">
            <div class="source-doc-top">
              <div class="source-ref"><span class="doc-id">${esc(g.doc_id)}</span><span class="sec-id">${esc(g.section_id)}</span></div>
              <span class="verify-badge bad">${icon("x")}Quote not found</span>
            </div>
            <div class="source-title">This section is not in the document set.</div>
            <div class="source-text">${esc(g.quotes.join("\n\n"))}</div>
          </div>`;
        }
        const { html, missing } = highlight(s.text, g.quotes);
        const ok = missing.length === 0 && g.verified;
        const isConfig = s.source_type === "CONFIG";
        const isPrior = s.doc_id === "PRIOR";
        const stype = isConfig
          ? `<span class="stype stype-config">CONFIG</span>`
          : isPrior
            ? `<span class="stype stype-prior">PRIOR ANSWER</span>`
            : `<span class="stype">${esc(s.source_type)}</span>`;
        return `<div class="source-doc${isConfig ? " is-config" : ""}">
          <div class="source-doc-top">
            <div class="source-ref"><span class="doc-id">${esc(s.doc_id)}</span><span class="sec-id">${esc(s.section_id)}</span>${stype}</div>
            <span class="verify-badge ${ok ? "ok" : "bad"}">${icon(ok ? "check" : "x")}${ok ? "Verified by code" : "Quote not found"}</span>
          </div>
          <div class="source-title">${esc(s.title)}${s.doc_date ? ` · dated ${esc(s.doc_date)}` : ""}</div>
          <div class="source-text">${html}</div>
          ${missing.length ? `<div class="source-missing">${icon("x")}<span>Not found word for word: “${esc(missing[0])}”</span></div>` : ""}
        </div>`;
      })
      .join("")}</div>`;
  }

  return `<aside class="card source-card" aria-label="Source documents">
    <div class="source-head">
      <h2>${icon("file-text")}Source documents</h2>
      <span class="count">${groups.size} cited section${groups.size === 1 ? "" : "s"}</span>
    </div>
    ${body}
    <p class="source-foot">Highlighted text is the model's quote. Code matched each quote word for word against the stored document before setting the badge.</p>
  </aside>`;
}

function historyHtml(id) {
  const list = (reviews[id] || []).slice().reverse();
  if (!list.length) {
    return `<p class="history-empty">No reviews yet. Nothing is final until a person approves, edits, or rejects it.</p>`;
  }
  return `<ul class="history-list">${list
    .map(
      (e) => `<li class="history-item a-${esc(e.human_action)}">
        <span class="h-act">${esc(ACTION_LABELS[e.human_action] || e.human_action)}</span>
        <span><span class="h-who">${esc(e.reviewer)}</span> · <span class="h-when">${esc(formatWhen(e.timestamp))}</span></span>
        <div class="h-answer">${e.final_answer ? esc(e.final_answer) : "Rejected — no answer will be sent."}</div>
      </li>`
    )
    .join("")}</ul>`;
}

function aloneHtml(it) {
  const base = it.baseline || {};
  if (!base.level) return "";
  const same = base.level === it.level;
  return `<details class="alone-details">
    <summary>${icon("chevron-right", "chev")}<span>Model alone said:</span>${pill(base.level)}</summary>
    <div class="alone-body">
      <p class="alone-note">Same model, same question, plain prompt, no code checks. It returned <strong>${esc(VERDICTS[base.level]?.label || base.level)}</strong> (${esc(base.level)}). ${same ? "The harness reached the same verdict on this item." : "The harness changed this verdict."}</p>
      <p class="alone-text${same ? " is-clean" : ""}">${esc(base.draft_answer || "")}</p>
    </div>
  </details>`;
}

function itemHtml(it) {
  const v = VERDICTS[it.level];
  const downgraded = it.level !== "ANSWER";
  const { prose, checks } = splitReason(it.reason);
  const idx = ITEMS.findIndex((x) => x.id === it.id);
  const prev = ITEMS[idx - 1];
  const next = ITEMS[idx + 1];
  const found = it.citations.filter(sectionHasQuote).length;
  const hasAsk = it.level !== "ANSWER" && (it.ask_whom || it.ask_what);

  const askBox = hasAsk
    ? `<div class="ask-box">
        <span class="ask-ico">${icon("user")}</span>
        <div class="ask-title">Before this can be sent</div>
        <div class="ask-who"><span class="aw-k">Ask whom</span>${esc(it.ask_whom || "The owner of this area")}</div>
        <div class="ask-what"><span class="aw-k">Ask what</span>${esc(it.ask_what || "")}</div>
      </div>`
    : "";

  return `
  <div class="item-top">
    <a class="link-quiet" href="#/results">${icon("arrow-left")}All results</a>
    <div class="item-nav">
      ${prev ? `<a class="btn btn-ghost btn-sm" href="#/item/${encodeURIComponent(prev.id)}">Previous · ${esc(prev.id)}</a>` : ""}
      ${next ? `<a class="btn btn-ghost btn-sm" href="#/item/${encodeURIComponent(next.id)}">Next · ${esc(next.id)}</a>` : ""}
    </div>
  </div>
  <div class="item-grid">
    <div class="item-main">
      <article class="card item-card">
        <div class="item-meta">
          <span class="qid">${esc(it.id)}</span>
          <span class="chip">${esc(it.topic)}</span>
          ${it.trap ? `<span class="chip chip-soft"><strong>Trap ${esc(it.trap)}</strong></span>` : ""}
          ${it.holdout ? `<span class="chip">Holdout</span>` : ""}
        </div>
        <h1 class="item-q">${esc(it.text)}</h1>
        <div class="level-banner lv-${v.cls}">
          ${icon(v.icon, "lb-ico")}
          <div>
            <div class="lb-title">${v.label} <code>${v.code}</code></div>
            <div class="lb-meaning">${v.meaning}</div>
          </div>
        </div>
        <div class="block-label">Why</div>
        <p class="reason-text">${esc(prose)}</p>
        ${
          checks.length
            ? `<ul class="code-checks">${checks
                .map((c) => `<li>${icon("code")}<span class="cc-tag">Code check</span><span>${esc(c)}</span></li>`)
                .join("")}</ul>`
            : ""
        }
        ${
          it.flags.length
            ? `<div class="flags-row">${it.flags
                .map((f) => `<span class="chip chip-warn">${esc(FLAGS[f]?.label || f)} <code>${esc(f)}</code></span>`)
                .join("")}</div>`
            : ""
        }
        <div class="draft-box${downgraded ? " is-void" : ""}">
          <div class="block-label">AI draft
            ${downgraded ? `<span class="tag tag-blocked">blocked by code</span>` : `<span class="tag tag-ok">verified · ready to send</span>`}
          </div>
          <p class="draft-text">${esc(it.draft_answer || "")}</p>
          <div class="draft-foot">${
            it.citations.length
              ? `${found} of ${it.citations.length} cited quote${it.citations.length === 1 ? "" : "s"} matched word for word.`
              : "No quotes cited."
          } ${downgraded ? "Struck through because this wording is not cleared to send as drafted." : ""}</div>
        </div>
        ${askBox}
      </article>

      <article class="card review-card" id="review-card" aria-label="Your decision">
        <div class="block-label">Your decision</div>
        <div class="review-row">
          <label for="reviewer-name">Reviewer</label>
          <input type="text" id="reviewer-name" placeholder="Your name" value="${esc(getReviewerName())}" autocomplete="name" maxlength="60">
          <span class="hint" style="font-size:13px;color:var(--faint)">Reviews are saved in this browser only.</span>
        </div>
        <label class="sr-only" for="final-answer">Final answer</label>
        <textarea id="final-answer" rows="5" spellcheck="true">${esc(it.draft_answer || "")}</textarea>
        <div class="review-actions">
          <button class="btn btn-approve btn-sm" type="button" data-action="ACCEPT">${icon("check")}Approve</button>
          <button class="btn btn-edit btn-sm" type="button" data-action="EDIT">${icon("edit")}Edit</button>
          <button class="btn btn-reject btn-sm" type="button" data-action="REJECT">${icon("x")}Reject</button>
          <span class="hint">Approve sends the text above. Edit saves your changes as the final answer. Reject sends nothing.</span>
        </div>
        <div id="review-flash" aria-live="polite"></div>
        <div class="history">
          <h3>Review history</h3>
          <div id="review-history">${historyHtml(it.id)}</div>
        </div>
      </article>

      ${aloneHtml(it)}
    </div>
    ${sourceHtml(it)}
  </div>`;
}

function missingHtml(id) {
  return `<div class="error-state">
    <strong>No question called “${esc(id)}”</strong>
    This item is not in the recorded run. <a href="#/results" style="text-decoration:underline">Back to results</a>
  </div>`;
}

function bindItem(it) {
  document.querySelectorAll(".review-actions [data-action]").forEach((btn) => {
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
    toast("Add your name first — every review records who decided.", false);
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
      toast("Write the final answer, then press Edit to save it.", false);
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

  const flash = document.getElementById("review-flash");
  flash.innerHTML = `<div class="review-flash ${ACTION_CLASS[action]}">${icon(action === "REJECT" ? "x" : "check-circle")}<span>${esc(ACTION_LABELS[action])} by ${esc(reviewer)} · ${esc(formatWhen(entry.timestamp))}</span></div>`;
  document.getElementById("review-history").innerHTML = historyHtml(it.id);
  updateChip();

  const messages = {
    ACCEPT: `Approved — ${it.id} is ready to send`,
    EDIT: `Edit saved for ${it.id}`,
    REJECT: `Rejected — ${it.id} will not be sent`,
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
    out.push(`<div class="fix-entry">
      <div class="who">${esc(it.ask_whom || "Owner")}<span class="for">for ${esc(it.id)}</span></div>
      <div class="what">${esc(it.ask_what || "")}</div>
    </div>`);
  });
  return out.length
    ? out.join("")
    : `<div class="fix-entry"><div class="what">No single owner is named. Decide who owns this answer, then fix the source document so the question can be answered.</div></div>`;
}

function gapsHtml() {
  const groups = gapGroups();
  const blocked = new Set(ITEMS.filter((it) => it.level !== "ANSWER").map((it) => it.id)).size;
  const cards = groups
    .map(
      (g) => `<article class="gap-card">
        <div class="gap-count"><span class="n">${g.items.length}</span><span class="u">item${g.items.length === 1 ? "" : "s"} blocked</span></div>
        <div class="gap-main">
          <h2>${esc(g.meta.label)} <code>${esc(g.key)}</code></h2>
          <p class="gap-desc">${esc(g.meta.desc)}</p>
          <div class="gap-items">
            ${g.items
              .map(
                (it) => `<a class="gap-item" href="#/item/${encodeURIComponent(it.id)}"><span class="gid">${esc(it.id)}</span><span>${esc(it.text)}</span></a>`
              )
              .join("")}
          </div>
        </div>
        <div class="gap-fix">
          <div class="fix-label">${icon("user")}Suggested fix</div>
          ${fixEntries(g.items)}
        </div>
      </article>`
    )
    .join("");
  return `
  <div class="page-head">
    <div>
      <h1>Gaps</h1>
      <p class="sub">${blocked} of ${ITEMS.length} items can't be sent as drafted. Each gap is sorted by how many items it blocks, so the top one unblocks the most answers. The fix tells you who to ask and what to ask.</p>
    </div>
    <span class="pill pill-soft pill-lg">${groups.length} gap${groups.length === 1 ? "" : "s"} · ${blocked} item${blocked === 1 ? "" : "s"} blocked</span>
  </div>
  <div class="gaps-list">${cards || `<div class="gaps-empty">No gaps: every item is supported by a verified quote.</div>`}</div>`;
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

function updateChip() {
  const el = document.getElementById("progress-chip");
  if (!el) return;
  const n = reviewedIds().length;
  el.innerHTML = `${icon("check-circle")}<span>${n} of ${ITEMS.length} reviewed</span>`;
}

function updateChrome(route) {
  const active = route.view === "item" ? "results" : route.view;
  document.querySelectorAll("[data-nav]").forEach((a) => {
    if (a.dataset.nav === active) a.setAttribute("aria-current", "page");
    else a.removeAttribute("aria-current");
  });
  updateChip();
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
  root.classList.remove("view");
  void root.offsetWidth;
  root.classList.add("view");
  updateChrome(route);
  window.scrollTo(0, 0);
}

async function init() {
  const root = document.getElementById("view");
  root.innerHTML = `<div class="loading-state"><span class="pipe-spinner"></span><span>Loading the recorded run…</span></div>`;
  try {
    const res = await fetch("data/demo.json");
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    DATA = await res.json();
    ITEMS = DATA.items;
    BY_ID = Object.fromEntries(ITEMS.map((it) => [it.id, it]));
    SECTIONS = new Map(DATA.sections.map((s) => [`${s.doc_id}|${s.section_id}`, s]));
  } catch (err) {
    root.innerHTML = `<div class="error-state"><strong>Could not load the demo data</strong>${esc(err.message)}. Open this page through a web server (for example <span class="mono">python -m http.server</span>) and reload.</div>`;
    return;
  }
  if (!location.hash) history.replaceState(null, "", "#/start");
  window.addEventListener("hashchange", render);
  render();
}

init();
