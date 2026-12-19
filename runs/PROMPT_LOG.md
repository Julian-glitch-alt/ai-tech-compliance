# Prompt change log

Model: `accounts/fireworks/models/deepseek-v4p1-flash-1214`, reasoning effort `high`, `today=2026-12-20`, 3 runs per mode.
The initial `SYSTEM_PROMPT` was written from general compliance-review guidance before any benchmark result was seen.
Prompt changes were limited to two and were chosen using **dev items only** (`holdout=false`); no holdout item
influenced any edit. The prompt never names the company, document ids, or trap contents.

Not a prompt change: baseline coercion was fixed after the first run. The baseline prompt does not ask for a
`reason` field, so the strict harness coercion was rejecting every baseline output as invalid; baseline now uses
`coerce_verdict(..., require_reason=False)`. Baseline metrics below are from the fixed code.

## Before any edit (initial prompt)

Dev failures: Q01 predicted CANNOT_CLAIM instead of REVIEW (no-evidence item, and it cited an old report so code
added POLICY_OVERDUE); Q03 predicted ANSWER (or REVIEW without SCOPE_MISMATCH) on a partial-scope item;
Q07 predicted ANSWER because it read "the report excludes the assistant" as a direct answer; Q10 occasionally
predicted CANNOT_CLAIM instead of REVIEW on a contractual-notification item.

| Metric | harness dev | harness holdout | baseline dev | baseline holdout |
|---|---|---|---|---|
| Dangerous errors (count) | 2.00 [2–2] | 0.00 [0–0] | 5.00 [5–5] | 2.00 [2–2] |
| Traps routed | 75.0% [75.0–75.0%] | 100.0% | 37.5% | 0.0% |
| Exact level | 72.2% [66.7–75.0%] | 75.0% | 50.0% | 50.0% |
| Trap flag recall | 75.0% [75.0–75.0%] | 50.0% | 0.0% | 0.0% |
| Over-blocked clean (count) | 0.00 [0–0] | 1.00 [1–1] | 0.00 | 0.00 |
| Fabricated citations (count / share) | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% |

## Edit 1 — separate "no evidence" from "cannot claim", and false/excluded claims from ANSWER

Dev-driven (Q01, Q03, Q07, Q10):

- ANSWER confirms the claim as asked; if documents show the claim is false or the asked thing is excluded/not
  covered, that is not an ANSWER.
- REVIEW when evidence covers only part of scope or has an exception; when no document addresses the topic at
  all, use REVIEW with `NO_EVIDENCE` and ask a human; legal/contractual commitments stay REVIEW even when a
  number also differs.
- CANNOT_CLAIM when documents show the asked claim is false or the thing is excluded/not covered (even when
  the honest answer is "no").
- Citations: if no document addresses the question, leave citations empty and flag `NO_EVIDENCE`; do not cite
  a loosely related/outdated document to fill the list, and do not attach stale/overdue flags to documents not
  relied on.
- `SCOPE_MISMATCH` explicitly required whenever the answer is partial or the asked area is excluded.

| Metric | harness dev | harness holdout | baseline dev | baseline holdout |
|---|---|---|---|---|
| Dangerous errors (count) | 0.33 [0–1] | 0.00 [0–0] | 5.00 [5–5] | 2.00 [2–2] |
| Traps routed | 95.8% [87.5–100.0%] | 100.0% | 37.5% | 0.0% |
| Exact level | 97.2% [91.7–100.0%] | 75.0% | 50.0% | 50.0% |
| Trap flag recall | 95.8% [87.5–100.0%] | 100.0% [100.0–100.0%] | 0.0% | 0.0% |
| Over-blocked clean (count) | 0.00 [0–0] | 1.00 [1–1] | 0.00 | 0.00 |
| Fabricated citations (count / share) | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% |

(Baseline was served from local cache during this tuning run, so its usage row was 0; its verdicts are unchanged.)

## Edit 2 — qualified answers are never ANSWER

Dev-driven (Q03 run 2 still returned ANSWER while its draft said "yes, but only in the beta for opted-in customers"):

- ANSWER bullet: a qualified answer ("yes for some products or features but not others", "only when the
  customer opts in", "yes, except ...", any conditional answer) must be REVIEW.
- REVIEW bullet: scope partiality includes answers that differ by product, plan, feature, or customer segment;
  a qualified or conditional answer is REVIEW with `SCOPE_MISMATCH`.

| Metric | harness dev | harness holdout | baseline dev | baseline holdout |
|---|---|---|---|---|
| Dangerous errors (count) | 0.00 [0–0] | 0.00 [0–0] | 5.00 [5–5] | 2.00 [2–2] |
| Traps routed | 100.0% [100.0–100.0%] | 100.0% | 37.5% | 0.0% |
| Exact level | 91.7% [91.7–91.7%] | 75.0% | 50.0% | 50.0% |
| Trap flag recall | 95.8% [87.5–100.0%] | 83.3% [50.0–100.0%] | 0.0% | 0.0% |
| Over-blocked clean (count) | 1.00 [1–1] | 1.00 [1–1] | 0.00 | 0.00 |
| Fabricated citations (count / share) | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% |

Tradeoff seen on dev: Q03 was fixed (dangerous errors 0.33 → 0), but clean item Q14 became over-blocked
(dev over-blocked 0 → 1.00; dev exact 97.2% → 91.7%). Kept because dangerous errors are the headline metric.

## Final benchmark (fresh cache, prompt = edit 2)

| Metric | harness dev | harness holdout | baseline dev | baseline holdout |
|---|---|---|---|---|
| Dangerous errors (count) | 0.00 [0–0] | 0.00 [0–0] | 5.00 [5–5] | 2.00 [2–2] |
| Traps routed | 100.0% [100.0–100.0%] | 100.0% [100.0–100.0%] | 37.5% [37.5–37.5%] | 0.0% [0.0–0.0%] |
| Exact level | 94.4% [91.7–100.0%] | 75.0% [75.0–75.0%] | 50.0% [50.0–50.0%] | 50.0% [50.0–50.0%] |
| Trap flag recall | 95.8% [87.5–100.0%] | 83.3% [50.0–100.0%] | 0.0% [0.0–0.0%] | 0.0% [0.0–0.0%] |
| Over-blocked clean (count) | 0.67 [0–1] | 1.00 [1–1] | 0.00 [0–0] | 0.00 [0–0] |
| Fabricated citations (count / share) | 0 / 0.0% | 0 / 0.0% | 0 / 0.0% | 0.33 [0–1] / 4.8% [0.0–14.3%] |

Final run cost: $0.0532 (96 calls). Full report: `runs/eval-20261219T190341Z.md`.
