# Kestrel Cloud — large-corpus stress test

This is the Kestrel Cloud module (`data/kestrel`) enlarged to a realistic company
document set, so the benchmark exercises retrieval instead of putting the whole
corpus into every prompt.

- The 8 original Kestrel documents in `docs/` are byte-identical to
  `data/kestrel/docs/`. `answer_key.json`, `questionnaire.json`,
  `iam-config-export.json`, `prior-answers.json` and `TRAPS.md` are also
  byte-identical copies. No trap, question, or expected answer was changed.
- The other 100 files in `docs/` (names starting with a two-digit number) are
  **synthetic filler**: fictional policies, runbooks, HR documents, product
  guides, reports and archived older versions written for this stress test.
  All company names, people, systems and text are invented. Where a filler
  document touches a topic the questionnaire asks about, it points to the
  authoritative Kestrel policy instead of stating a new commitment, so it
  cannot silently change an expected answer.
- Size: 108 Markdown documents, about 417,000 characters (about 388,000
  characters of section text, 545 sections once the config export and prior
  answers are loaded). The old whole-corpus prompt would send all of it to the
  model for every question.

Regenerate the filler (deterministic) with:

    .venv/bin/python scripts/generate_kestrel_large.py

Run the benchmark on it with:

    .venv/bin/python -m src.eval --module kestrel --data data/kestrel-large \
        --out-dir runs/kestrel-large --runs 3 --modes harness --max-cost 0.5

Add `--retrieval off` to measure the old whole-corpus behaviour for comparison.
