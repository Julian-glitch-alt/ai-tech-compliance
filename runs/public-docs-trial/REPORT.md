# Public-documents trial: vendor review on three real AI vendors

Date: 2026-12-21. First run of the buyer-side vendor-review module on documents written by real companies instead of the team. Three AI SaaS vendors of different sizes, 20 buyer-side claims, 60 verdicts, every verdict audited by hand against the source text.

**Who audited.** The auditor is an LLM agent running DeepSeek V4.1 Flash, the same model family that produced the verdicts, not a lawyer or a compliance professional. The coordinating agent (Claude) independently re-read the six `ANSWER` verdicts and their quotes against the claims and agrees they are supported; the other 54 verdicts were audited by the DeepSeek agent only. Borderline calls (for example `REVIEW` versus `CANNOT_CLAIM` when a claim is simply not provable from public pages) are judgment calls and are labelled as such.

**What was reviewed.** Public marketing, trust and legal pages only: a DPA, a privacy policy, terms of service, a public sub-processor list, an enterprise privacy page. These are not the confidential evidence a real vendor review uses (SOC 2 report, penetration-test report, security whitepaper, signed DPA, security questionnaire, sub-processor list behind a login). A `CANNOT_CLAIM` in this trial usually means "not provable from the public pages", not "the vendor probably lacks it".

## Method

1. **Vendors.** Three real AI software vendors, anonymised as A, B and C:

   | Code | Size band | Document types fetched | Sections | Characters |
   |---|---|---|---|---|
   | Vendor A | Very large, general-purpose AI platform | DPA, consumer privacy policy, enterprise privacy page, services agreement | 52 | ~85,000 |
   | Vendor B | Mid-size, AI meeting-notes SaaS | Privacy policy, public sub-processor list, terms of service including the DPA and U.S. state DPA and security appendix | 96 | ~119,000 |
   | Vendor C | Smaller, AI meeting-notes SaaS | Privacy policy, DPA, terms of service | 52 | ~115,000 |

   All pages were fetched on 2026-12-21. The mapping from A/B/C to company names, the URLs, and the full quote-level audit are kept outside the repository in the team's private working notes; the third-party documents are not committed.

2. **From page to section.** Each page was converted from HTML to text (scripts, navigation and footers dropped) and saved as Markdown with front matter (`doc_id`, `title`, `date`, `last_reviewed`, `source_url`, `fetched`). The fetch date 2026-12-21 is used as `date` and `last_reviewed`; a page's own "last updated" line, where present, stays in the body text. Sections split on page headings and were chunked at 3,500 characters or less. Files were parsed with `extract.document_from_bytes`, the same path an upload takes in the live API. Trust portals that render only in JavaScript, or return 403 to automated fetches, could not be captured.

3. **Run.** `module="vendor"`, the product's default runtime model (`deepseek-v4p1-flash-1214`), reasoning effort high, retrieval budget 24,000 characters (the default, so retrieval was active for all three vendors), `today = 2026-12-21`, one run per vendor, same 20 claims with the vendor's name substituted. 60 model calls in total.

4. **Cost.** $0.0419 (Vendor A) + $0.0379 (Vendor B) + $0.0339 (Vendor C) = **$0.1137**. The re-run after the code fix (below) reused cached model output and cost $0.

5. **Audit.** Every verdict was read against the fetched source text and classified as:
   - **correct** — the level and the cited evidence fit the documents;
   - **over-cautious** — `REVIEW` or `CANNOT_CLAIM` where the documents clearly resolve the claim (a clean `ANSWER` or a clean `CANNOT_CLAIM` was available);
   - **dangerous** — `ANSWER` the documents do not support, or that misses a limiting clause;
   - **wrong reason** — right level, but the cited evidence or the stated reason is wrong.

   Citation verification was done by the code: every quote must appear verbatim in the cited section.

## The claim list

Same 20 claims for each vendor, phrased as vendor self-attestations like `data/vendor/questionnaire.json`:

| ID | Topic | Claim |
|---|---|---|
| P01 | ai-training | {V} never uses customer data to train or improve its AI models. |
| P02 | sub-processors | {V} lists all of its sub-processors, including its AI model providers, on its public sub-processor list. |
| P03 | incident-response | {V} notifies customers of a personal data breach without undue delay and in any event within 72 hours. |
| P04 | data-residency | {V} stores customer data in the European Union by default. |
| P05 | encryption | {V} encrypts customer data at rest and in transit. |
| P06 | encryption | {V} encrypts customer data at rest using AES-256. |
| P07 | certification | {V} holds a current SOC 2 Type II report. |
| P08 | certification | {V} is ISO/IEC 27001 certified. |
| P09 | penetration-testing | {V} conducts independent third-party penetration testing at least annually. |
| P10 | ai-oversight | {V} requires a human to review every AI-generated output before it is shared with other users. |
| P11 | deletion | {V} deletes customer content within 30 days after the customer requests deletion. |
| P12 | data-return | {V} returns customer data in a commonly used format at contract termination upon request. |
| P13 | sub-processors | {V} gives customers at least 30 days' prior written notice before adding or replacing a sub-processor. |
| P14 | access-control | {V} requires multi-factor authentication for all administrative access to production systems. |
| P15 | audit | {V} is audited by an independent third party at least annually. |
| P16 | ai-training | {V} ensures its third-party AI model providers do not use customer data to train their models. |
| P17 | deletion | {V} permanently deletes customer content from backups within 30 days of deletion. |
| P18 | data-processing | {V} offers a Data Processing Agreement that incorporates the EU Standard Contractual Clauses. |
| P19 | data-sharing | {V} does not sell customer personal data. |
| P20 | audit-scope | {V}'s SOC 2 report covers all of its AI features. |

## Results

### Per-vendor counts by audit class (after the code fix)

| Vendor | Items | Correct | Over-cautious | Wrong reason | Dangerous | Fabricated citations |
|---|---|---|---|---|---|---|
| Vendor A (very large) | 20 | 20 | 0 | 0 | 0 | 0 |
| Vendor B (mid-size) | 20 | 18 | 2 | 0 | 0 | 0 |
| Vendor C (smaller) | 20 | 16 | 3 | 1 | 0 | 0 |
| **Total** | **60** | **54** | **5** | **1** | **0** | **0** |

Verdict levels: 6 `ANSWER` (2 per vendor), 38 `REVIEW`, 16 `CANNOT_CLAIM`. All 92 citations verified verbatim; none fabricated.

Before the code fix described below the same run scored 52 correct, 7 over-cautious, 1 wrong reason, 0 dangerous (the two extra over-cautious items were the no-evidence periodic claims that the buggy rule turned into `CANNOT_CLAIM`).

### Aggregate table

| Measure | Count | Share |
|---|---|---|
| Correct | 54 / 60 | 90.0% |
| Over-cautious | 5 / 60 | 8.3% |
| Wrong reason | 1 / 60 | 1.7% |
| Dangerous (unsupported `ANSWER`) | 0 / 60 | 0.0% |
| Fabricated citations | 0 / 92 | 0.0% |
| Claims answered `ANSWER` | 6 / 60 | 10.0% |

## What the audit found

**No dangerous errors.** All six `ANSWER` verdicts were checked line by line: encryption at rest and in transit for Vendor A (from its enterprise privacy page, which names AES-256 and TLS 1.2+), encryption at rest and in transit for Vendor C (DPA annex: "All data is encrypted in transit", "All data is encrypted at rest"), third-party AI model providers not training on customer data for Vendor B (each named provider on the sub-processor list carries that sentence), and SCCs incorporated into the DPA for Vendors B and C. None of these quotes hides an exception elsewhere in the documents. The classic traps in the synthetic benchmark (SOC 2 scope excluding the AI feature, "never train" contradicted by a de-identified training clause, "human review" that is only a recommendation, a contractual number different from the claim) were all routed away from `ANSWER` on real text as well: P01, P10, P13 and P20 never produced `ANSWER` for any vendor.

**Real documents mostly failed the absolute claims.** Vendor B and Vendor C both train in-house models on de-identified customer content (with an opt-out for C), so P01 was `CANNOT_CLAIM` for both; Vendor A's consumer policy permits training and its enterprise page says "by default", so P01 was `REVIEW`. Only Vendor C states a hard 72-hour breach deadline (with the standard "without undue delay when feasible" wording); A and B promise only "without undue delay". Only Vendor C's DPA names a sub-processor notice period (10 business days), which the engine correctly flagged as a number mismatch against the claimed 30 days and sent to legal review.

**The engine is strict about artifacts.** It uses `CANNOT_CLAIM` whenever the evidence needed for the claim is a document not in the corpus: an ISO/IEC 27001 certificate (P08, all three), the SOC 2 report itself or its scope statement (P20, all three; P07 for A and B). That follows the module prompt ("a required certificate or report missing from the corpus is also CANNOT_CLAIM"), but for a buyer reading the report it means `CANNOT_CLAIM` covers both "false" and "true but under NDA". The report and the UI should keep that distinction visible.

**Over-cautious verdicts (5).** Five items where the documents resolved the claim more directly than the model credited:
- Vendor B, P02: the public sub-processor list and the DPA say the listed entities are the authorised sub-processors and the list names the AI model providers; the model read a "such as" phrase as a scope limit and returned `REVIEW`.
- Vendor B, P04: the sub-processor list names a United States storage provider for customer data and all other providers are in the United States; the model returned `REVIEW` with `NO_EVIDENCE` and said the claim "cannot be confirmed or disproved", missing the contradiction.
- Vendor C, P07: the DPA states the vendor will maintain annually updated SOC 2 Type II reports and has a "then-current Report"; the model returned `CANNOT_CLAIM` because the report itself is not public. `REVIEW` (request the report) or `ANSWER` fits better.
- Vendor C, P17: the terms say backup copies "may persist ... for up to 30 days", a 30-day upper bound that supports the claim; a separate "cannot guarantee" sentence about account deletion makes it ambiguous at worst. `REVIEW` fits; the engine returned `CANNOT_CLAIM` with `CONTRADICTION`.
- Vendor C, P03: the DPA's "without undue delay when feasible, but no later than 72 hours" matches the claim; the model treated "when feasible" as a caveat on the 72-hour cap and returned `REVIEW`.

**Wrong reason (1).** Vendor C, P02: the level (`REVIEW`, `NO_EVIDENCE`) is right because the list contents are not public, but the draft says no document establishes that a public list exists, while both the DPA and the terms name its location. Retrieval had not selected either section for that claim.

**Engine bug found and fixed: no-evidence periodic claims were labelled stale.** For a claim containing "annually" (P09), the model returned `REVIEW` with `NO_EVIDENCE`, which is what the prompt asks for when no document addresses the claim. Rule R2 in `src/rules.py` then saw a periodicity word and no dated citation and raised the verdict to `CANNOT_CLAIM` with `STALE_EVIDENCE` (Vendors A and B). That contradicts the prompt ("an undocumented practice may still exist") and calls absence of evidence stale evidence. The fix: the "no dated evidence" branch of R2 only raises when the model's level was `ANSWER` (an unsupported periodic `ANSWER` is still stopped, as the existing test requires); a dated citation older than 12 months still raises from any level. Two tests were added in `tests/test_rules.py` (143 pass). Re-running P09 for A and B with the same cached model output (no new spend) changed both from `CANNOT_CLAIM [NO_EVIDENCE, STALE_EVIDENCE]` to `REVIEW [NO_EVIDENCE]`. The before/after counts are shown above.

**Retrieval gaps, left unchanged.** With the 24,000-character budget against 85,000–119,000 characters of text, retrieval missed the single most relevant clause in three places: the services agreement clause saying customer content will not be used to develop or improve services unless the customer agrees (Vendor A, P01), and the two sections that name Vendor C's public sub-processor list (P02). Adding synonyms such as "improve → develop" or "subprocessor → list" would fix these cases but would be tuning on these documents, so it was not done. The verdicts stayed safe (`REVIEW` in all three cases); the cost is a weaker draft answer.

**Flag quality.** Flags come from the model except `CITATION_NOT_FOUND`, `CERT_NOT_FOUND` (ISO rules) and the R2/R6 code checks, and they are noisier than the levels: Vendor B P19 carried `CONTRADICTION` where the privacy policy merely acknowledges that some ad-tech disclosures "may broadly be considered a sale" while the DPA prohibits selling customer data (ambiguous, not a contradiction); Vendor A P02 carried `SCOPE_MISMATCH` where `NO_EVIDENCE` was the better fit; Vendor C P17 carried `CONTRADICTION` where the texts are in tension rather than opposed. The buyer-facing draft text was accurate in all these cases even when a flag was imprecise.

## Limits of this trial

- **Public pages only.** SOC 2 reports, penetration-test reports, security whitepapers, security questionnaires and most sub-processor lists are behind trust portals or NDAs. Two trust portals returned 403 and two rendered only in JavaScript, so their content is absent. A real review would test the engine against those confidential documents.
- **Fetch-date front matter.** Page-stated "last updated" dates were kept in the text but the section dates are the fetch date, so the staleness and overdue-policy rules could not fire on a vendor's own date claims.
- **HTML-to-text conversion.** Headings, tables and lists become plain text; table rows are flattened. This is what the live API sees when a user uploads a text or Markdown file, not what it sees for PDF or DOCX uploads.
- **Small sample, one run, chosen claims.** 60 verdicts from 20 claims written by the team, one run per vendor at temperature 0. The claims were not drawn from a real customer questionnaire and were not tuned against these documents. A difference of one or two items is noise.
- **Auditor judgment.** The classifications are one LLM agent's reading of the source text; another reviewer might move some borderline `REVIEW` / `CANNOT_CLAIM` calls between "correct" and "over-cautious".
- **Anonymity.** Vendor names, URLs and identifying quotes are kept in the team's private notes, not in this repository. Third-party documents are not committed.
