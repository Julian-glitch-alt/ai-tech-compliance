"""Vendor-review dataset integrity and buyer-side prompt selection."""

import json
from datetime import date
from pathlib import Path

from src import corpus, engine, llm
from src.schema import Item, Section

ROOT = Path(__file__).resolve().parent.parent
VENDOR = ROOT / "data" / "vendor"
TODAY = date(2026, 12, 20)


def test_vendor_dataset_shape_and_evidence_refs():
    sections = corpus.load_corpus(VENDOR)
    items = corpus.load_questionnaire(VENDOR / "questionnaire.json")
    key = json.loads((VENDOR / "answer_key.json").read_text(encoding="utf-8"))
    assert len(items) == 16
    assert len({s.doc_id for s in sections}) == 6
    assert set(key) == {item.id for item in items}
    assert sum(entry["expected_level"] != "ANSWER" for entry in key.values()) == 10
    assert sum(entry["holdout"] for entry in key.values()) == 4
    idx = corpus.index(sections)
    for qid, entry in key.items():
        for ref in entry["evidence"]:
            doc_id, section_id = ref.split(" ", 1)
            assert (doc_id, section_id) in idx, f"{qid}: missing evidence ref {ref}"


def test_vendor_prompt_and_claim_framing(monkeypatch):
    section = Section(
        doc_id="DOC", section_id="§1", title="Vendor doc",
        text="Customer content is encrypted at rest using AES-256.",
        doc_date=TODAY, last_reviewed=TODAY,
    )
    item = Item(id="V1", text="Customer content is encrypted at rest using AES-256.", topic="encryption")
    captured = {}

    def fake_call_json(messages, **kwargs):
        captured["messages"] = messages
        return {"data": {
            "level": "ANSWER", "draft_answer": "Supported.", "reason": "Direct evidence.",
            "citations": [{"doc_id": "DOC", "section_id": "§1", "quote": section.text}],
            "flags": [], "gap_type": "NONE", "confidence": 0.9,
        }}

    monkeypatch.setattr(llm, "call_json", fake_call_json)
    verdict = engine.run_one(item, [section], today=TODAY, module="vendor")
    assert verdict.level == "ANSWER"
    assert captured["messages"][0]["content"] == engine.VENDOR_SYSTEM_PROMPT
    assert "Vendor documents:" in captured["messages"][1]["content"]
    assert "Vendor claim V1" in captured["messages"][1]["content"]


def test_vendor_baseline_uses_separate_prompt(monkeypatch):
    captured = {}

    def fake_call_json(messages, **kwargs):
        captured["messages"] = messages
        return {"data": {"level": "REVIEW", "draft_answer": "Check.", "citations": []}}

    monkeypatch.setattr(llm, "call_json", fake_call_json)
    item = Item(id="V1", text="A vendor claim.", topic="test")
    engine.run_one_baseline(item, [], today=TODAY, module="vendor")
    assert captured["messages"][0]["content"] == engine.VENDOR_BASELINE_SYSTEM_PROMPT
    assert captured["messages"][0]["content"] != engine.BASELINE_SYSTEM_PROMPT


def test_unknown_module_is_rejected():
    item = Item(id="V1", text="A vendor claim.", topic="test")
    try:
        engine.run_one(item, [], today=TODAY, module="unknown")
    except ValueError as exc:
        assert "unknown module" in str(exc)
    else:
        raise AssertionError("unknown module should fail before a model call")


def test_vendor_web_export_matches_demo_schema():
    demo = json.loads((ROOT / "web" / "data" / "demo.json").read_text(encoding="utf-8"))
    vendor = json.loads((ROOT / "web" / "data" / "vendor.json").read_text(encoding="utf-8"))
    assert list(vendor) == list(demo)
    assert list(vendor["dataset"]) == list(demo["dataset"])
    assert list(vendor["items"][0]) == list(demo["items"][0])
    assert list(vendor["sections"][0]) == list(demo["sections"][0])
    assert vendor["dataset"]["id"] == "vendor"
    assert vendor["dataset"]["item_count"] == 16
    assert vendor["dataset"]["trap_count"] == 10
    assert vendor["benchmark"]["runs_per_mode"] == 3
