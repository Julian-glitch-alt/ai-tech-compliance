"""Shared JSON shapes for the demo export and the HTTP API."""

from src.schema import Item, Section


def present_item(item: Item, verdict: dict) -> dict:
    """Shape one harness verdict the way the web app consumes it."""
    return {
        "id": item.id,
        "text": item.text,
        "topic": item.topic,
        "level": verdict["level"],
        "draft_answer": verdict.get("draft_answer"),
        "reason": verdict["reason"],
        "citations": verdict.get("citations", []),
        "flags": verdict.get("flags", []),
        "gap_type": verdict.get("gap_type", "NONE"),
        "ask_whom": verdict.get("ask_whom"),
        "ask_what": verdict.get("ask_what"),
        "confidence": verdict.get("confidence", 0.0),
    }


def present_section(section: Section) -> dict:
    """Shape one corpus section for the web app."""
    return {
        "doc_id": section.doc_id,
        "section_id": section.section_id,
        "title": section.title,
        "text": section.text,
        "doc_date": section.doc_date.isoformat() if section.doc_date else None,
        "source_type": section.source_type,
    }
