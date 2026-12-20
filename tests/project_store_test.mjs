// Node test for store.projectExport / store.validateProjectImport (no browser needed).
// Run by tests/test_project_import.py, or directly: node tests/project_store_test.mjs
import assert from "node:assert/strict";
import * as store from "../web/js/store.js";

const QUOTE = "Customer data is encrypted at rest using AES-256.";

function sampleProject() {
  return {
    id: "live-abc",
    name: "Acme Bank questionnaire",
    createdAt: "2026-12-20T09:00:00.000Z",
    updatedAt: "2026-12-20T10:00:00.000Z",
    today: "2026-12-20",
    model: "accounts/fireworks/models/deepseek-v4p1-flash",
    docCount: 1,
    docNames: ["sec-pol.md"],
    documentDates: { "sec-pol.md": "2026-11-01" },
    customerContext: "EU bank",
    usage: { calls: 2, prompt_tokens: 100, completion_tokens: 40, est_cost_usd: 0.001 },
    questionnaire: { name: "Acme.xlsx", xlsx: true },
    items: [
      {
        id: "SEC-1",
        text: "Is customer data encrypted at rest?",
        topic: "Encryption",
        level: "ANSWER",
        draft_answer: "Yes. " + QUOTE,
        reason: "Directly supported by the policy.",
        citations: [{ doc_id: "SEC-POL", section_id: "§1", quote: QUOTE, verified: true }],
        flags: [],
        gap_type: "NONE",
        ask_whom: null,
        ask_what: null,
        confidence: 0.9,
      },
      {
        id: "SEC-2",
        text: "Do admins use MFA?",
        topic: "Access",
        level: "REVIEW",
        draft_answer: "All admins use MFA, but two legacy accounts do not.",
        reason: "The policy is contradicted by the config.",
        citations: [{ doc_id: "SEC-POL", section_id: "§1", quote: QUOTE, verified: true }],
        flags: ["CONTRADICTION"],
        gap_type: "MISSING_CONTROL",
        ask_whom: "Security lead",
        ask_what: "Why do two accounts skip MFA?",
        confidence: 0.6,
      },
    ],
    sections: [
      {
        doc_id: "SEC-POL",
        section_id: "§1",
        title: "Security Policy — Encryption",
        text: QUOTE,
        doc_date: "2026-11-01",
        last_reviewed: "2026-10-15",
        source_type: "DOC",
      },
    ],
    reviews: {
      "SEC-1": [
        {
          item_id: "SEC-1",
          agent_level: "ANSWER",
          human_action: "ACCEPT",
          final_answer: "Yes. " + QUOTE,
          reviewer: "Mai Tran",
          timestamp: "2026-12-20T09:30:00.000Z",
        },
      ],
    },
    rechecks: {},
    trail: [
      {
        id: "t1",
        at: "2026-12-20T09:30:00.000Z",
        by: "Mai Tran",
        type: "approve",
        itemId: "SEC-1",
        detail: "Yes. " + QUOTE,
        level: "ANSWER",
      },
    ],
  };
}

function clone(x) {
  return JSON.parse(JSON.stringify(x));
}

const exported = store.projectExport(sampleProject(), "Mai Tran", new Date("2026-12-20T11:00:00.000Z"));
assert.equal(exported.format, "evidence-check-project");
assert.equal(exported.version, 1);
assert.equal(exported.exportedBy, "Mai Tran");
assert.equal(exported.project.items.length, 2);
assert.equal(exported.project.trail.length, 1);

// 1. A genuine export imports as a new project with the trail and decisions intact.
const { project } = store.validateProjectImport(clone(exported), { importedBy: "Legal Team", now: new Date("2026-12-21T08:00:00.000Z") });
assert.notEqual(project.id, "live-abc");
assert.equal(project.name, "Acme Bank questionnaire");
assert.equal(project.items.length, 2);
assert.deepEqual(project.reviews["SEC-1"].map((e) => [e.human_action, e.reviewer]), [["ACCEPT", "Mai Tran"]]);
assert.deepEqual(project.trail.map((e) => [e.type, e.by]), [["approve", "Mai Tran"]]);
assert.equal(project.rechecks && Object.keys(project.rechecks).length, 0);
assert.deepEqual(project.imported, {
  at: "2026-12-21T08:00:00.000Z",
  by: "Legal Team",
  from: "Mai Tran",
  exportedAt: "2026-12-20T11:00:00.000Z",
  originalId: "live-abc",
  originalName: "Acme Bank questionnaire",
});
assert.equal(project.docCount, 1);
assert.equal(project.sections[0].last_reviewed, "2026-10-15");

// 2. Re-exporting an imported project keeps the original provenance.
const again = store.projectExport(project, "Legal Team");
const { project: reimported } = store.validateProjectImport(again, { importedBy: "Someone Else" });
assert.equal(reimported.imported.from, "Mai Tran");
assert.equal(reimported.imported.exportedAt, "2026-12-20T11:00:00.000Z");

const rejects = (mutate, pattern, label) => {
  const file = clone(exported);
  mutate(file);
  assert.throws(() => store.validateProjectImport(file, { importedBy: "X" }), pattern, label);
};

// 3. An ANSWER whose quote is not in the cited section is rejected.
rejects((f) => { f.project.items[0].citations[0].quote = "Customer data is encrypted with a one-time pad."; }, /not in the cited section/, "tampered quote");
rejects((f) => { f.project.sections[0].text = "Something else entirely, much longer than a quote."; }, /not in the cited section/, "tampered section");
// 4. An ANSWER with no verified citation is rejected.
rejects((f) => { f.project.items[0].citations[0].verified = false; }, /marked Supported but no verified quote/, "unverified ANSWER");
rejects((f) => { f.project.items[0].citations = []; }, /marked Supported but no verified quote/, "bare ANSWER");
rejects((f) => { f.project.items[0].level = "ANSWER"; f.project.items[1].level = "ANSWER"; f.project.items[1].citations = []; }, /marked Supported/, "second item");
// 5. Shape and field checks.
rejects((f) => { f.format = "something-else"; }, /not an Evidence Check project export/, "format");
rejects((f) => { f.version = 2; }, /format version/, "version");
rejects((f) => { f.project.items[0].level = "APPROVED"; }, /unknown verdict level/, "level");
rejects((f) => { f.project.items[0].text = 42; }, /must be text/, "type");
rejects((f) => { f.project.items[0].text = "x".repeat(20001); }, /longer than 20000/, "item text length");
rejects((f) => { f.project.items = Array.from({ length: 301 }, (_, i) => ({ ...f.project.items[0], id: `Q${i}` })); }, /more than 300 questions/, "too many items");
rejects((f) => { f.project.sections[0].text = "x".repeat(500001); }, /(longer|more) than 500000 characters/, "section size");
rejects((f) => { f.project.sections[0].source_type = "OTHER"; }, /unknown source type/, "source type");
rejects((f) => { f.project.trail[0].type = "deleted"; }, /unknown event type/, "trail type");
rejects((f) => { f.project.trail[0].itemId = "NOPE"; }, /not in the file/, "trail item");
rejects((f) => { f.project.reviews["SEC-1"][0].human_action = "DELETE"; }, /unknown action/, "review action");
rejects((f) => { f.project.reviews["SEC-1"][0].timestamp = "not a date"; }, /not a valid date/, "review date");
rejects((f) => { f.project.reviews["NOPE"] = []; }, /not in the file/, "review item");
rejects((f) => { f.project.name = ""; }, /empty/, "name");
rejects((f) => { f.project.items[1].id = "SEC-1"; }, /share the id/, "duplicate id");

// 6. A re-check resting on an attestation quote is accepted.
const withRecheck = clone(exported);
const ATTEST = "We perform penetration testing every quarter.";
withRecheck.project.sections.push({
  doc_id: "SEC-POL", section_id: "§2", title: "Testing", text: "We test.", doc_date: "2026-11-01", last_reviewed: "2026-10-15", source_type: "DOC",
});
withRecheck.project.items.push({
  id: "SEC-3", text: "Do you pen test?", topic: "Testing", level: "REVIEW", draft_answer: "", reason: "No evidence.",
  citations: [], flags: ["NO_EVIDENCE"], gap_type: "MISSING_DOC", ask_whom: "Security lead", ask_what: "Pen testing?", confidence: 0.2,
});
withRecheck.project.rechecks["SEC-3"] = {
  item: {
    id: "SEC-3", text: "Do you pen test?", topic: "Testing", level: "ANSWER", draft_answer: "Yes. " + ATTEST, reason: "Based on human attestation by Jane Doe.",
    citations: [{ doc_id: "ATTEST-1", section_id: "§1", quote: ATTEST, verified: true }], flags: [], gap_type: "NONE", ask_whom: null, ask_what: null, confidence: 0.9,
  },
  attestation: { text: ATTEST, attested_by: "Jane Doe", date: "2026-12-20" },
  before: { level: "REVIEW", reason: "No evidence." },
  at: "2026-12-20T12:00:00.000Z",
};
const okRecheck = store.validateProjectImport(withRecheck, { importedBy: "Legal" });
assert.equal(okRecheck.project.rechecks["SEC-3"].item.level, "ANSWER");
assert.equal(okRecheck.project.rechecks["SEC-3"].attestation.attested_by, "Jane Doe");
// A re-check ANSWER that cites an attestation quote not in the statement is rejected.
const badRecheck = clone(withRecheck);
badRecheck.project.rechecks["SEC-3"].attestation.text = "Something unrelated that they said instead.";
assert.throws(() => store.validateProjectImport(badRecheck, { importedBy: "Legal" }), /not in the cited section/);

// 7. Script-like text is kept as plain data, never executed or trusted.
const html = clone(exported);
html.project.name = '<img src=x onerror=alert(1)>';
html.project.items[1].text = "<script>alert(1)</script>";
const safe = store.validateProjectImport(html, { importedBy: "Legal" });
assert.equal(safe.project.name, '<img src=x onerror=alert(1)>');
assert.equal(safe.project.items[1].text, "<script>alert(1)</script>");

console.log("project store tests: ok");
