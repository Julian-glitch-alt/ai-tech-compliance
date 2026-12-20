"""HTTP API: run the evidence-check harness on user-supplied documents and questions.

Run locally: .venv/bin/uvicorn src.api:app --reload
"""

import json
import os
import threading
import time
from collections import deque
from datetime import date, datetime, timezone
from pathlib import Path
from urllib.parse import quote

from typing import Literal

from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, Response
from pydantic import BaseModel, Field, ValidationError
from starlette.concurrency import run_in_threadpool

from src import corpus, engine, extract, llm, xlsx_export
from src.present import present_item, present_section, present_section_full
from src.schema import Item, Section

# Raised after the large-corpus benchmark (data/kestrel-large: 108 documents,
# ~420k characters, harness safety metrics unchanged with retrieval enabled).
MAX_DOCUMENTS = 120
MAX_TOTAL_CHARS = 500_000
# Questions per model-call batch (one request stays well inside the 300 s function timeout).
MAX_QUESTIONS = 25
# Questions in one run: the browser extracts once via /api/prepare and checks in batches of MAX_QUESTIONS.
MAX_RUN_QUESTIONS = 300
MAX_SECTIONS = 2_000
MAX_UPLOAD_BYTES = 12 * 1024 * 1024
MAX_EXPORT_RESULTS = 300
# A 300-question run is 1 prepare + 12 batches (13 requests); a re-run makes 26. 40 leaves room for rechecks.
RATE_LIMIT = 40
RATE_WINDOW_SECONDS = 600
DEFAULT_DAILY_CALL_CAP = 300

_RATE_LOCK = threading.Lock()
_HITS: dict[str, deque[float]] = {}
_DAILY = {"day": None, "calls": 0}


class Document(BaseModel):
    name: str = Field(min_length=1)
    text: str


class QuestionIn(BaseModel):
    id: str | None = None
    text: str = Field(min_length=1)
    topic: str | None = None


class CheckRequest(BaseModel):
    documents: list[Document] = Field(min_length=1)
    questions: list[str | QuestionIn] = Field(min_length=1)
    customer_context: str | None = None
    today: date | None = None


class SectionIn(BaseModel):
    """A section returned by /api/prepare and posted back with one batch."""

    doc_id: str = Field(min_length=1, max_length=120)
    section_id: str = Field(min_length=1, max_length=120)
    title: str = Field(default="", max_length=500)
    text: str
    doc_date: date | None = None
    last_reviewed: date | None = None
    source_type: Literal["DOC", "CONFIG", "HUMAN_ATTESTATION"] = "DOC"
    attested_by: str | None = Field(default=None, max_length=200)


class BatchCheckRequest(BaseModel):
    sections: list[SectionIn] = Field(min_length=1)
    items: list[QuestionIn] = Field(min_length=1)
    customer_context: str | None = None
    today: date | None = None


class Attestation(BaseModel):
    text: str = Field(min_length=1)
    attested_by: str = Field(min_length=1)
    date: date


class RecheckRequest(BaseModel):
    documents: list[Document] = Field(min_length=1)
    question: QuestionIn
    customer_context: str | None = None
    attestation: Attestation
    today: date | None = None


class ExportResultIn(BaseModel):
    """One result row posted back with the original questionnaire for filling in."""

    id: str = Field(min_length=1, max_length=200)
    level: str = Field(default="REVIEW", max_length=40)
    draft_answer: str | None = Field(default=None, max_length=20_000)
    citations: list[dict] = Field(default_factory=list, max_length=50)
    ask_whom: str | None = Field(default=None, max_length=1_000)
    ask_what: str | None = Field(default=None, max_length=4_000)
    review: dict | None = None


def reset_state() -> None:
    """Clear rate-limit and daily-cap counters (used by tests)."""
    with _RATE_LOCK:
        _HITS.clear()
        _DAILY["day"] = None
        _DAILY["calls"] = 0


def _client_ip(request: Request) -> str:
    forwarded = request.headers.get("x-forwarded-for", "")
    if forwarded.strip():
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


def _check_rate(request: Request) -> None:
    now = time.monotonic()
    ip = _client_ip(request)
    with _RATE_LOCK:
        hits = _HITS.setdefault(ip, deque())
        while hits and now - hits[0] > RATE_WINDOW_SECONDS:
            hits.popleft()
        if len(hits) >= RATE_LIMIT:
            raise HTTPException(
                status_code=429,
                detail=f"Rate limit exceeded: at most {RATE_LIMIT} requests per 10 minutes per client.",
            )
        hits.append(now)


def _daily_cap() -> int:
    try:
        return int(os.environ.get("DAILY_CALL_CAP", DEFAULT_DAILY_CALL_CAP))
    except ValueError:
        return DEFAULT_DAILY_CALL_CAP


def _reserve_calls(n: int) -> None:
    today = datetime.now(timezone.utc).date()
    cap = _daily_cap()
    with _RATE_LOCK:
        if _DAILY["day"] != today:
            _DAILY["day"] = today
            _DAILY["calls"] = 0
        if _DAILY["calls"] + n > cap:
            raise HTTPException(
                status_code=429,
                detail=f"Daily model call cap reached ({cap} calls). Try again tomorrow (UTC).",
            )
        _DAILY["calls"] += n


def _settle_calls(reserved: int, actual: int) -> None:
    with _RATE_LOCK:
        _DAILY["calls"] = max(0, _DAILY["calls"] + actual - reserved)


def _check_sizes(doc_count: int, total_chars: int, question_count: int) -> None:
    if doc_count > MAX_DOCUMENTS:
        raise HTTPException(status_code=413, detail=f"Too many documents: at most {MAX_DOCUMENTS} per request.")
    if total_chars > MAX_TOTAL_CHARS:
        raise HTTPException(
            status_code=413,
            detail=f"Documents too large: at most {MAX_TOTAL_CHARS} characters total per request.",
        )
    if question_count > MAX_QUESTIONS:
        raise HTTPException(status_code=413, detail=f"Too many questions: at most {MAX_QUESTIONS} per request.")


def _check_limits(documents: list[Document], question_count: int, extra_chars: int = 0) -> None:
    _check_sizes(len(documents), sum(len(d.text) for d in documents) + extra_chars, question_count)


def _check_run_sizes(doc_count: int, total_chars: int, question_count: int) -> None:
    """Limits for a whole run (POST /api/prepare): up to MAX_RUN_QUESTIONS questions."""
    if doc_count > MAX_DOCUMENTS:
        raise HTTPException(status_code=413, detail=f"Too many documents: at most {MAX_DOCUMENTS} per request.")
    if total_chars > MAX_TOTAL_CHARS:
        raise HTTPException(
            status_code=413,
            detail=f"Documents too large: at most {MAX_TOTAL_CHARS} characters total per request.",
        )
    if question_count > MAX_RUN_QUESTIONS:
        raise HTTPException(
            status_code=413,
            detail=f"Too many questions: at most {MAX_RUN_QUESTIONS} per run.",
        )


def _check_section_limits(sections: list[SectionIn], question_count: int) -> None:
    if len(sections) > MAX_SECTIONS:
        raise HTTPException(status_code=413, detail=f"Too many sections: at most {MAX_SECTIONS} per request.")
    if len({s.doc_id for s in sections}) > MAX_DOCUMENTS:
        raise HTTPException(status_code=413, detail=f"Too many documents: at most {MAX_DOCUMENTS} per request.")
    if sum(len(s.text) for s in sections) > MAX_TOTAL_CHARS:
        raise HTTPException(
            status_code=413,
            detail=f"Documents too large: at most {MAX_TOTAL_CHARS} characters total per request.",
        )
    if question_count > MAX_QUESTIONS:
        raise HTTPException(status_code=413, detail=f"Too many questions: at most {MAX_QUESTIONS} per request.")


def _sections(documents: list[Document]):
    sections = []
    seen: set[str] = set()
    for doc in documents:
        doc_sections = corpus.parse_document(doc.name, doc.text)
        if doc_sections:
            base = doc_sections[0].doc_id
            doc_id, n = base, 2
            while doc_id in seen:
                doc_id = f"{base}-{n}"
                n += 1
            seen.add(doc_id)
            if doc_id != base:
                doc_sections = [s.model_copy(update={"doc_id": doc_id}) for s in doc_sections]
        sections.extend(doc_sections)
    return sections


def _items(questions: list[str | QuestionIn]) -> list[Item]:
    items = []
    for n, q in enumerate(questions, 1):
        if isinstance(q, str):
            items.append(Item(id=f"Q{n:02d}", text=q, topic="general"))
        else:
            items.append(Item(id=q.id or f"Q{n:02d}", text=q.text, topic=q.topic or "general"))
    return items


def _usage_snapshot() -> dict:
    with llm._LOCK:
        return dict(llm.USAGE)


def _usage_delta(before: dict, after: dict) -> dict:
    delta = {k: after.get(k, 0) - before.get(k, 0) for k in ("calls", "cache_hits", "prompt_tokens", "completion_tokens", "cached_tokens")}
    model_calls = max(0, delta["calls"] - delta["cache_hits"])
    return {
        "calls": delta["calls"],
        "prompt_tokens": delta["prompt_tokens"],
        "completion_tokens": delta["completion_tokens"],
        "est_cost_usd": round(llm.estimate_cost(delta), 6),
        "_model_calls": model_calls,
    }


def _today(value: date | None) -> date:
    return value or datetime.now(timezone.utc).date()


def _origins() -> list[str]:
    raw = os.environ.get("ALLOWED_ORIGINS", "*")
    origins = [o.strip() for o in raw.split(",") if o.strip()]
    return origins or ["*"]


def _run_check(sections: list[Section], items: list[Item], today: date, customer_context: str | None,
               include_sections: bool = True) -> dict:
    _reserve_calls(len(items))
    before = _usage_snapshot()
    try:
        # disk_cache=False: customer documents and results must never be written to disk.
        verdicts = engine.run_all(items, sections, today=today, customer_context=customer_context,
                                  disk_cache=False)
    finally:
        delta = _usage_delta(before, _usage_snapshot())
        _settle_calls(len(items), delta["_model_calls"])
    delta.pop("_model_calls")
    out = {
        "items": [present_item(item, v.model_dump(mode="json")) for item, v in zip(items, verdicts)],
        "usage": delta,
    }
    if include_sections:
        out["sections"] = [present_section(s) for s in sections]
    return out


def _run_recheck(
    sections: list[Section], question: QuestionIn, attestation: Attestation,
    today: date, customer_context: str | None,
) -> dict:
    _reserve_calls(1)
    sections.append(
        corpus.make_attestation(attestation.text, attestation.attested_by, attestation.date, 1)
    )
    [item] = _items([question])
    before = _usage_snapshot()
    try:
        [verdict] = engine.run_all([item], sections, today=today, customer_context=customer_context,
                                   disk_cache=False)
    finally:
        delta = _usage_delta(before, _usage_snapshot())
        _settle_calls(1, delta["_model_calls"])
    return present_item(item, verdict.model_dump(mode="json"))


async def _read_upload(file: UploadFile, total: list[int]) -> tuple[str, bytes]:
    name = Path(file.filename or "").name.strip()
    if not name:
        raise HTTPException(status_code=422, detail="Every uploaded file needs a file name.")
    data = await file.read(extract.MAX_FILE_BYTES + 1)
    if len(data) > extract.MAX_FILE_BYTES:
        raise HTTPException(
            status_code=413,
            detail=f"{name}: file is larger than {extract.MAX_FILE_BYTES // (1024 * 1024)} MB.",
        )
    total[0] += len(data)
    if total[0] > MAX_UPLOAD_BYTES:
        raise HTTPException(
            status_code=413,
            detail=f"Upload too large: at most {MAX_UPLOAD_BYTES // (1024 * 1024)} MB per request.",
        )
    return name, data


async def _extract_documents(
    files: list[UploadFile], overrides: list[dict | None] | None = None
) -> list[Section]:
    if len(files) > MAX_DOCUMENTS:
        raise HTTPException(status_code=413, detail=f"Too many documents: at most {MAX_DOCUMENTS} per request.")
    total = [0]
    sections: list[Section] = []
    seen: set[str] = set()
    for index, file in enumerate(files):
        name, data = await _read_upload(file, total)
        try:
            doc_sections = extract.document_from_bytes(name, data)
        except extract.ExtractError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        override = overrides[index] if overrides else None
        if override:
            doc_sections = [s.model_copy(update=override) for s in doc_sections]
        base = doc_sections[0].doc_id
        doc_id, n = base, 2
        while doc_id in seen:
            doc_id = f"{base}-{n}"
            n += 1
        seen.add(doc_id)
        if doc_id != base:
            doc_sections = [s.model_copy(update={"doc_id": doc_id}) for s in doc_sections]
        sections.extend(doc_sections)
    return sections


def _parse_iso_date(value, field: str) -> date:
    if not isinstance(value, str) or not value.strip():
        raise HTTPException(status_code=422, detail=f"{field} must be a date like 2026-06-01.")
    try:
        return date.fromisoformat(value.strip())
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=f"{field} must be a date like 2026-06-01.") from exc


def _parse_document_dates(raw: str | None, names: list[str]) -> list[dict | None]:
    """Parse caller-supplied document dates that override file metadata.

    Accepts JSON `{"name.pdf": "2026-06-01"}` or `{"name.pdf": {"date": ..., "last_reviewed": ...}}`,
    a JSON array parallel to the uploaded files, or one plain `YYYY-MM-DD` for all documents.
    """
    count = len(names)
    if not raw or not raw.strip():
        return [None] * count
    text = raw.strip()
    try:
        if text.startswith("["):
            values = json.loads(text)
            if not isinstance(values, list) or len(values) != count:
                raise HTTPException(
                    status_code=422,
                    detail="document_dates JSON array must have one entry per uploaded document.",
                )
        elif text.startswith("{"):
            mapping = json.loads(text)
            if not isinstance(mapping, dict):
                raise HTTPException(status_code=422, detail="document_dates must be a JSON object or array.")
            by_name = {Path(str(k)).name.lower(): v for k, v in mapping.items()}
            values = [by_name.get(name.lower()) for name in names]
        else:
            values = [text] * count
    except json.JSONDecodeError as exc:
        raise HTTPException(status_code=422, detail="document_dates must be valid JSON.") from exc

    overrides: list[dict | None] = []
    for value in values:
        if value is None or value == "":
            overrides.append(None)
            continue
        if isinstance(value, str):
            value = {"date": value}
        if not isinstance(value, dict):
            raise HTTPException(status_code=422, detail="Each document date must be a date or an object.")
        doc_date = value.get("date", value.get("doc_date"))
        last_reviewed = value.get("last_reviewed")
        parsed_doc = _parse_iso_date(doc_date, "document date") if doc_date is not None else None
        parsed_reviewed = _parse_iso_date(last_reviewed, "last_reviewed") if last_reviewed is not None else None
        if parsed_doc is None and parsed_reviewed is None:
            raise HTTPException(status_code=422, detail="Each document date needs a date or last_reviewed.")
        parsed_doc = parsed_doc or parsed_reviewed
        overrides.append({"doc_date": parsed_doc, "last_reviewed": parsed_reviewed or parsed_doc})
    return overrides


def _parse_form_questions(raw: str | None) -> list[str | QuestionIn]:
    if not raw or not raw.strip():
        return []
    text = raw.strip()
    if text.startswith("["):
        try:
            values = json.loads(text)
        except json.JSONDecodeError as exc:
            raise HTTPException(status_code=422, detail="questions must be valid JSON or one question per line.") from exc
        if not isinstance(values, list):
            raise HTTPException(status_code=422, detail="questions must be a JSON array or one question per line.")
        parsed: list[str | QuestionIn] = []
        for value in values:
            try:
                parsed.append(value if isinstance(value, str) else QuestionIn.model_validate(value))
            except ValidationError as exc:
                raise HTTPException(status_code=422, detail="Each question needs non-empty text.") from exc
        return parsed
    return [line.strip() for line in text.splitlines() if line.strip()]


async def _extract_questions(questionnaire: UploadFile | None, raw_questions: str | None) -> list[Item]:
    inline = _parse_form_questions(raw_questions)
    items: list[Item] = []
    if questionnaire is not None and (questionnaire.filename or "").strip():
        name, data = await _read_upload(questionnaire, [0])
        try:
            items.extend(extract.questionnaire_from_bytes(name, data))
        except extract.ExtractError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
    if inline:
        offset = len(items)
        for n, question in enumerate(inline, offset + 1):
            if isinstance(question, str):
                items.append(Item(id=f"Q{n:02d}", text=question, topic="general"))
            else:
                items.append(Item(id=question.id or f"Q{n:02d}", text=question.text, topic=question.topic or "general"))
    if not items:
        raise HTTPException(status_code=422, detail="Provide a questionnaire file (XLSX/CSV) or questions.")
    return items


def create_app() -> FastAPI:
    app = FastAPI(title="Evidence Check API")
    app.add_middleware(
        CORSMiddleware,
        allow_origins=_origins(),
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.middleware("http")
    async def _limit_upload_size(request: Request, call_next):
        if request.url.path.endswith("/files") or request.url.path in ("/api/export/xlsx", "/api/prepare"):
            length = request.headers.get("content-length", "")
            if length.isdigit() and int(length) > MAX_UPLOAD_BYTES:
                return JSONResponse(
                    status_code=413,
                    content={"detail": f"Upload too large: at most {MAX_UPLOAD_BYTES // (1024 * 1024)} MB per request."},
                )
        return await call_next(request)

    @app.exception_handler(Exception)
    async def _unhandled(request: Request, exc: Exception) -> JSONResponse:
        # Never echo exception text: it could contain request or credential details.
        return JSONResponse(status_code=500, content={"detail": "Internal server error"})

    @app.get("/api/health")
    def health() -> dict:
        return {"ok": True, "model": llm._model(None)}

    @app.post("/api/check")
    def check(req: CheckRequest, request: Request) -> dict:
        _check_rate(request)
        _check_limits(req.documents, len(req.questions))
        sections = _sections(req.documents)
        items = _items(req.questions)
        return _run_check(sections, items, _today(req.today), req.customer_context)

    @app.post("/api/check/files")
    async def check_files(
        request: Request,
        documents: list[UploadFile] = File(...),
        questionnaire: UploadFile | None = File(None),
        questions: str | None = Form(None),
        document_dates: str | None = Form(None),
        customer_context: str | None = Form(None),
        today: date | None = Form(None),
    ) -> dict:
        _check_rate(request)
        overrides = _parse_document_dates(document_dates, [Path(f.filename or "").name for f in documents])
        sections = await _extract_documents(documents, overrides)
        items = await _extract_questions(questionnaire, questions)
        _check_sizes(len(documents), sum(len(s.text) for s in sections), len(items))
        return await run_in_threadpool(_run_check, sections, items, _today(today), customer_context)

    @app.post("/api/prepare")
    async def prepare(
        request: Request,
        documents: list[UploadFile] = File(...),
        questionnaire: UploadFile | None = File(None),
        questions: str | None = Form(None),
        document_dates: str | None = Form(None),
    ) -> dict:
        """Extract documents and questions once for a run of up to MAX_RUN_QUESTIONS questions.

        No model call, so it does not touch the daily call cap. The browser posts the returned
        sections back to /api/check/batch with MAX_QUESTIONS items at a time, keeping the
        questionnaire's own item ids and row positions.
        """
        _check_rate(request)
        overrides = _parse_document_dates(document_dates, [Path(f.filename or "").name for f in documents])
        sections = await _extract_documents(documents, overrides)
        items = await _extract_questions(questionnaire, questions)
        _check_run_sizes(len(documents), sum(len(s.text) for s in sections), len(items))
        return {
            "items": [item.model_dump() for item in items],
            "sections": [present_section_full(s) for s in sections],
            "max_batch": MAX_QUESTIONS,
        }

    @app.post("/api/check/batch")
    def check_batch(req: BatchCheckRequest, request: Request) -> dict:
        """Check one batch (at most MAX_QUESTIONS items) against sections from /api/prepare."""
        _check_rate(request)
        _check_section_limits(req.sections, len(req.items))
        sections = [Section(**s.model_dump()) for s in req.sections]
        items = _items(req.items)
        return _run_check(sections, items, _today(req.today), req.customer_context, include_sections=False)

    @app.post("/api/export/xlsx")
    async def export_xlsx(
        questionnaire: UploadFile = File(...),
        results: str = Form(...),
        mode: str = Form("all"),
    ) -> Response:
        """Fill the customer's uploaded XLSX/XLSM questionnaire with the posted results.

        Stateless and free: no upload is stored and no model is called. The browser posts the
        original file back together with the results it already holds.
        """
        name, data = await _read_upload(questionnaire, [0])
        try:
            parsed = json.loads(results)
        except json.JSONDecodeError as exc:
            raise HTTPException(status_code=422, detail="results must be valid JSON.") from exc
        if not isinstance(parsed, list) or len(parsed) > MAX_EXPORT_RESULTS:
            raise HTTPException(
                status_code=422,
                detail=f"results must be a JSON array of at most {MAX_EXPORT_RESULTS} items.",
            )
        try:
            rows = [ExportResultIn.model_validate(row).model_dump() for row in parsed]
        except ValidationError as exc:
            raise HTTPException(status_code=422, detail="Each result needs an id and valid fields.") from exc
        try:
            filled = await run_in_threadpool(xlsx_export.build_filled_workbook, name, data, rows, mode)
        except xlsx_export.ExportError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        ext = Path(name).suffix.lower()
        media = xlsx_export.XLSM_MEDIA if ext == ".xlsm" else xlsx_export.XLSX_MEDIA
        download = xlsx_export.filled_filename(name)
        headers = {
            "Content-Disposition": f"attachment; filename=\"filled-questionnaire{ext}\"; filename*=UTF-8''{quote(download)}"
        }
        return Response(content=filled, media_type=media, headers=headers)

    @app.post("/api/recheck")
    def recheck(req: RecheckRequest, request: Request) -> dict:
        _check_rate(request)
        _check_limits(req.documents, 1, extra_chars=len(req.attestation.text))
        sections = _sections(req.documents)
        return _run_recheck(sections, req.question, req.attestation, _today(req.today), req.customer_context)

    @app.post("/api/recheck/files")
    async def recheck_files(
        request: Request,
        documents: list[UploadFile] = File(...),
        question: str = Form(...),
        attestation_text: str = Form(..., min_length=1),
        attested_by: str = Form(..., min_length=1),
        attestation_date: date = Form(...),
        document_dates: str | None = Form(None),
        customer_context: str | None = Form(None),
        today: date | None = Form(None),
    ) -> dict:
        _check_rate(request)
        question_in = _parse_recheck_question(question)
        overrides = _parse_document_dates(document_dates, [Path(f.filename or "").name for f in documents])
        sections = await _extract_documents(documents, overrides)
        attestation = Attestation(text=attestation_text, attested_by=attested_by, date=attestation_date)
        _check_sizes(
            len(documents),
            sum(len(s.text) for s in sections) + len(attestation.text),
            1,
        )
        return await run_in_threadpool(
            _run_recheck, sections, question_in, attestation, _today(today), customer_context
        )

    return app


def _parse_recheck_question(raw: str) -> QuestionIn:
    text = raw.strip()
    if not text:
        raise HTTPException(status_code=422, detail="question must not be empty.")
    if text.startswith("{"):
        try:
            return QuestionIn.model_validate(json.loads(text))
        except (json.JSONDecodeError, ValidationError) as exc:
            raise HTTPException(status_code=422, detail="question JSON must contain non-empty text.") from exc
    return QuestionIn(text=text)


app = create_app()
