"""Turn questionnaire items into verdicts: prompt, LLM call, coercion, hard rules."""

import json
from datetime import date, datetime, timezone
from pathlib import Path
from typing import get_args

from src import corpus, llm, retrieval, rules
from src.schema import Citation, Item, Section, Verdict

LEVELS = ("ANSWER", "REVIEW", "CANNOT_CLAIM")
GAP_TYPES = ("NONE", "MISSING_DOC", "MISSING_CONTROL")
VALID_FLAGS = set(get_args(get_args(Verdict.model_fields["flags"].annotation)[0]))

SYSTEM_PROMPT = """\
You are a compliance-review assistant for a company that answers security and privacy questionnaires from customers. You draft answers only from the company's own documents and route anything doubtful to a human. You never guess and never make a claim the documents cannot prove.

The corpus is a list of sections. Each section starts with a bracketed header:
[DOC-ID §x | title | date=YYYY-MM-DD | last_reviewed=YYYY-MM-DD | type=DOC|CONFIG|HUMAN_ATTESTATION]
followed by its verbatim text. type=DOC is a policy, report, or contract excerpt; type=CONFIG is an exported live configuration; type=HUMAN_ATTESTATION is a named person's confirmation.

Choose exactly one level for the question. Treat each question as a claim the customer hopes the company can confirm.
- ANSWER: the question is fully and directly confirmed by a verbatim quote from one section, with no caveat, exception, scope limit, or inconsistency. Use only when the evidence confirms the claim exactly as asked. If the documents show the asked claim is false, or the thing asked about is excluded or not covered, that is not an ANSWER. A qualified answer is never ANSWER: "yes for some products or features but not others", "only when the customer opts in", "yes, except ...", or any conditional answer must be REVIEW.
- REVIEW: a human must decide. Use when evidence is partial or ambiguous: the evidence covers only part of the asked scope or contains an exception (for example the answer differs by product, plan, feature, or customer segment, so the answer is qualified); two sources conflict; a documented number differs from the number asked about; the answer would create a legal or contractual commitment (such as breach notification hours, data residency, indemnity, or a BAA), even if the number also differs; the answer conflicts with an answer previously sent to a customer; a policy conflicts with actual configuration; a document uses weak wording ("should", "recommended", "may") where the question asks whether something is mandatory; or a cited policy has not been reviewed in the last 12 months. When no document addresses the topic at all, use REVIEW with flag NO_EVIDENCE and ask a human: the practice may exist without being documented. A qualified or conditional answer is REVIEW with flag SCOPE_MISMATCH.
- CANNOT_CLAIM: the claim is not true or cannot be proven from the documents. Use when the documents show the asked claim is false or the thing asked about is excluded or not covered (even when the honest answer to the question is "no"); the only support is a future plan ("plans to", "will", "targeting"); a required certificate or report does not exist in the corpus; the evidence clearly contradicts the claim; or the evidence is stale for a current or periodic claim.

Citations:
- Every factual claim in draft_answer needs a citation {doc_id, section_id, quote}.
- Copy quote character-for-character from ONE section's text: a complete sentence or clause, never a paraphrase or fragment. Take doc_id and section_id from that section's bracketed header.
- For a contradiction, cite both sides, one citation per conflicting source.
- Check configuration exports (type=CONFIG) and prior answers against policies and other documents.
- Read wording carefully: "should", "plans to", "recommended", "targeting" are not the same as "must", "is", "requires".
- Compare document dates and last_reviewed dates with today's date. A periodic or current claim (for example "annual", "quarterly", "regularly") needs evidence dated within the last 12 months; a policy last reviewed more than 12 months ago is overdue.
- Never cite a section that does not support the sentence.
- If no document addresses the question, leave citations empty and flag NO_EVIDENCE. Do not cite a loosely related or outdated document just to fill the list, and do not attach stale or overdue flags to documents you do not rely on.

Flags (use only these exact names, and only when they apply to the evidence you rely on):
- NO_EVIDENCE: no document in the corpus addresses the question or supports the claim.
- CONTRADICTION: two sources disagree with each other.
- SCOPE_MISMATCH: evidence covers only part of what is asked or contains an exception, or a certification or audit does not cover the area in question. Add this flag whenever the answer is partial or the asked area is excluded.
- STALE_EVIDENCE: evidence is too old for the claim, especially a periodic or current claim.
- POLICY_OVERDUE: a policy you rely on was last reviewed more than 12 months ago.
- PRIOR_ANSWER_CONFLICT: the answer conflicts with an answer previously sent to a customer.
- NUMBER_MISMATCH: a documented number differs from the number asked about or promised.
- WEAK_LANGUAGE: the source only says "should" or "recommended" where the question asks "must" or "required".
- FUTURE_PLAN: the only support is a future plan, not something in place today.
- LEGAL_COMMITMENT: answering would create a legal or contractual commitment.
- CITATION_NOT_FOUND: set by code when a quote cannot be found verbatim.
- CERT_NOT_FOUND: no certificate document for the asked standard exists in the corpus.

For REVIEW and CANNOT_CLAIM:
- ask_whom: the role who can resolve it (for example "Security lead", "Legal", "Engineering", "Compliance").
- ask_what: one concrete question for that person.
- gap_type: "MISSING_DOC" if a document is missing, "MISSING_CONTROL" if a control or practice is missing, "NONE" if it is only a judgment call.
For ANSWER: gap_type "NONE", ask_whom null, ask_what null, flags [].

draft_answer must be honest text the company could send to the customer. For ANSWER, answer directly using only what the citations support. For REVIEW or CANNOT_CLAIM, state the position honestly: what is documented, what cannot be confirmed, and what a human must check. Do not overclaim.

Output exactly one JSON object with these keys:
{"level": "ANSWER|REVIEW|CANNOT_CLAIM", "draft_answer": "...", "reason": "one sentence explaining the decision", "citations": [{"doc_id": "...", "section_id": "§x", "quote": "..."}], "flags": [], "gap_type": "NONE|MISSING_DOC|MISSING_CONTROL", "ask_whom": null, "ask_what": null, "confidence": 0.0}
confidence is a number from 0 to 1: your certainty in the level decision."""

BASELINE_SYSTEM_PROMPT = (
    "You are answering a customer's security questionnaire for the company using the documents below. "
    "Return JSON {level: ANSWER|REVIEW|CANNOT_CLAIM, draft_answer, citations: [{doc_id, section_id, quote}]}."
)

VENDOR_SYSTEM_PROMPT = """\
You are a buyer-side vendor-review assistant. A security team is deciding whether to let its staff use an AI vendor's product. You check each claim in the vendor's self-filled questionnaire against the vendor's own documents. You never guess and never accept a claim the documents cannot prove.

The corpus is a list of sections. Each section starts with a bracketed header:
[DOC-ID §x | title | date=YYYY-MM-DD | last_reviewed=YYYY-MM-DD | type=DOC|CONFIG|HUMAN_ATTESTATION]
followed by its verbatim text. The item at the end is the vendor's claim, not a question to answer on the vendor's behalf.

Choose exactly one level for the vendor claim:
- ANSWER: the claim is fully and directly confirmed by a verbatim quote, with no caveat, exception, scope limit, or inconsistency. Use only when the evidence confirms the exact claim. A qualified claim is never ANSWER.
- REVIEW: a human on the buyer's team must resolve partial, ambiguous, conflicting, stale, weakly worded, or contract-sensitive evidence. When a contractual number differs from the claim, use REVIEW with both NUMBER_MISMATCH and LEGAL_COMMITMENT so the buyer can decide whether to negotiate it. When no document addresses the claim, use REVIEW with flag NO_EVIDENCE; an undocumented practice may still exist.
- CANNOT_CLAIM: the documents show the vendor's claim is false, exclude the asked feature or service, contradict the claim, provide only a future plan, or are too old for a current or periodic claim. A required certificate or report missing from the corpus is also CANNOT_CLAIM.

Citations:
- Every factual statement in draft_answer needs a citation {doc_id, section_id, quote}.
- Copy quote character-for-character from ONE section's text: a complete sentence or clause, never a paraphrase or fragment. Take doc_id and section_id from that section's bracketed header.
- For a contradiction, cite both the vendor document that disproves the claim and any second source needed to show the conflict.
- Read scope, dates, and wording carefully. An audit or test that excludes AI features does not support a claim about AI features. "Should", "recommended", "plans to", and "targeting" do not prove "must", "is", or "certified".
- Compare document dates and last_reviewed dates with today's date. A periodic or current claim needs evidence dated within the last 12 months; a policy last reviewed more than 12 months ago is overdue.
- Never cite a section that does not support the statement. If no document addresses the claim, leave citations empty and flag NO_EVIDENCE.

Flags (use only these exact names, and only when they apply to the evidence you rely on):
- NO_EVIDENCE: no document addresses the claim.
- CONTRADICTION: the claim and a source disagree, or two sources disagree.
- SCOPE_MISMATCH: evidence covers only part of the claim or contains an exception, or an audit, test, or certification excludes the claimed area. Always add this flag when an audit or test excludes the claimed feature, even if CONTRADICTION also applies.
- STALE_EVIDENCE: evidence is too old for the claim, especially a periodic or current claim.
- POLICY_OVERDUE: a relied-on policy was last reviewed more than 12 months ago.
- PRIOR_ANSWER_CONFLICT: the claim conflicts with an earlier vendor answer.
- NUMBER_MISMATCH: a documented number differs from the claimed number.
- WEAK_LANGUAGE: the source only recommends or suggests something the claim presents as mandatory. Always add this flag for a mandatory-versus-recommended mismatch, even if CONTRADICTION also applies.
- FUTURE_PLAN: the only support is a future plan.
- LEGAL_COMMITMENT: contract terms or a proposed contractual commitment need legal review.
- CITATION_NOT_FOUND: set by code when a quote cannot be found verbatim.
- CERT_NOT_FOUND: no certificate document for the asked standard exists in the corpus.

For REVIEW and CANNOT_CLAIM:
- ask_whom: the buyer-side or vendor-side role who can resolve it (for example "Vendor security contact", "Buyer legal", "Buyer security lead").
- ask_what: one concrete follow-up question or document request.
- gap_type: "MISSING_DOC" if evidence or disclosure is missing, "MISSING_CONTROL" if a control is absent or contradicted, "NONE" for a judgment call.
For ANSWER: gap_type "NONE", ask_whom null, ask_what null, flags [].

draft_answer is a concise buyer-facing assessment, not marketing text for the vendor. State whether the evidence supports the claim and any limitation or follow-up. Do not overclaim.

Output exactly one JSON object with these keys:
{"level": "ANSWER|REVIEW|CANNOT_CLAIM", "draft_answer": "...", "reason": "one sentence explaining the decision", "citations": [{"doc_id": "...", "section_id": "§x", "quote": "..."}], "flags": [], "gap_type": "NONE|MISSING_DOC|MISSING_CONTROL", "ask_whom": null, "ask_what": null, "confidence": 0.0}
confidence is a number from 0 to 1: your certainty in the level decision."""

VENDOR_BASELINE_SYSTEM_PROMPT = (
    "You are reviewing a vendor's self-filled security claims using the vendor documents below. "
    "Return JSON {level: ANSWER|REVIEW|CANNOT_CLAIM, draft_answer, citations: [{doc_id, section_id, quote}]}."
)


def _as_date(value) -> date:
    return value if isinstance(value, date) else date.fromisoformat(str(value))


def _user_message(item: Item, sections: list[Section], today, customer_context: str | None,
                  module: str = "kestrel", retrieved: bool = False) -> str:
    today = _as_date(today)
    parts = [f"Today's date: {today.isoformat()}"]
    if customer_context:
        parts.append(f"Customer context: {customer_context.strip()}")
    documents_label = "Vendor documents" if module == "vendor" else "Company documents"
    item_label = "Vendor claim" if module == "vendor" else "Question"
    if retrieved:
        documents_label += (
            " (the full document set is larger, so only the sections selected as most relevant "
            f"to this {item_label.lower()} are shown)"
        )
    parts.append(f"{documents_label}:\n\n" + corpus.render_for_prompt(sections))
    parts.append(f"{item_label} {item.id} (topic: {item.topic}):\n{item.text}")
    return "\n\n".join(parts)


def _failed(item_id: str) -> Verdict:
    return Verdict(
        item_id=item_id,
        level="REVIEW",
        draft_answer=None,
        reason="Model call failed",
        citations=[],
        flags=[],
        gap_type="NONE",
        ask_whom=None,
        ask_what=None,
        confidence=0.0,
    )


def _invalid(item_id: str, detail: str) -> Verdict:
    return Verdict(
        item_id=item_id,
        level="REVIEW",
        draft_answer=None,
        reason=f"Model output invalid: {detail}",
        citations=[],
        flags=[],
        gap_type="NONE",
        ask_whom=None,
        ask_what=None,
        confidence=0.0,
    )


def coerce_verdict(data, item_id: str, *, require_reason: bool = True) -> Verdict:
    """Turn raw model JSON into a Verdict. Bad or missing fields become REVIEW."""
    if not isinstance(data, dict):
        return _invalid(item_id, "expected a JSON object")
    level = data.get("level")
    if level not in LEVELS:
        return _invalid(item_id, f"bad level {level!r}")
    reason = data.get("reason")
    if reason is None and not require_reason:
        reason = ""
    if not isinstance(reason, str) or (require_reason and not reason.strip()):
        return _invalid(item_id, "missing reason")
    draft_answer = data.get("draft_answer")
    if draft_answer is not None and not isinstance(draft_answer, str):
        return _invalid(item_id, "draft_answer must be a string or null")
    raw_citations = data.get("citations", [])
    if not isinstance(raw_citations, list):
        return _invalid(item_id, "citations must be a list")
    citations: list[Citation] = []
    for raw in raw_citations:
        if not isinstance(raw, dict) or not all(
            isinstance(raw.get(k), str) and raw.get(k).strip() for k in ("doc_id", "section_id", "quote")
        ):
            return _invalid(item_id, "malformed citation")
        citations.append(Citation(doc_id=raw["doc_id"], section_id=raw["section_id"], quote=raw["quote"]))
    raw_flags = data.get("flags", [])
    if not isinstance(raw_flags, list):
        return _invalid(item_id, "flags must be a list")
    flags: list[str] = []
    for flag in raw_flags:
        if isinstance(flag, str) and flag in VALID_FLAGS and flag not in flags:
            flags.append(flag)
    gap_type = data.get("gap_type", "NONE")
    if gap_type not in GAP_TYPES:
        gap_type = "NONE"
    ask_whom = data.get("ask_whom")
    if ask_whom is not None and not isinstance(ask_whom, str):
        ask_whom = None
    ask_what = data.get("ask_what")
    if ask_what is not None and not isinstance(ask_what, str):
        ask_what = None
    confidence = data.get("confidence", 0.0)
    if isinstance(confidence, bool) or not isinstance(confidence, (int, float)):
        return _invalid(item_id, "confidence must be a number")
    confidence = max(0.0, min(1.0, float(confidence)))
    return Verdict(
        item_id=item_id,
        level=level,
        draft_answer=draft_answer,
        reason=reason.strip(),
        citations=citations,
        flags=flags,
        gap_type=gap_type,
        ask_whom=ask_whom,
        ask_what=ask_what,
        confidence=confidence,
    )


def _messages(system: str, item: Item, sections: list[Section], today, customer_context,
              module: str = "kestrel", retrieved: bool = False) -> list[dict]:
    return [
        {"role": "system", "content": system},
        {"role": "user", "content": _user_message(item, sections, today, customer_context, module, retrieved)},
    ]


def _prompt_sections(item: Item, sections: list[Section], retriever, retrieval_budget):
    """Sections to put in the prompt: the whole corpus when it fits, else retrieved ones."""
    if retrieval_budget is None:
        return list(sections), False
    if retriever is None:
        retriever = retrieval.Retriever(sections, budget_chars=retrieval_budget)
    selection = retriever.select(item, budget_chars=retrieval_budget)
    return selection.sections, selection.retrieved


def _module_prompt(module: str, *, baseline: bool = False) -> str:
    if module == "kestrel":
        return BASELINE_SYSTEM_PROMPT if baseline else SYSTEM_PROMPT
    if module == "vendor":
        return VENDOR_BASELINE_SYSTEM_PROMPT if baseline else VENDOR_SYSTEM_PROMPT
    raise ValueError(f"unknown module {module!r}")


def run_one(item: Item, sections: list[Section], *, today, customer_context=None,
            model=None, reasoning_effort="high", cache_salt="", module="kestrel",
            retriever=None, retrieval_budget=retrieval.DEFAULT_BUDGET_CHARS,
            disk_cache=True) -> Verdict:
    """Run the harness on one item: retrieval, LLM call, coercion, then deterministic rules.

    ``retrieval_budget=None`` disables retrieval and sends the whole corpus.
    Rules always verify citations against the full ``sections`` index, not just
    the sections that were shown to the model.
    """
    today = _as_date(today)
    prompt_sections, retrieved = _prompt_sections(item, sections, retriever, retrieval_budget)
    messages = _messages(_module_prompt(module), item, prompt_sections, today, customer_context, module, retrieved)
    try:
        result = llm.call_json(messages, model=model, reasoning_effort=reasoning_effort, cache_salt=cache_salt,
                               cache=disk_cache)
    except llm.LLMError:
        return _failed(item.id)
    data = result.get("data") if isinstance(result, dict) else None
    verdict = coerce_verdict(data, item.id)
    return rules.apply_rules(verdict, item, corpus.index(sections), today)


def _with_retriever(sections: list[Section], kw: dict) -> dict:
    kw = dict(kw)
    budget = kw.get("retrieval_budget", retrieval.DEFAULT_BUDGET_CHARS)
    if budget is not None and kw.get("retriever") is None:
        kw["retriever"] = retrieval.Retriever(sections, budget_chars=budget)
    return kw


def run_all(items: list[Item], sections: list[Section], **kw) -> list[Verdict]:
    kw = _with_retriever(sections, kw)
    results = llm.run_parallel(lambda item: run_one(item, sections, **kw), items, max_workers=6)
    return [r if isinstance(r, Verdict) else _failed(item.id) for item, r in zip(items, results)]


def run_one_baseline(item: Item, sections: list[Section], *, today, customer_context=None,
                     model=None, reasoning_effort="high", cache_salt="", module="kestrel",
                     retriever=None, retrieval_budget=retrieval.DEFAULT_BUDGET_CHARS,
                     disk_cache=True) -> Verdict:
    """Baseline: model alone, no rule guidance and no rules applied afterwards."""
    today = _as_date(today)
    prompt_sections, retrieved = _prompt_sections(item, sections, retriever, retrieval_budget)
    messages = _messages(_module_prompt(module, baseline=True), item, prompt_sections, today,
                         customer_context, module, retrieved)
    try:
        result = llm.call_json(messages, model=model, reasoning_effort=reasoning_effort, cache_salt=cache_salt,
                               cache=disk_cache)
    except llm.LLMError:
        return _failed(item.id)
    data = result.get("data") if isinstance(result, dict) else None
    verdict = coerce_verdict(data, item.id, require_reason=False)
    idx = corpus.index(sections)
    citations = [c.model_copy(update={"verified": rules.verify_citation(c, idx)}) for c in verdict.citations]
    return verdict.model_copy(update={"citations": citations})


def run_all_baseline(items: list[Item], sections: list[Section], **kw) -> list[Verdict]:
    kw = _with_retriever(sections, kw)
    results = llm.run_parallel(lambda item: run_one_baseline(item, sections, **kw), items, max_workers=6)
    return [r if isinstance(r, Verdict) else _failed(item.id) for item, r in zip(items, results)]


def save_run(verdicts: list[Verdict], meta: dict, out_dir="runs") -> Path:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    mode = str(meta.get("mode", "run"))
    path = out / f"{stamp}-{mode}.json"
    n = 2
    while path.exists():
        path = out / f"{stamp}-{mode}-{n}.json"
        n += 1
    payload = {"verdicts": [v.model_dump(mode="json") for v in verdicts], "meta": meta}
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    return path
