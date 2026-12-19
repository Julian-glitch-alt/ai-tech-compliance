// Shared vocabulary and helpers for both pages.

export const VERDICTS = {
  ANSWER: {
    label: "Supported",
    code: "ANSWER",
    icon: "check-circle",
    cls: "answer",
    meaning: "Proven by a verbatim quote from your documents. Send it as drafted.",
  },
  REVIEW: {
    label: "Needs review",
    code: "REVIEW",
    icon: "alert-triangle",
    cls: "review",
    meaning: "A person must decide before this is sent: the evidence conflicts, is qualified, or the answer needs approval.",
  },
  CANNOT_CLAIM: {
    label: "Can't claim",
    code: "CANNOT_CLAIM",
    icon: "x-octagon",
    cls: "cannot",
    meaning: "The documents don't support this, or show it isn't true. Don't send it as a claim.",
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

export const ACTION_LABELS = { ACCEPT: "Approved", EDIT: "Edited", REJECT: "Rejected" };
export const ACTION_CLASS = { ACCEPT: "ok", EDIT: "edit", REJECT: "reject" };

export function esc(value) {
  return String(value ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#39;");
}

export function icon(name, cls = "") {
  return `<svg class="${cls}" aria-hidden="true" focusable="false"><use href="#i-${name}"></use></svg>`;
}

export function pill(level, { large = false } = {}) {
  const v = VERDICTS[level];
  if (!v) return `<span class="pill">${esc(level || "unknown")}</span>`;
  return `<span class="pill pill-${v.cls}${large ? " pill-lg" : ""}">${icon(v.icon)}<span>${v.label}</span></span>`;
}

/** Split a verdict reason into its prose and the repeated "Code check:" notes. */
export function splitReason(reason) {
  const parts = String(reason || "").split("Code check:").map((s) => s.trim()).filter(Boolean);
  const checks = [...new Set(parts.slice(1))];
  return { prose: parts[0] || "", checks };
}

/** One-line summary of a reason: the prose before any code checks. */
export function oneLine(reason) {
  return splitReason(reason).prose;
}

export function formatWhen(iso) {
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return "";
  return d.toLocaleString("en-GB", { day: "2-digit", month: "short", year: "numeric", hour: "2-digit", minute: "2-digit" });
}

export function shortModel(model) {
  return String(model || "").split("/").pop();
}
