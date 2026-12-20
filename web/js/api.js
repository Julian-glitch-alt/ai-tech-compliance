// Client for the live-check API. Every call fails with an Error whose message is safe to show.

import { API_BASE } from "./config.js";

const OVERRIDE_KEY = "evidence-check:api-base";

/** The API origin: ?api= on the URL (remembered for this tab), else config.js, else "" (no API). */
export function apiBase() {
  try {
    const fromUrl = new URLSearchParams(location.search).get("api");
    if (fromUrl !== null) {
      if (fromUrl) sessionStorage.setItem(OVERRIDE_KEY, fromUrl);
      else sessionStorage.removeItem(OVERRIDE_KEY);
    }
    const base = sessionStorage.getItem(OVERRIDE_KEY) || API_BASE;
    return String(base || "").trim().replace(/\/+$/, "");
  } catch {
    return String(API_BASE || "").trim().replace(/\/+$/, "");
  }
}

async function request(path, { method = "GET", body, json, timeout = 15000, signal } = {}) {
  const base = apiBase();
  if (!base) throw new Error("No live API is configured.");
  const ctrl = new AbortController();
  const timer = setTimeout(() => ctrl.abort("timeout"), timeout);
  if (signal) signal.addEventListener("abort", () => ctrl.abort("cancel"), { once: true });
  let res;
  try {
    res = await fetch(base + path, {
      method,
      body: json !== undefined ? JSON.stringify(json) : body,
      headers: json !== undefined ? { "Content-Type": "application/json" } : undefined,
      signal: ctrl.signal,
    });
  } catch (err) {
    if (ctrl.signal.aborted) {
      throw new Error(ctrl.signal.reason === "cancel" ? "Cancelled." : "The live API took too long to answer. Try fewer questions or documents.");
    }
    throw new Error(`Could not reach the live API at ${base}.`);
  } finally {
    clearTimeout(timer);
  }
  let data = null;
  try {
    data = await res.json();
  } catch {
    /* non-JSON body */
  }
  if (!res.ok) throw new Error(errorText(res.status, data));
  return data;
}

function errorText(status, data) {
  const detail = data && data.detail;
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail) && detail.length) {
    const d = detail[0];
    const where = Array.isArray(d.loc) ? d.loc.filter((x) => x !== "body").join(" → ") : "";
    return `${where ? where + ": " : ""}${d.msg || "invalid input"}`;
  }
  if (status === 429) return "Too many requests. Wait a few minutes and try again.";
  if (status >= 500) return "The live API hit an error. Your recorded results still work.";
  return `The live API answered with HTTP ${status}.`;
}

export function health() {
  return request("/api/health", { timeout: 5000 });
}

export function checkFiles(form, signal) {
  return request("/api/check/files", { method: "POST", body: form, timeout: 240000, signal });
}

/** Extract documents and questions once (no model call) for a batched run. */
export function prepare(form, signal) {
  return request("/api/prepare", { method: "POST", body: form, timeout: 180000, signal });
}

/** Check one batch of up to 25 questions against the sections returned by prepare. */
export function checkBatch(payload, signal) {
  return request("/api/check/batch", { method: "POST", json: payload, timeout: 240000, signal });
}

export function recheck(payload) {
  return request("/api/recheck", { method: "POST", json: payload, timeout: 120000 });
}

export function recheckFiles(form) {
  return request("/api/recheck/files", { method: "POST", body: form, timeout: 120000 });
}

/** Post the original questionnaire back with the results; resolves to the filled .xlsx as a Blob. */
export async function exportXlsx(form) {
  const base = apiBase();
  if (!base) throw new Error("No live API is configured.");
  const ctrl = new AbortController();
  const timer = setTimeout(() => ctrl.abort("timeout"), 60000);
  let res;
  try {
    res = await fetch(base + "/api/export/xlsx", { method: "POST", body: form, signal: ctrl.signal });
  } catch (err) {
    if (ctrl.signal.aborted) throw new Error("The live API took too long to fill the workbook. Try again.");
    throw new Error(`Could not reach the live API at ${base}.`);
  } finally {
    clearTimeout(timer);
  }
  if (!res.ok) {
    let data = null;
    try {
      data = await res.json();
    } catch {
      /* non-JSON body */
    }
    throw new Error(errorText(res.status, data));
  }
  return res.blob();
}

/**
 * Rebuild plain documents from the sections a check returned, so a question can be re-checked
 * without the original files. Front matter keeps each document's id, section ids, and date.
 */
export function documentsFromSections(sections) {
  const docs = new Map();
  sections
    .filter((s) => s.source_type !== "HUMAN_ATTESTATION" && !/^ATTEST-/.test(s.doc_id))
    .forEach((s) => {
      if (!docs.has(s.doc_id)) docs.set(s.doc_id, []);
      docs.get(s.doc_id).push(s);
    });
  return [...docs.entries()].map(([docId, list]) => {
    const date = list.find((s) => s.doc_date)?.doc_date;
    if (!date && list.length === 1) return { name: `${docId}.txt`, text: list[0].text };
    const split = (t) => {
      const i = String(t).indexOf(" — ");
      return i > 0 ? [t.slice(0, i), t.slice(i + 3)] : [null, t];
    };
    const docTitle = split(list[0].title)[0] || docId;
    const body = list
      .map((s) => `## ${s.section_id.startsWith("§") ? s.section_id : "§" + s.section_id} ${split(s.title)[1] || "Section"}\n${s.text}`)
      .join("\n\n");
    const front = `---\ndoc_id: ${docId}\ntitle: ${docTitle}\ndate: ${date || todayIso()}\nlast_reviewed: ${date || todayIso()}\n---\n`;
    return { name: `${docId}.md`, text: front + body };
  });
}

export function todayIso() {
  const d = new Date();
  const pad = (n) => String(n).padStart(2, "0");
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;
}
