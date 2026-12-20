"""Tests for large questionnaire runs: /api/prepare, /api/check/batch, and the raised limits."""

import io

import pytest
from fastapi.testclient import TestClient

from src import api, extract, llm

STRUCTURED_DOC = """\
---
doc_id: SEC-POL
title: Security Policy
date: 2026-11-01
last_reviewed: 2026-10-15
---
## §1 Encryption
Customer data is encrypted at rest using AES-256.
"""
QUOTE = "Customer data is encrypted at rest using AES-256."
BATCH = api.MAX_QUESTIONS


def _canned_answer(captured=None):
    def fake_call_json(messages, **kwargs):
        if captured is not None:
            captured.append(messages)
        # Count each fake model call the way src/llm.py does, so the daily cap settles correctly.
        with llm._LOCK:
            llm.USAGE["calls"] = llm.USAGE.get("calls", 0) + 1
        return {
            "data": {
                "level": "ANSWER",
                "draft_answer": "Yes. " + QUOTE,
                "reason": "Directly supported by the policy.",
                "citations": [{"doc_id": "SEC-POL", "section_id": "§1", "quote": QUOTE}],
                "flags": [],
                "gap_type": "NONE",
                "ask_whom": None,
                "ask_what": None,
                "confidence": 0.9,
            },
            "usage": {"prompt_tokens": 10, "completion_tokens": 5, "cached_tokens": 0},
        }

    return fake_call_json


def _make_xlsx(n_questions: int, header=("No", "Topic", "Question")) -> bytes:
    from openpyxl import Workbook

    wb = Workbook()
    ws = wb.active
    ws.title = "Questionnaire"
    ws.append(["Customer Security Questionnaire", None, None])
    ws.append(list(header))
    for i in range(1, n_questions + 1):
        ws.append([f"Q-{i:03d}", "Encryption", f"Question number {i} about encryption?"])
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def _prepare(client, *, doc_text=STRUCTURED_DOC, questions=None, questionnaire=None, ip="10.9.0.1"):
    data = {}
    if questions is not None:
        data["questions"] = "\n".join(questions)
    files = [("documents", ("sec-pol.md", doc_text.encode(), "text/markdown"))]
    if questionnaire is not None:
        files.append(
            (
                "questionnaire",
                ("customer-q.xlsx", questionnaire, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"),
            )
        )
    return client.post("/api/prepare", data=data, files=files, headers={"x-forwarded-for": ip})


def _batch(client, prepared, items, ip="10.9.0.1"):
    return client.post(
        "/api/check/batch",
        json={
            "sections": prepared["sections"],
            "items": items,
            "today": "2026-12-20",
        },
        headers={"x-forwarded-for": ip},
    )


@pytest.fixture(autouse=True)
def _clean_state():
    api.reset_state()
    yield
    api.reset_state()


@pytest.fixture
def client():
    return TestClient(api.app)


def test_prepare_extracts_items_and_sections_without_calling_the_model(client, monkeypatch):
    monkeypatch.setattr(llm, "call_json", lambda *a, **k: pytest.fail("prepare must not call the model"))
    r = _prepare(client, questionnaire=_make_xlsx(4))
    assert r.status_code == 200, r.text
    body = r.json()
    assert [it["id"] for it in body["items"]] == ["Q-001", "Q-002", "Q-003", "Q-004"]
    assert body["max_batch"] == BATCH
    [section] = body["sections"]
    assert section["doc_id"] == "SEC-POL"
    assert section["doc_date"] == "2026-11-01"
    assert section["last_reviewed"] == "2026-10-15"
    assert section["source_type"] == "DOC"
    assert body["items"][0]["text"] == "Question number 1 about encryption?"


def test_batch_keeps_item_ids_and_returns_items_and_usage_only(client, monkeypatch):
    monkeypatch.setattr(llm, "call_json", _canned_answer())
    prepared = _prepare(client, questionnaire=_make_xlsx(3)).json()
    r = _batch(client, prepared, prepared["items"][:2])
    assert r.status_code == 200, r.text
    body = r.json()
    assert set(body) == {"items", "usage"}
    assert [it["id"] for it in body["items"]] == ["Q-001", "Q-002"]
    assert all(it["level"] == "ANSWER" for it in body["items"])
    assert body["items"][0]["citations"][0]["verified"] is True


def test_batch_preserves_last_reviewed_for_policy_overdue_rule(client, monkeypatch):
    captured = []
    monkeypatch.setattr(llm, "call_json", _canned_answer(captured))
    prepared = _prepare(client, questions=["Is customer data encrypted at rest?"]).json()
    assert _batch(client, prepared, prepared["items"]).status_code == 200
    prompt = captured[0][1]["content"]
    assert "last_reviewed=2026-10-15" in prompt


def test_200_question_xlsx_runs_in_batches_and_exports_every_row(client, monkeypatch):
    monkeypatch.setattr(llm, "call_json", _canned_answer())
    workbook = _make_xlsx(200)
    prepared = _prepare(client, questionnaire=workbook).json()
    items = prepared["items"]
    assert len(items) == 200
    assert [it["id"] for it in items] == [f"Q-{i:03d}" for i in range(1, 201)]

    results = []
    for start in range(0, len(items), BATCH):
        r = _batch(client, prepared, items[start : start + BATCH])
        assert r.status_code == 200, r.text
        results.extend(r.json()["items"])
    assert [it["id"] for it in results] == [it["id"] for it in items]

    export = client.post(
        "/api/export/xlsx",
        data={
            "results": __import__("json").dumps(
                [{"id": it["id"], "level": it["level"], "draft_answer": it["draft_answer"]} for it in results]
            ),
            "mode": "all",
        },
        files=[("questionnaire", ("customer-q.xlsx", workbook, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"))],
    )
    assert export.status_code == 200, export.text
    from openpyxl import load_workbook

    ws = load_workbook(io.BytesIO(export.content))["Questionnaire"]
    headers = [c.value for c in ws[2]]
    status_col = headers.index("Status") + 1
    answer_col = headers.index("Answer") + 1
    # Row 3 holds Q-001, row 202 holds Q-200.
    for row in (3, 102, 202):
        assert ws.cell(row=row, column=status_col).value == "Answer"
        assert ws.cell(row=row, column=answer_col).value == "Yes. " + QUOTE
    assert all(ws.cell(row=row, column=status_col).value == "Answer" for row in range(3, 203))


def test_questionnaire_row_and_export_result_limits_match(client):
    assert extract.MAX_QUESTION_ROWS >= 300
    assert api.MAX_EXPORT_RESULTS >= extract.MAX_QUESTION_ROWS
    assert api.MAX_RUN_QUESTIONS == extract.MAX_QUESTION_ROWS
    # 300 rows are accepted by extraction; 301 are rejected with a clear message.
    items = extract.questionnaire_from_bytes("q.xlsx", _make_xlsx(300))
    assert len(items) == 300
    with pytest.raises(extract.ExtractError, match="max 300"):
        extract.questionnaire_from_bytes("q.xlsx", _make_xlsx(301))


def test_prepare_rejects_more_than_the_run_limit(client, monkeypatch):
    monkeypatch.setattr(llm, "call_json", lambda *a, **k: pytest.fail("must not call the model"))
    r = _prepare(client, questions=[f"Question {i}?" for i in range(api.MAX_RUN_QUESTIONS + 1)])
    assert r.status_code == 413
    assert "300" in r.json()["detail"]
    too_many_rows = _prepare(client, questionnaire=_make_xlsx(api.MAX_RUN_QUESTIONS + 1))
    assert too_many_rows.status_code == 422
    assert "300" in too_many_rows.json()["detail"]


def test_batch_rejects_bad_requests(client, monkeypatch):
    monkeypatch.setattr(llm, "call_json", lambda *a, **k: pytest.fail("must not call the model"))
    prepared = _prepare(client, questions=["Q?"]).json()
    # 26 items in one batch.
    r = client.post(
        "/api/check/batch",
        json={"sections": prepared["sections"], "items": [{"text": f"Q{i}?"} for i in range(26)]},
        headers={"x-forwarded-for": "10.9.0.2"},
    )
    assert r.status_code == 413
    assert "25" in r.json()["detail"]
    # Too much section text.
    big = [dict(prepared["sections"][0], text="x" * (api.MAX_TOTAL_CHARS + 1))]
    r = client.post(
        "/api/check/batch",
        json={"sections": big, "items": prepared["items"]},
        headers={"x-forwarded-for": "10.9.0.3"},
    )
    assert r.status_code == 413
    # Too many distinct documents.
    many = [dict(prepared["sections"][0], doc_id=f"D{i}") for i in range(api.MAX_DOCUMENTS + 1)]
    r = client.post(
        "/api/check/batch",
        json={"sections": many, "items": prepared["items"]},
        headers={"x-forwarded-for": "10.9.0.4"},
    )
    assert r.status_code == 413
    # Too many sections.
    lots = [dict(prepared["sections"][0], section_id=f"§{i}") for i in range(api.MAX_SECTIONS + 1)]
    r = client.post(
        "/api/check/batch",
        json={"sections": lots, "items": prepared["items"]},
        headers={"x-forwarded-for": "10.9.0.5"},
    )
    assert r.status_code == 413
    # Unknown section source type is rejected by validation.
    bad = [dict(prepared["sections"][0], source_type="SOMETHING")]
    r = client.post(
        "/api/check/batch",
        json={"sections": bad, "items": prepared["items"]},
        headers={"x-forwarded-for": "10.9.0.6"},
    )
    assert r.status_code == 422


def test_daily_cap_mid_run_fails_clearly_and_keeps_earlier_batches(client, monkeypatch):
    monkeypatch.setenv("DAILY_CALL_CAP", "30")
    monkeypatch.setattr(llm, "call_json", _canned_answer())
    prepared = _prepare(client, questions=[f"Question {i}?" for i in range(60)]).json()
    first = _batch(client, prepared, prepared["items"][:25])
    assert first.status_code == 200
    second = _batch(client, prepared, prepared["items"][25:50])
    assert second.status_code == 429
    detail = second.json()["detail"]
    assert "Daily model call cap reached (30 calls)" in detail
    assert "tomorrow" in detail
    # Calls already spent by the first batch are not rolled back or over-counted.
    assert api._DAILY["calls"] == 25


def test_rate_limit_mid_run_fails_clearly_and_keeps_earlier_batches(client, monkeypatch):
    monkeypatch.setattr(api, "RATE_LIMIT", 3)
    monkeypatch.setattr(llm, "call_json", _canned_answer())
    ip = "10.9.1.1"
    prepared = _prepare(client, questions=["Q1?", "Q2?", "Q3?", "Q4?"], ip=ip).json()  # request 1
    assert _batch(client, prepared, prepared["items"][:2], ip=ip).status_code == 200  # request 2
    assert _batch(client, prepared, prepared["items"][2:], ip=ip).status_code == 200  # request 3
    r = _batch(client, prepared, prepared["items"][:1], ip=ip)  # request 4
    assert r.status_code == 429
    assert "Rate limit exceeded: at most 3 requests per 10 minutes per client." in r.json()["detail"]
    # Another client is unaffected.
    assert _batch(client, prepared, prepared["items"][:1], ip="10.9.1.2").status_code == 200


def test_300_question_run_plus_rerun_fits_the_rate_limit(client, monkeypatch):
    monkeypatch.setenv("DAILY_CALL_CAP", "2000")  # isolate the per-client rate limit from the daily cap
    monkeypatch.setattr(llm, "call_json", _canned_answer())
    ip = "10.9.2.1"
    questions = [f"Question {i}?" for i in range(300)]
    assert api.RATE_LIMIT >= 2 * (1 + -(-300 // BATCH))
    for _ in range(2):
        r = _prepare(client, questions=questions, ip=ip)
        assert r.status_code == 200, r.text
        prepared = r.json()
        assert len(prepared["items"]) == 300
        results = []
        for start in range(0, 300, BATCH):
            batch = _batch(client, prepared, prepared["items"][start : start + BATCH], ip=ip)
            assert batch.status_code == 200, batch.text
            results.extend(batch.json()["items"])
        assert [it["id"] for it in results] == [f"Q{i:02d}" if i < 100 else f"Q{i}" for i in range(1, 301)]


def test_export_rejects_more_than_300_results(client):
    workbook = _make_xlsx(1)
    results = [{"id": f"Q-{i:03d}", "level": "ANSWER"} for i in range(api.MAX_EXPORT_RESULTS + 1)]
    r = client.post(
        "/api/export/xlsx",
        data={"results": __import__("json").dumps(results)},
        files=[("questionnaire", ("q.xlsx", workbook, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"))],
    )
    assert r.status_code == 422
    assert str(api.MAX_EXPORT_RESULTS) in r.json()["detail"]
