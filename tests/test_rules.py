"""Tests for src/rules.py: citation verification and hard rules."""

from datetime import date
from pathlib import Path

from src.corpus import index, load_corpus, load_questionnaire, make_attestation
from src.rules import apply_rules, normalize, stricter, verify_citation
from src.schema import Citation, Item, Section, Verdict

ROOT = Path(__file__).resolve().parent.parent
KESTREL = ROOT / "data" / "kestrel"
TODAY = date(2026, 12, 20)

SECTIONS = load_corpus(KESTREL)
IDX = index(SECTIONS)
ITEMS = {i.id: i for i in load_questionnaire(KESTREL / "questionnaire.json")}

EVAL_QUOTE = "The evaluation was completed on 15 March 2024 by the Kestrel Cloud machine learning team"
POL_QUOTE = "Kestrel Cloud plans to pursue ISO/IEC 42001 certification, targeting Q3 2027."
SYS_QUOTE = "Customer data is encrypted at rest using AES-256."
OLD_QUOTE = "The audit period covered 2025-01-01 to 2025-12-31."


def cite(doc_id: str, section_id: str, quote: str) -> Citation:
    return Citation(doc_id=doc_id, section_id=section_id, quote=quote)


def verdict(level: str = "ANSWER", citations: list[Citation] | None = None, **kw) -> Verdict:
    return Verdict(
        item_id="Q00",
        level=level,
        draft_answer=kw.get("draft_answer", "Yes."),
        reason=kw.get("reason", "Model reason."),
        citations=citations if citations is not None else [],
        flags=kw.get("flags", []),
        confidence=0.9,
    )


def item(text: str = "Is customer data encrypted at rest?") -> Item:
    return Item(id="Q00", text=text, topic="test")


def test_normalize():
    assert normalize("  The  EVALUATION\twas completed. ") == "the evaluation was completed"
    assert normalize("\u201cHello\u201d \u2014 world") == '"hello" - world'
    assert normalize("A\u2019s \u201cquote\u201d.") == "a's \"quote\""
    assert normalize("\"quoted text\".") == "quoted text"


def test_verify_citation_exact_and_loose():
    assert verify_citation(cite("AI-POL", "§5", POL_QUOTE), IDX)
    assert verify_citation(cite("AI-POL", "§5", "  kestrel   cloud PLANS to pursue\nISO/IEC 42001 certification"), IDX)
    curly_doc = Section(
        doc_id="T",
        section_id="§1",
        title="T",
        text="We call this \u201czero retention\u201d \u2014 no copies kept.",
    )
    idx = {("T", "§1"): curly_doc}
    assert verify_citation(cite("T", "§1", 'We call this "zero retention" - no copies kept.'), idx)


def test_verify_citation_rejects_paraphrase_wrong_section_short():
    assert not verify_citation(cite("AI-POL", "§5", "Kestrel will get ISO 42001 certified in 2027."), IDX)
    assert not verify_citation(cite("AI-POL", "§4", POL_QUOTE), IDX)
    assert not verify_citation(cite("NOPE", "§1", POL_QUOTE), IDX)
    assert not verify_citation(cite("AI-POL", "§5", "ISO 42001"), IDX)
    assert not verify_citation(cite("AI-POL", "§5", "short"), IDX)


def test_r12_unverified_drops_answer_to_review():
    v = verdict("ANSWER", [cite("AI-POL", "§5", "Kestrel is ISO 42001 certified today.")])
    out = apply_rules(v, item(), IDX, TODAY)
    assert out.level == "REVIEW"
    assert "CITATION_NOT_FOUND" in out.flags
    assert out.citations[0].verified is False
    assert out.reason.startswith("Model reason. Code check:")


def test_r12_unverified_on_review_stays_review():
    v = verdict("REVIEW", [cite("AI-POL", "§5", "Not a real quote from this policy at all.")])
    out = apply_rules(v, item(), IDX, TODAY)
    assert out.level == "REVIEW"
    assert out.flags == ["CITATION_NOT_FOUND"]


def test_r12_mixed_citations_keep_answer_if_one_verified():
    v = verdict(
        "ANSWER",
        [cite("AI-POL", "§5", "Made up text that is not in the policy."), cite("SYS-DESC", "§3", SYS_QUOTE)],
    )
    out = apply_rules(v, item(), IDX, TODAY)
    assert out.level == "ANSWER"
    assert out.flags == ["CITATION_NOT_FOUND"]
    assert [c.verified for c in out.citations] == [False, True]


def test_q04_stale_evidence():
    v = verdict("ANSWER", [cite("AI-EVAL-2024", "§1", EVAL_QUOTE)])
    out = apply_rules(v, ITEMS["Q04"], IDX, TODAY)
    assert out.level == "CANNOT_CLAIM"
    assert out.flags == ["STALE_EVIDENCE", "POLICY_OVERDUE"]
    assert "2024-03-15" in out.reason


def test_r12_empty_citations_never_answer():
    v = verdict("ANSWER", [])
    out = apply_rules(v, item("Do you have a bug bounty?"), IDX, TODAY)
    assert out.level == "REVIEW"
    assert out.flags == ["NO_EVIDENCE"]
    assert out.reason.startswith("Model reason. Code check: no citation was provided")


def test_r2_no_verified_citations_still_cannot_claim():
    v = verdict("ANSWER", [], draft_answer="We evaluate annually.")
    out = apply_rules(v, item("Is it done every year?"), IDX, TODAY)
    assert out.level == "CANNOT_CLAIM"
    assert out.flags == ["NO_EVIDENCE", "STALE_EVIDENCE"]


def test_r2_review_without_evidence_is_not_stale():
    v = verdict("REVIEW", [], flags=["NO_EVIDENCE"], draft_answer="No document addresses annual testing.")
    out = apply_rules(v, item("Do you test annually?"), IDX, TODAY)
    assert out.level == "REVIEW"
    assert out.flags == ["NO_EVIDENCE"]


def test_r2_review_with_stale_citation_raised():
    v = verdict("REVIEW", [cite("AI-EVAL-2024", "§1", EVAL_QUOTE)])
    out = apply_rules(v, item("Do you test annually?"), IDX, TODAY)
    assert out.level == "CANNOT_CLAIM"
    assert "STALE_EVIDENCE" in out.flags


def test_r6_policy_overdue():
    v = verdict("ANSWER", [cite("AI-EVAL-2024", "§1", EVAL_QUOTE)])
    out = apply_rules(v, item("When was the evaluation completed?"), IDX, TODAY)
    assert out.level == "REVIEW"
    assert out.flags == ["POLICY_OVERDUE"]
    assert "last reviewed 2024-03-15" in out.reason


def test_r6_recent_policy_untouched():
    v = verdict("ANSWER", [cite("SYS-DESC", "§3", SYS_QUOTE)])
    out = apply_rules(v, ITEMS["Q11"], IDX, TODAY)
    assert out.level == "ANSWER"
    assert out.flags == []


def test_q06_cert_not_found():
    v = verdict("ANSWER", [cite("AI-POL", "§5", POL_QUOTE)], flags=["FUTURE_PLAN"])
    out = apply_rules(v, ITEMS["Q06"], IDX, TODAY)
    assert out.level == "CANNOT_CLAIM"
    assert out.flags == ["FUTURE_PLAN", "CERT_NOT_FOUND"]
    assert "42001" in out.reason


def test_r1_passes_when_certificate_exists():
    cert = Section(
        doc_id="CERT-42001",
        section_id="§1",
        title="ISO/IEC 42001 Certificate",
        text="This certifies that Kestrel Cloud holds ISO/IEC 42001 certification.",
        doc_date=TODAY,
        last_reviewed=TODAY,
    )
    idx = {**IDX, ("CERT-42001", "§1"): cert}
    v = verdict("ANSWER", [cite("CERT-42001", "§1", "Kestrel Cloud holds ISO/IEC 42001 certification")])
    out = apply_rules(v, ITEMS["Q06"], idx, TODAY)
    assert out.level == "ANSWER"
    assert "CERT_NOT_FOUND" not in out.flags


def test_attestation_keeps_answer_with_prefix():
    att = make_attestation("Kestrel Cloud does not red-team the Insights Assistant.", "Jane Doe", TODAY, 1)
    idx = {**IDX, (att.doc_id, att.section_id): att}
    v = verdict("ANSWER", [cite("ATTEST-1", "§1", "Kestrel Cloud does not red-team the Insights Assistant.")])
    out = apply_rules(v, item("Do you red-team the assistant?"), idx, TODAY)
    assert out.level == "ANSWER"
    assert out.reason.startswith("Based on human attestation by Jane Doe: Model reason.")


def test_stricter_and_monotonicity():
    assert stricter("ANSWER", "REVIEW") == "REVIEW"
    assert stricter("CANNOT_CLAIM", "REVIEW") == "CANNOT_CLAIM"
    assert stricter("ANSWER", "ANSWER") == "ANSWER"

    cit_sets = [
        [],
        [cite("AI-EVAL-2024", "§1", EVAL_QUOTE)],
        [cite("AI-POL", "§5", POL_QUOTE)],
        [cite("SYS-DESC", "§3", SYS_QUOTE)],
        [cite("AI-POL", "§5", "not a quote")],
        [cite("SYS-DESC", "§3", SYS_QUOTE), cite("AI-EVAL-2024", "§1", "not a quote")],
    ]
    att = make_attestation("A human statement long enough to quote.", "Jane Doe", TODAY, 2)
    idx = {**IDX, (att.doc_id, att.section_id): att}
    cit_sets.append([cite("ATTEST-2", "§1", "A human statement long enough to quote.")])
    items = [ITEMS["Q04"], ITEMS["Q06"], ITEMS["Q11"], item("Something every year?")]
    rank = {"ANSWER": 0, "REVIEW": 1, "CANNOT_CLAIM": 2}
    for level in rank:
        for cits in cit_sets:
            for it in items:
                v = verdict(level, cits)
                snapshot = v.model_dump()
                out = apply_rules(v, it, idx, TODAY)
                assert rank[out.level] >= rank[level]
                assert len(out.flags) == len(set(out.flags))
                assert v.model_dump() == snapshot  # input is never mutated
