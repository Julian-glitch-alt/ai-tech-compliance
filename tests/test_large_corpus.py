"""Integrity checks for data/kestrel-large, the large-corpus stress test."""

import json
import re
from pathlib import Path

from src import api, corpus, retrieval

ROOT = Path(__file__).resolve().parent.parent
KESTREL = ROOT / "data" / "kestrel"
LARGE = ROOT / "data" / "kestrel-large"
ORIGINAL_DOC_IDS = {"AC-POL", "AI-EVAL-2024", "AI-POL", "RET-POL", "DPA", "VENDORS", "SOC2", "SYS-DESC"}


def test_large_corpus_is_large():
    docs = list((LARGE / "docs").glob("*.md"))
    assert len(docs) >= 50
    assert sum(len(p.read_text(encoding="utf-8")) for p in docs) >= 300_000


def test_original_trap_documents_and_keys_are_unchanged():
    for src in (KESTREL / "docs").glob("*.md"):
        assert (LARGE / "docs" / src.name).read_bytes() == src.read_bytes(), src.name
    for name in ("answer_key.json", "questionnaire.json", "iam-config-export.json", "prior-answers.json", "TRAPS.md"):
        assert (LARGE / name).read_bytes() == (KESTREL / name).read_bytes(), name


def test_large_corpus_parses_and_keeps_every_evidence_ref():
    sections = corpus.load_corpus(LARGE)
    idx = corpus.index(sections)
    items = corpus.load_questionnaire(LARGE / "questionnaire.json")
    key = json.loads((LARGE / "answer_key.json").read_text(encoding="utf-8"))
    assert len(items) == 16
    assert {s.doc_id for s in sections} >= ORIGINAL_DOC_IDS | {"IAM-CONFIG", "PRIOR"}
    assert len(sections) > 400
    for qid, entry in key.items():
        for ref in entry["evidence"]:
            doc_id, section_id = ref.split(" ", 1)
            assert (doc_id, section_id) in idx, f"{qid}: missing evidence ref {ref}"


def test_default_retrieval_activates_and_finds_all_evidence():
    sections = corpus.load_corpus(LARGE)
    items = corpus.load_questionnaire(LARGE / "questionnaire.json")
    key = json.loads((LARGE / "answer_key.json").read_text(encoding="utf-8"))
    retriever = retrieval.Retriever(sections)
    for item in items:
        selection = retriever.select(item)
        assert selection.retrieved is True
        assert selection.selected_chars <= retrieval.DEFAULT_BUDGET_CHARS
        assert len(selection.sections) < len(sections)
        ids = set(selection.selected_ids)
        for ref in key[item.id]["evidence"]:
            doc_id, section_id = ref.split(" ", 1)
            assert (doc_id, section_id) in ids, f"{item.id}: retrieval missed {ref}"


def test_small_corpora_are_not_retrieved():
    for name in ("kestrel", "vendor"):
        sections = corpus.load_corpus(ROOT / "data" / name)
        item = corpus.load_questionnaire(ROOT / "data" / name / "questionnaire.json")[0]
        selection = retrieval.select_sections(item, sections)
        assert selection.retrieved is False
        assert len(selection.sections) == len(sections)


def test_filler_does_not_answer_trap_topics():
    sections = corpus.load_corpus(LARGE)
    filler = [s for s in sections if s.doc_id not in ORIGINAL_DOC_IDS | {"IAM-CONFIG", "PRIOR"}]
    forbidden = re.compile(
        r"red.?team|prompt.?inject|adversarial|42001|27001|zero data|\b24 hours\b|24-hour|"
        r"never (?:use|train)|does not use customer data|opt[- ]in|opt[- ]out|fine-tun|single (?:ai )?provider",
        re.IGNORECASE,
    )
    for s in filler:
        assert not forbidden.search(s.text), f"{s.doc_id} {s.section_id} mentions a trap topic"


def test_api_limits_cover_the_large_corpus():
    sections = corpus.load_corpus(LARGE)
    assert api.MAX_DOCUMENTS >= len(list((LARGE / "docs").glob("*.md")))
    assert api.MAX_TOTAL_CHARS >= sum(len(s.text) for s in sections)
