// Shared vocabulary, helpers, and the UI pieces both pages render from demo.json.
// The landing page uses the same components as the app, so what you see there is the real UI.

export const VERDICTS = {
  ANSWER: {
    label: "Supported",
    code: "ANSWER",
    cls: "ok",
    meaning: "Proven by a verbatim quote from your documents. Cleared to send.",
  },
  REVIEW: {
    label: "Needs review",
    code: "REVIEW",
    cls: "warn",
    meaning: "Held for a person. The evidence conflicts, is qualified, or restates a legal term.",
  },
  CANNOT_CLAIM: {
    label: "Can't claim",
    code: "CANNOT_CLAIM",
    cls: "stop",
    meaning: "The claim is blocked. Your documents don't support it, or show it isn't true.",
  },
};

export const FLAGS = {
  NO_EVIDENCE: {
    label: "No evidence on file",
    desc: "Nothing in the document set covers this question. The answer has to come from a person.",
  },
  CONTRADICTION: {
    label: "Documents contradict each other",
    desc: "Two sources disagree. Someone has to decide which one is right and correct the other.",
  },
  SCOPE_MISMATCH: {
    label: "Scope mismatch",
    desc: "The evidence covers a narrower scope than the question asks about.",
  },
  STALE_EVIDENCE: {
    label: "Evidence is out of date",
    desc: "The newest evidence is older than the 12-month rule allows.",
  },
  POLICY_OVERDUE: {
    label: "Policy review overdue",
    desc: "A cited policy has not been reviewed within the last 12 months.",
  },
  PRIOR_ANSWER_CONFLICT: {
    label: "Conflicts with a prior answer",
    desc: "A current document conflicts with an answer already sent to a customer.",
  },
  NUMBER_MISMATCH: {
    label: "Number doesn't match the ask",
    desc: "The number in the documents differs from the number the customer asked about.",
  },
  WEAK_LANGUAGE: {
    label: "Optional wording, not a commitment",
    desc: "The policy says should instead of must, so it does not prove the control is required.",
  },
  FUTURE_PLAN: {
    label: "Future plan, not a fact today",
    desc: "The document describes something planned, not something true now.",
  },
  LEGAL_COMMITMENT: {
    label: "Restates a legal commitment",
    desc: "Answering confirms or restates a contractual term. Legal should confirm the wording.",
  },
  CITATION_NOT_FOUND: {
    label: "Quote not found in source",
    desc: "The model's quote could not be found word for word in the source document.",
  },
  CERT_NOT_FOUND: {
    label: "Certificate not in records",
    desc: "No certificate for the standard asked about exists in the document set.",
  },
  MISSING_DOC: {
    label: "Missing document",
    desc: "The document that would prove this is missing from the set.",
  },
  MISSING_CONTROL: {
    label: "Missing control",
    desc: "The live configuration does not match the control described in policy.",
  },
  CLAIM_NOT_TRUE: {
    label: "Claim isn't true",
    desc: "The documents show the claim asked about is false, so it cannot be answered with a yes.",
  },
};

export const ACTION_LABELS = { ACCEPT: "Approved", EDIT: "Edited", REJECT: "Rejected", REOPEN: "Sent back" };
export const ACTION_CLASS = { ACCEPT: "ok", EDIT: "edit", REJECT: "stop", REOPEN: "edit" };

export function esc(value) {
  return String(value ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#39;");
}

export function icon(name, cls = "") {
  return `<svg class="ico ${cls}" aria-hidden="true" focusable="false"><use href="#i-${name}"></use></svg>`;
}

/** Verdict = dot + word. Color is never the only signal. */
export function verdict(level, { meaning = false, meaningText = "" } = {}) {
  const v = VERDICTS[level];
  if (!v) return `<span class="verdict">${esc(level || "Unknown")}</span>`;
  return `<span class="verdict v-${v.cls}"><span class="dot" aria-hidden="true"></span><span class="v-word">${v.label}</span>${
    meaning ? `<span class="v-meaning">${esc(meaningText || v.meaning)}</span>` : ""
  }</span>`;
}

export function shortModel(model) {
  return String(model || "").split("/").pop();
}

export function formatWhen(iso) {
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return "";
  return d.toLocaleString("en-GB", { day: "2-digit", month: "short", year: "numeric", hour: "2-digit", minute: "2-digit" });
}

export async function loadDemo() {
  const res = await fetch("data/demo.json");
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  const data = await res.json();
  data.byId = Object.fromEntries(data.items.map((it) => [it.id, it]));
  data.sectionMap = new Map(data.sections.map((s) => [`${s.doc_id}|${s.section_id}`, s]));
  return data;
}

/* ---------- reasons and code checks ---------- */

const REVIEW_CHECK = /^(.+?) (§\S+) was last reviewed (.+), older than 12 months\.$/;

/** Collapse "DOC §1 was last reviewed ..." checks that differ only by section id. */
function groupReviewChecks(checks) {
  const groups = new Map();
  const out = [];
  checks.forEach((c) => {
    const m = c.match(REVIEW_CHECK);
    if (!m) {
      out.push(c);
      return;
    }
    const [, doc, sec, date] = m;
    const key = `${doc}|${date}`;
    let g = groups.get(key);
    if (!g) {
      g = { doc, date, sections: [], slots: [] };
      groups.set(key, g);
    }
    if (!g.sections.includes(sec)) {
      g.slots.push(out.length);
      g.sections.push(sec);
      out.push(null);
    }
  });
  groups.forEach((g) => {
    let label;
    const nums = g.sections.map((s) => (/^§\d+$/.test(s) ? Number(s.slice(1)) : NaN));
    const consecutive = nums.length > 1 && nums.every((n, i) => i === 0 || n === nums[i - 1] + 1);
    if (g.sections.length === 1) label = g.sections[0];
    else if (consecutive) label = `${g.sections[0]}–${g.sections[g.sections.length - 1]}`;
    else label = g.sections.join(", ");
    const verb = g.sections.length === 1 ? "was" : "were";
    const text = `${g.doc} ${label} ${verb} last reviewed ${g.date}, older than 12 months.`;
    g.slots.forEach((slot, i) => {
      out[slot] = i === 0 ? text : null;
    });
  });
  return out.filter(Boolean);
}

/** Split a verdict reason into its prose and the repeated "Code check:" notes. */
export function splitReason(reason) {
  const parts = String(reason || "").split("Code check:").map((s) => s.trim()).filter(Boolean);
  const checks = groupReviewChecks([...new Set(parts.slice(1))]);
  return { prose: parts[0] || "", checks };
}

export function oneLine(reason) {
  return splitReason(reason).prose;
}

export function quoteFound(c, sectionMap) {
  const s = sectionMap.get(`${c.doc_id}|${c.section_id}`);
  return !!s && !!c.quote && s.text.includes(c.quote);
}

/** The deterministic checks for an item: quote matching first, then rule findings. */
export function checkRows(it, sectionMap) {
  const rows = [];
  const total = it.citations.length;
  const found = it.citations.filter((c) => quoteFound(c, sectionMap)).length;
  if (total) {
    rows.push({ pass: found === total, text: `${found} of ${total} quote${total === 1 ? "" : "s"} matched word for word` });
  } else {
    rows.push({ pass: false, text: "No quote cited, so nothing can be verified" });
  }
  splitReason(it.reason).checks.forEach((c) => rows.push({ pass: false, text: c.replace(/\.$/, "") }));
  return rows;
}

export function checksHtml(rows) {
  return `<ul class="checks">${rows
    .map(
      (r) => `<li class="${r.pass ? "is-pass" : "is-fail"}"><span class="mark" aria-hidden="true">${r.pass ? "✓" : "✗"}</span><span class="sr-only">${
        r.pass ? "Passed: " : "Failed: "
      }</span><span>${esc(r.text)}</span></li>`
    )
    .join("")}</ul>`;
}

/* ---------- source viewer ---------- */

export function highlight(text, quotes) {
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

/** Group an item's citations by document section, keeping citation order. */
export function citationGroups(it) {
  const groups = new Map();
  it.citations.forEach((c) => {
    const key = `${c.doc_id}|${c.section_id}`;
    if (!groups.has(key)) groups.set(key, { doc_id: c.doc_id, section_id: c.section_id, quotes: [], verified: true });
    const g = groups.get(key);
    g.quotes.push(c.quote);
    g.verified = g.verified && !!c.verified;
  });
  return [...groups.values()];
}

/** One cited section: reference, verified badge, title and date, full text with the quotes highlighted. */
export function sourceDocHtml(g, sectionMap) {
  const s = sectionMap.get(`${g.doc_id}|${g.section_id}`);
  if (!s) {
    return `<div class="src">
      <div class="src-top">
        <span class="src-ref">${esc(g.doc_id)} <span>${esc(g.section_id)}</span></span>
        <span class="badge is-fail"><span aria-hidden="true">✗</span> Quote not found</span>
      </div>
      <div class="src-title">This section is not in the document set.</div>
      <div class="src-text">${esc(g.quotes.join("\n\n"))}</div>
    </div>`;
  }
  const { html, missing } = highlight(s.text, g.quotes);
  const ok = missing.length === 0 && g.verified;
  const isConfig = s.source_type === "CONFIG";
  const isAttest = s.source_type === "HUMAN_ATTESTATION";
  const kind = isAttest
    ? "Human attestation"
    : isConfig
      ? "Live config"
      : s.doc_id === "PRIOR"
        ? "Prior answer"
        : "Document";
  return `<div class="src${isConfig ? " is-config" : ""}${isAttest ? " is-attest" : ""}">
    <div class="src-top">
      <span class="src-ref">${esc(s.doc_id)} <span>${esc(s.section_id)}</span></span>
      <span class="badge ${ok ? "is-pass" : "is-fail"}"><span aria-hidden="true">${ok ? "✓" : "✗"}</span> ${ok ? "Verified by code" : "Quote not found"}</span>
    </div>
    <div class="src-title">${esc(s.title)}<span class="src-meta">${kind}${s.doc_date ? ` · ${esc(s.doc_date)}` : ""}</span></div>
    <div class="src-text">${html}</div>
    ${missing.length ? `<div class="src-missing">Not found word for word: “${esc(missing[0])}”</div>` : ""}
  </div>`;
}

/** The drafted reply. It is never struck through: what gets blocked is the claim, not this honest text. */
export function replyHtml(it, { askWhom, note, copyable = false } = {}) {
  if (!it.draft_answer) return "";
  const who = askWhom || it.ask_whom || "a reviewer";
  const copy = {
    ANSWER: ["Cleared to send", "is-pass", "Backed by quotes that code matched word for word."],
    REVIEW: ["Waiting for sign-off", "is-warn", `Drafted from the cited evidence. It can go out once ${who} confirms it, or after you edit it.`],
    CANNOT_CLAIM: [
      "Honest reply, awaiting approval",
      "is-muted",
      "The claim is blocked, not this text. It answers from the evidence without claiming what your documents can't support.",
    ],
  }[it.level] || ["Awaiting review", "is-muted", ""];
  return `<div class="reply">
    <div class="reply-head"><span class="reply-title">Suggested reply</span><span class="tag ${copy[1]}">${copy[0]}</span>${
      copyable ? `<button type="button" class="reply-copy" data-copy-reply>${icon("copy")}<span>Copy</span></button>` : ""
    }</div>
    <p class="reply-text">${esc(it.draft_answer)}</p>
    ${note || copy[2] ? `<p class="reply-note">${esc(note || copy[2])}</p>` : ""}
  </div>`;
}

export function askHtml(it) {
  if (it.level === "ANSWER" || !(it.ask_whom || it.ask_what)) return "";
  return `<div class="ask">
    <div class="ask-label">Before this can be sent</div>
    <dl class="ask-grid">
      <dt>Ask</dt><dd class="ask-who">${esc(it.ask_whom || "The owner of this area")}</dd>
      <dt>Question</dt><dd>${esc(it.ask_what || "")}</dd>
    </dl>
  </div>`;
}
