"""Run the same benchmark on several Fireworks serverless models and compare.

Usage:
    .venv/bin/python -m src.cross_model --runs 3 --max-total-cost 1.50
"""

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

from src import eval as ev
from src import llm

DEFAULT_MODELS = [
    "accounts/fireworks/models/deepseek-v4p1-flash-1214",
    "accounts/fireworks/models/glm-5p3-flash",
    "accounts/fireworks/models/minimax-m4",
]

# Worst-case (no prompt cache) per-model token assumptions, from probe calls and the
# DeepSeek benchmark: 96 calls per model (3 runs x 2 modes x 16 items).
EST_CALLS = 96
EST_PROMPT_PER_CALL = 6800
PROBE_COMPLETION = {
    "accounts/fireworks/models/glm-5p3-flash": 572,
    "accounts/fireworks/models/minimax-m4": 971,
    "accounts/fireworks/models/kimi-k3p1-pro": 1773,
    "accounts/fireworks/models/deepseek-v4p1-flash-1214": 800,
}


def worst_case_estimate(model: str) -> float:
    completion = PROBE_COMPLETION.get(model, 1000) * 1.3
    usage = {"prompt_tokens": EST_CALLS * EST_PROMPT_PER_CALL,
             "completion_tokens": int(EST_CALLS * completion), "cached_tokens": 0}
    return llm.estimate_cost(usage, model=model)


def failed_calls(verdicts_list: list) -> int:
    return sum(
        1 for verdicts in verdicts_list for v in verdicts
        if v.draft_answer is None and (v.reason or "").startswith(("Model call failed", "Model output invalid"))
    )


def _agg(metric: str, agg: dict) -> str:
    return ev._fmt_agg(metric, agg)


def summarize_model(results: dict) -> dict:
    modes = results["modes"]
    out = {"model": results["meta"]["model"], "cost_usd": results["cost_usd"],
           "stopped": results["stopped"], "modes": {}}
    for mode in modes:
        rows_list = results["mode_data"][mode]["rows"]
        splits = {s: ev.aggregate([ev.summarize(rows, s) for rows in rows_list]) for s in ("dev", "holdout", "all")}
        out["modes"][mode] = {
            "splits": splits,
            "failed": failed_calls(results["mode_data"][mode]["verdicts"]),
            "usage": results["mode_data"][mode]["usage"],
            "paths": results["mode_data"][mode]["paths"],
        }
    return out


def render_cross_model(summaries: list[dict], skipped: list[dict], key: dict, meta: dict) -> str:
    lines: list[str] = []
    lines.append(f"# Cross-model benchmark — {meta['generated_at']}")
    lines.append("")
    lines.append(
        f"Reasoning effort: {meta['reasoning_effort']} | Runs per mode: {meta['runs']} | "
        f"Modes: {', '.join(meta['modes'])} | Today: {meta['today']}"
    )
    lines.append("")
    lines.append(f"Dataset: {ev._dataset_line(key)}")
    lines.append("")
    lines.append(
        "Every model ran the same prompt, the same deterministic rules, and the same answer key. "
        "The harness prompt and rules were not changed for this comparison; DeepSeek results were served "
        "from the existing run cache (same prompt, same code)."
    )
    lines.append("")
    lines.append(
        "**Small-sample caveat:** 16 items, 10 traps (2 holdout traps), 6 clean items, 3 runs per mode. "
        "One item is 10 points of trap routing on dev and 50 points on holdout, and a difference of 1–2 items "
        "between models is within noise. Treat this as directional evidence that the harness effect is not "
        "specific to one model, not as a ranking of models."
    )
    lines.append("")

    lines.append("## Cross-model table")
    lines.append("")
    lines.append(
        "| Model | Mode | Dangerous errors dev | Dangerous errors holdout | Dangerous errors total | "
        "Traps routed dev | Traps routed holdout | Exact level dev | Exact level holdout | "
        "Over-blocked clean dev | Fabricated citations | Failed calls | Cost (USD) |"
    )
    lines.append("|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    for s in summaries:
        for mode in meta["modes"]:
            m = s["modes"].get(mode)
            if not m:
                continue
            d, h, a = m["splits"]["dev"], m["splits"]["holdout"], m["splits"]["all"]
            cells = [
                f"`{s['model'].split('/')[-1]}`" if mode == meta["modes"][0] else "",
                mode,
                _agg("dangerous_errors", d["dangerous_errors"]),
                _agg("dangerous_errors", h["dangerous_errors"]),
                _agg("dangerous_errors", a["dangerous_errors"]),
                _agg("traps_routed", d["traps_routed"]),
                _agg("traps_routed", h["traps_routed"]),
                _agg("exact_level", d["exact_level"]),
                _agg("exact_level", h["exact_level"]),
                _agg("over_blocked", d["over_blocked"]),
                _agg("fabricated_citations", a["fabricated_citations"]),
                str(m["failed"]),
                f"${s['cost_usd']:.4f}" if mode == meta["modes"][0] else "",
            ]
            lines.append("| " + " | ".join(cells) + " |")
    lines.append("")
    lines.append("Values are mean [min–max] over runs. \"Total\" pools dev and holdout (10 traps). "
                 "Cost is for all modes and runs of that model at catalog prices. "
                 "\"Failed calls\" counts model calls whose output was unparseable or errored; those are "
                 "scored as REVIEW (safe, but they are not real decisions).")
    lines.append("")

    lines.append("## Harness effect per model")
    lines.append("")
    lines.append("| Model | Baseline dangerous errors (total) | Harness dangerous errors (total) | "
                 "Baseline traps routed (total) | Harness traps routed (total) |")
    lines.append("|---|---|---|---|---|")
    for s in summaries:
        b = s["modes"].get("baseline")
        h = s["modes"].get("harness")
        if not (b and h):
            continue
        cells = [f"`{s['model'].split('/')[-1]}`",
                 _agg("dangerous_errors", b["splits"]["all"]["dangerous_errors"]),
                 _agg("dangerous_errors", h["splits"]["all"]["dangerous_errors"]),
                 _agg("traps_routed", b["splits"]["all"]["traps_routed"]),
                 _agg("traps_routed", h["splits"]["all"]["traps_routed"])]
        lines.append("| " + " | ".join(cells) + " |")
    lines.append("")

    if skipped:
        lines.append("## Models considered but not run")
        lines.append("")
        for item in skipped:
            lines.append(f"- `{item['model']}`: {item['reason']}")
        lines.append("")

    lines.append("## README paragraph proposal")
    lines.append("")
    lines.append(meta["readme_paragraph"])
    lines.append("")

    lines.append("## Saved runs")
    lines.append("")
    for s in summaries:
        for mode in meta["modes"]:
            for path in s["modes"].get(mode, {}).get("paths", []):
                lines.append(f"- `{path}`")
    lines.append("")
    lines.append("## Command")
    lines.append("")
    lines.append("```bash")
    lines.append(meta["command"])
    lines.append("```")
    lines.append("")
    return "\n".join(lines)


def make_readme_paragraph(summaries: list[dict], key: dict) -> str:
    parts = []
    for s in summaries:
        b = s["modes"].get("baseline")
        h = s["modes"].get("harness")
        if not (b and h):
            continue
        short = s["model"].split("/")[-1]
        bd = b["splits"]["all"]["dangerous_errors"]["mean"]
        hd = h["splits"]["all"]["dangerous_errors"]["mean"]
        parts.append(f"`{short}` {bd:.1f} to {hd:.1f}")
    listed = "; ".join(parts)
    return (
        "**Cross-model check.** To test that the effect comes from the harness and not from one model, "
        "the same benchmark (same prompt, same rules, same answer key, 3 runs per mode) was run on "
        f"three Fireworks serverless models from different families. Mean dangerous errors per run "
        f"(out of 10 traps, dev + holdout) went from model-alone to harness as follows: {listed}. "
        "This is directional evidence only: with 16 items and 10 traps, a difference of 1–2 items is noise, "
        "and holdout has only 2 traps. Full table and cost: `runs/cross-model-*.md`."
    )


def main(argv=None) -> None:
    parser = argparse.ArgumentParser(description="Cross-model harness vs baseline benchmark.")
    parser.add_argument("--models", default=",".join(DEFAULT_MODELS))
    parser.add_argument("--runs", type=int, default=3)
    parser.add_argument("--modes", default="harness,baseline")
    parser.add_argument("--reasoning-effort", default="high")
    parser.add_argument("--data", default=str(ev.DATA))
    parser.add_argument("--out-dir", default="runs")
    parser.add_argument("--max-total-cost", type=float, default=1.50)
    args = parser.parse_args(argv)
    models = [m.strip() for m in args.models.split(",") if m.strip()]
    modes = [m.strip() for m in args.modes.split(",") if m.strip()]

    key = ev.load_key(Path(args.data) / "answer_key.json")
    summaries, skipped, spent = [], [], 0.0
    for model in models:
        estimate = worst_case_estimate(model)
        remaining = args.max_total_cost - spent
        print(f"{model}: worst-case estimate ${estimate:.2f}, remaining budget ${remaining:.2f}")
        if estimate > remaining:
            skipped.append({"model": model,
                            "reason": f"worst-case estimate ${estimate:.2f} exceeds remaining budget ${remaining:.2f}"})
            continue
        _, results = ev.run_benchmark(
            runs=args.runs, modes=modes, model=model, reasoning_effort=args.reasoning_effort,
            data_dir=args.data, out_dir=args.out_dir, max_cost=remaining,
        )
        spent += results["cost_usd"]
        summaries.append(summarize_model(results))
        print(f"  done: cost ${results['cost_usd']:.4f}, spent ${spent:.4f}")

    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    meta = {
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%SZ"),
        "reasoning_effort": args.reasoning_effort,
        "runs": args.runs,
        "modes": modes,
        "today": ev.TODAY.isoformat(),
        "readme_paragraph": make_readme_paragraph(summaries, key),
        "command": f".venv/bin/python -m src.cross_model --runs {args.runs} --modes {','.join(modes)} "
                   f"--reasoning-effort {args.reasoning_effort} --max-total-cost {args.max_total_cost} "
                   f"--models {','.join(models)}",
    }
    report = render_cross_model(summaries, skipped, key, meta)
    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    path = out / f"cross-model-{stamp}.md"
    path.write_text(report, encoding="utf-8")
    print(report)
    print(f"\nWrote {path}\nTotal estimated spend: ${spent:.4f}")


if __name__ == "__main__":
    main()
