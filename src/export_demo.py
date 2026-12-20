"""Build web/data/demo.json from recorded runs, the corpus and the eval report.

Usage: .venv/bin/python -m src.export_demo
"""

import argparse
import json
import re
from pathlib import Path

from src.corpus import load_corpus, load_questionnaire
from src.present import present_item, present_section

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


def _newest(pattern: str, runs_dir: str | Path = RUNS) -> Path:
    matches = sorted(Path(runs_dir).glob(pattern))
    if not matches:
        raise FileNotFoundError(f"no {Path(runs_dir) / pattern}")
    return matches[-1]


def _repo_path(path: Path) -> str:
    try:
        return path.resolve().relative_to(ROOT).as_posix()
    except ValueError:
        return str(path)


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
        "report": _repo_path(path),
        "title": title,
        "note": note,
        "model": model,
        "runs_per_mode": int(runs_per_mode.group(1)) if runs_per_mode else None,
        "dataset_line": dataset_line[len("Dataset:") :].strip(),
        "metrics": metrics,
        "usage": usage,
    }


def build(data_dir: str | Path = DATA, runs_dir: str | Path = RUNS,
          eval_path: str | Path | None = None) -> dict:
    data_dir = Path(data_dir)
    harness_path = _newest("*-harness.json", runs_dir)
    baseline_path = _newest("*-baseline.json", runs_dir)
    eval_path = Path(eval_path) if eval_path else _newest("eval-*.md", runs_dir)
    harness = _load_run(harness_path)
    baseline = _load_run(baseline_path)

    sections = load_corpus(data_dir)
    items = load_questionnaire(data_dir / "questionnaire.json")
    answer_key = json.loads((data_dir / "answer_key.json").read_text(encoding="utf-8"))

    h_by_id = {v["item_id"]: v for v in harness["verdicts"]}
    b_by_id = {v["item_id"]: v for v in baseline["verdicts"]}

    merged = []
    for item in items:
        h = h_by_id[item.id]
        b = b_by_id.get(item.id, {})
        key = answer_key.get(item.id, {})
        merged.append(
            {
                **present_item(item, h),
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
    if data_dir.name == "vendor":
        dataset_id = "vendor"
        dataset_name = "Aster Scribe vendor review"
        description = "Buyer-side review of an AI meeting-notes vendor: 16 self-filled claims, 10 of them traps."
        customer_context = "Kestrel Cloud security review before staff use"
    else:
        dataset_id = "kestrel"
        dataset_name = "Kestrel Cloud demo"
        description = "40-person EU analytics SaaS with an AI summarizer. 16 customer security and AI questions, 10 of them traps."
        customer_context = "EU bank, procurement review"
    return {
        "product": {
            "name": "Evidence Check",
            "tagline": "Other tools help you answer faster. This one stops the answers you can't prove.",
        },
        "sources": {
            "harness_run": _repo_path(harness_path),
            "baseline_run": _repo_path(baseline_path),
            "eval_report": _repo_path(eval_path),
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
                "id": dataset_id,
                "name": dataset_name,
                "description": description,
                "customer_context_default": customer_context,
            }
        ],
        "dataset": {
            "id": dataset_id,
            "name": dataset_name,
            "item_count": len(merged),
            "doc_count": len({s.doc_id for s in sections}),
            "section_count": len(sections),
            "trap_count": sum(1 for m in merged if m["trap"]),
        },
        "summary": {"harness": counts, "baseline": b_counts},
        "items": merged,
        "sections": [present_section(s) for s in sections],
        "benchmark": parse_eval_report(eval_path),
    }


def main(argv=None) -> None:
    parser = argparse.ArgumentParser(description="Build a web demo JSON from recorded runs.")
    parser.add_argument("--data", default=str(DATA))
    parser.add_argument("--runs-dir", default=str(RUNS))
    parser.add_argument("--out", default=str(OUT))
    parser.add_argument("--eval-report", default=None)
    args = parser.parse_args(argv)
    payload = build(args.data, args.runs_dir, args.eval_report)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"wrote {_repo_path(out)}: {len(payload['items'])} items, {len(payload['sections'])} sections, "
          f"{len(payload['benchmark']['metrics'])} metrics")


if __name__ == "__main__":
    main()
