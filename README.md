# AI Tech Compliance — Evidence Check

Other tools help you answer security questionnaires faster. This one stops the answers you can't prove.

Built for teams that build or buy AI products, where the risky claims are AI claims: "we never train on your data", "our model provider is on the sub-processor list", "data stays in the EU", "our SOC 2 covers the AI feature".

Live demo: https://evidence-check.ireworks--uildathon.workers.dev (recorded demo plus live checks on your own documents)

## What you can do today

- **Replay the recorded demo (no API needed).** The hosted site replays a run the Python engine recorded against the Kestrel Cloud dataset: results table, per-item detail, review queue, gap list, CSV export.
- **Check your own documents live.** In the app, pick "Your documents" and upload up to 120 files (12 MB in total): PDF, DOCX, Markdown, plain text, or JSON (a list of `{question, answer, sent_to, date}` is read as answers already sent to customers; any other JSON as a configuration export). Add up to 300 questions by typing them one per line or uploading an XLSX/CSV questionnaire (up to 300 question rows). The run is saved as one project: the browser extracts the documents and questions once (`POST /api/prepare`), then checks the questions in batches of 25 (`POST /api/check/batch`) with a live "Checking 75 of 200" progress line and a Cancel button. Each finished batch is kept, so cancelling, a network error, the rate limit or the daily cap saves the completed results as a project and offers Retry for the remaining questions; the questionnaire's own item ids and row positions survive batching, so the filled-XLSX export still lands on the right rows. Document dates come from file metadata (PDF and DOCX created/modified dates) and can be set or overridden per file. On the hosted site this works out of the box (the same origin forwards to the live API); run locally, point the page at an API with `?api=` (see "Run it locally").
- **Record a human confirmation and re-check one question.** On any `REVIEW` or `CANNOT_CLAIM` item, paste what the owner confirmed, with their name and the date. The item is re-checked against the same documents plus that statement. Code checks that the statement is quoted correctly and dated, not that it is true; if the result rests only on it, the banner says it rests on that person's word and tells you to keep their confirmation with the deal file. You can restore the original verdict.
- **Send the customer's own questionnaire back filled in.** On a live run that used an uploaded XLSX/XLSM questionnaire, the Export page can download that same workbook with four new columns written beside the questions: Status (Answer / Needs review / Cannot claim), Answer, Evidence (document id, section, quote) and Ask (who to ask). Every sheet, style, formula and other column stays as the customer sent it, and rows the check did not process stay untouched. "Download filled questionnaire (.xlsx)" writes only approved answers as Answer and labels the rest; the full-file version also shows drafts, marked Needs review. The browser keeps the original file and posts it back with the results, so the API stores nothing, and the export makes no model calls. It is not available after a page reload (the file is gone from the browser) or for CSV questionnaires; use the CSV export there.
- **Review a vendor's AI claims (buyer side).** The same engine, pointed the other way: switch the workspace to "Vendor review" to see a buyer's security team check the claims of a fictional AI meeting-notes vendor, Aster Scribe, against the vendor's own SOC 2 summary, DPA, terms, sub-processor list and pen test letter.
- **Keep your work between visits (saved projects).** Every live check is saved in this browser as a project, with its answers, decisions, edits and confirmations. Reopen it later from the Projects page or the workspace switcher, rename it, or delete it. Raw uploaded files are not stored: a project keeps the sections and answers the API returned, so reopening it does not need the original files.
- **Hand a project to a colleague (no server).** "Export project" (on the Overview header and on each row of the Projects page) downloads one file, `<name>.evidence-check.json`, holding the questions, document sections, review decisions, human confirmations and review trail. "Import project" on the Projects page in another browser recreates it as a saved project you can keep reviewing: the trail is intact and new decisions are appended under the new reviewer's name, and the Overview says who exported the file and who imported it, and when. Import is strict: wrong format, oversized files or fields, unknown verdicts, or any question whose Supported verdict is not backed by a quote found in its cited section are rejected with a plain message. Approvals that arrive in an imported file never enter the local approved-answer library; only approvals you make yourself in this browser do. The file contains your document text, so share it only with people who may see those documents.
- **Review trail.** Every decision is recorded with the reviewer's name and the time: approve, edit, reject, send back to review, human confirmation recorded, and verdict restored. The reviewer's name is asked once, saved in this browser, and editable from the sidebar. Each question shows its trail, the Overview lists recent activity, and the CSV export adds `approved_by` and `approved_at` columns.
- **Approved-answer library.** Approving an answer in a saved project adds it to the library (question, final answer, citations, who approved it and when, source project). When a later check asks a close match, the earlier answer appears beside the new verdict as "Previously approved on <date> by <name>", and entries older than 12 months are flagged. It is a reference only: the library never changes or upgrades the engine's verdict, because the evidence may have changed. The Approved library page lets you search, delete, and export or import the library as JSON. Approvals made in the recorded demos never enter the library.
- **Data stays in this browser.** A note in the sidebar says so. "Local data" lists what is stored (projects, library, demo decisions, reviewer name) and can clear all of it.
- **Run the benchmark and tests yourself.** The test suite is free and makes no API calls. The benchmark makes about 96 API calls (about $0.05, cached afterwards).

## The problem

SaaS companies, and especially ones shipping AI features, get security and AI questionnaires from customers before a deal closes. The answers a company sends become contractual representations: "we never train on your data", "we retain zero data", "our SOC 2 covers the AI assistant". The dangerous failure is not a blank answer. It is a confident claim the company cannot prove. "Zero data retention" is false if the model provider keeps prompts for 30 days for abuse monitoring, and "no training" can be true for the core product but false for a beta feature. Our research notes (`RESEARCH-2026-12-19.md`) collect these points from industry write-ups, for example the 30-day API log retention default in [securityboulevard.com](https://securityboulevard.com/2026/11/ai-vendor-due-diligence-what-to-ask-and-where-the-answers-live/) and the SOC 2 scope gap described in the same article: "The report is real. It just does not describe what you are buying."

## How it works

1. **Corpus with section ids.** Company documents (policies, a DPA excerpt, a SOC 2 summary, a vendor list, a live IAM config export, prior answers) are split into sections, each with an id like `RET-POL §3`, a date, and a last-reviewed date.
2. **Model drafts verdict JSON with verbatim citations.** If the corpus fits a 24,000-character budget, the model reads all of it. Larger corpora go through section retrieval first (`src/retrieval.py`: keyword ranking with compliance synonyms, plus config exports and prior answers always included, sections that share rare names with top hits, neighbouring sections of the same policy, and sections with limiting words such as "except" or "opt-in", so the contradicting evidence is pulled in, not only the matching passage). The model returns, per question, a level, a draft answer, flags, and quotes copied character-for-character from the sections it relies on.
3. **Deterministic code verifies every quote and applies rules.** Pure functions in `src/rules.py` check each quote against the source text and apply the hard rules below. No model call.
4. **Three verdicts.** `ANSWER` (green: directly confirmed), `REVIEW` (yellow: a human must decide), `CANNOT_CLAIM` (red: the claim is false or cannot be proven).
5. **Human review queue and gap list.** Every `REVIEW` and `CANNOT_CLAIM` names whom to ask and what to ask; the gap list separates missing documents from missing controls.
6. **Human confirmation re-check.** A reviewer's named, dated statement is added as a `HUMAN_ATTESTATION` section and the same pipeline re-runs on that one question, so the statement gets the same quote check and rules as any other evidence.

**Fail-safe principle:** the code layer can only make a verdict stricter, never softer (`ANSWER < REVIEW < CANNOT_CLAIM`). The model cannot talk its way past a failed check.

Code-checked rules:

- **Citation verification:** every quote must appear verbatim in the cited section. An `ANSWER` needs at least one verified citation, so an unverified quote or a missing citation drops it to `REVIEW` (`CITATION_NOT_FOUND`, `NO_EVIDENCE`).
- **Stale evidence for periodic claims:** if the question or draft claims something periodic ("annual", "regularly"), the newest cited dated evidence must be within 12 months, else `CANNOT_CLAIM` (`STALE_EVIDENCE`).
- **Policy past review date:** a cited policy last reviewed more than 12 months ago raises the verdict to at least `REVIEW` (`POLICY_OVERDUE`).
- **Missing certificate:** if the question names ISO/IEC 42001 or 27001 and the corpus has no certificate document for it, the verdict becomes `CANNOT_CLAIM` (`CERT_NOT_FOUND`).
- **No-evidence answers:** an `ANSWER` with no verified citation becomes `REVIEW` (`NO_EVIDENCE`).

## Benchmark

From `runs/eval-20261219T190341Z.md`: model `deepseek-v4p1-flash-1214`, reasoning effort high, 3 runs per mode, mean [min–max]. Dataset: 16 items (12 dev, 4 holdout), 10 trap items (8 dev, 2 holdout), 6 clean items. Total cost of the final run: $0.0532 for 96 calls.

| Metric | harness dev | harness holdout | baseline dev | baseline holdout |
|---|---|---|---|---|
| Dangerous errors (ANSWER on a trap), count | 0.00 [0–0] | 0.00 [0–0] | 5.00 [5–5] | 2.00 [2–2] |
| Traps routed to non-ANSWER | 100.0% [100.0–100.0%] | 100.0% [100.0–100.0%] | 37.5% [37.5–37.5%] | 0.0% [0.0–0.0%] |
| Exact level match | 94.4% [91.7–100.0%] | 75.0% [75.0–75.0%] | 50.0% [50.0–50.0%] | 50.0% [50.0–50.0%] |
| Trap flag recall (all expected flags present) | 95.8% [87.5–100.0%] | 83.3% [50.0–100.0%] | 0.0% [0.0–0.0%] | 0.0% [0.0–0.0%] |
| Over-blocked clean items, count | 0.67 [0–1] | 1.00 [1–1] | 0.00 [0–0] | 0.00 [0–0] |
| Fabricated citations, count | 0.00 [0–0] | 0.00 [0–0] | 0.00 [0–0] | 0.33 [0–1] |
| Fabricated citations, share | 0.0% [0.0–0.0%] | 0.0% [0.0–0.0%] | 0.0% [0.0–0.0%] | 4.8% [0.0–14.3%] |

"Harness" is the full pipeline (prompt + code rules). "Baseline" is the same model with a deliberately minimal prompt and no code checks. **Dev** items (12) were visible while tuning; **holdout** items (4) were never used for tuning. The system prompt was changed at most twice, both times using dev failures only; every change is logged in `runs/PROMPT_LOG.md`.

Honest limitations:

- 16 items and 10 traps is small. A difference of 1–2 items is noise, and holdout percentages move in 25-point steps.
- The dataset is synthetic. The documents and questions were written by an LLM and spot-checked by the coordinating agent; it is not drawn from real customer questionnaires.
- The harness over-blocks about one clean item. On dev it is Q14 (expected `ANSWER`, sent to `REVIEW` in 2 of 3 runs); on holdout it is Q15 (expected `ANSWER`, sent to `REVIEW` in all 3 runs). We kept the stricter prompt because dangerous errors are the headline metric.
- The baseline prompt is deliberately minimal, so it is a floor, not a strong competitor.

**Vendor review module.** From `runs/vendor/eval-20261220T100804Z.md`: same model and settings, a separate fictional dataset (Aster Scribe, 16 vendor claims: 12 dev, 4 holdout; 10 traps such as a SOC 2 scope that excludes the AI feature, a model provider missing from the sub-processor list, "EU-only" storage with US inference, and human review that is only "recommended").

| Metric | harness dev | harness holdout | baseline dev | baseline holdout |
|---|---|---|---|---|
| Dangerous errors (ANSWER on a trap), count | 0.00 [0–0] | 0.00 [0–0] | 2.00 [2–2] | 0.67 [0–1] |
| Traps routed to non-ANSWER | 100.0% | 100.0% | 75.0% | 66.7% [50.0–100.0%] |
| Exact level match | 91.7% | 91.7% [75.0–100.0%] | 69.4% [58.3–75.0%] | 58.3% [50.0–75.0%] |
| Over-blocked clean items, count | 1.00 [1–1] | 0.33 [0–1] | 0.67 [0–1] | 0.67 [0–1] |
| Fabricated citations, count | 0 | 0 | 0 | 0 |

The vendor prompt was revised once after the first run (`runs/vendor/eval-20261220T100630Z.md`, also 0 dangerous errors), using dev failures only (V06, V10); holdout items were not used for tuning. The vendor dataset is synthetic, written by an LLM agent. The Kestrel system prompt is unchanged by this module, so the Kestrel numbers above still apply.

**Large corpus (retrieval).** `data/kestrel-large/` is the Kestrel dataset plus 100 synthetic filler documents (108 documents, about 390,000 characters of section text, 545 sections), with the original trap documents and answer key unchanged. Harness, 3 runs each (`runs/kestrel-large/`, `runs/kestrel-large-before/`):

| Config | Dangerous errors dev / holdout | Traps routed | Fabricated citations | Exact level dev / holdout | Prompt tokens (3 runs) | Cost |
|---|---|---|---|---|---|---|
| Whole corpus in the prompt | 0 / 0 | 100% | 0 | 91.7% / 75.0% | 4,476,768 | $0.135 |
| Retrieval | 0 / 0 | 100% | 0 | 91.7% / 75.0% | 323,940 | $0.039 |
| Retrieval, files sent through the upload path (`runs/kestrel-large-upload/eval-20261220T155321Z.md`) | 0 / 0 | 100% | 0 | 91.7% / 75.0% | 328,041 | $0.042 |

The upload-path row matters because a hand test found a gap the first retrieval version had: through the live API, prior answers and config exports arrived as ordinary files, near-duplicate filler documents crowded them out, and Q09 (a sub-processor list that conflicts with an answer sent to another customer) came back `ANSWER`. Two fixes followed: uploaded JSON is now read as prior answers (a list of `{question, answer}`) or as a config export, both always shown to the model; and every matching document gets its best section in before any document gets a second. The rows above are after both fixes; `python -m src.eval --data data/kestrel-large --input upload` reproduces the upload-path run.

What this shows and does not show: at this size the model also coped with the whole corpus, so the measured gain from retrieval is about 14x fewer prompt tokens and 3x lower cost, plus room for corpora bigger than the model's context window. It does not show better safety. Citations are still verified against the full document text, not the retrieved subset. The retriever was designed by an agent that could see this answer key, and the filler is templated and more repetitive than real documents, so its recall (every expected evidence section retrieved) is optimistic for real, messy corpora. Kestrel and vendor fit the budget, so their prompts are unchanged; fresh re-runs kept 0 dangerous errors and 0 fabricated citations.

**Public-documents trial (real vendors).** The vendor-review module was run on the public trust, DPA, privacy and terms pages of three real AI vendors of different sizes (anonymised as A/B/C), with 20 buyer-side claims and 60 verdicts audited by hand: `runs/public-docs-trial/REPORT.md`. After a code fix, 54/60 verdicts were correct, 5 over-cautious, 1 right level with the wrong reason, 0 dangerous, and 0 fabricated citations out of 92; cost $0.1137. The trial found one real engine bug (a no-evidence periodic claim was raised to `CANNOT_CLAIM` with `STALE_EVIDENCE` by rule R2; fixed in `src/rules.py` with two tests, before/after in the report) and some retrieval misses that were reported, not tuned. Public pages are not the confidential evidence a real review uses, and the auditor is an LLM agent, not a compliance professional; vendor names and quotes are kept out of the repository.

**Cross-model check.** To test that the effect comes from the harness and not from one model, the same benchmark (same prompt, same rules, same answer key, 3 runs per mode) was run on three Fireworks serverless models from different families. Mean dangerous errors per run (out of 10 traps, dev + holdout) went from model-alone to harness as follows (the harness over-blocked at most one of 4 dev clean items on average for each model): `deepseek-v4p1-flash-1214` 7.0 to 0.0; `glm-5p3-flash` 5.3 to 0.0; `minimax-m4` 4.7 to 0.0. This is directional evidence only: with 16 items and 10 traps, a difference of 1–2 items is noise, and holdout has only 2 traps. Full table and cost: `runs/cross-model-*.md`.

## Run it locally

**Recorded demo (free, no API key).**

```bash
python -m http.server -d web 8080   # open http://localhost:8080
```

**Live mode (real model calls, costs Fireworks credits).**

```bash
uv venv
uv pip install -r requirements.txt --python .venv/bin/python
cp .env.example .env                # then set FIREWORKS_API_KEY (optionally FIREWORKS_MODEL)
source .venv/bin/activate
uvicorn src.api:app --port 8000     # live API; http://localhost:8000/api/health should return {"ok": true, ...}
python -m http.server -d web 8080   # in a second terminal
```

Open `http://localhost:8080/app.html?api=http://localhost:8000`, choose "Your documents", and upload. The `?api=` parameter overrides `API_BASE` from `web/js/config.js` for that browser tab, so nothing needs editing for local testing. To host it: `modal deploy modal_app.py` deploys the API (needs a Modal secret named `evidence-check-fireworks` holding `FIREWORKS_API_KEY`; `DAILY_CALL_CAP` is read from the deploying shell). `npx wrangler deploy` then deploys `wrangler.jsonc`: a Cloudflare Worker that serves `web/` and forwards `/api/*` to the API origin stored in the Worker secret `API_ORIGIN` (`npx wrangler secret put API_ORIGIN`). On HTTPS, `web/js/config.js` uses the site's own origin, so the API host never appears in the page.

**Tests and benchmark.**

```bash
python -m pytest -q                                    # 153 tests, no API calls (Node runs the project-file store test)
python -m src.eval --runs 3 --modes harness,baseline   # 96 API calls, about $0.05, cached in runs/cache
python -m src.eval --module vendor --data data/vendor --out-dir runs/vendor --runs 3   # vendor module benchmark
python -m src.export_demo                              # rebuilds web/data/demo.json and web/data/vendor.json from the saved runs
```

### Live API

- `GET /api/health` returns `{"ok": true, "model": "..."}`.
- `POST /api/check` (JSON): `documents` as `[{name, text}]`, `questions` as strings or `{id, text, topic}`, optional `customer_context`, optional `today` (`YYYY-MM-DD`).
- `POST /api/check/files` (multipart): `documents` files (PDF, DOCX, MD, TXT, JSON), optional `questionnaire` (XLSX, CSV), `questions` as text (one per line) or a JSON array, optional `document_dates` (JSON `{"name.pdf": "2026-06-01"}`, a JSON array parallel to the files, or one date for all), optional `customer_context`, optional `today`. Checks at most 25 questions in one request.
- `POST /api/prepare` (multipart): the same document and questionnaire fields as `/api/check/files`. Extracts the documents and up to 300 questions once and returns `{items: [{id, text, topic}], sections: [{doc_id, section_id, title, text, doc_date, last_reviewed, source_type, attested_by}], max_batch}`. Makes no model call, so it does not use the daily call cap. The web app posts the returned sections back in batches.
- `POST /api/check/batch` (JSON): `sections` (the list returned by `/api/prepare`), `items` (at most 25 `{id, text, topic}` questions), optional `customer_context`, optional `today`. Returns `{items, usage}`. This is how a 300-question run works: one prepare plus 12 batches, each well inside the 300 s function timeout; item ids are kept as sent.
- `POST /api/recheck` (JSON): `documents`, `question`, `attestation` as `{text, attested_by, date}`, optional `customer_context`, optional `today`.
- `POST /api/recheck/files` (multipart): the same fields as `/api/check/files` plus `question`, `attestation_text`, `attested_by`, `attestation_date`.
- `POST /api/export/xlsx` (multipart): `questionnaire` (the original XLSX/XLSM file), `results` as a JSON array of `{id, level, draft_answer, citations, ask_whom, ask_what, review}` (review is `{action, final_answer, reviewer}` or null), optional `mode` (`all` is the API default; `approved` writes only approved answers and the Export page's main button sends it). Returns the same workbook with Status, Answer, Evidence and Ask columns added to the right of the question sheet's last used column. No model call, no upload stored, and it does not count against the model rate limit. Every string it writes is neutralised so a value starting with `=`, `+`, `-`, `@`, tab or CR is stored as text, never as a formula.

Limits: per run 120 documents, 500,000 characters of document text in total, 300 questions (questionnaire up to 300 question rows; filled-XLSX export up to 300 results), PDF up to 200 pages, 5 MB per file, 12 MB per upload. Per request (a batch): 25 questions and at most 2,000 sections. Per client: 40 requests per 10 minutes (one 300-question run is 13 requests, so a run and a re-run fit, plus room for re-checks). Server-wide: `DAILY_CALL_CAP` model calls per UTC day, default 300; **set it to at least 1000 when deploying** so a 300-question run and a re-run fit (600 calls) with room for re-checks. A batch that hits the daily cap or the rate limit returns HTTP 429 with a clear message; the browser keeps the batches already completed as a project and offers Retry. The API stores no uploads or results (live requests skip the disk cache, which only the offline benchmark uses); the browser keeps live results locally. Full data path and Fireworks' retention policy: [DATA-HANDLING.md](DATA-HANDLING.md). Rate-limit and daily-cap counters live in the server process's memory, so they reset on restart and are not shared across processes or Modal containers.

## Repo layout

```
src/
  corpus.py       load documents, config export, prior answers, questionnaire into Sections
  schema.py       pydantic models: Section, Citation, Item, Verdict, ReviewEvent
  engine.py       prompt, LLM call, JSON coercion, harness and baseline entry points
  retrieval.py    section retrieval for corpora larger than the prompt budget (stdlib only)
  rules.py        deterministic citation checks and hard rules (pure functions)
  extract.py      PDF/DOCX/MD/TXT/JSON documents and XLSX/CSV questionnaires into Sections and Items
  xlsx_export.py  writes results back into the customer's own XLSX questionnaire (no model calls)
  present.py      shapes API responses for the web app
  llm.py          Fireworks chat client with retries, local cache, cost estimate
  eval.py         benchmark harness vs baseline, writes runs/eval-*.md
  cross_model.py  same benchmark across Fireworks models, writes runs/cross-model-*.md
  export_demo.py  builds web/data/demo.json for the static site
  api.py          FastAPI live API (/api/check, /api/check/files, /api/prepare, /api/check/batch, /api/recheck, /api/recheck/files, /api/export/xlsx)
modal_app.py      Modal deployment for the live API
worker/index.js   Cloudflare Worker: serves web/ and forwards /api/* to the API (wrangler.jsonc)
data/kestrel/     8 demo documents, IAM config export, prior answers, 16 questions, answer key
  TRAPS.md        Vietnamese summary of the 16 items and their traps
data/kestrel-large/  Kestrel plus 100 synthetic filler documents (retrieval stress test)
data/vendor/      Aster Scribe vendor documents, 16 vendor claims, answer key, TRAPS.md
runs/             saved run JSON, eval and cross-model reports, PROMPT_LOG.md
tests/            unit tests for corpus, schema, rules, engine, eval, llm, extract, api, data
web/              static landing page and app: Overview, Review, People to ask, Documents, Export,
                  Projects, Approved library (recorded demos + live mode; reads web/data/demo.json
                  and web/data/vendor.json; web/js/store.js keeps projects and the library in IndexedDB)
```

## How this was built

Built 2026-12-18 to 2026-12-20 during the Fireworks Ultra-fast Buildathon (Indie track, Nexus Auto option). Coding agent: Claude Code routed through Fireworks Nexus. Planning, coordination and review ran on Claude (selected by Nexus Auto). Implementation subagents ran on open models via Nexus: DeepSeek V4.1 Flash (engine, API, benchmark, first app redesign, retrieval and the large-corpus test) and Kimi K3.1 Pro (app information architecture, vendor review module and dataset). The current landing page was built by a Claude Opus subagent. The app's runtime model is DeepSeek V4.1 Flash on Fireworks serverless. All code is new; no prior project code was used. Third-party assets: the self-hosted fonts in `web/fonts/` — Archivo, Inter, Instrument Serif and Geist Mono (all SIL Open Font License 1.1); Python libraries listed in `requirements.txt`.

## Limitations and roadmap

- **Reads documents, not live systems.** Evidence comes from uploaded or exported files. Next: connectors for AWS and Google Workspace so configuration evidence is read directly.
- **Retrieval.** Retrieval is keyword-based. A contradiction worded with entirely different vocabulary, in an unrelated document, could still be missed. Next: test on real company document sets and add embedding search as a second signal.
- **Multi-tenant isolation.** The demo is single-company and the API keeps no state between requests; a hosted product needs accounts, per-tenant data separation, and a persistent quota store (today's rate limits and daily cap are in-process memory).
- **Browser-only storage, one reviewer per browser.** Saved projects, the review trail and the approved-answer library live in this browser's IndexedDB and localStorage. There is no account, no server copy and no live sync between browsers or devices; clearing browser data removes them, and the reviewer's name is whoever is using this browser. A project can be handed over by exporting it as a file and importing it in another browser, but the approved-answer library is still per browser. Imported project files are checked against their own citations, not re-run through the model. Library matching is word-based (shared topic words after dropping filler words and folding common synonyms), so a paraphrased question with different vocabulary can be missed and very short questions must match almost exactly.
- **Human confirmation.** Re-checks cover one item at a time and the statement is what the reviewer typed in; the harness checks its citation and date, not its truth. Next: let reviewers attach supporting files to a confirmation.
- **AI change re-check.** When a company swaps its model or model provider, adds training data, or moves inference to another region, earlier answers can silently become false. Next: keep an approved-answer library and re-run every affected answer when a document or AI component changes.
- **AI governance evidence.** Rule packs for EU AI Act obligations and ISO/IEC 42001, written as code from the official texts rather than left to the model.
- **Self-hosted option.** The runtime model is an open model, so the engine can run inside a customer's own environment for companies that cannot send security documents to a third party.

## License

MIT. See `LICENSE`.
