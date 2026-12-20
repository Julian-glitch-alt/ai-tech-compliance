// Evidence Check local store: saved projects, the approved-answer library, and their helpers.
// Everything is kept in this browser's IndexedDB (no accounts, no server storage).
// Raw uploaded file bytes are never stored; projects keep only the sections and items the API returned.

const DB_NAME = "evidence-check";
const DB_VERSION = 1;
const STORES = ["projects", "library"];

let dbPromise = null;
let memoryOnly = false;
const memory = { projects: new Map(), library: new Map() };

function openDb() {
  if (dbPromise) return dbPromise;
  dbPromise = new Promise((resolve, reject) => {
    if (typeof indexedDB === "undefined") {
      reject(new Error("IndexedDB is not available"));
      return;
    }
    const req = indexedDB.open(DB_NAME, DB_VERSION);
    req.onupgradeneeded = () => {
      const db = req.result;
      for (const name of STORES) {
        if (!db.objectStoreNames.contains(name)) db.createObjectStore(name, { keyPath: "id" });
      }
    };
    req.onsuccess = () => resolve(req.result);
    req.onerror = () => reject(req.error || new Error("IndexedDB could not be opened"));
    req.onblocked = () => reject(new Error("IndexedDB is blocked by another tab"));
  }).catch((err) => {
    // Private windows or locked-down browsers may refuse IndexedDB. Keep working in memory for this tab.
    memoryOnly = true;
    console.warn("Evidence Check: using in-memory storage for this tab.", err);
    return null;
  });
  return dbPromise;
}

export function isMemoryOnly() {
  return memoryOnly;
}

export async function all(storeName) {
  const db = await openDb();
  if (!db) return [...memory[storeName].values()];
  return new Promise((resolve, reject) => {
    const req = db.transaction(storeName, "readonly").objectStore(storeName).getAll();
    req.onsuccess = () => resolve(req.result || []);
    req.onerror = () => reject(req.error);
  });
}

export async function put(storeName, value) {
  const db = await openDb();
  if (!db) {
    memory[storeName].set(value.id, value);
    return;
  }
  return new Promise((resolve, reject) => {
    const t = db.transaction(storeName, "readwrite");
    t.objectStore(storeName).put(value);
    t.oncomplete = () => resolve();
    t.onerror = () => reject(t.error || new Error("Could not write to browser storage"));
    t.onabort = () => reject(t.error || new Error("Could not write to browser storage"));
  });
}

export async function del(storeName, id) {
  const db = await openDb();
  if (!db) {
    memory[storeName].delete(id);
    return;
  }
  return new Promise((resolve, reject) => {
    const t = db.transaction(storeName, "readwrite");
    t.objectStore(storeName).delete(id);
    t.oncomplete = () => resolve();
    t.onerror = () => reject(t.error || new Error("Could not delete from browser storage"));
    t.onabort = () => reject(t.error || new Error("Could not delete from browser storage"));
  });
}

export async function clearAllData() {
  for (const name of STORES) {
    memory[name].clear();
    const db = await openDb();
    if (!db) continue;
    await new Promise((resolve, reject) => {
      const t = db.transaction(name, "readwrite");
      t.objectStore(name).clear();
      t.oncomplete = () => resolve();
      t.onerror = () => reject(t.error);
    });
  }
}

/* ---------- question matching (for the approved-answer library) ---------- */

// Words that carry no topic. Negations (not, no, never, without) stay in on purpose.
const STOP = new Set(
  "a an the and or of to in on at for with by from as is are was were be been being do does did have has had you your yours we our ours us i it its this that these those please describe explain provide detail details company organization organisation firm if any all can could would should will whether there how what which when who about into per such than then also tell give list state".split(" ")
);

// Common inflections and compliance synonyms mapped to one token.
const SYNONYMS = {
  encrypted: "encrypt", encryption: "encrypt", encrypts: "encrypt", encrypting: "encrypt",
  training: "train", trained: "train", trains: "train", trainings: "train",
  retention: "retain", retained: "retain", retaining: "retain", retains: "retain",
  storage: "store", stored: "store", stores: "store", storing: "store",
  subprocessor: "subprocessor", subprocessors: "subprocessor",
  employees: "employee", staff: "employee", personnel: "employee",
  authentication: "auth", authenticate: "auth", authenticated: "auth",
  vulnerabilities: "vulnerability",
  backups: "backup",
  incidents: "incident",
  logging: "log", logged: "log", logs: "log",
  deletion: "delete", deleted: "delete", deleting: "delete", removing: "delete", removed: "delete",
  accessed: "access", accessing: "access",
  planning: "plan", planned: "plan",
  running: "run",
};

function stemToken(w) {
  if (SYNONYMS[w]) return SYNONYMS[w];
  let out = w;
  if (out.length > 4 && out.endsWith("ies")) out = out.slice(0, -3) + "y";
  else if (out.length > 5 && out.endsWith("ing")) out = out.slice(0, -3);
  else if (out.length > 4 && out.endsWith("ed")) out = out.slice(0, -2);
  else if (out.length > 3 && out.endsWith("s") && !out.endsWith("ss") && !out.endsWith("us")) out = out.slice(0, -1);
  out = out.replace(/([bdglmnprt])\1$/, "$1");
  return SYNONYMS[out] || out;
}

/** Lowercase, drop filler words, fold synonyms. Two questions with the same meaning share tokens. */
export function normalizeQuestion(text) {
  return String(text ?? "")
    .toLowerCase()
    .replace(/[\u2019']/g, "")
    .replace(/sub[-\s]?processors?/g, "subprocessor")
    .replace(/red[-\s]?team(?:ing|ed|s)?/g, "redteam")
    .replace(/[^\p{L}\p{N}]+/gu, " ")
    .trim()
    .split(/\s+/)
    .filter((w) => w && !STOP.has(w))
    .map(stemToken)
    .join(" ");
}

function matchNormalized(na, nb) {
  if (!na || !nb) return { matched: false, score: 0 };
  if (na === nb) return { matched: true, score: 1 };
  const A = new Set(na.split(" "));
  const B = new Set(nb.split(" "));
  let inter = 0;
  for (const t of A) if (B.has(t)) inter++;
  const union = A.size + B.size - inter;
  const min = Math.min(A.size, B.size);
  const jaccard = union ? inter / union : 0;
  const containment = min ? inter / min : 0;
  // Close match: nearly the same words, or every word of the shorter question appears in the longer one
  // (at least 3 shared topic words, so short questions must match exactly).
  const matched = jaccard >= 0.8 || (containment >= 0.85 && inter >= 3);
  return { matched, score: Math.max(jaccard, containment) };
}

/** Best matching library entry for a question, or null. Never changes a verdict; it is only a reference. */
export function findLibraryMatch(question, entries, { excludeProjectId = "", excludeItemId = "" } = {}) {
  if (!Array.isArray(entries) || !entries.length) return null;
  const norm = normalizeQuestion(question);
  if (!norm) return null;
  let best = null;
  for (const entry of entries) {
    if (!entry || typeof entry.answer !== "string" || !entry.answer.trim()) continue;
    if (excludeProjectId && excludeItemId && entry.sourceProjectId === excludeProjectId && entry.itemId === excludeItemId) continue;
    const m = matchNormalized(norm, entry.questionNorm || normalizeQuestion(entry.question || ""));
    if (!m.matched) continue;
    const time = Date.parse(entry.approvedAt) || 0;
    if (!best || m.score > best.score + 1e-9 || (Math.abs(m.score - best.score) <= 1e-9 && time > best.time)) {
      best = { entry, score: m.score, time };
    }
  }
  return best ? { entry: best.entry, score: best.score } : null;
}

export function isOlderThan12Months(iso, now = new Date()) {
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return false;
  const cutoff = new Date(now.getTime());
  cutoff.setFullYear(cutoff.getFullYear() - 1);
  return d < cutoff;
}

/* ---------- approved-answer library entries ---------- */

export const LIBRARY_FORMAT = "evidence-check-library";
export const LIBRARY_VERSION = 1;

/** Build the library record for an approval in a saved live project. */
export function buildLibraryEntry(run, item, review) {
  return {
    id: `lib:${run.id}:${item.id}`,
    question: String(item.text || ""),
    questionNorm: normalizeQuestion(item.text),
    answer: String(review.final_answer || item.draft_answer || ""),
    citations: (item.citations || []).slice(0, 50).map((c) => ({
      doc_id: String(c.doc_id || ""),
      section_id: String(c.section_id || ""),
      quote: String(c.quote || ""),
    })),
    approvedBy: String(review.reviewer || "Unknown"),
    approvedAt: String(review.timestamp || new Date().toISOString()),
    sourceProjectId: String(run.id || ""),
    sourceProject: String(run.name || "Saved project"),
    itemId: String(item.id || ""),
    level: String(item.level || ""),
    approvalId: `${run.id}|${item.id}|${review.timestamp}`,
  };
}

export function libraryExport(entries) {
  return {
    format: LIBRARY_FORMAT,
    version: LIBRARY_VERSION,
    exportedAt: new Date().toISOString(),
    entries: entries.map((e) => ({
      id: e.id,
      question: e.question,
      answer: e.answer,
      citations: e.citations || [],
      approvedBy: e.approvedBy || "",
      approvedAt: e.approvedAt || "",
      sourceProject: e.sourceProject || "",
      itemId: e.itemId || "",
      level: e.level || "",
    })),
  };
}

function hashId(str) {
  let h = 5381;
  for (let i = 0; i < str.length; i++) h = ((h << 5) + h + str.charCodeAt(i)) >>> 0;
  return h.toString(36);
}

const clean = (v, max) => (typeof v === "string" ? v.trim().slice(0, max) : "");
const LEVELS = new Set(["ANSWER", "REVIEW", "CANNOT_CLAIM"]);

/**
 * Validate imported library JSON. Accepts the export shape ({format, entries}) or a bare array.
 * Throws on a file that is not a library at all; skips and reports individual bad entries.
 */
export function validateLibraryImport(data) {
  let list;
  if (Array.isArray(data)) list = data;
  else if (data && typeof data === "object" && Array.isArray(data.entries)) list = data.entries;
  else throw new Error("This file is not an Evidence Check library export (expected a JSON object with an entries list).");
  if (list.length > 2000) throw new Error("This file has more than 2,000 entries, which is more than the library accepts.");

  const entries = [];
  const errors = [];
  let skipped = 0;
  const skip = (msg) => {
    skipped++;
    if (errors.length < 5) errors.push(msg);
  };
  const nowIso = new Date().toISOString();
  list.forEach((raw, i) => {
    const where = `Entry ${i + 1}`;
    if (!raw || typeof raw !== "object" || Array.isArray(raw)) return skip(`${where}: not an object.`);
    const question = clean(raw.question, 2000);
    if (!question) return skip(`${where}: missing question.`);
    const answer = clean(raw.answer, 20000);
    if (!answer) return skip(`${where}: missing answer.`);
    const when = new Date(clean(raw.approvedAt, 40));
    if (Number.isNaN(when.getTime())) return skip(`${where}: approvedAt is not a valid date.`);
    const approvedBy = clean(raw.approvedBy, 120) || "Unknown";
    const sourceProject = clean(raw.sourceProject, 200) || "Imported";
    const citations = [];
    if (Array.isArray(raw.citations)) {
      raw.citations.slice(0, 50).forEach((c) => {
        if (!c || typeof c !== "object") return;
        const doc_id = clean(c.doc_id, 60);
        const section_id = clean(c.section_id, 60);
        const quote = clean(c.quote, 2000);
        if (doc_id || section_id || quote) citations.push({ doc_id, section_id, quote });
      });
    }
    const questionNorm = normalizeQuestion(question);
    entries.push({
      id: `imp:${hashId(`${questionNorm}|${when.toISOString()}|${approvedBy}`)}`,
      question,
      questionNorm,
      answer,
      citations,
      approvedBy,
      approvedAt: when.toISOString(),
      sourceProjectId: "",
      sourceProject,
      itemId: clean(raw.itemId, 60),
      level: LEVELS.has(raw.level) ? raw.level : "",
      approvalId: "",
      imported: true,
      importedAt: nowIso,
    });
  });
  return { entries, skipped, errors };
}

/* ---------- project export / import (sharing a project as one file) ---------- */

export const PROJECT_FORMAT = "evidence-check-project";
export const PROJECT_VERSION = 1;
export const PROJECT_IMPORT_MAX_BYTES = 20 * 1024 * 1024;
export const PROJECT_MAX_SECTIONS = 2500;
export const PROJECT_MAX_ITEMS = 300;
export const PROJECT_MAX_TEXT_CHARS = 500000;
export const PROJECT_MAX_TRAIL = 5000;
export const PROJECT_MAX_REVIEW_EVENTS = 200;

const ACTIONS = new Set(["ACCEPT", "EDIT", "REJECT", "REOPEN"]);
const TRAIL_TYPES = new Set(["approve", "edit", "reject", "reopen", "confirm", "restore"]);
const SOURCE_TYPES = new Set(["DOC", "CONFIG", "HUMAN_ATTESTATION"]);
const GAP_TYPES = new Set(["NONE", "MISSING_DOC", "MISSING_CONTROL"]);

/** One shareable file holding everything a colleague needs to continue the review. */
export function projectExport(project, exportedBy = "", now = new Date()) {
  const p = project || {};
  return {
    format: PROJECT_FORMAT,
    version: PROJECT_VERSION,
    exportedAt: now.toISOString(),
    exportedBy: String(exportedBy || "").slice(0, 120),
    project: {
      id: p.id || "",
      name: p.name || "Untitled project",
      createdAt: p.createdAt || now.toISOString(),
      updatedAt: p.updatedAt || now.toISOString(),
      today: p.today || "",
      model: p.model || "",
      docCount: Number(p.docCount) || 0,
      docNames: Array.isArray(p.docNames) ? p.docNames : [],
      documentDates: p.documentDates && typeof p.documentDates === "object" ? p.documentDates : {},
      customerContext: p.customerContext || "",
      usage: p.usage || null,
      questionnaire: p.questionnaire || null,
      imported: p.imported || null,
      items: p.items || [],
      sections: p.sections || [],
      reviews: p.reviews || {},
      rechecks: p.rechecks || {},
      trail: p.trail || [],
    },
  };
}

// Mirrors src/rules.py normalize() so a quote the engine verified is accepted here too.
function normalizeQuote(s) {
  let text = String(s ?? "")
    .normalize("NFKC")
    .replace(/[\u2018\u2019]/g, "'")
    .replace(/[\u201c\u201d]/g, '"')
    .replace(/[\u2013\u2014\u2212]/g, "-")
    .replace(/\s+/g, " ")
    .trim()
    .toLowerCase();
  for (;;) {
    const before = text;
    text = text.replace(/[\s.,;:!?]+$/, "");
    if (text.length >= 2 && (text[0] === '"' || text[0] === "'") && text[text.length - 1] === text[0]) {
      text = text.slice(1, -1);
    }
    if (text === before) return text;
  }
}

function quoteVerifies(citation, sectionMap) {
  const section = sectionMap.get(`${citation.doc_id}|${citation.section_id}`);
  if (!section) return false;
  const quote = normalizeQuote(citation.quote);
  return quote.length >= 12 && normalizeQuote(section.text).includes(quote);
}

/**
 * Validate an imported project file strictly: shape, sizes, field lengths, and the verdict
 * levels against their own citations. Returns { project, warnings } or throws an Error whose
 * message is safe to show. Never trusts a verdict the citations cannot back.
 */
export function validateProjectImport(data, { importedBy = "", now = new Date() } = {}) {
  const bad = (msg) => {
    throw new Error(msg);
  };
  const obj = (v, where) => {
    if (!v || typeof v !== "object" || Array.isArray(v)) bad(`${where} must be an object.`);
    return v;
  };
  const txt = (v, max, where, { required = false, min = 0 } = {}) => {
    if (v === undefined || v === null) {
      if (required) bad(`${where} is missing.`);
      return "";
    }
    if (typeof v !== "string") bad(`${where} must be text.`);
    if (v.length > max) bad(`${where} is longer than ${max} characters.`);
    if (required && !v.trim()) bad(`${where} is empty.`);
    if (v.length < min) bad(`${where} is empty.`);
    return v;
  };
  const optTxt = (v, max, where) => {
    if (v === undefined || v === null) return null;
    if (typeof v !== "string") bad(`${where} must be text or null.`);
    if (v.length > max) bad(`${where} is longer than ${max} characters.`);
    return v;
  };
  const iso = (v, where, { required = true } = {}) => {
    if (v === undefined || v === null || v === "") {
      if (required) bad(`${where} is missing.`);
      return null;
    }
    if (typeof v !== "string" || v.length > 40 || Number.isNaN(new Date(v).getTime())) bad(`${where} is not a valid date.`);
    return v;
  };
  const day = (v, where) => {
    if (v === undefined || v === null || v === "") return null;
    if (typeof v !== "string" || !/^\d{4}-\d{2}-\d{2}$/.test(v) || Number.isNaN(new Date(`${v}T00:00:00Z`).getTime())) {
      bad(`${where} must be a date like 2026-06-01.`);
    }
    return v;
  };
  const num = (v, where, { min = 0, max = 1e12 } = {}) => {
    if (typeof v !== "number" || !Number.isFinite(v) || v < min || v > max) bad(`${where} must be a number.`);
    return v;
  };
  const level = (v, where) => {
    if (v === "") return "";
    if (!LEVELS.has(v)) bad(`${where} has an unknown verdict level.`);
    return v;
  };

  obj(data, "The file");
  if (data.format !== PROJECT_FORMAT) {
    bad(`This file is not an Evidence Check project export (expected format "${PROJECT_FORMAT}").`);
  }
  if (data.version !== PROJECT_VERSION) {
    bad(`This project file uses format version ${String(data.version)}; this app reads version ${PROJECT_VERSION}.`);
  }
  const exportedAt = iso(data.exportedAt, "exportedAt");
  const exportedBy = txt(data.exportedBy, 120, "exportedBy") || "Unknown";
  const raw = obj(data.project, "project");
  const name = txt(raw.name, 200, "project.name", { required: true }).trim();

  // --- sections
  if (!Array.isArray(raw.sections) || !raw.sections.length) bad("The project file has no document sections.");
  if (raw.sections.length > PROJECT_MAX_SECTIONS) bad(`The project file has more than ${PROJECT_MAX_SECTIONS} sections.`);
  let totalChars = 0;
  const sections = raw.sections.map((s, i) => {
    const where = `Section ${i + 1}`;
    obj(s, where);
    const out = {
      doc_id: txt(s.doc_id, 120, `${where} doc_id`, { required: true }),
      section_id: txt(s.section_id, 120, `${where} section_id`, { required: true }),
      title: txt(s.title, 500, `${where} title`),
      text: txt(s.text, PROJECT_MAX_TEXT_CHARS, `${where} text`),
      doc_date: day(s.doc_date, `${where} doc_date`),
      last_reviewed: day(s.last_reviewed, `${where} last_reviewed`),
      source_type: SOURCE_TYPES.has(s.source_type) ? s.source_type : bad(`${where} has an unknown source type.`),
      attested_by: optTxt(s.attested_by, 200, `${where} attested_by`),
    };
    totalChars += out.text.length;
    return out;
  });
  if (totalChars > PROJECT_MAX_TEXT_CHARS) bad(`The project file holds more than ${PROJECT_MAX_TEXT_CHARS} characters of document text.`);
  if (new Set(sections.map((s) => s.doc_id)).size > 120) bad("The project file names more than 120 documents.");

  // --- items
  if (!Array.isArray(raw.items) || !raw.items.length) bad("The project file has no questions.");
  if (raw.items.length > PROJECT_MAX_ITEMS) bad(`The project file has more than ${PROJECT_MAX_ITEMS} questions.`);
  const readItem = (it, where, expectedId = "") => {
    obj(it, where);
    const id = txt(it.id, 200, `${where} id`, { required: true });
    if (expectedId && id !== expectedId) bad(`${where} does not match its question id.`);
    const citations = Array.isArray(it.citations) ? it.citations : bad(`${where} citations must be a list.`);
    if (citations.length > 50) bad(`${where} has more than 50 citations.`);
    const flags = Array.isArray(it.flags) ? it.flags : [];
    if (flags.length > 30) bad(`${where} has too many flags.`);
    const baseline = it.baseline && typeof it.baseline === "object" && !Array.isArray(it.baseline) ? it.baseline : null;
    return {
      id,
      text: txt(it.text, 20000, `${where} text`, { required: true }),
      topic: txt(it.topic, 120, `${where} topic`) || "general",
      level: LEVELS.has(it.level) ? it.level : bad(`${where} has an unknown verdict level.`),
      draft_answer: optTxt(it.draft_answer, 20000, `${where} draft_answer`),
      reason: txt(it.reason, 20000, `${where} reason`),
      citations: citations.map((c, j) => {
        obj(c, `${where} citation ${j + 1}`);
        if (typeof c.verified !== "boolean") bad(`${where} citation ${j + 1} needs a true or false verified flag.`);
        return {
          doc_id: txt(c.doc_id, 120, `${where} citation doc_id`, { required: true }),
          section_id: txt(c.section_id, 120, `${where} citation section_id`, { required: true }),
          quote: txt(c.quote, 4000, `${where} citation quote`),
          verified: c.verified,
        };
      }),
      flags: flags.map((f, j) => txt(f, 60, `${where} flag ${j + 1}`)),
      gap_type: GAP_TYPES.has(it.gap_type) ? it.gap_type : "NONE",
      ask_whom: optTxt(it.ask_whom, 1000, `${where} ask_whom`),
      ask_what: optTxt(it.ask_what, 4000, `${where} ask_what`),
      confidence: typeof it.confidence === "number" && Number.isFinite(it.confidence) ? Math.max(0, Math.min(1, it.confidence)) : 0,
      ...(baseline && LEVELS.has(baseline.level)
        ? { baseline: { level: baseline.level, draft_answer: optTxt(baseline.draft_answer, 20000, `${where} baseline draft_answer`) || "" } }
        : {}),
    };
  };
  const items = raw.items.map((it, i) => readItem(it, `Question ${i + 1}`));
  const itemIds = new Set();
  items.forEach((it) => {
    if (itemIds.has(it.id)) bad(`Two questions share the id "${it.id}".`);
    itemIds.add(it.id);
  });

  // --- human confirmations (re-checks)
  const rawRechecks = raw.rechecks === undefined || raw.rechecks === null ? {} : obj(raw.rechecks, "rechecks");
  const recheckKeys = Object.keys(rawRechecks);
  if (recheckKeys.length > items.length) bad("The project file has more re-checks than questions.");
  const rechecks = {};
  for (const id of recheckKeys) {
    if (!itemIds.has(id)) bad(`A re-check refers to question "${id}", which is not in the file.`);
    const rc = obj(rawRechecks[id], `Re-check for ${id}`);
    const att = obj(rc.attestation, `Re-check for ${id} attestation`);
    const before = obj(rc.before, `Re-check for ${id} before`);
    const recheckItem = readItem(rc.item, `Re-check item ${id}`, id);
    rechecks[id] = {
      item: recheckItem,
      attestation: {
        text: txt(att.text, 20000, `Re-check for ${id} attestation text`, { required: true }),
        attested_by: txt(att.attested_by, 200, `Re-check for ${id} attested_by`, { required: true }),
        date: day(att.date, `Re-check for ${id} date`) || bad(`Re-check for ${id} date is missing.`),
      },
      before: { level: level(before.level, `Re-check for ${id} before.level`) || "REVIEW", reason: txt(before.reason, 20000, `Re-check for ${id} before.reason`) },
      at: iso(rc.at, `Re-check for ${id} at`, { required: false }) || new Date(now).toISOString(),
    };
  }

  // --- review decisions
  const rawReviews = raw.reviews === undefined || raw.reviews === null ? {} : obj(raw.reviews, "reviews");
  const reviews = {};
  for (const id of Object.keys(rawReviews)) {
    if (!itemIds.has(id)) bad(`A review decision refers to question "${id}", which is not in the file.`);
    const list = rawReviews[id];
    if (!Array.isArray(list)) bad(`Review history for ${id} must be a list.`);
    if (list.length > PROJECT_MAX_REVIEW_EVENTS) bad(`Review history for ${id} has more than ${PROJECT_MAX_REVIEW_EVENTS} decisions.`);
    reviews[id] = list.map((e, j) => {
      const where = `Review decision ${j + 1} for ${id}`;
      obj(e, where);
      if (e.item_id !== undefined && e.item_id !== id) bad(`${where} has the wrong item_id.`);
      if (!ACTIONS.has(e.human_action)) bad(`${where} has an unknown action.`);
      return {
        item_id: id,
        agent_level: level(e.agent_level, `${where} agent_level`),
        human_action: e.human_action,
        final_answer: optTxt(e.final_answer, 20000, `${where} final_answer`),
        reviewer: txt(e.reviewer, 120, `${where} reviewer`, { required: true }),
        timestamp: iso(e.timestamp, `${where} timestamp`),
      };
    });
  }

  // --- review trail
  const rawTrail = raw.trail === undefined || raw.trail === null ? [] : raw.trail;
  if (!Array.isArray(rawTrail)) bad("The review trail must be a list.");
  if (rawTrail.length > PROJECT_MAX_TRAIL) bad(`The review trail has more than ${PROJECT_MAX_TRAIL} events.`);
  const trail = rawTrail.map((e, i) => {
    const where = `Trail event ${i + 1}`;
    obj(e, where);
    if (!TRAIL_TYPES.has(e.type)) bad(`${where} has an unknown event type.`);
    const itemId = txt(e.itemId, 200, `${where} itemId`);
    if (itemId && !itemIds.has(itemId)) bad(`${where} refers to question "${itemId}", which is not in the file.`);
    return {
      id: txt(e.id, 100, `${where} id`) || `imp-${i}`,
      at: iso(e.at, `${where} at`),
      by: txt(e.by, 120, `${where} by`) || "Unknown",
      type: e.type,
      itemId,
      detail: txt(e.detail, 20000, `${where} detail`),
      level: level(e.level, `${where} level`),
      meta: txt(e.meta, 2000, `${where} meta`),
    };
  });

  // --- verdicts must match their own citations (same rules the app shows on screen)
  const sectionMap = new Map(sections.map((s) => [`${s.doc_id}|${s.section_id}`, s]));
  for (const rc of Object.values(rechecks)) {
    (rc.item.citations || []).forEach((c) => {
      if (/^ATTEST-/.test(c.doc_id) && !sectionMap.has(`${c.doc_id}|${c.section_id}`)) {
        sectionMap.set(`${c.doc_id}|${c.section_id}`, { doc_id: c.doc_id, section_id: c.section_id, text: rc.attestation.text, source_type: "HUMAN_ATTESTATION" });
      }
    });
  }
  const checkVerdict = (it, where) => {
    it.citations.forEach((c, j) => {
      if (c.verified === true && !quoteVerifies(c, sectionMap)) {
        bad(`${where} (${it.id}) claims citation ${j + 1} was verified, but that quote is not in the cited section. The file was not imported.`);
      }
    });
    if (it.level === "ANSWER" && !it.citations.some((c) => c.verified === true && quoteVerifies(c, sectionMap))) {
      bad(`${where} (${it.id}) is marked Supported but no verified quote backs it. The file was not imported.`);
    }
  };
  items.forEach((it) => checkVerdict(it, "Question"));
  Object.values(rechecks).forEach((rc) => checkVerdict(rc.item, "Re-checked question"));

  // --- the rest of the project record
  const docNames = Array.isArray(raw.docNames) ? raw.docNames : [];
  if (docNames.length > 120) bad("The project file lists more than 120 document names.");
  const documentDates = raw.documentDates && typeof raw.documentDates === "object" && !Array.isArray(raw.documentDates) ? raw.documentDates : {};
  const dateKeys = Object.keys(documentDates);
  if (dateKeys.length > 120) bad("The project file has too many document dates.");
  const cleanDates = {};
  dateKeys.forEach((k) => {
    const key = txt(k, 300, "document date name");
    cleanDates[key] = day(documentDates[k], `document date for ${key}`) || bad(`document date for ${key} is missing.`);
  });
  const usage = raw.usage && typeof raw.usage === "object" && !Array.isArray(raw.usage)
    ? {
        calls: num(Number(raw.usage.calls) || 0, "usage.calls"),
        prompt_tokens: num(Number(raw.usage.prompt_tokens) || 0, "usage.prompt_tokens"),
        completion_tokens: num(Number(raw.usage.completion_tokens) || 0, "usage.completion_tokens"),
        est_cost_usd: num(Number(raw.usage.est_cost_usd) || 0, "usage.est_cost_usd", { max: 1e6 }),
      }
    : null;
  const questionnaire = raw.questionnaire && typeof raw.questionnaire === "object" && !Array.isArray(raw.questionnaire)
    ? { name: txt(raw.questionnaire.name, 200, "questionnaire.name", { required: true }), xlsx: !!raw.questionnaire.xlsx }
    : null;
  const rawImported = raw.imported && typeof raw.imported === "object" && !Array.isArray(raw.imported) ? raw.imported : null;
  const imported = rawImported
    ? {
        at: iso(rawImported.at, "imported.at", { required: false }) || exportedAt,
        by: txt(rawImported.by, 120, "imported.by") || "Unknown",
        from: txt(rawImported.from, 120, "imported.from") || exportedBy,
        exportedAt: iso(rawImported.exportedAt, "imported.exportedAt", { required: false }) || exportedAt,
        originalId: txt(rawImported.originalId, 200, "imported.originalId"),
        originalName: txt(rawImported.originalName, 200, "imported.originalName"),
      }
    : null;
  const nowIso = new Date(now).toISOString();
  const project = {
    id: `imp-${Date.now().toString(36)}-${Math.random().toString(36).slice(2, 8)}`,
    name,
    createdAt: iso(raw.createdAt, "createdAt", { required: false }) || nowIso,
    updatedAt: nowIso,
    today: day(raw.today, "today") || nowIso.slice(0, 10),
    model: txt(raw.model, 120, "model"),
    docCount: new Set(sections.map((s) => s.doc_id)).size,
    docNames: docNames.map((n, i) => txt(n, 300, `docNames[${i}]`)),
    documentDates: cleanDates,
    customerContext: txt(raw.customerContext, 4000, "customerContext"),
    usage,
    questionnaire,
    items,
    sections,
    reviews,
    rechecks,
    trail,
    imported: {
      at: nowIso,
      by: String(importedBy || "").trim().slice(0, 120) || "Unknown",
      from: imported ? imported.from : exportedBy,
      exportedAt: imported ? imported.exportedAt : exportedAt,
      originalId: imported ? imported.originalId : txt(raw.id, 200, "project.id"),
      originalName: imported ? imported.originalName : name,
    },
  };
  return { project, warnings: [] };
}
