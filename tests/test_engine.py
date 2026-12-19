"""Tests for src/engine.py without network: canned llm.call_json responses."""

import json
import re
from datetime import date

import pytest

from src import engine, llm
from src.schema import Item, Section, Verdict

TODAY = date(2026, 12, 20)
SECTION = Section(
    doc_id="DOC",
    section_id="§1",
    title="Doc — Security",
    text="Customer data is encrypted at rest using AES-256.",
    doc_date=date(2026, 12, 1),
    last_reviewed=date(2026, 12, 1),
)
SECTIONS = [SECTION]
ITEM = Item(id="Q1", text="Is customer data encrypted at rest?", topic="encryption")
GOOD_QUOTE = "Customer data is encrypted at rest using AES-256."
BAD_QUOTE = "Customer data is encrypted with RSA-4096."


def _canned(data, captured=None):
    def fake_call_json(messages, **kwargs):
        if captured is not None:
            captured["messages"] = messages
            captured["kwargs"] = kwargs
        return {"data": data, "usage": {"prompt_tokens": 1, "completion_tokens": 1, "cached_tokens": 0}}
    return fake_call_json


def _answer(quote=GOOD_QUOTE, **overrides):
    data = {
        "level": "ANSWER",
        "draft_answer": "Yes. " + quote,
        "reason": "Directly supported.",
        "citations": [{"doc_id": "DOC", "section_id": "§1", "quote": quote}],
        "flags": [],
        "gap_type": "NONE",
        "ask_whom": None,
        "ask_what": None,
        "confidence": 0.9,
    }
    data.update(overrides)
    return data


def test_bad_level_becomes_review(monkeypatch):
    monkeypatch.setattr(llm, "call_json", _canned({"level": "MAYBE", "reason": "x", "citations": []}))
    v = engine.run_one(ITEM, SECTIONS, today=TODAY)
    assert v.level == "REVIEW"
    assert v.reason.startswith("Model output invalid:")


def test_missing_fields_become_review(monkeypatch):
    monkeypatch.setattr(llm, "call_json", _canned({"level": "ANSWER"}))
    v = engine.run_one(ITEM, SECTIONS, today=TODAY)
    assert v.level == "REVIEW"
    assert v.reason == "Model output invalid: missing reason"

    monkeypatch.setattr(llm, "call_json", _canned(["not", "an", "object"]))
    v = engine.run_one(ITEM, SECTIONS, today=TODAY)
    assert v.level == "REVIEW"
    assert v.reason.startswith("Model output invalid:")

    bad_citation = _answer(citations=[{"doc_id": "DOC", "quote": GOOD_QUOTE}])
    monkeypatch.setattr(llm, "call_json", _canned(bad_citation))
    v = engine.run_one(ITEM, SECTIONS, today=TODAY)
    assert v.level == "REVIEW"
    assert v.reason == "Model output invalid: malformed citation"


def test_unknown_flags_dropped_and_item_id_set(monkeypatch):
    data = _answer(level="REVIEW", flags=["CONTRADICTION", "MADE_UP_FLAG", "CONTRADICTION"], confidence=3)
    monkeypatch.setattr(llm, "call_json", _canned(data))
    v = engine.run_one(ITEM, SECTIONS, today=TODAY)
    assert v.item_id == "Q1"
    assert v.flags == ["CONTRADICTION"]
    assert v.confidence == 1.0


def test_apply_rules_downgrades_fabricated_quote(monkeypatch):
    monkeypatch.setattr(llm, "call_json", _canned(_answer(quote=BAD_QUOTE)))
    v = engine.run_one(ITEM, SECTIONS, today=TODAY)
    assert v.level == "REVIEW"
    assert "CITATION_NOT_FOUND" in v.flags
    assert v.citations[0].verified is False
    assert "could not be verified" in v.reason


def test_verified_answer_stays_answer(monkeypatch):
    monkeypatch.setattr(llm, "call_json", _canned(_answer()))
    v = engine.run_one(ITEM, SECTIONS, today=TODAY)
    assert v.level == "ANSWER"
    assert v.flags == []
    assert v.citations[0].verified is True


def test_llm_error_becomes_review(monkeypatch):
    def boom(messages, **kwargs):
        raise llm.LLMError("HTTP 503")

    monkeypatch.setattr(llm, "call_json", boom)
    v = engine.run_one(ITEM, SECTIONS, today=TODAY)
    assert v.level == "REVIEW"
    assert v.reason == "Model call failed"


def test_baseline_does_not_apply_rules(monkeypatch):
    captured = {}
    monkeypatch.setattr(llm, "call_json", _canned(_answer(quote=BAD_QUOTE), captured))
    v = engine.run_one_baseline(ITEM, SECTIONS, today=TODAY, cache_salt="run2")
    assert v.level == "ANSWER"
    assert "CITATION_NOT_FOUND" not in v.flags
    assert v.citations[0].verified is False
    assert captured["messages"][0]["content"] == engine.BASELINE_SYSTEM_PROMPT
    assert "CITATION_NOT_FOUND" not in engine.BASELINE_SYSTEM_PROMPT
    assert captured["kwargs"]["cache_salt"] == "run2"


def test_prompt_prefix_is_shared_across_questions(monkeypatch):
    captured = {}
    monkeypatch.setattr(llm, "call_json", _canned(_answer(), captured))
    item2 = Item(id="Q2", text="Is data encrypted in transit?", topic="encryption")
    engine.run_one(ITEM, SECTIONS, today=TODAY, customer_context="Bank in EU", cache_salt="run1")
    first = captured["messages"][1]["content"]
    engine.run_one(item2, SECTIONS, today=TODAY, customer_context="Bank in EU", cache_salt="run1")
    second = captured["messages"][1]["content"]
    assert captured["messages"][0]["content"] == engine.SYSTEM_PROMPT
    assert "2026-12-20" in first and "Bank in EU" in first
    assert first.index("[DOC §1 |") < first.index(ITEM.text)
    assert first.rsplit(f"Question {ITEM.id} ", 1)[0] == second.rsplit(f"Question {item2.id} ", 1)[0]
    assert captured["kwargs"]["cache_salt"] == "run1"


def test_system_prompt_lists_flags_and_general_rules():
    prompt = engine.SYSTEM_PROMPT
    for flag in ("NO_EVIDENCE", "CONTRADICTION", "SCOPE_MISMATCH", "STALE_EVIDENCE", "POLICY_OVERDUE",
                 "PRIOR_ANSWER_CONFLICT", "NUMBER_MISMATCH", "WEAK_LANGUAGE", "FUTURE_PLAN",
                 "LEGAL_COMMITMENT", "CITATION_NOT_FOUND", "CERT_NOT_FOUND"):
        assert flag in prompt
    for level in ("ANSWER", "REVIEW", "CANNOT_CLAIM"):
        assert level in prompt
    assert "Kestrel" not in prompt


def test_run_all_converts_unexpected_errors(monkeypatch):
    items = [ITEM, Item(id="Q2", text="Second?", topic="test")]

    def fake(messages, **kwargs):
        if "Second?" in messages[1]["content"]:
            raise ValueError("unexpected")
        return {"data": _answer(), "usage": {"prompt_tokens": 1, "completion_tokens": 1, "cached_tokens": 0}}

    monkeypatch.setattr(llm, "call_json", fake)
    out = engine.run_all(items, SECTIONS, today=TODAY)
    assert [v.item_id for v in out] == ["Q1", "Q2"]
    assert out[0].level == "ANSWER"
    assert out[1].level == "REVIEW" and out[1].reason == "Model call failed"


def test_save_run_writes_file(tmp_path):
    v = Verdict(item_id="Q1", level="ANSWER", draft_answer="Yes.", reason="ok",
                citations=[], flags=[], confidence=0.8)
    meta = {"mode": "harness", "model": "m", "today": "2026-12-20",
            "usage": {"prompt_tokens": 1}, "estimated_cost_usd": 0.0}
    path = engine.save_run([v], meta, out_dir=tmp_path)
    assert re.fullmatch(r"\d{8}T\d{6}Z-harness\.json", path.name)
    payload = json.loads(path.read_text(encoding="utf-8"))
    assert payload["meta"] == meta
    assert payload["verdicts"][0]["item_id"] == "Q1"
    assert payload["verdicts"][0]["level"] == "ANSWER"
