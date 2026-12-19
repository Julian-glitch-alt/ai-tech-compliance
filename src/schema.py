"""Pydantic models shared across the project."""

from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel


class Section(BaseModel):
    """One chunk of a source document."""

    doc_id: str
    section_id: str
    title: str
    text: str
    doc_date: date | None = None
    last_reviewed: date | None = None
    source_type: Literal["DOC", "CONFIG", "HUMAN_ATTESTATION"] = "DOC"
    attested_by: str | None = None


class Citation(BaseModel):
    """A verbatim quote from a section, verified by code."""

    doc_id: str
    section_id: str
    quote: str
    verified: bool = False


class Item(BaseModel):
    """One questionnaire question."""

    id: str
    text: str
    topic: str


class Verdict(BaseModel):
    """The engine's decision for one item."""

    item_id: str
    level: Literal["ANSWER", "REVIEW", "CANNOT_CLAIM"]
    draft_answer: str | None = None
    reason: str
    citations: list[Citation]
    flags: list[
        Literal[
            "NO_EVIDENCE",
            "CONTRADICTION",
            "SCOPE_MISMATCH",
            "STALE_EVIDENCE",
            "POLICY_OVERDUE",
            "PRIOR_ANSWER_CONFLICT",
            "NUMBER_MISMATCH",
            "WEAK_LANGUAGE",
            "FUTURE_PLAN",
            "LEGAL_COMMITMENT",
            "CITATION_NOT_FOUND",
            "CERT_NOT_FOUND",
        ]
    ]
    gap_type: Literal["NONE", "MISSING_DOC", "MISSING_CONTROL"] = "NONE"
    ask_whom: str | None = None
    ask_what: str | None = None
    confidence: float


class ReviewEvent(BaseModel):
    """A human review action on an item."""

    item_id: str
    agent_level: str
    human_action: Literal["ACCEPT", "EDIT", "REJECT"]
    final_answer: str | None
    reviewer: str
    timestamp: datetime
