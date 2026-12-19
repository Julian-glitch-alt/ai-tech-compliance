// Landing page: renders real product UI and benchmark numbers from data/demo.json.

import {
  VERDICTS,
  FLAGS,
  esc,
  verdict,
  loadDemo,
  checkRows,
  checksHtml,
  citationGroups,
  sourceDocHtml,
  askHtml,
  replyHtml,
  shortModel,
} from "./shared.js";

const HERO_ID = "Q06";
const REVIEW_ID = "Q08";
const DIFF_IDS = ["Q09", "Q03", "Q10"];
const reduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

function flagsList(it) {
  if (!it.flags.length) return "";
  return `<ul class="flags">${it.flags
    .map((f) => `<li><span class="flag-name">${esc(FLAGS[f]?.label || f)}</span><code>${esc(f)}</code></li>`)
    .join("")}</ul>`;
}

function renderHero(data) {
  const it = data.byId[HERO_ID];
  const pos = data.items.indexOf(it) + 1;
  const base = it.baseline || {};
  const groups = citationGroups(it);
  const body = document.getElementById("hero-body");
  body.innerHTML = `
    <div class="iv">
      <div class="iv-crumb mono" aria-hidden="true"><span>← All results</span><span>${esc(it.id)} of ${data.items.length}</span></div>
      <div class="iv-meta mono">${esc(it.id)} · ${esc(it.topic)}${it.trap ? ` · trap ${esc(it.trap)}` : ""}</div>
      <h3 class="iv-q">${esc(it.text)}</h3>
      <div class="iv-verdict">${verdict(it.level, { meaning: true })}</div>
      ${
        base.level && base.level !== it.level
          ? `<p class="iv-alone">Model alone marked this <strong>${esc(VERDICTS[base.level]?.label || base.level)}</strong> and ready to send.</p>`
          : ""
      }
      <div class="iv-label">Evidence</div>
      <div class="src-list">${groups.map((g) => sourceDocHtml(g, data.sectionMap)).join("")}</div>
      <div class="iv-label">Code checks</div>
      ${checksHtml(checkRows(it, data.sectionMap))}
      ${flagsList(it)}
      ${replyHtml(it)}
    </div>`;
  body.dataset.pos = pos;
  const frame = document.getElementById("hero-frame");
  requestAnimationFrame(() => frame.classList.add("is-ready"));
  // One ambient moment: the verified quote lights up after the frame settles.
  setTimeout(() => frame.classList.add("is-lit"), reduced ? 0 : 420);
}

function renderReview(data) {
  const it = data.byId[REVIEW_ID];
  const groups = citationGroups(it);
  document.getElementById("review-body").innerHTML = `
    <div class="rv" inert>
      <div class="rv-main">
        <div class="iv-meta mono">${esc(it.id)} · ${esc(it.topic)}</div>
        <h3 class="iv-q">${esc(it.text)}</h3>
        <div class="iv-verdict">${verdict(it.level)}</div>
        <p class="rv-reason">${esc(it.reason)}</p>
        ${askHtml(it)}
        <div class="rv-actions" aria-hidden="true">
          <span class="btn btn-sm btn-approve">Approve</span>
          <span class="btn btn-sm btn-quiet">Save edit</span>
          <span class="btn btn-sm btn-reject">Reject</span>
        </div>
      </div>
      <div class="rv-side">
        <div class="iv-label">Sources <span class="iv-label-note">${groups.length} cited sections</span></div>
        <div class="src-list">${groups.map((g) => sourceDocHtml(g, data.sectionMap)).join("")}</div>
      </div>
    </div>`;
}

function renderProof(data) {
  const dmg = data.benchmark.metrics.find((m) => m.key === "dangerous_errors").values;
  const routed = data.benchmark.metrics.find((m) => m.key === "traps_routed").values;
  const devTraps = data.items.filter((i) => i.trap && !i.holdout).length;
  const ofTraps = (pct) => Math.round((pct / 100) * devTraps);
  const cites = data.items.flatMap((it) => it.citations);
  const matched = cites.filter((c) => {
    const s = data.sectionMap.get(`${c.doc_id}|${c.section_id}`);
    return s && s.text.includes(c.quote);
  }).length;
  const cells = [
    {
      num: `${dmg.harness_dev.mean.toFixed(0)} <span>vs</span> ${dmg.baseline_dev.mean.toFixed(0)}`,
      label: "Unprovable answers marked ready to send",
      sub: `Evidence Check vs the model alone, on ${devTraps} trap questions`,
    },
    {
      num: `${ofTraps(routed.harness_dev.mean)} <span>of</span> ${devTraps}`,
      label: "Trap questions sent to a person instead of answered",
      sub: `The model alone sent ${ofTraps(routed.baseline_dev.mean)} of ${devTraps}`,
    },
    {
      num: `${matched} <span>of</span> ${cites.length}`,
      label: "Quotes the model cited were found word for word in the source",
      sub: "Checked by code, not by the model",
    },
  ];
  document.getElementById("proof").innerHTML = cells
    .map(
      (c) => `<div class="proof-cell"><div class="proof-num">${c.num}</div><div class="proof-label">${esc(c.label)}</div><div class="proof-sub">${esc(c.sub)}</div></div>`
    )
    .join("");

  const ds = data.dataset;
  document.getElementById("hero-note").textContent = `${ds.item_count} questions · ${ds.trap_count} traps · ${ds.name}`;

  const counts = data.summary.harness;
  document.querySelectorAll("#verdict-cols .vcol").forEach((col, i) => {
    const level = Object.keys(VERDICTS)[i];
    const p = document.createElement("p");
    p.className = "vcol-count mono";
    p.textContent = `${counts[level]} of ${ds.item_count} in the demo run`;
    col.appendChild(p);
  });
}

function renderBenchmark(data) {
  const b = data.benchmark;
  const m = Object.fromEntries(b.metrics.map((x) => [x.key, x.values]));
  const traps = (holdout) => data.items.filter((i) => i.trap && !!i.holdout === holdout).length;
  const clean = (holdout) => data.items.filter((i) => !i.trap && !!i.holdout === holdout).length;

  document.getElementById("duel-h").textContent = m.dangerous_errors.harness_dev.mean.toFixed(0);
  document.getElementById("duel-b").textContent = m.dangerous_errors.baseline_dev.mean.toFixed(0);
  document.getElementById("bench-label").textContent = `Benchmark · ${b.runs_per_mode} runs · dev / holdout`;
  document.getElementById("bench-model").textContent = `${shortModel(b.model)} on Fireworks · ${b.dataset_line}`;

  const rows = [
    { label: "Dangerous answers, dev", note: "lower is better", v: m.dangerous_errors, split: "dev", max: traps(false), fmt: (x) => `${fmtNum(x)} of ${traps(false)}` },
    { label: "Dangerous answers, holdout", note: "lower is better", v: m.dangerous_errors, split: "holdout", max: traps(true), fmt: (x) => `${fmtNum(x)} of ${traps(true)}` },
    { label: "Traps routed to a person, dev", note: "higher is better", v: m.traps_routed, split: "dev", max: 100, fmt: (x) => `${fmtNum(x)}%` },
    { label: "Verdict matches the answer key, dev", note: "higher is better", v: m.exact_level, split: "dev", max: 100, fmt: (x) => `${fmtNum(x)}%` },
    { label: "Clean answers held back, dev", note: "the cost · lower is better", v: m.over_blocked, split: "dev", max: clean(false), fmt: (x) => `${fmtNum(x)} of ${clean(false)}` },
  ];
  const bar = (who, val, max, text, cls) => {
    const pct = max ? Math.min(100, (val / max) * 100) : 0;
    return `<div class="bar ${cls}"><span class="bar-who">${who}</span><span class="bar-track"><span class="bar-fill" style="--w:${pct / 100}"></span></span><span class="bar-val mono">${text}</span></div>`;
  };
  const el = document.getElementById("bench-rows");
  el.innerHTML = rows
    .map((r) => {
      const h = r.v[`harness_${r.split}`].mean;
      const base = r.v[`baseline_${r.split}`].mean;
      return `<div class="bench-row" role="group" aria-label="${esc(r.label)}">
        <div class="bench-row-head"><span>${esc(r.label)}</span><span class="mono">${esc(r.note)}</span></div>
        ${bar("Evidence Check", h, r.max, r.fmt(h), "is-h")}
        ${bar("Model alone", base, r.max, r.fmt(base), "is-b")}
      </div>`;
    })
    .join("");

  document.getElementById("bench-note").textContent = b.note || "";

  if (reduced || !("IntersectionObserver" in window)) {
    el.classList.add("is-in");
    return;
  }
  const io = new IntersectionObserver(
    (entries) => {
      if (entries.some((e) => e.isIntersecting)) {
        el.classList.add("is-in");
        io.disconnect();
      }
    },
    { threshold: 0.3 }
  );
  io.observe(el);
}

function fmtNum(x) {
  return Number.isInteger(x) ? String(x) : x.toFixed(1).replace(/\.0$/, "");
}

function renderDiff(data) {
  const html = DIFF_IDS.map((id) => {
    const it = data.byId[id];
    if (!it) return "";
    const base = it.baseline || {};
    return `<div class="diff-row">
      <div class="diff-q"><span class="mono">${esc(it.id)}</span><p>${esc(it.text)}</p></div>
      <div class="diff-side">
        <span class="diff-who">Model alone</span>
        <div class="diff-verdict">${verdict(base.level)}<span class="diff-tag mono">ready to send</span></div>
        <p class="diff-text">${esc(base.draft_answer)}</p>
      </div>
      <div class="diff-side">
        <span class="diff-who">With Evidence Check</span>
        <div class="diff-verdict">${verdict(it.level)}</div>
        <p class="diff-text is-strong">${esc(it.why)}</p>
        ${flagsList(it)}
      </div>
    </div>`;
  }).join("");
  document.getElementById("diff").insertAdjacentHTML("beforeend", html);
}

async function init() {
  try {
    const data = await loadDemo();
    renderHero(data);
    renderProof(data);
    renderReview(data);
    renderBenchmark(data);
    renderDiff(data);
  } catch (err) {
    document.getElementById("hero-body").innerHTML = `<div class="frame-loading">Could not load the demo data: ${esc(err.message)}. Serve this folder over HTTP and reload.</div>`;
    console.error(err);
  }
}

init();
