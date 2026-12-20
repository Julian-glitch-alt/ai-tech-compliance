"""Deterministic citation checks and hard rules. Pure functions, no I/O."""

import re
import unicodedata
from datetime import date

from src.schema import Citation, Item, Section, Verdict

RANK = {"ANSWER": 0, "REVIEW": 1, "CANNOT_CLAIM": 2}
_YEAR = 365
_CHAR_MAP = str.maketrans(
    {"\u2018": "'", "\u2019": "'", "\u201c": '"', "\u201d": '"', "\u2013": "-", "\u2014": "-", "\u2212": "-"}
)
_PERIODIC = re.compile(
    r"\b(annual|annually|yearly|every year|regularly|periodic|periodically|at least once a year)\b",
    re.IGNORECASE,
)
_STANDARDS = ("42001", "27001")


def normalize(s: str) -> str:
    s = unicodedata.normalize("NFKC", s).translate(_CHAR_MAP)
    s = re.sub(r"\s+", " ", s).strip().casefold()
    while True:
        before = s
        s = re.sub(r"[\s.,;:!?]+$", "", s)
        if len(s) >= 2 and s[0] in "\"'" and s[-1] == s[0]:
            s = s[1:-1]
        if s == before:
            return s


def verify_citation(c: Citation, idx: dict[tuple[str, str], Section]) -> bool:
    section = idx.get((c.doc_id, c.section_id))
    if section is None:
        return False
    quote = normalize(c.quote)
    return len(quote) >= 12 and quote in normalize(section.text)


def stricter(a: str, b: str) -> str:
    return a if RANK[a] >= RANK[b] else b


def _add_flag(flags: list[str], flag: str) -> None:
    if flag not in flags:
        flags.append(flag)


def _has_certificate(idx: dict[tuple[str, str], Section], std: str) -> bool:
    return any(std in s.title and "certificate" in s.title.lower() for s in idx.values())


def apply_rules(v: Verdict, item: Item, idx: dict[tuple[str, str], Section], today: date) -> Verdict:
    """Verify citations and apply hard rules. May only make a verdict stricter."""
    citations = [c.model_copy(update={"verified": verify_citation(c, idx)}) for c in v.citations]
    verified = [c for c in citations if c.verified]
    sections = [idx[(c.doc_id, c.section_id)] for c in verified]
    level = v.level
    reason = v.reason
    flags: list[str] = list(v.flags)

    def raise_to(target: str, flag: str, clause: str) -> None:
        nonlocal level, reason
        level = stricter(level, target)
        _add_flag(flags, flag)
        reason = f"{reason} {clause}".strip()

    # R12: an ANSWER needs at least one verified citation; every quote must verify.
    bad = len(citations) - len(verified)
    if bad:
        clause = f"Code check: {bad} citation(s) could not be verified verbatim in the source."
        if v.level == "ANSWER" and not verified:
            clause += " No verified citation remains, so this needs review."
        raise_to("REVIEW" if v.level == "ANSWER" and not verified else level, "CITATION_NOT_FOUND", clause)
    elif v.level == "ANSWER" and not verified:
        raise_to("REVIEW", "NO_EVIDENCE", "Code check: no citation was provided, so this needs review.")

    # R2: a periodicity claim needs cited evidence dated within the last 12 months.
    # A model ANSWER with no dated support is raised here; a REVIEW with no evidence
    # stays REVIEW/NO_EVIDENCE, because absence of evidence is not stale evidence.
    claim_text = f"{item.text} {v.draft_answer or ''}"
    if _PERIODIC.search(claim_text):
        newest = max((s.doc_date for s in sections if s.doc_date), default=None)
        if newest is None:
            if v.level == "ANSWER":
                raise_to(
                    "CANNOT_CLAIM",
                    "STALE_EVIDENCE",
                    "Code check: periodicity claim has no verified dated evidence.",
                )
        elif (today - newest).days > _YEAR:
            raise_to(
                "CANNOT_CLAIM",
                "STALE_EVIDENCE",
                f"Code check: newest cited evidence is dated {newest.isoformat()}, older than 12 months.",
            )

    # R6: a cited policy that has not been reviewed in 12 months needs review.
    for s in sections:
        if s.source_type == "DOC" and s.last_reviewed and (today - s.last_reviewed).days > _YEAR:
            raise_to(
                "REVIEW",
                "POLICY_OVERDUE",
                f"Code check: {s.doc_id} {s.section_id} was last reviewed {s.last_reviewed.isoformat()}, "
                "older than 12 months.",
            )

    # R1: a certification claim needs a certificate document for that standard.
    asked = [std for std in _STANDARDS if re.search(rf"\bISO(?:/IEC)?\s*{std}\b", item.text, re.IGNORECASE)]
    for std in asked:
        if not _has_certificate(idx, std):
            raise_to(
                "CANNOT_CLAIM",
                "CERT_NOT_FOUND",
                f"Code check: no ISO/IEC {std} certificate document exists in the corpus.",
            )

    # Human attestation: allowed to stay ANSWER, but say whose word it is.
    if level == "ANSWER" and verified and all(c.source_type == "HUMAN_ATTESTATION" for c in sections):
        names = sorted({s.attested_by or "unknown" for s in sections})
        reason = f"Based on human attestation by {', '.join(names)}: {reason}"

    return v.model_copy(update={"level": level, "reason": reason, "citations": citations, "flags": flags})
