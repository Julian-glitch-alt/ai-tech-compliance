"""Tests for src/retrieval.py and the retrieval step in src/engine.py."""

import json
from datetime import date
from pathlib import Path

from src import corpus, engine, llm, retrieval
from src.schema import Item, Section

ROOT = Path(__file__).resolve().parent.parent
TODAY = date(2026, 12, 20)


def _section(doc_id, n, text, *, source_type="DOC", doc_date=TODAY):
    return Section(
        doc_id=doc_id,
        section_id=f"§{n}",
        title=f"{doc_id} — Section {n}",
        text=text,
        doc_date=doc_date,
        last_reviewed=doc_date,
        source_type=source_type,
    )


def _filler(i, extra=""):
    return _section(
        f"FILL-{i:03d}",
        1,
        f"Kestrel Cloud policy number {i} describes office administration, travel booking, and expense "
        f"reporting for the team. Employees submit receipts through the finance portal each month. {extra}",
    )


def test_small_corpus_is_returned_whole_and_in_order():
    sections = [_section("A", 1, "Alpha text about encryption."), _section("B", 1, "Beta text.")]
    selection = retrieval.select_sections(Item(id="Q1", text="Is data encrypted?", topic="encryption"), sections)
    assert selection.retrieved is False
    assert selection.sections == sections


def test_large_corpus_selects_subset_within_budget():
    sections = [_filler(i) for i in range(80)]
    sections.append(_section("SEC", 1, "Customer data is encrypted at rest using AES-256."))
    item = Item(id="Q1", text="Is customer data encrypted at rest?", topic="encryption")
    selection = retrieval.select_sections(item, sections, budget_chars=6_000)
    assert selection.retrieved is True
    assert len(selection.sections) < len(sections)
    assert selection.selected_chars <= 6_000
    assert ("SEC", "§1") in selection.selected_ids


def test_mandatory_sources_are_always_included():
    sections = [_filler(i) for i in range(80)]
    config = _section("IAM-CONFIG", 1, "user: legacy-admin-1, role: admin, mfa_enabled: false", source_type="CONFIG")
    prior = _section("PRIOR", 1, "Q: Which AI providers? A: A single provider.")
    attest = _section("ATTEST-1", 1, "We perform annual penetration testing.", source_type="HUMAN_ATTESTATION")
    sections += [config, prior, attest]
    item = Item(id="Q1", text="How often are office receipts submitted?", topic="finance")
    selection = retrieval.select_sections(item, sections, budget_chars=2_500)
    ids = selection.selected_ids
    assert ("IAM-CONFIG", "§1") in ids
    assert ("PRIOR", "§1") in ids
    assert ("ATTEST-1", "§1") in ids


def test_contradicting_sections_are_both_selected():
    """The evidence key names both sides of every trap; retrieval must keep both."""
    for base in (ROOT / "data" / "kestrel", ROOT / "data" / "kestrel-large"):
        sections = corpus.load_corpus(base)
        items = corpus.load_questionnaire(base / "questionnaire.json")
        key = json.loads((base / "answer_key.json").read_text(encoding="utf-8"))
        retriever = retrieval.Retriever(sections)
        for item in items:
            selection = retriever.select(item)
            ids = set(selection.selected_ids)
            for ref in key[item.id]["evidence"]:
                doc_id, section_id = ref.split(" ", 1)
                assert (doc_id, section_id) in ids, f"{base.name} {item.id} missing {ref}"


def test_vendor_evidence_recall_with_retrieval():
    base = ROOT / "data" / "vendor"
    sections = corpus.load_corpus(base)
    items = corpus.load_questionnaire(base / "questionnaire.json")
    key = json.loads((base / "answer_key.json").read_text(encoding="utf-8"))
    retriever = retrieval.Retriever(sections)
    for item in items:
        ids = set(retriever.select(item, budget_chars=8_000).selected_ids)
        for ref in key[item.id]["evidence"]:
            doc_id, section_id = ref.split(" ", 1)
            assert (doc_id, section_id) in ids, f"{item.id} missing {ref}"


def test_second_hop_finds_section_that_uses_different_words():
    """A section naming the same provider as a top hit is pulled in even if it
    never repeats the question's wording."""
    sections = [
        _section("LIST", 1, "The sub-processor table lists Cirrus Host and RelayPost for the hosted service."),
        _section("LIST", 2, "The architecture identifies Nuvora AI as the provider for inference."),
        _section("ARCH", 1, "Aster Scribe sends meeting audio to Nuvora AI for transcription in us-east-1."),
    ] + [_filler(i, "The finance portal tracks receipts.") for i in range(30)]
    item = Item(id="Q1", text="Are all sub-processors, including the AI provider, listed?", topic="sub-processors")
    selection = retrieval.select_sections(item, sections, budget_chars=1_200)
    assert ("ARCH", "§1") in selection.selected_ids


def test_limiting_language_boosts_a_matching_section():
    sections = [
        _section("A", 1, "Customer data is never used to train models."),
        _section("B", 1, "Customer data is never used to train models, except for the beta feature where "
                         "customers opt in; the rule does not cover that beta."),
    ] + [_filler(i) for i in range(20)]
    item = Item(id="Q1", text="Is customer data used to train models?", topic="ai-training")
    selection = retrieval.select_sections(item, sections, budget_chars=1_000)
    ids = selection.selected_ids
    assert ("B", "§1") in ids
    assert ("A", "§1") in ids


def test_prefix_matching_handles_word_forms():
    assert retrieval._prefix_match("train", "training")
    assert retrieval._prefix_match("encrypt", "encryption")
    assert retrieval._prefix_match("prompt", "prompts")
    assert retrieval._prefix_match("admin", "administrator")
    assert not retrieval._prefix_match("date", "data")
    # retain/retention differ after four letters; the synonym map covers that pair.
    assert "retention" in retrieval._query_terms(Item(id="Q", text="How long are prompts retained?", topic="t"))


def test_selection_is_deterministic():
    sections = corpus.load_corpus(ROOT / "data" / "kestrel-large")
    item = Item(id="Q2", text="How long are Insights Assistant prompts retained?", topic="ai-data-retention")
    first = retrieval.select_sections(item, sections)
    second = retrieval.select_sections(item, sections)
    assert first.selected_ids == second.selected_ids


def test_engine_prompt_uses_retrieved_sections_and_rules_use_full_corpus(monkeypatch):
    sections = [_filler(i) for i in range(150)]
    sections.append(_section("SEC", 1, "Customer data is encrypted at rest using AES-256."))
    item = Item(id="Q1", text="Is customer data encrypted at rest?", topic="encryption")
    captured = {}

    def fake_call_json(messages, **kwargs):
        captured["messages"] = messages
        return {"data": {
            "level": "ANSWER", "draft_answer": "Yes. Customer data is encrypted at rest using AES-256.",
            "reason": "Directly stated.", "citations": [
                {"doc_id": "SEC", "section_id": "§1", "quote": "Customer data is encrypted at rest using AES-256."}
            ], "flags": [], "gap_type": "NONE", "confidence": 0.9,
        }}

    monkeypatch.setattr(llm, "call_json", fake_call_json)
    verdict = engine.run_one(item, sections, today=TODAY)
    assert verdict.level == "ANSWER"
    user = captured["messages"][1]["content"]
    assert "Customer data is encrypted at rest using AES-256." in user
    assert "FILL-001" not in user
    assert "selected as most relevant" in user

    # A fabricated quote is still caught by R12 against the full corpus index.
    def fake_bad(messages, **kwargs):
        return {"data": {
            "level": "ANSWER", "draft_answer": "Yes. AES-512.",
            "reason": "Directly stated.", "citations": [
                {"doc_id": "SEC", "section_id": "§1", "quote": "Customer data is encrypted with AES-512."}
            ], "flags": [], "gap_type": "NONE", "confidence": 0.9,
        }}

    monkeypatch.setattr(llm, "call_json", fake_bad)
    verdict = engine.run_one(item, sections, today=TODAY)
    assert verdict.level == "REVIEW"
    assert "CITATION_NOT_FOUND" in verdict.flags


def test_engine_retrieval_off_sends_whole_corpus(monkeypatch):
    sections = [_filler(i) for i in range(150)]
    captured = {}

    def fake_call_json(messages, **kwargs):
        captured["messages"] = messages
        return {"data": {"level": "REVIEW", "draft_answer": "Check.", "reason": "No evidence.",
                         "citations": [], "flags": ["NO_EVIDENCE"], "confidence": 0.5}}

    monkeypatch.setattr(llm, "call_json", fake_call_json)
    item = Item(id="Q1", text="Is customer data encrypted at rest?", topic="encryption")
    engine.run_one(item, sections, today=TODAY, retrieval_budget=None)
    user = captured["messages"][1]["content"]
    assert "FILL-001" in user and "FILL-149" in user
    assert "selected as most relevant" not in user


def test_engine_keeps_small_corpus_prompt_unchanged(monkeypatch):
    sections = [_section("SEC", 1, "Customer data is encrypted at rest using AES-256.")]
    captured = {}

    def fake_call_json(messages, **kwargs):
        captured["messages"] = messages
        return {"data": {"level": "REVIEW", "draft_answer": None, "reason": "x", "citations": [],
                         "flags": [], "confidence": 0.5}}

    monkeypatch.setattr(llm, "call_json", fake_call_json)
    item = Item(id="Q1", text="Is customer data encrypted at rest?", topic="encryption")
    engine.run_one(item, sections, today=TODAY)
    user = captured["messages"][1]["content"]
    assert "Company documents:\n\n" in user
    assert "selected as most relevant" not in user


def test_one_matching_document_is_not_crowded_out_by_near_duplicates():
    # Six near-identical documents about sub-processors would fill the budget on
    # score alone; the single conflicting document must still get a section in.
    dupes = [
        _section(f"DUP-{d}", n, f"Sub-processor vendor provider review checklist {d}-{n}. " * 12)
        for d in range(6) for n in range(1, 6)
    ]
    odd = _section(
        "OLD-EMAIL", 1,
        "Meeting notes from the March call with the bank covered onboarding dates, invoicing, the "
        "training calendar, office access badges and the support rota. " * 4
        + "We told the bank we use one provider only.",
    )
    fillers = [_filler(i) for i in range(40)]
    sections = dupes + [odd] + fillers
    item = Item(id="Q1", text="List all sub-processors and providers.", topic="vendors")
    selection = retrieval.select_sections(item, sections, budget_chars=8_000)
    assert selection.retrieved is True
    assert ("OLD-EMAIL", "§1") in selection.selected_ids


def test_uploaded_json_prior_answers_and_config_are_structural():
    prior = corpus.parse_document("answers-we-sent.json", json.dumps([
        {"question": "Which AI providers?", "answer": "One provider.", "sent_to": "Bank A", "date": "2026-03-12"},
        {"question": "Encrypted?", "answer": "Yes.", "sent_to": "Bank B", "date": "not a date"},
    ]))
    assert [s.doc_id for s in prior] == ["PRIOR", "PRIOR"]
    assert prior[0].doc_date == date(2026, 3, 12) and prior[1].doc_date is None
    assert "sent to Bank A on 2026-03-12" in prior[0].text
    config = corpus.parse_document("okta-export.json", '{"users": [{"user": "a", "mfa": false}]}')
    assert len(config) == 1 and config[0].source_type == "CONFIG"
    assert retrieval._is_mandatory(prior[0]) and retrieval._is_mandatory(config[0])
    assert retrieval._is_mandatory(prior[0].model_copy(update={"doc_id": "PRIOR-2"}))
    # Not JSON, or JSON-looking prose, stays an ordinary document.
    assert corpus.parse_document("notes.txt", "[draft] plain notes")[0].source_type == "DOC"
