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
