// Landing page: hero ledger, benchmark counters, model-alone comparison.

import { pill, icon, esc, shortModel } from "./shared.js";

const HERO_IDS = ["Q01", "Q02", "Q03", "Q04", "Q05", "Q06", "Q11"];
const VERSUS_IDS = ["Q06", "Q02", "Q10"];
const reduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

function countUp(el, target, { decimals = 0, suffix = "", duration = 1000 } = {}) {
  const fmt = (n) => n.toFixed(decimals) + suffix;
  if (reduced) {
    el.textContent = fmt(target);
    return;
  }
  const start = performance.now();
  let finished = false;
  const tick = (now) => {
    const t = Math.min(1, (now - start) / duration);
    const eased = 1 - Math.pow(1 - t, 3);
    el.textContent = fmt(target * eased);
    if (t < 1) requestAnimationFrame(tick);
    else finished = true;
  };
  requestAnimationFrame(tick);
  // If frames are throttled (background tab, headless), still land on the real number.
  setTimeout(() => {
    if (!finished) {
      finished = true;
      el.textContent = fmt(target);
    }
  }, duration + 120);
}

function onVisible(el, fn, threshold = 0.25) {
  if (!el) return;
  if (reduced || !("IntersectionObserver" in window)) {
    fn();
    return;
  }
  let done = false;
  let io = null;
  const run = () => {
    if (done) return;
    done = true;
    if (io) io.disconnect();
    fn();
  };
  io = new IntersectionObserver(
    (entries) => {
      if (entries.some((e) => e.isIntersecting)) run();
    },
    { threshold }
  );
  io.observe(el);
  // If the element is already on screen when the page loads, play it without waiting for the observer.
  const r = el.getBoundingClientRect();
  if (r.top < window.innerHeight && r.bottom > 0) setTimeout(run, 350);
}

function renderHero(data) {
  const rows = document.getElementById("hero-rows");
  const byId = Object.fromEntries(data.items.map((it) => [it.id, it]));
  rows.innerHTML = HERO_IDS.map(
    (id) => `<li class="ledger-row">
        <span class="qid">${esc(id)}</span>
        <span class="qtext">${esc(byId[id].text)}</span>
        ${pill(byId[id].level)}
        <span class="qwhy">${esc(shortWhy(byId[id]))}</span>
      </li>`
  ).join("");

  const sub = document.getElementById("ledger-sub");
  sub.textContent = `${data.dataset.name} · ${data.dataset.item_count} items`;
  document.getElementById("ledger-foot-count").textContent = `+ ${data.dataset.item_count - HERO_IDS.length} more items`;

  const counts = data.summary.harness;
  const ledger = document.querySelector(".ledger");
  onVisible(
    ledger,
    () => {
      [...rows.children].forEach((row, i) => setTimeout(() => row.classList.add("is-in"), 140 + i * 90));
      countUp(document.querySelector("#tally-answer .num"), counts.ANSWER, { duration: 900 });
      countUp(document.querySelector("#tally-review .num"), counts.REVIEW, { duration: 1100 });
      countUp(document.querySelector("#tally-cannot .num"), counts.CANNOT_CLAIM, { duration: 1300 });
    },
    0.15
  );
}

function shortWhy(item) {
  return String(item.reason || "").split("Code check:")[0].trim();
}

function renderBenchmark(data) {
  const b = data.benchmark;
  const metrics = Object.fromEntries(b.metrics.map((m) => [m.key, m]));
  const dmg = metrics.dangerous_errors.values;
  const trapsDev = data.items.filter((i) => i.trap && !i.holdout).length;
  const trapsHold = data.items.filter((i) => i.trap && i.holdout).length;

  document.getElementById("bench-model").innerHTML =
    `<span class="mono">${esc(shortModel(b.model))}</span> on Fireworks<br>${b.runs_per_mode} runs per mode · ${esc(b.dataset_line)}`;

  const duelH = document.getElementById("duel-harness");
  const duelB = document.getElementById("duel-baseline");
  const bench = document.querySelector(".bench");
  onVisible(bench, () => {
    countUp(duelH, dmg.harness_dev.mean, { decimals: 0, duration: 900 });
    countUp(duelB, dmg.baseline_dev.mean, { decimals: 0, duration: 1300 });
  });

  const splitRow = (name, total, h, base) => {
    const hp = total ? Math.round((h / total) * 1000) / 10 : 0;
    const bp = total ? Math.round((base / total) * 1000) / 10 : 0;
    return `<div class="split-row">
        <div class="split-label"><span>${name} · ${total} traps</span><span class="mono">marked ANSWER</span></div>
        <div class="split-bar" role="img" aria-label="With harness: ${h} of ${total} traps marked ANSWER. Model alone: ${base} of ${total}.">
          <span class="seg-h" style="width:${hp}%"></span>
          <span class="seg-b" style="width:${bp}%"></span>
        </div>
        <div class="split-nums"><span>With harness <strong>${h.toFixed(0)}</strong></span><span class="b">Model alone <strong class="b">${base.toFixed(0)}</strong></span></div>
      </div>`;
  };
  document.getElementById("duel-splits").innerHTML =
    splitRow("Dev split", trapsDev, dmg.harness_dev.mean, dmg.baseline_dev.mean) +
    splitRow("Holdout split", trapsHold, dmg.harness_holdout.mean, dmg.baseline_holdout.mean);

  const tiles = [
    { key: "traps_routed", split: "dev", label: "Traps routed to a person instead of answered" },
    { key: "exact_level", split: "dev", label: "Exact verdict match with the answer key" },
    { key: "flag_recall", split: "dev", label: "Trap flags caught, all expected flags present" },
    { key: "fabricated_share", split: "holdout", label: "Fabricated citations (holdout split)" },
  ];
  const grid = document.getElementById("stat-grid");
  grid.innerHTML = tiles
    .map((t, i) => {
      const m = metrics[t.key];
      const h = m.values[`harness_${t.split}`];
      const base = m.values[`baseline_${t.split}`];
      return `<div class="stat-tile">
          <div class="stat-label">${esc(t.label)}</div>
          <div class="stat-value" data-target="${h.mean}" data-decimals="1" data-suffix="%">0.0%</div>
          <div class="stat-vs"><b>Model alone ${base.mean.toFixed(1)}%</b><span>with harness ${h.mean.toFixed(1)}% · ${t.split} split</span></div>
        </div>`;
    })
    .join("");

  onVisible(grid, () => {
    grid.querySelectorAll(".stat-value").forEach((el, i) => {
      setTimeout(() => {
        countUp(el, parseFloat(el.dataset.target), {
          decimals: parseInt(el.dataset.decimals, 10),
          suffix: el.dataset.suffix || "",
          duration: 1100,
        });
      }, i * 110);
    });
  }, 0.3);

  const note = b.note || "";
  const cut = note.indexOf(". ");
  const lead = cut > 0 ? note.slice(0, cut + 1) : note;
  const rest = cut > 0 ? note.slice(cut + 1).trim() : "";
  document.getElementById("bench-caveat").innerHTML =
    `${icon("info")}<div><strong>Read this first:</strong> ${esc(lead)} ${esc(rest)}</div>`;
}

function renderVersus(data) {
  const byId = Object.fromEntries(data.items.map((it) => [it.id, it]));
  document.getElementById("versus-grid").innerHTML = VERSUS_IDS.map((id) => {
    const it = byId[id];
    if (!it) return "";
    const aloneClean = it.baseline.level === it.level;
    return `<article class="versus-card">
        <h3 class="versus-q"><span class="qid">${esc(it.id)}</span>${esc(it.text)}</h3>
        <div class="versus-side alone">
          <div class="vs-head"><span class="vs-who">Model alone</span>${pill(it.baseline.level)}</div>
          <p class="vs-text${aloneClean ? " is-clean" : ""}">${esc(it.baseline.draft_answer)}</p>
        </div>
        <div class="versus-side harness">
          <div class="vs-head"><span class="vs-who">With Evidence Check</span>${pill(it.level)}</div>
          <p class="vs-text">${esc(it.draft_answer)}</p>
        </div>
        <p class="versus-why"><strong>What the harness caught:</strong> ${esc(it.why)}</p>
      </article>`;
  }).join("");
}

async function init() {
  try {
    const res = await fetch("data/demo.json");
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const data = await res.json();
    renderHero(data);
    renderBenchmark(data);
    renderVersus(data);
  } catch (err) {
    document.getElementById("hero-rows").innerHTML =
      `<li class="ledger-row is-in"><span></span><span class="qtext">Could not load demo data: ${esc(err.message)}</span></li>`;
    console.error(err);
  }
}

init();
