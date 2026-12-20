"""Tests for src/api.py without network: FastAPI TestClient with llm.call_json canned."""

import pytest
from fastapi.testclient import TestClient

from src import api, llm

STRUCTURED_DOC = """\
---
doc_id: SEC-POL
title: Security Policy
date: 2026-11-01
last_reviewed: 2026-11-01
---
## §1 Encryption
Customer data is encrypted at rest using AES-256.
"""
QUOTE = "Customer data is encrypted at rest using AES-256."
PLAIN_DOC = "Customer data is encrypted at rest using AES-256."
ATTEST_TEXT = "We perform penetration testing of production systems every quarter."
ATTEST_QUOTE = "We perform penetration testing of production systems every quarter."


def _canned(data, captured=None):
    def fake_call_json(messages, **kwargs):
        if captured is not None:
            captured.append(messages)
        return {"data": data, "usage": {"prompt_tokens": 10, "completion_tokens": 5, "cached_tokens": 0}}

    return fake_call_json


def _answer(quote=QUOTE, doc_id="SEC-POL", section_id="§1", **overrides):
    data = {
        "level": "ANSWER",
        "draft_answer": "Yes. " + quote,
        "reason": "Directly supported by the policy.",
        "citations": [{"doc_id": doc_id, "section_id": section_id, "quote": quote}],
        "flags": [],
        "gap_type": "NONE",
        "ask_whom": None,
        "ask_what": None,
        "confidence": 0.9,
    }
    data.update(overrides)
    return data


@pytest.fixture(autouse=True)
def _clean_state():
    api.reset_state()
    yield
    api.reset_state()


@pytest.fixture
def client():
    return TestClient(api.app)


def test_health(client):
    r = client.get("/api/health")
    assert r.status_code == 200
    body = r.json()
    assert body["ok"] is True
    assert isinstance(body["model"], str) and body["model"]


def test_check_happy_path(client, monkeypatch):
    monkeypatch.setattr(llm, "call_json", _canned(_answer()))
    r = client.post(
        "/api/check",
        json={
            "documents": [{"name": "sec-pol.md", "text": STRUCTURED_DOC}],
            "questions": ["Is customer data encrypted at rest?"],
            "today": "2026-12-20",
        },
    )
    assert r.status_code == 200
    body = r.json()
    assert set(body) == {"items", "sections", "usage"}
    assert set(body["usage"]) == {"calls", "prompt_tokens", "completion_tokens", "est_cost_usd"}
    [item] = body["items"]
    assert item["id"] == "Q01"
    assert item["level"] == "ANSWER"
    assert item["flags"] == []
    assert item["citations"][0]["doc_id"] == "SEC-POL"
    assert item["citations"][0]["section_id"] == "§1"
    assert item["citations"][0]["verified"] is True
    [section] = body["sections"]
    assert section == {
        "doc_id": "SEC-POL",
        "section_id": "§1",
        "title": "Security Policy — Encryption",
        "text": QUOTE,
        "doc_date": "2026-11-01",
        "source_type": "DOC",
    }


def test_check_plain_doc_becomes_one_section(client, monkeypatch):
    monkeypatch.setattr(
        llm, "call_json", _canned(_answer(doc_id="SECURITY-POLICY"))
    )
    r = client.post(
        "/api/check",
        json={
            "documents": [{"name": "security-policy.md", "text": PLAIN_DOC}],
            "questions": [{"id": "Q1", "text": "Is customer data encrypted at rest?"}],
            "today": "2026-12-20",
        },
    )
    assert r.status_code == 200
    body = r.json()
    [section] = body["sections"]
    assert section["doc_id"] == "SECURITY-POLICY"
    assert section["section_id"] == "§1"
    assert section["text"] == PLAIN_DOC
    assert section["doc_date"] is None
    [item] = body["items"]
    assert item["id"] == "Q1"
    assert item["level"] == "ANSWER"
    assert item["citations"][0]["verified"] is True


def test_limits_return_413(client):
    doc = {"name": "a.md", "text": "Some text."}
    too_many_docs = client.post(
        "/api/check",
        json={"documents": [doc] * (api.MAX_DOCUMENTS + 1), "questions": ["Q?"]},
        headers={"x-forwarded-for": "10.0.0.1"},
    )
    assert too_many_docs.status_code == 413
    assert "detail" in too_many_docs.json()

    too_big = client.post(
        "/api/check",
        json={"documents": [{"name": "big.md", "text": "x" * (api.MAX_TOTAL_CHARS + 1)}], "questions": ["Q?"]},
        headers={"x-forwarded-for": "10.0.0.2"},
    )
    assert too_big.status_code == 413

    too_many_questions = client.post(
        "/api/check",
        json={"documents": [doc], "questions": [f"Question {i}?" for i in range(26)]},
        headers={"x-forwarded-for": "10.0.0.3"},
    )
    assert too_many_questions.status_code == 413


def test_rate_limit_returns_429(client, monkeypatch):
    monkeypatch.setattr(llm, "call_json", _canned(_answer()))
    payload = {
        "documents": [{"name": "sec-pol.md", "text": STRUCTURED_DOC}],
        "questions": ["Is customer data encrypted at rest?"],
        "today": "2026-12-20",
    }
    headers = {"x-forwarded-for": "10.0.0.99"}
    for _ in range(api.RATE_LIMIT):
        assert client.post("/api/check", json=payload, headers=headers).status_code == 200
    r = client.post("/api/check", json=payload, headers=headers)
    assert r.status_code == 429
    assert "detail" in r.json()
    # A different client is unaffected.
    assert client.post("/api/check", json=payload, headers={"x-forwarded-for": "10.0.0.100"}).status_code == 200


def test_daily_call_cap_returns_429(client, monkeypatch):
    monkeypatch.setenv("DAILY_CALL_CAP", "2")
    monkeypatch.setattr(llm, "call_json", _canned(_answer()))
    r = client.post(
        "/api/check",
        json={
            "documents": [{"name": "sec-pol.md", "text": STRUCTURED_DOC}],
            "questions": ["Q1?", "Q2?", "Q3?"],
            "today": "2026-12-20",
        },
    )
    assert r.status_code == 429


def test_llm_failure_returns_review_without_leaking_key(client, monkeypatch):
    secret = "fw-SUPERSECRETKEY"

    def boom(messages, **kwargs):
        raise llm.LLMError(f"HTTP 500: upstream rejected key {secret}")

    monkeypatch.setattr(llm, "call_json", boom)
    r = client.post(
        "/api/check",
        json={
            "documents": [{"name": "sec-pol.md", "text": STRUCTURED_DOC}],
            "questions": ["Is customer data encrypted at rest?"],
            "today": "2026-12-20",
        },
    )
    assert r.status_code == 200
    assert secret not in r.text
    [item] = r.json()["items"]
    assert item["level"] == "REVIEW"
    assert item["reason"] == "Model call failed"


def _recheck(client, canned, **question):
    return client.post(
        "/api/recheck",
        json={
            "documents": [{"name": "security-policy.md", "text": PLAIN_DOC}],
            "question": {"id": "Q1", "text": question.get("text", "Do you perform penetration testing of production systems?")},
            "attestation": {"text": ATTEST_TEXT, "attested_by": "Jane Doe", "date": "2026-12-20"},
            "today": "2026-12-20",
        },
    )


def test_recheck_attestation_cited_becomes_answer(client, monkeypatch):
    captured = []
    data = _answer(
        quote=ATTEST_QUOTE,
        doc_id="ATTEST-1",
        section_id="§1",
        reason="A named person attested to it.",
    )
    monkeypatch.setattr(llm, "call_json", _canned(data, captured))
    r = _recheck(client, data)
    assert r.status_code == 200
    item = r.json()
    assert item["id"] == "Q1"
    assert item["level"] == "ANSWER"
    assert item["citations"][0]["doc_id"] == "ATTEST-1"
    assert item["citations"][0]["verified"] is True
    assert item["reason"].startswith("Based on human attestation by Jane Doe: ")
    assert "ATTEST-1" in captured[0][1]["content"]
    assert "HUMAN_ATTESTATION" in captured[0][1]["content"]


def test_recheck_without_attestation_citation_stays_review(client, monkeypatch):
    # Model cites a section that does not exist: the citation fails verification, so REVIEW.
    data = _answer(quote=ATTEST_QUOTE, doc_id="ATTEST-9", section_id="§1")
    monkeypatch.setattr(llm, "call_json", _canned(data))
    r = _recheck(client, data)
    assert r.status_code == 200
    item = r.json()
    assert item["level"] == "REVIEW"
    assert item["citations"][0]["verified"] is False
    assert "CITATION_NOT_FOUND" in item["flags"]
    assert not item["reason"].startswith("Based on human attestation")


def test_recheck_no_evidence_stays_review(client, monkeypatch):
    data = _answer(level="REVIEW", draft_answer="", citations=[], flags=["NO_EVIDENCE"],
                   reason="No document addresses this.", gap_type="MISSING_DOC",
                   ask_whom="Security lead", ask_what="Is penetration testing performed?")
    monkeypatch.setattr(llm, "call_json", _canned(data))
    r = _recheck(client, data)
    assert r.status_code == 200
    item = r.json()
    assert item["level"] == "REVIEW"
    assert item["flags"] == ["NO_EVIDENCE"]
    assert item["citations"] == []


def test_live_requests_never_use_the_disk_cache(client, monkeypatch):
    # Customer documents and results must not be written to runs/cache.
    seen = []

    def fake_call_json(messages, **kwargs):
        seen.append(kwargs.get("cache", True))
        return {"data": _answer(), "usage": {"prompt_tokens": 10, "completion_tokens": 5, "cached_tokens": 0}}

    monkeypatch.setattr(llm, "call_json", fake_call_json)
    docs = [{"name": "sec-pol.md", "text": STRUCTURED_DOC}]
    assert client.post("/api/check", json={"documents": docs, "questions": ["Encrypted at rest?"],
                                           "today": "2026-12-20"}).status_code == 200
    r = client.post("/api/recheck", json={
        "documents": docs, "question": {"id": "Q1", "text": "Do you pen test quarterly?"},
        "attestation": {"text": ATTEST_TEXT, "attested_by": "A. Owner", "date": "2026-12-01"},
        "today": "2026-12-20",
    })
    assert r.status_code == 200
    assert seen and seen == [False] * len(seen)
