# Where your documents go

Written for a security reviewer deciding whether to upload company documents to Evidence Check. It describes this repository's code as of 2026-12-20. Evidence Check is a hackathon project. It holds no certification (no SOC 2, no ISO 27001), and no one has audited it.

## The path of one request

1. **Your browser.** It reads the files you pick and sends them to the Evidence Check API over HTTPS.
2. **The Evidence Check API** (`src/api.py`, hosted on Modal when deployed):
   - extracts the text in memory (`POST /api/prepare`, no model call);
   - for a large questionnaire, the browser posts those sections back in batches of up to 25 questions (`POST /api/check/batch`);
   - picks the relevant sections for each batch;
   - sends each question with those sections to the model;
   - checks every quote against your text;
   - returns the results. Each request is held in memory only; nothing is stored between batches by the API.
3. **The model.** DeepSeek V4.1 Flash, an open-weight model, served by Fireworks AI over its chat completions endpoint.
4. **Back in your browser.** Results, review decisions and saved projects stay in the browser's local storage on your machine.

## What is stored, and where

| Place | Stores your documents or results? | Detail |
|---|---|---|
| Evidence Check API | No | Files are held in memory for one request only. Live requests run with the disk cache turned off (`disk_cache=False` in `src/api.py`). A test, `test_live_requests_never_use_the_disk_cache` in `tests/test_api.py`, fails if that changes. The disk cache under `runs/cache` is used only by the offline benchmark. Rate-limit counters hold client addresses and timestamps in process memory. They hold no content and are cleared on restart. Each batch of a large run is a separate in-memory request; the browser holds the completed results between batches. |
| Fireworks AI | No, by Fireworks' published policy (see the next section) | Prompts exist only for the length of the request. Prompt caches live in volatile memory. Fireworks keeps metadata such as token counts. |
| Modal (API host) | Not by this code | This code writes no request bodies to logs. Modal's own platform logs (for example request lines) follow Modal's policies. This document does not cover them. |
| Your browser | Yes | Saved projects, review decisions and your approved-answer library live in this browser only. Clearing the site's data, or using the app's "clear all local data" control, removes them. Nothing syncs between devices or people. |
| An exported project file | Yes, wherever you send it | "Export project" downloads a `.evidence-check.json` file that contains your document text (the extracted sections), questions, answers, review decisions, human confirmations and review trail. It is not encrypted and no server is involved: anyone who receives the file can read all of it, so share it only with people who may see those documents. Importing it stores a copy in the importing browser only; approvals that came in the file do not enter that browser's approved-answer library. |

## Fireworks' published data policy

From Fireworks' documentation, [Zero Data Retention](https://docs.fireworks.ai/guides/security_compliance/data_handling), read on 2026-12-20:

- "Fireworks does not log or store prompt or generation data for open models, without explicit user opt-in."
- With prompt caching, "some prompt data (and associated KV caches) can be stored in volatile memory for several minutes".
- "Fireworks logs metadata (e.g. number of tokens in a request) as required to deliver the service."
- Zero data retention does not apply to the Batch API, or to the Responses API with `store=True`. Evidence Check uses neither: it calls `/chat/completions` (`src/llm.py`).

See also [What Zero Data Retention means at Fireworks](https://fireworks.ai/blog/what-zero-data-retention-means-at-fireworks) and the [Fireworks security page](https://fireworks.ai/security).

## Running it inside your own environment

The model is open-weight and the API is one small Python service, so a company that cannot send documents to a third-party host can run all of it itself:

- **Your own API host:** run `uvicorn src.api:app` on your infrastructure.
- **Your own Fireworks account:** set `FIREWORKS_API_KEY` to your key.
- **Your own model endpoint:** set `FIREWORKS_BASE_URL` and `FIREWORKS_MODEL` to point at any endpoint that speaks the same chat completions API. That includes a dedicated deployment or a model you host yourself.
- **The web app:** serve the `web/` folder from your own host, and point it at your API with `?api=` or `web/js/config.js`.

## What this does not cover yet

- **Access control:** there are no accounts and no per-company isolation. Anyone who can reach a deployed API can send it documents. The API stores nothing, but it would still spend the operator's model credits, up to the daily cap.
- **Encryption of browser data:** local browser storage is not encrypted beyond what the operating system and browser provide.
- **Audit:** no independent party has audited the system or tested it for intrusions.
