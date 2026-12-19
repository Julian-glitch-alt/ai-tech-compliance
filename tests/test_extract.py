"""Tests for uploaded document/questionnaire extraction and the /files API routes.

All fixtures are generated in memory; no network, no committed binaries.
"""

import io

import pytest
from fastapi.testclient import TestClient

from src import api, extract, llm, rules
from src.schema import Citation


def _pdf_escape(line: str) -> str:
    return line.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def make_pdf(pages: list[list[str]], metadata: dict[str, str] | None = None) -> bytes:
    """Build a tiny valid text PDF. `pages` is a list of pages, each a list of text lines."""
    objects: list[bytes] = []

    def add(body: bytes) -> int:
        objects.append(body)
        return len(objects)

    catalog_id = add(b"")  # placeholder, filled at the end
    pages_id = add(b"")
    font_id = add(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>")
    info_id = None
    if metadata:
        entries = b" ".join(
            b"/" + key.lstrip("/").encode("ascii") + b" (" + _pdf_escape(value).encode("latin-1") + b")"
            for key, value in metadata.items()
        )
        info_id = add(b"<< " + entries + b" >>")
    page_ids = []
    for lines in pages:
        ops = ["BT", "/F1 11 Tf", "72 720 Td", "14 TL"]
        for i, line in enumerate(lines):
            if i:
                ops.append("T*")
            ops.append(f"({_pdf_escape(line)}) Tj")
        ops.append("ET")
        stream = "\n".join(ops).encode("latin-1")
        content_id = add(b"<< /Length %d >>\nstream\n" % len(stream) + stream + b"\nendstream")
        page_ids.append(add(
            b"<< /Type /Page /Parent %d 0 R /MediaBox [0 0 612 792] "
            b"/Resources << /Font << /F1 %d 0 R >> >> /Contents %d 0 R >>"
            % (pages_id, font_id, content_id)
        ))
    kids = b" ".join(b"%d 0 R" % pid for pid in page_ids)
    objects[pages_id - 1] = b"<< /Type /Pages /Kids [%s] /Count %d >>" % (kids, len(page_ids))
    objects[catalog_id - 1] = b"<< /Type /Catalog /Pages %d 0 R >>" % pages_id

    out = bytearray(b"%PDF-1.4\n")
    offsets = []
    for number, body in enumerate(objects, 1):
        offsets.append(len(out))
        out += b"%d 0 obj\n" % number + body + b"\nendobj\n"
    xref_at = len(out)
    out += b"xref\n0 %d\n" % (len(objects) + 1)
    out += b"0000000000 65535 f \n"
    for offset in offsets:
        out += b"%010d 00000 n \n" % offset
    out += b"trailer\n<< /Size %d /Root %d 0 R" % (len(objects) + 1, catalog_id)
    if info_id is not None:
        out += b" /Info %d 0 R" % info_id
    out += b" >>\nstartxref\n%d\n%%%%EOF\n" % xref_at
    return bytes(out)


def make_docx(
    headings_and_paragraphs: list[tuple[str | None, str]],
    table: list[list[str]] | None = None,
    created=None,
    modified=None,
) -> bytes:
    from docx import Document as DocxDocument

    doc = DocxDocument()
    if created is not None:
        doc.core_properties.created = created
    if modified is not None:
        doc.core_properties.modified = modified
    for heading, text in headings_and_paragraphs:
        if heading is not None:
            doc.add_heading(heading, level=1)
        if text:
            doc.add_paragraph(text)
    if table:
        t = doc.add_table(rows=len(table), cols=len(table[0]))
        for r, row in enumerate(table):
            for c, value in enumerate(row):
                t.cell(r, c).text = value
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


def make_xlsx(rows: list[list], sheet_name: str = "Questionnaire") -> bytes:
    from openpyxl import Workbook

    wb = Workbook()
    ws = wb.active
    ws.title = sheet_name
    for row in rows:
        ws.append(row)
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


# --- PDF ---------------------------------------------------------------------


def test_pdf_pages_strip_header_footer_and_dehyphenate():
    pdf = make_pdf([
        [
            "Acme Security Policy",
            "1. Encryption",
            "Customer data is encryp-",
            "ted at rest using AES-256.",
            "Page 1 of 2",
        ],
        [
            "Acme Security Policy",
            "2. Access",
            "All admin accounts use",
            "multi-factor authentication.",
            "Page 2 of 2",
        ],
    ])
    sections = extract.document_from_bytes("security-policy.pdf", pdf)
    assert [s.doc_id for s in sections] == ["SECURITY-POLICY", "SECURITY-POLICY"]
    assert [s.section_id for s in sections] == ["§p1", "§p2"]
    assert sections[0].title == "security-policy — page 1"
    assert "Acme Security Policy" not in sections[0].text
    assert "Page 1 of 2" not in sections[0].text
    assert "Customer data is encrypted at rest using AES-256." in sections[0].text
    assert "multi-factor authentication" in sections[1].text

    idx = {(s.doc_id, s.section_id): s for s in sections}
    assert rules.verify_citation(
        Citation(doc_id="SECURITY-POLICY", section_id="§p1",
                 quote="Customer data is encrypted at rest using AES-256."),
        idx,
    )
    assert rules.verify_citation(
        Citation(doc_id="SECURITY-POLICY", section_id="§p2",
                 quote="All admin accounts use multi-factor authentication."),
        idx,
    )


def test_pdf_without_text_is_rejected():
    pdf = make_pdf([[]])
    with pytest.raises(extract.ExtractError, match="OCR"):
        extract.document_from_bytes("scan.pdf", pdf)


def test_pdf_not_actually_pdf_is_rejected():
    with pytest.raises(extract.ExtractError):
        extract.document_from_bytes("broken.pdf", b"not a pdf")


def test_encrypted_pdf_is_rejected():
    from pypdf import PdfReader, PdfWriter

    reader = PdfReader(io.BytesIO(make_pdf([["Secret text."]])))
    writer = PdfWriter()
    writer.append_pages_from_reader(reader)
    writer.encrypt("pw")
    buf = io.BytesIO()
    writer.write(buf)
    with pytest.raises(extract.ExtractError, match="password"):
        extract.document_from_bytes("locked.pdf", buf.getvalue())


# --- DOCX --------------------------------------------------------------------


def test_docx_sections_follow_headings_and_tables():
    data = make_docx(
        [
            (None, "This policy applies to all staff."),
            ("Encryption", "Customer data is encrypted at rest using AES-256."),
            ("Access Control", "Admin accounts require multi-factor authentication."),
        ],
        table=[["Control", "Owner"], ["Encryption", "Security"]],
    )
    sections = extract.document_from_bytes("Security Policy.docx", data)
    assert [s.doc_id for s in sections] == ["SECURITY-POLICY"] * 3
    assert [s.section_id for s in sections] == ["§0-preamble", "§1-encryption", "§2-access-control"]
    assert sections[0].text == "This policy applies to all staff."
    assert sections[1].title == "Security Policy — Encryption"
    assert "Customer data is encrypted at rest using AES-256." in sections[1].text
    assert "Encryption | Security" in sections[2].text

    idx = {(s.doc_id, s.section_id): s for s in sections}
    assert rules.verify_citation(
        Citation(doc_id="SECURITY-POLICY", section_id="§1-encryption",
                 quote="Customer data is encrypted at rest using AES-256."),
        idx,
    )


def test_docx_without_headings_is_one_section():
    data = make_docx([(None, "Customer data is encrypted at rest using AES-256.")])
    [section] = extract.document_from_bytes("plain.docx", data)
    assert section.doc_id == "PLAIN"
    assert section.section_id == "§1"
    assert section.text == "Customer data is encrypted at rest using AES-256."


def test_docx_corrupt_zip_is_rejected():
    with pytest.raises(extract.ExtractError):
        extract.document_from_bytes("bad.docx", b"PK\x03\x04not really")


# --- Markdown / text ---------------------------------------------------------


def test_markdown_keeps_existing_section_rules():
    md = (
        "---\ndoc_id: SEC-POL\ntitle: Security Policy\n"
        "date: 2026-11-01\nlast_reviewed: 2026-11-01\n---\n"
        "## §1 Encryption\nCustomer data is encrypted at rest using AES-256.\n"
    )
    sections = extract.document_from_bytes("sec-pol.md", md.encode("utf-8"))
    assert [(s.doc_id, s.section_id) for s in sections] == [("SEC-POL", "§1")]

    plain = extract.document_from_bytes("notes.txt", b"Plain policy text.")
    assert [(s.doc_id, s.section_id, s.text) for s in plain] == [("NOTES", "§1", "Plain policy text.")]


# --- Dates -------------------------------------------------------------------


def test_pdf_metadata_dates_fill_doc_date_and_last_reviewed():
    pdf = make_pdf(
        [["Customer data is encrypted at rest using AES-256."]],
        metadata={"/CreationDate": "D:20260115093000Z", "/ModDate": "D:20260601120000Z"},
    )
    [section] = extract.document_from_bytes("policy.pdf", pdf)
    assert section.doc_date.isoformat() == "2026-01-15"
    assert section.last_reviewed.isoformat() == "2026-06-01"


def test_pdf_without_metadata_leaves_dates_unknown():
    [section] = extract.document_from_bytes("policy.pdf", make_pdf([["Some policy text."]]))
    assert section.doc_date is None and section.last_reviewed is None


def test_docx_core_properties_dates():
    from datetime import datetime

    data = make_docx(
        [("Encryption", QUOTE)],
        created=datetime(2026, 2, 1, 9, 0),
        modified=datetime(2026, 6, 15, 17, 30),
    )
    [section] = extract.document_from_bytes("security-policy.docx", data)
    assert section.doc_date.isoformat() == "2026-02-01"
    assert section.last_reviewed.isoformat() == "2026-06-15"


def test_markdown_front_matter_dates_are_kept():
    md = (
        "---\ndoc_id: SEC-POL\ntitle: Security Policy\n"
        "date: 2026-11-01\nlast_reviewed: 2026-11-05\n---\n"
        "## §1 Encryption\nCustomer data is encrypted at rest using AES-256.\n"
    )
    [section] = extract.document_from_bytes("sec-pol.md", md.encode("utf-8"))
    assert section.doc_date.isoformat() == "2026-11-01"
    assert section.last_reviewed.isoformat() == "2026-11-05"


def test_unsupported_document_type_is_rejected():
    with pytest.raises(extract.ExtractError, match="unsupported"):
        extract.document_from_bytes("old.doc", b"binary")


# --- Questionnaires ----------------------------------------------------------


def test_csv_finds_question_column_by_header():
    csv_bytes = (
        "No.,Category,Question\n"
        "1,Encryption,Is customer data encrypted at rest?\n"
        "2,Access,Do admins use multi-factor authentication?\n"
    ).encode("utf-8")
    items = extract.questionnaire_from_bytes("questionnaire.csv", csv_bytes)
    assert [(i.id, i.topic, i.text) for i in items] == [
        ("1", "Encryption", "Is customer data encrypted at rest?"),
        ("2", "Access", "Do admins use multi-factor authentication?"),
    ]


def test_csv_semicolon_delimiter_without_id_column():
    csv_bytes = "Requirement;Topic\nDo you run annual pen tests?;Testing\nIs data encrypted?;Encryption\n".encode("utf-8")
    items = extract.questionnaire_from_bytes("q.csv", csv_bytes)
    assert [i.text for i in items] == ["Do you run annual pen tests?", "Is data encrypted?"]
    assert [i.id for i in items] == ["Q01", "Q02"]
    assert [i.topic for i in items] == ["Testing", "Encryption"]


def test_csv_without_header_uses_text_heaviest_column():
    csv_bytes = "1,Is customer data encrypted at rest?\n2,Do you perform annual penetration testing?\n".encode("utf-8")
    items = extract.questionnaire_from_bytes("q.csv", csv_bytes)
    assert [i.text for i in items] == [
        "Is customer data encrypted at rest?",
        "Do you perform annual penetration testing?",
    ]
    assert [i.id for i in items] == ["Q01", "Q02"]


def test_xlsx_finds_header_after_title_row():
    data = make_xlsx([
        ["Customer Security Questionnaire", None, None],
        ["Question ID", "Domain", "Question"],
        ["SEC-1", "Encryption", "Is customer data encrypted at rest?"],
        ["SEC-2", "Access", "Do admins use MFA?"],
    ])
    items = extract.questionnaire_from_bytes("questionnaire.xlsx", data)
    assert [(i.id, i.topic, i.text) for i in items] == [
        ("SEC-1", "Encryption", "Is customer data encrypted at rest?"),
        ("SEC-2", "Access", "Do admins use MFA?"),
    ]


def test_xlsx_skips_instructions_sheet():
    from openpyxl import Workbook

    wb = Workbook()
    ws = wb.active
    ws.title = "Instructions"
    ws.append(["Please answer every question in the next sheet."])
    ws2 = wb.create_sheet("Questions")
    ws2.append(["No", "Topic", "Question"])
    ws2.append([1, "General", "Is there a security policy?"])
    buf = io.BytesIO()
    wb.save(buf)
    items = extract.questionnaire_from_bytes("q.xlsx", buf.getvalue())
    assert [(i.id, i.topic, i.text) for i in items] == [("1", "General", "Is there a security policy?")]


def test_empty_questionnaire_is_rejected():
    with pytest.raises(extract.ExtractError):
        extract.questionnaire_from_bytes("q.csv", b"")
    with pytest.raises(extract.ExtractError):
        extract.questionnaire_from_bytes("q.csv", b"ID,Topic,Question\n")
    with pytest.raises(extract.ExtractError, match="unsupported"):
        extract.questionnaire_from_bytes("q.xls", b"binary")


# --- API upload routes -------------------------------------------------------

QUOTE = "Customer data is encrypted at rest using AES-256."


def _canned(data):
    def fake_call_json(messages, **kwargs):
        return {"data": data, "usage": {"prompt_tokens": 10, "completion_tokens": 5, "cached_tokens": 0}}

    return fake_call_json


def _answer(quote=QUOTE, doc_id="SECURITY-POLICY", section_id="§p1"):
    return {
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


@pytest.fixture(autouse=True)
def _clean_state():
    api.reset_state()
    yield
    api.reset_state()


@pytest.fixture
def client():
    return TestClient(api.app)


def _pdf_fixture() -> bytes:
    return make_pdf([
        ["Acme Security Policy", "Customer data is encryp-", "ted at rest using AES-256.", "Page 1 of 1"],
    ])


def test_check_files_with_pdf_and_csv(client, monkeypatch):
    monkeypatch.setattr(llm, "call_json", _canned(_answer()))
    r = client.post(
        "/api/check/files",
        files={
            "documents": ("security-policy.pdf", _pdf_fixture(), "application/pdf"),
            "questionnaire": ("q.csv", b"ID,Topic,Question\nQ1,Encryption,Is customer data encrypted at rest?\n", "text/csv"),
        },
        data={"today": "2026-12-20"},
    )
    assert r.status_code == 200, r.text
    body = r.json()
    [section] = body["sections"]
    assert section["doc_id"] == "SECURITY-POLICY"
    assert section["section_id"] == "§p1"
    assert "encrypted at rest" in section["text"]
    assert "Page 1 of 1" not in section["text"]
    [item] = body["items"]
    assert item["id"] == "Q1"
    assert item["level"] == "ANSWER"
    assert item["citations"][0]["doc_id"] == "SECURITY-POLICY"
    assert item["citations"][0]["section_id"] == "§p1"
    assert item["citations"][0]["verified"] is True


def test_check_files_with_docx_and_xlsx_and_inline_questions(client, monkeypatch):
    captured = []
    data = _answer(doc_id="SECURITY-POLICY", section_id="§1-encryption")

    def fake_call_json(messages, **kwargs):
        captured.append(messages)
        return {"data": data, "usage": {"prompt_tokens": 10, "completion_tokens": 5, "cached_tokens": 0}}

    monkeypatch.setattr(llm, "call_json", fake_call_json)
    from datetime import datetime

    docx_bytes = make_docx(
        [("Encryption", QUOTE)],
        created=datetime(2026, 10, 1, 9, 0),
        modified=datetime(2026, 11, 1, 9, 0),
    )
    xlsx_bytes = make_xlsx([["No", "Topic", "Question"], [1, "Encryption", "Is customer data encrypted at rest?"]])
    r = client.post(
        "/api/check/files",
        files={
            "documents": ("security-policy.docx", docx_bytes,
                          "application/vnd.openxmlformats-officedocument.wordprocessingml.document"),
            "questionnaire": ("q.xlsx", xlsx_bytes,
                              "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"),
        },
        data={"questions": "Do you log admin actions?", "today": "2026-12-20"},
    )
    assert r.status_code == 200, r.text
    body = r.json()
    assert [s["section_id"] for s in body["sections"]] == ["§1-encryption"]
    assert [i["id"] for i in body["items"]] == ["1", "Q02"]
    assert all(i["level"] == "ANSWER" for i in body["items"])
    assert all(i["citations"][0]["verified"] is True for i in body["items"])
    assert any("Do you log admin actions?" in call[1]["content"] for call in captured)


def test_check_files_questions_json_array(client, monkeypatch):
    monkeypatch.setattr(llm, "call_json", _canned(_answer()))
    r = client.post(
        "/api/check/files",
        files={"documents": ("security-policy.pdf", _pdf_fixture(), "application/pdf")},
        data={"questions": '[{"id": "X1", "text": "Is data encrypted?", "topic": "Encryption"}]',
              "today": "2026-12-20"},
    )
    assert r.status_code == 200, r.text
    [item] = r.json()["items"]
    assert item["id"] == "X1"
    assert item["level"] == "ANSWER"


def test_recheck_files_with_docx(client, monkeypatch):
    attest = "We perform penetration testing of production systems every quarter."
    data = _answer(quote=attest, doc_id="ATTEST-1", section_id="§1")
    monkeypatch.setattr(llm, "call_json", _canned(data))
    r = client.post(
        "/api/recheck/files",
        files={"documents": ("security-policy.docx", make_docx([("Encryption", QUOTE)]),
                             "application/vnd.openxmlformats-officedocument.wordprocessingml.document")},
        data={
            "question": "Do you perform penetration testing of production systems?",
            "attestation_text": attest,
            "attested_by": "Jane Doe",
            "attestation_date": "2026-12-20",
            "today": "2026-12-20",
        },
    )
    assert r.status_code == 200, r.text
    item = r.json()
    assert item["id"] == "Q01"
    assert item["level"] == "ANSWER"
    assert item["citations"][0]["doc_id"] == "ATTEST-1"
    assert item["citations"][0]["verified"] is True


def test_check_files_rejects_bad_uploads(client, monkeypatch):
    monkeypatch.setattr(llm, "call_json", _canned(_answer()))
    headers = {"x-forwarded-for": "10.0.1.1"}
    too_big = client.post(
        "/api/check/files",
        files={"documents": ("big.txt", b"x" * (extract.MAX_FILE_BYTES + 1), "text/plain")},
        data={"questions": "Q?"},
        headers=headers,
    )
    assert too_big.status_code == 413

    wrong_type = client.post(
        "/api/check/files",
        files={"documents": ("old.doc", b"binary", "application/msword")},
        data={"questions": "Q?"},
        headers={"x-forwarded-for": "10.0.1.2"},
    )
    assert wrong_type.status_code == 422

    no_questions = client.post(
        "/api/check/files",
        files={"documents": ("policy.txt", b"Some policy.", "text/plain")},
        headers={"x-forwarded-for": "10.0.1.3"},
    )
    assert no_questions.status_code == 422

    bad_questionnaire = client.post(
        "/api/check/files",
        files={
            "documents": ("policy.txt", b"Some policy.", "text/plain"),
            "questionnaire": ("q.xls", b"binary", "application/vnd.ms-excel"),
        },
        headers={"x-forwarded-for": "10.0.1.4"},
    )
    assert bad_questionnaire.status_code == 422

    too_many_questions = client.post(
        "/api/check/files",
        files={"documents": ("policy.txt", b"Some policy.", "text/plain")},
        data={"questions": "\n".join(f"Question {i}?" for i in range(26))},
        headers={"x-forwarded-for": "10.0.1.5"},
    )
    assert too_many_questions.status_code == 413


def test_check_files_content_length_cap(client):
    r = client.post(
        "/api/check/files",
        content=b"x" * (api.MAX_UPLOAD_BYTES + 1),
        headers={"content-type": "multipart/form-data; boundary=x", "x-forwarded-for": "10.0.1.6"},
    )
    assert r.status_code == 413


def test_check_files_uses_metadata_dates_and_allows_overrides(client, monkeypatch):
    captured = []

    def fake_call_json(messages, **kwargs):
        captured.append(messages)
        return {"data": _answer(), "usage": {"prompt_tokens": 10, "completion_tokens": 5, "cached_tokens": 0}}

    monkeypatch.setattr(llm, "call_json", fake_call_json)
    from datetime import datetime

    docx_bytes = make_docx(
        [("Encryption", QUOTE)],
        created=datetime(2026, 3, 1, 9, 0),
        modified=datetime(2026, 6, 15, 17, 30),
    )
    pdf_bytes = make_pdf([["Admin accounts use multi-factor authentication."]])
    r = client.post(
        "/api/check/files",
        files=[
            ("documents", ("security-policy.docx", docx_bytes,
                           "application/vnd.openxmlformats-officedocument.wordprocessingml.document")),
            ("documents", ("admin.pdf", pdf_bytes, "application/pdf")),
        ],
        data={"questions": "Is customer data encrypted at rest?", "today": "2026-12-20"},
        headers={"x-forwarded-for": "10.0.2.1"},
    )
    assert r.status_code == 200, r.text
    sections = {s["doc_id"]: s for s in r.json()["sections"]}
    assert sections["SECURITY-POLICY"]["doc_date"] == "2026-03-01"
    # No metadata: dates stay null and the prompt header says so explicitly.
    assert sections["ADMIN"]["doc_date"] is None
    assert "date=unknown | last_reviewed=unknown" in captured[0][1]["content"]
    assert "date=2026-03-01 | last_reviewed=2026-06-15" in captured[0][1]["content"]

    # Caller-supplied dates override file metadata, keyed by file name.
    r = client.post(
        "/api/check/files",
        files={"documents": ("security-policy.docx", docx_bytes,
                             "application/vnd.openxmlformats-officedocument.wordprocessingml.document")},
        data={
            "questions": "Is customer data encrypted at rest?",
            "document_dates": '{"security-policy.docx": {"date": "2026-10-01", "last_reviewed": "2026-11-01"}}',
            "today": "2026-12-20",
        },
        headers={"x-forwarded-for": "10.0.2.2"},
    )
    assert r.status_code == 200, r.text
    [section] = r.json()["sections"]
    assert section["doc_date"] == "2026-10-01"
    [override] = api._parse_document_dates('{"security-policy.docx": "2026-10-01"}', ["security-policy.docx"])
    assert override["doc_date"].isoformat() == "2026-10-01"
    assert override["last_reviewed"].isoformat() == "2026-10-01"

    # Plain date applies to every uploaded document; array form is positional.
    r = client.post(
        "/api/check/files",
        files=[("documents", ("admin.pdf", pdf_bytes, "application/pdf")),
               ("documents", ("admin-2.pdf", pdf_bytes, "application/pdf"))],
        data={"questions": "Is MFA used?", "document_dates": '["2026-05-01", null]', "today": "2026-12-20"},
        headers={"x-forwarded-for": "10.0.2.3"},
    )
    assert r.status_code == 200, r.text
    sections = r.json()["sections"]
    assert sections[0]["doc_date"] == "2026-05-01"
    assert sections[1]["doc_date"] is None

    r = client.post(
        "/api/check/files",
        files={"documents": ("admin.pdf", pdf_bytes, "application/pdf")},
        data={"questions": "Is MFA used?", "document_dates": "not-a-date", "today": "2026-12-20"},
        headers={"x-forwarded-for": "10.0.2.4"},
    )
    assert r.status_code == 422
