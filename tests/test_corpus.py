"""Tests for src/corpus.py against the Kestrel demo dataset."""

from datetime import date
from pathlib import Path

from src.corpus import (
    index,
    load_config,
    load_corpus,
    load_docs,
    load_prior_answers,
    load_questionnaire,
    make_attestation,
    render_for_prompt,
)

ROOT = Path(__file__).resolve().parent.parent
KESTREL = ROOT / "data" / "kestrel"
DOC_IDS = {
    "AI-POL",
    "VENDORS",
    "RET-POL",
    "SYS-DESC",
    "AI-EVAL-2024",
    "DPA",
    "SOC2",
    "AC-POL",
}


def test_every_doc_parses_with_sections():
    docs = load_docs(KESTREL / "docs")
    assert {s.doc_id for s in docs} == DOC_IDS
    for doc_id in DOC_IDS:
        sections = [s for s in docs if s.doc_id == doc_id]
        assert sections, f"{doc_id} has no sections"
        for s in sections:
            assert s.section_id.startswith("§")
            assert s.text and s.title
            assert s.source_type == "DOC"
            assert isinstance(s.doc_date, date) and isinstance(s.last_reviewed, date)


def test_section_ids_are_unique_per_doc():
    docs = load_docs(KESTREL / "docs")
    keys = [(s.doc_id, s.section_id) for s in docs]
    assert len(keys) == len(set(keys))


def test_config_renders_legacy_admins_without_mfa():
    [section] = load_config(KESTREL / "iam-config-export.json")
    assert section.doc_id == "IAM-CONFIG"
    assert section.section_id == "§1"
    assert section.source_type == "CONFIG"
    lines = section.text.splitlines()
    assert len(lines) == 8
    assert "user: legacy-admin-1, role: admin, mfa_enabled: false, last_login: 2026-12-15" in lines
    assert "user: legacy-admin-2, role: admin, mfa_enabled: false, last_login: 2026-11-30" in lines
    assert sum("mfa_enabled: false" in line for line in lines) == 2


def test_prior_answers():
    prior = load_prior_answers(KESTREL / "prior-answers.json")
    assert [s.section_id for s in prior] == ["§1", "§2", "§3", "§4", "§5"]
    assert all(s.doc_id == "PRIOR" and s.doc_date for s in prior)
    assert prior[0].text.startswith("Q: Which AI model providers do you use? A: ")
    assert prior[0].text.endswith("(sent to Lindenberg Bank on 2026-03-12)")


def test_questionnaire():
    items = load_questionnaire(KESTREL / "questionnaire.json")
    assert len(items) == 16
    assert items[3].id == "Q04" and "annually" in items[3].text


def test_make_attestation():
    s = make_attestation("We do not red-team the assistant.", "Jane Doe", date(2026, 12, 20), 1)
    assert s.doc_id == "ATTEST-1"
    assert s.section_id == "§1"
    assert s.source_type == "HUMAN_ATTESTATION"
    assert s.attested_by == "Jane Doe"
    assert s.doc_date == date(2026, 12, 20)


def test_load_corpus_and_index():
    sections = load_corpus(KESTREL)
    idx = index(sections)
    assert len(idx) == len(sections)
    assert ("IAM-CONFIG", "§1") in idx
    assert ("PRIOR", "§5") in idx
    assert ("AI-POL", "§5") in idx


def test_render_for_prompt():
    sections = load_corpus(KESTREL)
    text = render_for_prompt(sections)
    assert "[AI-POL §5 | " in text
    assert "| date=2026-06-01 | last_reviewed=2026-06-01 | type=DOC]" in text
    assert "| type=CONFIG]" in text
    assert text.count("[") >= len(sections)
    assert "\n\n" in text
