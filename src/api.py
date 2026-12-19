"""HTTP API: run the evidence-check harness on user-supplied documents and questions.

Run locally: .venv/bin/uvicorn src.api:app --reload
"""

import os
import threading
import time
from collections import deque
from datetime import date, datetime, timezone

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from src import corpus, engine, llm
from src.present import present_item, present_section
from src.schema import Item

MAX_DOCUMENTS = 12
MAX_TOTAL_CHARS = 60_000
MAX_QUESTIONS = 25
RATE_LIMIT = 10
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


def _check_limits(documents: list[Document], question_count: int, extra_chars: int = 0) -> None:
    if len(documents) > MAX_DOCUMENTS:
        raise HTTPException(status_code=413, detail=f"Too many documents: at most {MAX_DOCUMENTS} per request.")
    total_chars = sum(len(d.text) for d in documents) + extra_chars
    if total_chars > MAX_TOTAL_CHARS:
        raise HTTPException(
            status_code=413,
            detail=f"Documents too large: at most {MAX_TOTAL_CHARS} characters total per request.",
        )
    if question_count > MAX_QUESTIONS:
        raise HTTPException(status_code=413, detail=f"Too many questions: at most {MAX_QUESTIONS} per request.")


def _sections(documents: list[Document]):
    sections = []
    for doc in documents:
        sections.extend(corpus.parse_document(doc.name, doc.text))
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


def create_app() -> FastAPI:
    app = FastAPI(title="Evidence Check API")
    app.add_middleware(
        CORSMiddleware,
        allow_origins=_origins(),
        allow_methods=["*"],
        allow_headers=["*"],
    )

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
        _reserve_calls(len(req.questions))
        sections = _sections(req.documents)
        items = _items(req.questions)
        before = _usage_snapshot()
        try:
            verdicts = engine.run_all(
                items, sections, today=_today(req.today), customer_context=req.customer_context
            )
        finally:
            delta = _usage_delta(before, _usage_snapshot())
            _settle_calls(len(items), delta["_model_calls"])
        delta.pop("_model_calls")
        return {
            "items": [present_item(item, v.model_dump(mode="json")) for item, v in zip(items, verdicts)],
            "sections": [present_section(s) for s in sections],
            "usage": delta,
        }

    @app.post("/api/recheck")
    def recheck(req: RecheckRequest, request: Request) -> dict:
        _check_rate(request)
        _check_limits(req.documents, 1, extra_chars=len(req.attestation.text))
        _reserve_calls(1)
        sections = _sections(req.documents)
        sections.append(
            corpus.make_attestation(
                req.attestation.text, req.attestation.attested_by, req.attestation.date, 1
            )
        )
        [item] = _items([req.question])
        before = _usage_snapshot()
        try:
            [verdict] = engine.run_all(
                [item], sections, today=_today(req.today), customer_context=req.customer_context
            )
        finally:
            delta = _usage_delta(before, _usage_snapshot())
            _settle_calls(1, delta["_model_calls"])
        return present_item(item, verdict.model_dump(mode="json"))

    return app


app = create_app()
