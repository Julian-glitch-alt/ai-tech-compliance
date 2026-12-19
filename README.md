# AI Tech Compliance — Evidence Check

Other tools help you answer security questionnaires faster. This one stops the answers you can't prove.

Live demo: <LIVE_URL>

## The problem

SaaS companies, and especially ones shipping AI features, get security and AI questionnaires from customers before a deal closes. The answers a company sends become contractual representations: "we never train on your data", "we retain zero data", "our SOC 2 covers the AI assistant". The dangerous failure is not a blank answer. It is a confident claim the company cannot prove. "Zero data retention" is false if the model provider keeps prompts for 30 days for abuse monitoring, and "no training" can be true for the core product but false for a beta feature. Our research notes (`RESEARCH-2026-12-19.md`) collect these points from industry write-ups, for example the 30-day API log retention default in [securityboulevard.com](https://securityboulevard.com/2026/11/ai-vendor-due-diligence-what-to-ask-and-where-the-answers-live/) and the SOC 2 scope gap described in the same article: "The report is real. It just does not describe what you are buying."

## How it works

1. **Corpus with section ids.** Company documents (policies, a DPA excerpt, a SOC 2 summary, a vendor list, a live IAM config export, prior answers) are split into sections, each with an id like `RET-POL §3`, a date, and a last-reviewed date.
2. **Model drafts verdict JSON with verbatim citations.** The model reads the whole corpus (no vector search; the demo corpus is small) and returns, per question, a level, a draft answer, flags, and quotes copied character-for-character from the sections it relies on.
3. **Deterministic code verifies every quote and applies rules.** Pure functions in `src/rules.py` check each quote against the source text and apply the hard rules below. No model call.
4. **Three verdicts.** `ANSWER` (green: directly confirmed), `REVIEW` (yellow: a human must decide), `CANNOT_CLAIM` (red: the claim is false or cannot be proven).
5. **Human review queue and gap list.** Every `REVIEW` and `CANNOT_CLAIM` names whom to ask and what to ask; the gap list separates missing documents from missing controls.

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

**Cross-model check.** To test that the effect comes from the harness and not from one model, the same benchmark (same prompt, same rules, same answer key, 3 runs per mode) was run on three Fireworks serverless models from different families. Mean dangerous errors per run (out of 10 traps, dev + holdout) went from model-alone to harness as follows (the harness over-blocked at most one of 4 dev clean items on average for each model): `deepseek-v4p1-flash-1214` 7.0 to 0.0; `glm-5p3-flash` 5.3 to 0.0; `minimax-m4` 4.7 to 0.0. This is directional evidence only: with 16 items and 10 traps, a difference of 1–2 items is noise, and holdout has only 2 traps. Full table and cost: `runs/cross-model-*.md`.

## Run it locally

```bash
uv venv
uv pip install -r requirements.txt --python .venv/bin/python
cp .env.example .env        # then set FIREWORKS_API_KEY (optionally FIREWORKS_MODEL)
source .venv/bin/activate
python -m src.eval --runs 3 --modes harness,baseline   # 96 API calls, about $0.05, cached in runs/cache
python -m src.export_demo                              # rebuilds web/data/demo.json from the saved runs
python -m http.server -d web                           # open http://localhost:8000
python -m pytest -q                                    # 60 tests, no API calls
```

## Repo layout

```
src/
  corpus.py       load documents, config export, prior answers, questionnaire into Sections
  schema.py       pydantic models: Section, Citation, Item, Verdict, ReviewEvent
  engine.py       prompt, LLM call, JSON coercion, harness and baseline entry points
  rules.py        deterministic citation checks and hard rules (pure functions)
  llm.py          Fireworks chat client with retries, local cache, cost estimate
  eval.py         benchmark harness vs baseline, writes runs/eval-*.md
  export_demo.py  builds web/data/demo.json for the static site
data/kestrel/     8 demo documents, IAM config export, prior answers, 16 questions, answer key
  TRAPS.md        Vietnamese summary of the 16 items and their traps
runs/             saved run JSON, eval reports, PROMPT_LOG.md
tests/            unit tests for corpus, schema, rules, engine, eval, llm, data
web/              static landing page and 4-view demo app (reads web/data/demo.json)
```

## How this was built

Built 2026-12-18 to 2026-12-20 during the Fireworks Ultra-fast Buildathon (Indie track, Nexus Auto option). Coding agent: Claude Code routed through Fireworks Nexus. Planning and coordination turns ran on Claude, selected by Nexus Auto; implementation subagents ran on DeepSeek V4.1 Flash via Nexus. The app's runtime model is DeepSeek V4.1 Flash on Fireworks serverless. All code is new; no prior project code was used. Third-party assets: the Barlow font files in `web/fonts/` (SIL Open Font License 1.1) and Ubuntu Sans Mono (Ubuntu Font Licence); Python libraries listed in `requirements.txt`.

## Limitations and roadmap

- **Reads documents, not live systems.** Evidence comes from exported files. Next: connectors for AWS and Google Workspace so configuration evidence is read directly.
- **Human attestation loop (in progress).** The engine already supports a `HUMAN_ATTESTATION` source type; next is a UI box where a reviewer pastes a named, dated confirmation and the item is re-run, with answers resting only on it saying whose word they are.
- **Ingestion.** Only Markdown and JSON exports today. Next: PDF, DOCX, and XLSX ingestion.
- **Retrieval.** The whole corpus goes into the prompt. Larger corpora need section retrieval, with the same verbatim citation check afterwards.
- **Multi-tenant isolation.** The demo is single-company; a hosted version needs per-tenant data separation.
- **Vendor-side review.** The "D" side (checking a vendor's claims against their SOC 2 report) can reuse the same engine and is planned next.

## License

MIT. See `LICENSE`.
