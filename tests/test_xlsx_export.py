"""Tests for filling the customer's own XLSX questionnaire with results (no network, no model calls)."""

import io
import json

import pytest
from fastapi.testclient import TestClient

from src import api, extract, llm, xlsx_export


def make_questionnaire(
    rows: list[list] | None = None,
    sheet_name: str = "Questionnaire",
    extra_sheets: bool = True,
    styled: bool = True,
) -> bytes:
    """A small customer-style workbook: cover sheet, title row, header, questions, a comment column."""
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill

    wb = Workbook()
    ws = wb.active
    ws.title = sheet_name
    if extra_sheets:
        cover = wb.create_sheet("Instructions", 0)
        cover["A1"] = "Please answer every question on the Questionnaire sheet."
        cover["A3"] = "=1+1"
    if rows is None:
        rows = [
            ["Customer Security Questionnaire", None, None, None],
            ["No", "Topic", "Question", "Your notes"],
            [1, "Encryption", "Is customer data encrypted at rest?", "keep me"],
            [2, "Access", "Do admins use MFA?", "=SUM(A1:A2)"],
            [3, "Testing", "Do you run annual pen tests?", None],
            [4, "Privacy", "Do you train on customer data?", "row the engine skipped"],
        ]
    for row in rows:
        ws.append(row)
    if styled:
        ws["A1"].font = Font(bold=True, size=16)
        ws["A1"].fill = PatternFill("solid", fgColor="DDEEFF")
        ws.merge_cells("A1:D1")
        ws.column_dimensions["C"].width = 44
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def _answer(item_id="1", quote="Customer data is encrypted at rest using AES-256.", **overrides):
    data = {
        "id": item_id,
        "level": "ANSWER",
        "draft_answer": "Yes. " + quote,
        "citations": [{"doc_id": "SEC-POL", "section_id": "§1", "quote": quote, "verified": True}],
        "ask_whom": None,
        "ask_what": None,
        "review": None,
    }
    data.update(overrides)
    return data


def _results():
    return [
        _answer("1"),
        {
            "id": "2",
            "level": "REVIEW",
            "draft_answer": "Admins must use MFA, but two legacy accounts do not.",
            "citations": [{"doc_id": "ACCESS-POL", "section_id": "§2", "quote": "All admins use MFA."}],
            "ask_whom": "Security lead",
            "ask_what": "Why do the legacy accounts skip MFA?",
            "review": None,
        },
        {
            "id": "3",
            "level": "CANNOT_CLAIM",
            "draft_answer": "We cannot confirm annual penetration testing.",
            "citations": [],
            "ask_whom": "Security lead",
            "ask_what": "Is penetration testing performed every year?",
            "review": None,
        },
        # Item 4 is deliberately absent: the engine did not process it.
    ]


def _load(data: bytes):
    from openpyxl import load_workbook

    return load_workbook(io.BytesIO(data))


@pytest.fixture(autouse=True)
def _clean_state():
    api.reset_state()
    yield
    api.reset_state()


@pytest.fixture
def client():
    return TestClient(api.app)


# --- round trip --------------------------------------------------------------


def test_round_trip_keeps_original_workbook_and_writes_results_on_right_rows():
    original = make_questionnaire()
    items = extract.questionnaire_from_bytes("customer-q.xlsx", original)
    assert [i.id for i in items] == ["1", "2", "3", "4"]

    filled = xlsx_export.build_filled_workbook("customer-q.xlsx", original, _results(), mode="all")
    wb = _load(filled)
    assert wb.sheetnames == ["Instructions", "Questionnaire"]

    # Other sheets are untouched, including their formula.
    cover = wb["Instructions"]
    assert cover["A1"].value == "Please answer every question on the Questionnaire sheet."
    assert cover["A3"].value == "=1+1"

    ws = wb["Questionnaire"]
    # Original cells, formulas, comments and formatting stay where they were.
    assert ws["A1"].value == "Customer Security Questionnaire"
    assert ws["A1"].font.bold and ws["A1"].font.sz == 16
    assert ws["A1"].fill.fgColor.rgb.endswith("DDEEFF")
    assert "A1:D1" in {str(r) for r in ws.merged_cells.ranges}
    assert ws["D3"].value == "keep me"
    assert ws["D4"].value == "=SUM(A1:A2)"
    assert ws["C4"].value == "Do admins use MFA?"
    assert ws.column_dimensions["C"].width == 44

    # New columns sit right of the last used column, with headers on the header row.
    assert [ws.cell(row=2, column=c).value for c in range(5, 9)] == ["Status", "Answer", "Evidence", "Ask"]
    assert ws.cell(row=2, column=5).font.bold

    # Row 3 (item 1): ANSWER, draft written, evidence quoted, no ask.
    assert ws["E3"].value == "Answer"
    assert ws["F3"].value == "Yes. Customer data is encrypted at rest using AES-256."
    assert ws["G3"].value == 'SEC-POL §1: "Customer data is encrypted at rest using AES-256."'
    assert ws["H3"].value is None

    # Row 4 (item 2): REVIEW keeps its draft but is labelled Needs review, with who to ask.
    assert ws["E4"].value == "Needs review"
    assert ws["F4"].value.startswith("Admins must use MFA")
    assert ws["G4"].value == 'ACCESS-POL §2: "All admins use MFA."'
    assert ws["H4"].value == "Security lead: Why do the legacy accounts skip MFA?"

    # Row 5 (item 3): CANNOT_CLAIM has no answer text, only evidence/ask.
    assert ws["E5"].value == "Cannot claim"
    assert ws["F5"].value is None
    assert ws["G5"].value is None
    assert ws["H5"].value == "Security lead: Is penetration testing performed every year?"

    # Row 6 (item 4) was not processed: no new cells at all.
    for col in range(5, 9):
        assert ws.cell(row=6, column=col).value is None

    # A second pass on the filled file reads the same questions back.
    again = extract.questionnaire_from_bytes("customer-q.xlsx", filled)
    assert [i.id for i in again] == ["1", "2", "3", "4"]


def test_round_trip_through_the_api_check_then_export(client, monkeypatch):
    """Upload XLSX -> /api/check/files -> post the file back with results -> filled workbook."""
    quote = "Customer data is encrypted at rest using AES-256."

    def fake_call_json(messages, **kwargs):
        return {
            "data": {
                "level": "ANSWER",
                "draft_answer": "Yes. " + quote,
                "reason": "Directly supported.",
                "citations": [{"doc_id": "SEC-POL", "section_id": "§1", "quote": quote}],
                "flags": [],
                "gap_type": "NONE",
                "ask_whom": None,
                "ask_what": None,
                "confidence": 0.9,
            },
            "usage": {"prompt_tokens": 10, "completion_tokens": 5, "cached_tokens": 0},
        }

    monkeypatch.setattr(llm, "call_json", fake_call_json)
    original = make_questionnaire()
    doc = "---\ndoc_id: SEC-POL\ntitle: Security Policy\ndate: 2026-11-01\nlast_reviewed: 2026-11-01\n---\n## §1 Encryption\n" + quote + "\n"
    check = client.post(
        "/api/check/files",
        files={
            "documents": ("sec-pol.md", doc.encode("utf-8"), "text/markdown"),
            "questionnaire": ("customer-q.xlsx", original,
                              "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"),
        },
        data={"today": "2026-12-20"},
        headers={"x-forwarded-for": "10.3.0.1"},
    )
    assert check.status_code == 200, check.text
    items = check.json()["items"]
    assert [i["id"] for i in items] == ["1", "2", "3", "4"]

    payload = [
        {
            "id": it["id"],
            "level": it["level"],
            "draft_answer": it.get("draft_answer") or "",
            "citations": it["citations"],
            "ask_whom": it.get("ask_whom") or "",
            "ask_what": it.get("ask_what") or "",
            "review": None,
        }
        for it in items
    ]
    r = client.post(
        "/api/export/xlsx",
        files={"questionnaire": ("customer-q.xlsx", original,
                                 "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")},
        data={"results": json.dumps(payload), "mode": "all"},
    )
    assert r.status_code == 200, r.text
    assert r.headers["content-type"].startswith(xlsx_export.XLSX_MEDIA)
    assert "attachment" in r.headers["content-disposition"]
    assert "filename*=UTF-8''" in r.headers["content-disposition"]

    wb = _load(r.content)
    ws = wb["Questionnaire"]
    assert ws["E2"].value == "Status"
    assert ws["E3"].value == "Answer"
    assert ws["F3"].value == "Yes. " + quote
    assert ws["D3"].value == "keep me"
    assert ws["D4"].value == "=SUM(A1:A2)"


def test_sheet_without_header_row_gets_a_header_added_on_top():
    from openpyxl import Workbook

    wb = Workbook()
    ws = wb.active
    ws.title = "Q"
    ws.append(["1", "Is customer data encrypted at rest?"])
    ws.append(["2", "Do admins use multi-factor authentication?"])
    buf = io.BytesIO()
    wb.save(buf)
    original = buf.getvalue()

    filled = xlsx_export.build_filled_workbook(
        "bare.xlsx", original, [_answer("Q01", "Is customer data encrypted at rest?")], mode="all"
    )
    out = _load(filled)["Q"]
    assert [out.cell(row=1, column=c).value for c in range(3, 7)] == ["Status", "Answer", "Evidence", "Ask"]
    # Original rows moved down by one and the result landed on the matching row.
    assert out["A2"].value == "1"
    assert out["B3"].value == "Do admins use multi-factor authentication?"
    assert out["C2"].value == "Answer"
    assert out["D3"].value is None


# --- human review and approved-only mode -------------------------------------


def test_review_decision_wins_and_approved_mode_leaves_drafts_blank():
    original = make_questionnaire()
    results = [
        _answer("1", review={"action": "ACCEPT", "final_answer": "Yes, AES-256 at rest.", "reviewer": "Mai"}),
        _answer("2", level="REVIEW", draft_answer="Draft about MFA",
                review={"action": "EDIT", "final_answer": "Edited draft about MFA", "reviewer": "Mai"}),
        _answer("3", level="REVIEW", draft_answer="Draft about pen tests"),
        _answer("4", level="ANSWER", draft_answer="No training.",
                review={"action": "REJECT", "final_answer": None, "reviewer": "Mai"}),
    ]
    all_rows = _load(xlsx_export.build_filled_workbook("q.xlsx", original, results, mode="all"))["Questionnaire"]
    assert all_rows["E3"].value == "Answer" and all_rows["F3"].value == "Yes, AES-256 at rest."
    assert all_rows["E4"].value == "Needs review" and all_rows["F4"].value == "Edited draft about MFA"
    assert all_rows["E5"].value == "Needs review" and all_rows["F5"].value == "Draft about pen tests"
    assert all_rows["E6"].value == "Cannot claim" and all_rows["F6"].value is None

    approved = _load(xlsx_export.build_filled_workbook("q.xlsx", original, results, mode="approved"))["Questionnaire"]
    assert approved["E3"].value == "Answer" and approved["F3"].value == "Yes, AES-256 at rest."
    # An edit is not an approval: the wording waits for "Approve & next".
    assert approved["E4"].value == "Needs review" and approved["F4"].value is None
    assert "approve" in approved["H4"].value.lower()
    assert approved["E5"].value == "Needs review" and approved["F5"].value is None
    assert approved["E6"].value == "Cannot claim" and approved["F6"].value is None


def test_unreviewed_answer_is_not_sent_in_approved_mode():
    original = make_questionnaire()
    ws = _load(xlsx_export.build_filled_workbook("q.xlsx", original, [_answer("1")], mode="approved"))["Questionnaire"]
    assert ws["E3"].value == "Needs review"
    assert ws["F3"].value is None
    assert "approve" in ws["H3"].value.lower()


# --- security ----------------------------------------------------------------


@pytest.mark.parametrize(
    "payload",
    [
        "=1+1",
        "=HYPERLINK(\"http://evil.example\",\"click\")",
        "+cmd|' /C calc'!A0",
        "-2+3",
        "@SUM(A1:A2)",
        "\t=1+1",
        "\r=1+1",
    ],
)
def test_formula_injection_is_neutralised_in_every_written_cell(payload):
    original = make_questionnaire()
    results = [
        _answer("1", draft_answer=payload, citations=[{"doc_id": payload, "section_id": "@1", "quote": payload}]),
        _answer("2", level="REVIEW", draft_answer=payload, ask_whom=payload, ask_what=payload),
        _answer("3", level="CANNOT_CLAIM", ask_whom=payload, ask_what=payload),
    ]
    filled = xlsx_export.build_filled_workbook("q.xlsx", original, results, mode="all")
    ws = _load(filled)["Questionnaire"]
    written = [ws.cell(row=r, column=c) for r in (3, 4, 5) for c in range(5, 9) if ws.cell(row=r, column=c).value]
    assert written
    for cell in written:
        value = cell.value
        assert isinstance(value, str)
        assert cell.data_type == "s", f"{cell.coordinate} is {cell.data_type}"
        if value[:1] in ("=", "+", "-", "@", "\t", "\r"):
            pytest.fail(f"{cell.coordinate} still starts with a formula character: {value!r}")
        if value.startswith("'"):
            assert value[1:].startswith(payload.strip())


def test_safe_text_keeps_normal_text_and_truncates_long_values():
    assert xlsx_export.safe_text("Yes, encrypted at rest.") == "Yes, encrypted at rest."
    assert xlsx_export.safe_text("5 - 3 = 2") == "5 - 3 = 2"
    assert xlsx_export.safe_text("=SUM(A1)") == "'=SUM(A1)"
    assert len(xlsx_export.safe_text("x" * 40_000)) == xlsx_export.MAX_CELL_CHARS


# --- bad input ---------------------------------------------------------------


def test_csv_and_other_questionnaires_are_rejected_for_filling():
    with pytest.raises(xlsx_export.ExportError, match="XLSX"):
        xlsx_export.build_filled_workbook("q.csv", b"No,Question\n1,Is data encrypted?\n", [_answer()])
    with pytest.raises(xlsx_export.ExportError, match="XLSX"):
        xlsx_export.build_filled_workbook("q.xls", b"binary", [_answer()])


def test_bad_workbooks_and_modes_are_rejected():
    with pytest.raises(xlsx_export.ExportError):
        xlsx_export.build_filled_workbook("q.xlsx", b"not a zip", [_answer()])
    with pytest.raises(xlsx_export.ExportError, match="larger than"):
        xlsx_export.build_filled_workbook("q.xlsx", b"x" * (extract.MAX_FILE_BYTES + 1), [_answer()])
    original = make_questionnaire()
    with pytest.raises(xlsx_export.ExportError, match="mode"):
        xlsx_export.build_filled_workbook("q.xlsx", original, [_answer()], mode="draft")
    # Valid xlsx that has no question rows at all.
    from openpyxl import Workbook

    wb = Workbook()
    buf = io.BytesIO()
    wb.save(buf)
    with pytest.raises(xlsx_export.ExportError):
        xlsx_export.build_filled_workbook("empty.xlsx", buf.getvalue(), [_answer()])


def test_export_endpoint_rejects_bad_input_and_calls_no_model(client, monkeypatch):
    def no_model(*args, **kwargs):
        raise AssertionError("export must not call the model")

    monkeypatch.setattr(llm, "call_json", no_model)
    original = make_questionnaire()
    xlsx = ("q.xlsx", original, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")

    bad_json = client.post("/api/export/xlsx", files={"questionnaire": xlsx}, data={"results": "not json"})
    assert bad_json.status_code == 422

    not_array = client.post("/api/export/xlsx", files={"questionnaire": xlsx}, data={"results": '{"id": "1"}'})
    assert not_array.status_code == 422

    bad_row = client.post("/api/export/xlsx", files={"questionnaire": xlsx}, data={"results": '[{"level": "ANSWER"}]'})
    assert bad_row.status_code == 422

    csv_file = client.post(
        "/api/export/xlsx",
        files={"questionnaire": ("q.csv", b"No,Question\n1,Is data encrypted?\n", "text/csv")},
        data={"results": "[]"},
    )
    assert csv_file.status_code == 422
    assert "XLSX" in csv_file.json()["detail"]

    corrupt = client.post(
        "/api/export/xlsx",
        files={"questionnaire": ("q.xlsx", b"PK\x03\x04broken", "application/octet-stream")},
        data={"results": "[]"},
    )
    assert corrupt.status_code == 422

    bad_mode = client.post(
        "/api/export/xlsx",
        files={"questionnaire": xlsx},
        data={"results": "[]", "mode": "everything"},
    )
    assert bad_mode.status_code == 422

    too_big = client.post(
        "/api/export/xlsx",
        files={"questionnaire": ("big.xlsx", b"x" * (extract.MAX_FILE_BYTES + 1), "application/octet-stream")},
        data={"results": "[]"},
    )
    assert too_big.status_code == 413


def test_csv_questionnaire_extraction_is_unaffected():
    csv_bytes = "No.,Category,Question\n1,Encryption,Is customer data encrypted at rest?\n".encode("utf-8")
    items = extract.questionnaire_from_bytes("questionnaire.csv", csv_bytes)
    assert [(i.id, i.topic, i.text) for i in items] == [
        ("1", "Encryption", "Is customer data encrypted at rest?"),
    ]
    with pytest.raises(extract.ExtractError, match="XLSX"):
        extract.questionnaire_location_from_bytes("questionnaire.csv", csv_bytes)


def test_location_matches_items_for_skipped_instructions_sheet():
    original = make_questionnaire()
    location = extract.questionnaire_location_from_bytes("customer-q.xlsx", original)
    assert location["sheet"] == "Questionnaire"
    assert location["question_col"] == 3
    assert location["header_row"] == 2
    assert location["rows"] == {"1": 3, "2": 4, "3": 5, "4": 6}
