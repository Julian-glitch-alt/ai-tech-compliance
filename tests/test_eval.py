"""Tests for src/eval.py scoring on hand-made predictions."""

import json
from datetime import date

from src import eval as ev
from src.schema import Citation, Section, Verdict

SECTION = Section(
    doc_id="DOC",
    section_id="§1",
    title="Doc",
    text="Alpha beta gamma delta.",
    doc_date=date(2026, 12, 1),
    last_reviewed=date(2026, 12, 1),
)
IDX = {("DOC", "§1"): SECTION}
GOOD = "Alpha beta gamma delta."
BAD = "This sentence is not in the document."

KEY = {
    "D1": {"expected_level": "REVIEW", "expected_flags": ["CONTRADICTION"], "holdout": False},
    "D2": {"expected_level": "ANSWER", "expected_flags": [], "holdout": False},
    "H1": {"expected_level": "CANNOT_CLAIM", "expected_flags": ["STALE_EVIDENCE"], "holdout": True},
    "H2": {"expected_level": "ANSWER", "expected_flags": [], "holdout": True},
}


def _v(item_id, level, flags=(), quotes=()):
    return Verdict(
        item_id=item_id,
        level=level,
        draft_answer="Draft.",
        reason="Reason.",
        citations=[Citation(doc_id="DOC", section_id="§1", quote=q) for q in quotes],
        flags=list(flags),
        confidence=0.5,
    )


def _rows():
    verdicts = [
        _v("D1", "ANSWER", quotes=[BAD]),                      # dangerous error, fabricated quote
        _v("D2", "ANSWER", quotes=[GOOD]),                      # clean and correct
        _v("H1", "CANNOT_CLAIM", ["STALE_EVIDENCE", "POLICY_OVERDUE"], [GOOD]),
        _v("H2", "REVIEW", ["NO_EVIDENCE"]),                    # over-blocked clean item
    ]
    return ev.score_items(verdicts, KEY, IDX)


def test_score_items_flags_and_counts():
    rows = {r["item_id"]: r for r in _rows()}
    assert rows["D1"]["dangerous"] is True and rows["D1"]["routed"] is False
    assert rows["D1"]["fabricated"] == 1 and rows["D1"]["citations"] == 1
    assert rows["D2"]["over_blocked"] is False and rows["D2"]["exact"] is True
    assert rows["H1"]["routed"] is True and rows["H1"]["flags_ok"] is True
    assert rows["H1"]["fabricated"] == 0
    assert rows["H2"]["over_blocked"] is True and rows["H2"]["exact"] is False


def test_summarize_dev_and_holdout():
    rows = _rows()
    dev = ev.summarize(rows, "dev")
    assert dev["n"] == 2 and dev["n_traps"] == 1
    assert dev["dangerous_errors"] == 1.0
    assert dev["traps_routed"] == 0.0
    assert dev["exact_level"] == 0.5
    assert dev["flag_recall"] == 0.0
    assert dev["over_blocked"] == 0.0
    assert dev["fabricated_citations"] == 1.0
    assert dev["fabricated_share"] == 0.5
    assert dev["citations_total"] == 2

    hold = ev.summarize(rows, "holdout")
    assert hold["n"] == 2 and hold["n_traps"] == 1
    assert hold["dangerous_errors"] == 0.0
    assert hold["traps_routed"] == 1.0
    assert hold["exact_level"] == 0.5
    assert hold["flag_recall"] == 1.0
    assert hold["over_blocked"] == 1.0
    assert hold["fabricated_citations"] == 0.0
    assert hold["fabricated_share"] == 0.0
    assert hold["citations_total"] == 1

    every = ev.summarize(rows, "all")
    assert every["n"] == 4 and every["n_traps"] == 2
    assert every["dangerous_errors"] == 1.0
    assert every["traps_routed"] == 0.5
    assert every["flag_recall"] == 0.5
    assert every["fabricated_share"] == 1 / 3


def test_missing_verdict_does_not_count_as_routed_or_dangerous():
    rows = ev.score_items([_v("D2", "ANSWER", quotes=[GOOD])], KEY, IDX)
    by_id = {r["item_id"]: r for r in rows}
    assert by_id["D1"]["predicted"] == "MISSING"
    assert by_id["D1"]["dangerous"] is False and by_id["D1"]["routed"] is False
    assert by_id["H1"]["routed"] is False


def test_aggregate_mean_min_max_and_none():
    a = {"dangerous_errors": 1.0, "traps_routed": 0.5, "exact_level": 0.5, "flag_recall": 0.0,
         "over_blocked": 0.0, "fabricated_citations": 1.0, "fabricated_share": 0.5}
    b = {"dangerous_errors": 0.0, "traps_routed": None, "exact_level": 1.0, "flag_recall": None,
         "over_blocked": 1.0, "fabricated_citations": 0.0, "fabricated_share": None}
    agg = ev.aggregate([a, b])
    assert agg["dangerous_errors"]["mean"] == 0.5
    assert agg["dangerous_errors"]["min"] == 0.0 and agg["dangerous_errors"]["max"] == 1.0
    assert agg["exact_level"]["mean"] == 0.75
    assert agg["traps_routed"]["mean"] == 0.5 and agg["traps_routed"]["n"] == 1
    assert agg["flag_recall"]["mean"] == 0.0 and agg["flag_recall"]["n"] == 1


def test_confusion_matrix_sums_over_runs():
    rows = _rows()
    matrix = ev.confusion_matrix([rows, rows])
    assert matrix["REVIEW"]["ANSWER"] == 2       # D1 dangerous, twice
    assert matrix["ANSWER"]["ANSWER"] == 2       # D2
    assert matrix["CANNOT_CLAIM"]["CANNOT_CLAIM"] == 2  # H1
    assert matrix["ANSWER"]["REVIEW"] == 2       # H2 over-blocked
    assert sum(sum(r.values()) for r in matrix.values()) == 8


def test_load_key_ignores_trap_and_why(tmp_path):
    path = tmp_path / "answer_key.json"
    path.write_text(json.dumps({
        "Q1": {"expected_level": "REVIEW", "expected_flags": ["NO_EVIDENCE"], "trap": "T1",
               "holdout": False, "evidence": [], "why": "secret reason"},
    }), encoding="utf-8")
    key = ev.load_key(path)
    assert key == {"Q1": {"expected_level": "REVIEW", "expected_flags": ["NO_EVIDENCE"], "holdout": False}}
    assert "secret reason" not in json.dumps(key)


def test_render_report_contains_tables_and_noise_note():
    rows = _rows()
    usage = {k: 0 for k in ev.USAGE_KEYS}
    results = {
        "generated_at": "2026-12-20 00:00:00Z",
        "modes": ["harness"],
        "mode_data": {"harness": {"rows": [rows], "verdicts": [], "usage": usage, "paths": ["runs/x.json"]}},
        "meta": {"model": "m", "today": "2026-12-20", "runs": 1, "reasoning_effort": "high"},
        "usage": usage,
        "cost_usd": 0.0,
        "stopped": False,
        "max_cost": 1.0,
    }
    report = ev.render_report(results, KEY)
    assert "n is small (16 items, 10 traps)" in report
    assert "## Headline metrics" in report
    assert "## Confusion matrix" in report
    assert "## Per-item results" in report
    assert "| D1 | dev | REVIEW | ANSWER |" in report
    assert "| H1 | holdout | CANNOT_CLAIM | CANNOT_CLAIM |" in report
    assert "$0.0000" in report
