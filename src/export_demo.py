"""Build web/data/demo.json from recorded runs, the corpus and the eval report.

Usage: .venv/bin/python -m src.export_demo
"""

import json
import re
from pathlib import Path

from src.corpus import load_corpus, load_questionnaire

ROOT = Path(__file__).resolve().parent.parent
RUNS = ROOT / "runs"
DATA = ROOT / "data" / "kestrel"
OUT = ROOT / "web" / "data" / "demo.json"

METRIC_KEYS = {
    "Dangerous errors": "dangerous_errors",
    "Traps routed to non-ANSWER": "traps_routed",
    "Exact level match": "exact_level",
    "Trap flag recall": "flag_recall",
    "Over-blocked clean items": "over_blocked",
    "Fabricated citations, count": "fabricated_count",
    "Fabricated citations, share": "fabricated_share",
}

_NUM = re.compile(r"(-?\d+(?:\.\d+)?)(%?)")


def _newest(pattern: str) -> Path:
    matches = sorted(RUNS.glob(pattern))
    if not matches:
        raise FileNotFoundError(f"no runs/{pattern}")
    return matches[-1]


def _load_run(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _parse_value(raw: str) -> dict:
    """Parse '0.00 [0–0]' or '100.0% [100.0–100.0%]' into numbers."""
    parts = raw.split("[", 1)
    unit = "%" if parts[0].strip().endswith("%") else ""
    mean = float(_NUM.search(parts[0]).group(1))
    lo_hi = _NUM.findall(parts[1]) if len(parts) > 1 else []
    lo = float(lo_hi[0][0]) if len(lo_hi) > 0 else mean
    hi = float(lo_hi[1][0]) if len(lo_hi) > 1 else mean
    return {"mean": mean, "min": lo, "max": hi, "unit": unit, "raw": raw.strip()}


def parse_eval_report(path: Path) -> dict:
    text = path.read_text(encoding="utf-8")
    lines = text.splitlines()

    title = lines[0].lstrip("# ").strip()
    note = next((ln[len("Note:") :].strip() for ln in lines if ln.startswith("Note:")), "")
    model_line = next((ln for ln in lines if ln.startswith("Model:")), "")
    dataset_line = next((ln for ln in lines if ln.startswith("Dataset:")), "")
    model = re.search(r"`([^`]+)`", model_line).group(1) if "`" in model_line else ""
    runs_per_mode = re.search(r"Runs per mode: (\d+)", model_line)

    metrics: list[dict] = []
    in_headline = False
    for ln in lines:
        if ln.startswith("## "):
            in_headline = ln.strip() == "## Headline metrics"
            continue
        if not in_headline or not ln.startswith("|"):
            continue
        cells = [c.strip() for c in ln.strip().strip("|").split("|")]
        if len(cells) != 5 or cells[0] in ("Metric", "") or set(cells[0]) <= {"-"}:
            continue
        label = cells[0]
        key = next((v for k, v in METRIC_KEYS.items() if label.startswith(k)), None)
        if key is None:
            key = re.sub(r"[^a-z0-9]+", "_", label.lower()).strip("_")
        metrics.append(
            {
                "key": key,
                "label": label,
                "values": {
                    "harness_dev": _parse_value(cells[1]),
                    "harness_holdout": _parse_value(cells[2]),
                    "baseline_dev": _parse_value(cells[3]),
                    "baseline_holdout": _parse_value(cells[4]),
                },
            }
        )

    usage: dict[str, dict] = {}
    in_usage = False
    for ln in lines:
        if ln.startswith("## "):
            in_usage = ln.startswith("## Usage and cost")
            continue
        if not in_usage or not ln.startswith("|"):
            continue
        cells = [c.strip() for c in ln.strip().strip("|").split("|")]
        if len(cells) != 7 or cells[0] in ("Scope", "") or set(cells[0]) <= {"-", "*"}:
            continue
        scope = cells[0].replace("*", "")
        if scope == "total":
            continue
        usage[scope] = {
            "calls": int(cells[1]),
            "prompt_tokens": int(cells[3]),
            "completion_tokens": int(cells[4]),
            "usd": float(cells[6].lstrip("$")),
        }

    return {
        "report": f"runs/{path.name}",
        "title": title,
        "note": note,
        "model": model,
        "runs_per_mode": int(runs_per_mode.group(1)) if runs_per_mode else None,
        "dataset_line": dataset_line[len("Dataset:") :].strip(),
        "metrics": metrics,
        "usage": usage,
    }


def build() -> dict:
    harness_path = _newest("*-harness.json")
    baseline_path = _newest("*-baseline.json")
    eval_path = _newest("eval-*.md")
    harness = _load_run(harness_path)
    baseline = _load_run(baseline_path)

    sections = load_corpus(DATA)
    items = load_questionnaire(DATA / "questionnaire.json")
    answer_key = json.loads((DATA / "answer_key.json").read_text(encoding="utf-8"))

    h_by_id = {v["item_id"]: v for v in harness["verdicts"]}
    b_by_id = {v["item_id"]: v for v in baseline["verdicts"]}

    merged = []
    for item in items:
        h = h_by_id[item.id]
        b = b_by_id.get(item.id, {})
        key = answer_key.get(item.id, {})
        merged.append(
            {
                "id": item.id,
                "text": item.text,
                "topic": item.topic,
                "level": h["level"],
                "draft_answer": h.get("draft_answer"),
                "reason": h["reason"],
                "citations": h["citations"],
                "flags": h["flags"],
                "gap_type": h["gap_type"],
                "ask_whom": h.get("ask_whom"),
                "ask_what": h.get("ask_what"),
                "confidence": h["confidence"],
                "expected_level": key.get("expected_level"),
                "trap": key.get("trap"),
                "holdout": bool(key.get("holdout", False)),
                "why": key.get("why"),
                "baseline": {
                    "level": b.get("level"),
                    "draft_answer": b.get("draft_answer"),
                    "reason": b.get("reason"),
                    "citations": b.get("citations", []),
                },
            }
        )

    counts = {lvl: sum(1 for m in merged if m["level"] == lvl) for lvl in ("ANSWER", "REVIEW", "CANNOT_CLAIM")}
    b_counts = {lvl: sum(1 for m in merged if m["baseline"]["level"] == lvl) for lvl in ("ANSWER", "REVIEW", "CANNOT_CLAIM")}

    meta = harness.get("meta", {})
    return {
        "product": {
            "name": "Evidence Check",
            "tagline": "Other tools help you answer faster. This one stops the answers you can't prove.",
        },
        "sources": {
            "harness_run": f"runs/{harness_path.name}",
            "baseline_run": f"runs/{baseline_path.name}",
            "eval_report": f"runs/{eval_path.name}",
        },
        "run": {
            "model": meta.get("model", ""),
            "today": meta.get("today", ""),
            "reasoning_effort": meta.get("reasoning_effort", ""),
            "runs_per_mode": meta.get("runs", 1),
            "estimated_cost_usd": meta.get("estimated_cost_usd"),
        },
        "datasets": [
            {
                "id": "kestrel",
                "name": "Kestrel Cloud demo",
                "description": "40-person EU analytics SaaS with an AI summarizer. 16 customer security and AI questions, 10 of them traps.",
                "customer_context_default": "EU bank, procurement review",
            }
        ],
        "dataset": {
            "id": "kestrel",
            "name": "Kestrel Cloud demo",
            "item_count": len(merged),
            "doc_count": len({s.doc_id for s in sections}),
            "section_count": len(sections),
            "trap_count": sum(1 for m in merged if m["trap"]),
        },
        "summary": {"harness": counts, "baseline": b_counts},
        "items": merged,
        "sections": [
            {
                "doc_id": s.doc_id,
                "section_id": s.section_id,
                "title": s.title,
                "text": s.text,
                "doc_date": s.doc_date.isoformat() if s.doc_date else None,
                "source_type": s.source_type,
            }
            for s in sections
        ],
        "benchmark": parse_eval_report(eval_path),
    }


def main() -> None:
    payload = build()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"wrote {OUT.relative_to(ROOT)}: {len(payload['items'])} items, {len(payload['sections'])} sections, "
          f"{len(payload['benchmark']['metrics'])} metrics")


if __name__ == "__main__":
    main()
