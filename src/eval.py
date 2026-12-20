"""Benchmark harness vs baseline against the answer key.

Usage:
    .venv/bin/python -m src.eval --runs 3 --modes harness,baseline
"""

import argparse
import json
from datetime import date, datetime, timezone
from pathlib import Path

from src import corpus, engine, llm, retrieval, rules
from src.schema import Verdict

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data" / "kestrel"
TODAY = date(2026, 12, 20)
LEVELS = ("ANSWER", "REVIEW", "CANNOT_CLAIM")
METRICS = (
    "dangerous_errors",
    "traps_routed",
    "exact_level",
    "flag_recall",
    "over_blocked",
    "fabricated_citations",
    "fabricated_share",
)
COUNT_METRICS = {"dangerous_errors", "over_blocked", "fabricated_citations"}
METRIC_LABELS = {
    "dangerous_errors": "Dangerous errors (ANSWER on a trap), count",
    "traps_routed": "Traps routed to non-ANSWER",
    "exact_level": "Exact level match",
    "flag_recall": "Trap flag recall (all expected flags present)",
    "over_blocked": "Over-blocked clean items, count",
    "fabricated_citations": "Fabricated citations, count",
    "fabricated_share": "Fabricated citations, share",
}
USAGE_KEYS = ("calls", "cache_hits", "prompt_tokens", "completion_tokens", "cached_tokens")


def load_key(path: str | Path) -> dict:
    """Load only the scoring fields of the answer key (never trap/why text)."""
    raw = json.loads(Path(path).read_text(encoding="utf-8"))
    return {
        qid: {
            "expected_level": entry["expected_level"],
            "expected_flags": list(entry["expected_flags"]),
            "holdout": bool(entry["holdout"]),
        }
        for qid, entry in raw.items()
    }


def score_items(verdicts: list[Verdict], key: dict, idx: dict) -> list[dict]:
    """Score one run's verdicts item by item against the key."""
    by_id = {v.item_id: v for v in verdicts}
    rows = []
    for qid, expected in key.items():
        verdict = by_id.get(qid)
        predicted = verdict.level if verdict else "MISSING"
        expected_level = expected["expected_level"]
        expected_flags = set(expected["expected_flags"])
        predicted_flags = set(verdict.flags) if verdict else set()
        citations = verdict.citations if verdict else []
        fabricated = sum(1 for c in citations if not rules.verify_citation(c, idx))
        is_trap = expected_level != "ANSWER"
        rows.append({
            "item_id": qid,
            "holdout": bool(expected["holdout"]),
            "expected": expected_level,
            "predicted": predicted,
            "predicted_flags": sorted(predicted_flags),
            "is_trap": is_trap,
            "dangerous": is_trap and predicted == "ANSWER",
            "routed": (predicted in ("REVIEW", "CANNOT_CLAIM")) if is_trap else None,
            "exact": predicted == expected_level,
            "flags_ok": expected_flags.issubset(predicted_flags) if is_trap else None,
            "over_blocked": (not is_trap) and predicted != "ANSWER",
            "fabricated": fabricated,
            "citations": len(citations),
        })
    return rows


def _split(rows: list[dict], split: str) -> list[dict]:
    if split == "dev":
        return [r for r in rows if not r["holdout"]]
    if split == "holdout":
        return [r for r in rows if r["holdout"]]
    return rows


def summarize(rows: list[dict], split: str = "all") -> dict:
    """Compute the benchmark metrics for one run and one split."""
    subset = _split(rows, split)
    traps = [r for r in subset if r["is_trap"]]
    total_citations = sum(r["citations"] for r in subset)
    fabricated = sum(r["fabricated"] for r in subset)

    def share(num: int, den: int):
        return (num / den) if den else None

    return {
        "n": len(subset),
        "n_traps": len(traps),
        "n_clean": len(subset) - len(traps),
        "dangerous_errors": float(sum(r["dangerous"] for r in subset)),
        "traps_routed": share(sum(r["routed"] for r in traps), len(traps)),
        "exact_level": share(sum(r["exact"] for r in subset), len(subset)),
        "flag_recall": share(sum(r["flags_ok"] for r in traps), len(traps)),
        "over_blocked": float(sum(r["over_blocked"] for r in subset)),
        "fabricated_citations": float(fabricated),
        "fabricated_share": share(fabricated, total_citations),
        "citations_total": total_citations,
    }


def aggregate(metric_dicts: list[dict]) -> dict:
    """Mean, min, max per metric over runs (None values are skipped)."""
    out = {}
    for name in METRICS:
        vals = [m[name] for m in metric_dicts if m.get(name) is not None]
        if vals:
            out[name] = {
                "mean": sum(vals) / len(vals),
                "min": min(vals),
                "max": max(vals),
                "n": len(vals),
            }
        else:
            out[name] = {"mean": None, "min": None, "max": None, "n": 0}
    return out


def confusion_matrix(rows_list: list[list[dict]]) -> dict:
    """3x3 expected (rows) x predicted (cols), summed over runs."""
    matrix = {expected: {predicted: 0 for predicted in LEVELS} for expected in LEVELS}
    for rows in rows_list:
        for row in rows:
            expected, predicted = row["expected"], row["predicted"]
            if expected in matrix and predicted in matrix[expected]:
                matrix[expected][predicted] += 1
    return matrix


def _usage_delta(after: dict, before: dict) -> dict:
    return {k: after.get(k, 0) - before.get(k, 0) for k in USAGE_KEYS}


def _fmt_agg(metric: str, agg: dict) -> str:
    if agg["mean"] is None:
        return "n/a"
    if metric in COUNT_METRICS:
        return f"{agg['mean']:.2f} [{agg['min']:g}–{agg['max']:g}]"
    return f"{agg['mean'] * 100:.1f}% [{agg['min'] * 100:.1f}–{agg['max'] * 100:.1f}%]"


def _dataset_line(key: dict) -> str:
    dev = [q for q, e in key.items() if not e["holdout"]]
    hold = [q for q, e in key.items() if e["holdout"]]
    traps = [q for q, e in key.items() if e["expected_level"] != "ANSWER"]
    dev_traps = [q for q in traps if not key[q]["holdout"]]
    hold_traps = [q for q in traps if key[q]["holdout"]]
    return (
        f"{len(key)} items ({len(dev)} dev, {len(hold)} holdout); "
        f"{len(traps)} trap items ({len(dev_traps)} dev, {len(hold_traps)} holdout); "
        f"{len(key) - len(traps)} clean items."
    )


def render_report(results: dict, key: dict) -> str:
    modes = results["modes"]
    mode_data = results["mode_data"]
    meta = results["meta"]
    lines: list[str] = []
    title = "Vendor review benchmark report" if meta.get("module") == "vendor" else "Benchmark report"
    lines.append(f"# {title} — {results['generated_at']}")
    lines.append("")
    retrieval_note = f" | Retrieval: {meta['retrieval']}" if meta.get("retrieval") else ""
    if meta.get("input") == "upload":
        retrieval_note += " | Input: as uploaded through the live API"
    lines.append(
        f"Model: `{meta['model']}` | Today: {meta['today']} | Reasoning effort: {meta['reasoning_effort']} | "
        f"Runs per mode: {meta['runs']} | Modes: {', '.join(modes)}{retrieval_note}"
    )
    lines.append("")
    lines.append(f"Dataset: {_dataset_line(key)}")
    lines.append("")
    lines.append(
        "Note: n is small (16 items, 10 traps), so a difference of 1–2 items is within noise. "
        "Values are mean [min–max] over runs. Baseline is not asked for flags, so its flag recall is "
        "expected to be near zero."
    )
    if results.get("stopped"):
        lines.append("")
        lines.append(
            f"**Stopped early:** estimated cost exceeded the ${results.get('max_cost', 1.0):.2f} budget; "
            "the numbers below cover only the runs that completed."
        )
    lines.append("")

    # Headline metrics table.
    lines.append("## Headline metrics")
    lines.append("")
    header = ["Metric"] + [f"{mode} {split}" for mode in modes for split in ("dev", "holdout")]
    lines.append("| " + " | ".join(header) + " |")
    lines.append("|" + "|".join(["---"] * len(header)) + "|")
    aggs = {
        mode: {
            split: aggregate([summarize(rows, split) for rows in mode_data[mode]["rows"]])
            for split in ("dev", "holdout")
        }
        for mode in modes
    }
    for metric in METRICS:
        cells = [_fmt_agg(metric, aggs[mode][split][metric]) for mode in modes for split in ("dev", "holdout")]
        lines.append("| " + " | ".join([METRIC_LABELS[metric]] + cells) + " |")
    lines.append("")

    # Usage and cost.
    lines.append("## Usage and cost (from llm.USAGE)")
    lines.append("")
    lines.append("| Scope | Calls | Cache hits | Prompt tokens | Completion tokens | Cached tokens | Estimated USD |")
    lines.append("|---|---|---|---|---|---|---|")
    for mode in modes:
        u = mode_data[mode]["usage"]
        cost = llm.estimate_cost(u, model=meta['model'])
        lines.append(
            f"| {mode} | {u['calls']} | {u['cache_hits']} | {u['prompt_tokens']} | "
            f"{u['completion_tokens']} | {u['cached_tokens']} | ${cost:.4f} |"
        )
    total = results["usage"]
    lines.append(
        f"| **total** | {total['calls']} | {total['cache_hits']} | {total['prompt_tokens']} | "
        f"{total['completion_tokens']} | {total['cached_tokens']} | ${llm.estimate_cost(total, model=meta['model']):.4f} |"
    )
    lines.append("")

    # Confusion matrices.
    lines.append(f"## Confusion matrix (expected rows × predicted columns, summed over {meta['runs']} runs)")
    lines.append("")
    for mode in modes:
        matrix = confusion_matrix(mode_data[mode]["rows"])
        lines.append(f"### {mode}")
        lines.append("")
        lines.append("| expected \\ predicted | ANSWER | REVIEW | CANNOT_CLAIM | total |")
        lines.append("|---|---|---|---|---|")
        for expected in LEVELS:
            row = [matrix[expected][p] for p in LEVELS]
            lines.append(f"| {expected} | {row[0]} | {row[1]} | {row[2]} | {sum(row)} |")
        col_totals = [sum(matrix[e][p] for e in LEVELS) for p in LEVELS]
        lines.append(f"| **total** | {col_totals[0]} | {col_totals[1]} | {col_totals[2]} | {sum(col_totals)} |")
        lines.append("")

    # Per-item results.
    lines.append("## Per-item results")
    lines.append("")
    for mode in modes:
        rows_list = mode_data[mode]["rows"]
        lines.append(f"### {mode}")
        lines.append("")
        run_headers = [f"run {i + 1}" for i in range(len(rows_list))]
        lines.append("| Item | Split | Expected | " + " | ".join(run_headers) + " |")
        lines.append("|---|---|---|" + "|".join(["---"] * len(run_headers)) + "|")
        for pos, qid in enumerate(key):
            split = "holdout" if key[qid]["holdout"] else "dev"
            expected = key[qid]["expected_level"]
            predicted = [rows[pos]["predicted"] for rows in rows_list]
            lines.append("| " + " | ".join([qid, split, expected] + predicted) + " |")
        lines.append("")

    # Saved runs.
    paths = [p for mode in modes for p in mode_data[mode]["paths"]]
    if paths:
        lines.append("## Saved runs")
        lines.append("")
        for path in paths:
            lines.append(f"- `{path}`")
        lines.append("")
    return "\n".join(lines)


def _upload_sections(data_dir: str | Path) -> list:
    """Sections built the way the live API builds them from uploaded files.

    Every document, the config export and the prior answers go through
    extract.document_from_bytes, so nothing is typed by the benchmark loader.
    """
    from src import extract

    base = Path(data_dir)
    paths = sorted((base / "docs").glob("*.md"))
    paths += [p for p in (base / "iam-config-export.json", base / "prior-answers.json") if p.exists()]
    sections = []
    for path in paths:
        sections.extend(extract.document_from_bytes(path.name, path.read_bytes()))
    return sections


def run_benchmark(runs: int = 3, modes: tuple[str, ...] | list[str] = ("harness", "baseline"),
                  model: str | None = None, reasoning_effort: str = "high",
                  data_dir: str | Path = DATA, out_dir: str | Path = "runs",
                  today: date = TODAY, max_cost: float = 1.0, module: str = "kestrel",
                  retrieval_mode: str = "on", input_mode: str = "loader") -> tuple[str, dict]:
    if retrieval_mode not in ("on", "off"):
        raise ValueError(f"unknown retrieval mode {retrieval_mode!r}")
    retrieval_budget = None if retrieval_mode == "off" else retrieval.DEFAULT_BUDGET_CHARS
    sections = _upload_sections(data_dir) if input_mode == "upload" else corpus.load_corpus(data_dir)
    idx = corpus.index(sections)
    items = corpus.load_questionnaire(Path(data_dir) / "questionnaire.json")
    key = load_key(Path(data_dir) / "answer_key.json")
    total_start = dict(llm.USAGE)
    mode_data: dict[str, dict] = {}
    stopped = False

    for mode in modes:
        mode_start = dict(llm.USAGE)
        rows_list, verdicts_list, paths = [], [], []
        for r in range(1, runs + 1):
            run_start = dict(llm.USAGE)
            salt = f"run{r}"
            if mode == "harness":
                verdicts = engine.run_all(items, sections, today=today, model=model,
                                          reasoning_effort=reasoning_effort, cache_salt=salt, module=module,
                                          retrieval_budget=retrieval_budget)
            elif mode == "baseline":
                verdicts = engine.run_all_baseline(items, sections, today=today, model=model,
                                                   reasoning_effort=reasoning_effort, cache_salt=salt, module=module,
                                                   retrieval_budget=retrieval_budget)
            else:
                raise ValueError(f"unknown mode {mode!r}")
            usage = _usage_delta(llm.USAGE, run_start)
            meta = {
                "model": llm._model(model),
                "mode": mode,
                "today": today.isoformat(),
                "run": r,
                "runs": runs,
                "cache_salt": salt,
                "reasoning_effort": reasoning_effort,
                "module": module,
                "retrieval": retrieval_mode,
                "input": input_mode,
                "retrieval_budget_chars": retrieval_budget,
                "corpus_sections": len(sections),
                "corpus_chars": sum(len(s.text) for s in sections),
                "item_count": len(items),
                "usage": usage,
                "estimated_cost_usd": round(llm.estimate_cost(usage, model=llm._model(model)), 6),
            }
            path = engine.save_run(verdicts, meta, out_dir=out_dir)
            paths.append(str(path))
            verdicts_list.append(verdicts)
            rows_list.append(score_items(verdicts, key, idx))
            if llm.estimate_cost(_usage_delta(llm.USAGE, total_start), model=llm._model(model)) > max_cost:
                stopped = True
                break
        mode_data[mode] = {
            "rows": rows_list,
            "verdicts": verdicts_list,
            "usage": _usage_delta(llm.USAGE, mode_start),
            "paths": paths,
        }
        if stopped:
            break

    total_usage = _usage_delta(llm.USAGE, total_start)
    results = {
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%SZ"),
        "modes": list(modes),
        "mode_data": mode_data,
        "meta": {
            "model": llm._model(model),
            "today": today.isoformat(),
            "runs": runs,
            "reasoning_effort": reasoning_effort,
            "module": module,
            "retrieval": retrieval_mode,
            "input": input_mode,
        },
        "usage": total_usage,
        "cost_usd": llm.estimate_cost(total_usage, model=llm._model(model)),
        "stopped": stopped,
        "max_cost": max_cost,
    }
    report = render_report(results, key)
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    report_path = out / f"eval-{stamp}.md"
    report_path.write_text(report, encoding="utf-8")
    return report, results


def main(argv=None) -> None:
    parser = argparse.ArgumentParser(description="Benchmark the harness against the baseline.")
    parser.add_argument("--runs", type=int, default=3)
    parser.add_argument("--modes", default="harness,baseline")
    parser.add_argument("--model", default=None)
    parser.add_argument("--reasoning-effort", default="high")
    parser.add_argument("--data", default=str(DATA))
    parser.add_argument("--out-dir", default="runs")
    parser.add_argument("--max-cost", type=float, default=1.0)
    parser.add_argument("--module", choices=("kestrel", "vendor"), default="kestrel")
    parser.add_argument("--input", choices=("loader", "upload"), default="loader",
                        help="upload: build sections as the live API does from uploaded files")
    parser.add_argument("--retrieval", choices=("on", "off"), default="on",
                        help="on: retrieve sections when the corpus exceeds the budget; off: send the whole corpus")
    args = parser.parse_args(argv)
    modes = [m.strip() for m in args.modes.split(",") if m.strip()]
    report, _ = run_benchmark(
        runs=args.runs,
        modes=modes,
        model=args.model,
        reasoning_effort=args.reasoning_effort,
        data_dir=args.data,
        out_dir=args.out_dir,
        max_cost=args.max_cost,
        module=args.module,
        retrieval_mode=args.retrieval,
        input_mode=args.input,
    )
    print(report)


if __name__ == "__main__":
    main()
