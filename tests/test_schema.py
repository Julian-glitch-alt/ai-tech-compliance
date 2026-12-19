from datetime import datetime

import pytest
from pydantic import ValidationError

from src.schema import Citation, ReviewEvent, Verdict


def test_verdict_round_trip():
    v = Verdict(
        item_id="q1",
        level="ANSWER",
        draft_answer="Yes.",
        reason="Quote verified.",
        citations=[Citation(doc_id="d1", section_id="s1", quote="Yes.", verified=True)],
        flags=[],
        confidence=0.9,
    )
    again = Verdict.model_validate_json(v.model_dump_json())
    assert again == v


def test_invalid_level_rejected():
    with pytest.raises(ValidationError):
        Verdict(
            item_id="q1",
            level="MAYBE",
            reason="x",
            citations=[],
            flags=[],
            confidence=0.5,
        )
