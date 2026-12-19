"""Load the document corpus into Section objects."""

import json
import re
from datetime import date
from pathlib import Path

from src.schema import Item, Section

_HEADING = re.compile(r"^## §(\S+) (.+)$")


def _parse_doc(path: Path) -> list[Section]:
    lines = path.read_text(encoding="utf-8").splitlines()
    end = lines.index("---", 1)
    meta: dict[str, str] = {}
    for line in lines[1:end]:
        key, sep, value = line.partition(":")
        if sep and key.strip() and value.strip():
            meta[key.strip()] = value.strip()
    raw: list[dict] = []
    for line in lines[end + 1 :]:
        match = _HEADING.match(line)
        if match:
            raw.append({"id": f"§{match.group(1)}", "title": match.group(2).strip(), "lines": []})
        elif raw:
            raw[-1]["lines"].append(line)
    return [
        Section(
            doc_id=meta["doc_id"],
            section_id=s["id"],
            title=f"{meta['title']} — {s['title']}",
            text="\n".join(s["lines"]).strip(),
            doc_date=date.fromisoformat(meta["date"]),
            last_reviewed=date.fromisoformat(meta["last_reviewed"]),
        )
        for s in raw
    ]


def load_docs(docs_dir: str | Path) -> list[Section]:
    sections: list[Section] = []
    for path in sorted(Path(docs_dir).glob("*.md")):
        sections.extend(_parse_doc(path))
    return sections


def load_config(path: str | Path) -> list[Section]:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    text = "\n".join(
        f"user: {u['user']}, role: {u['role']}, "
        f"mfa_enabled: {str(u['mfa_enabled']).lower()}, last_login: {u['last_login']}"
        for u in data["users"]
    )
    return [
        Section(
            doc_id=data["doc_id"],
            section_id=data["section_id"],
            title=data["title"],
            text=text,
            doc_date=date.fromisoformat(data["date"]),
            last_reviewed=date.fromisoformat(data["last_reviewed"]),
            source_type="CONFIG",
        )
    ]


def load_prior_answers(path: str | Path) -> list[Section]:
    items = json.loads(Path(path).read_text(encoding="utf-8"))
    return [
        Section(
            doc_id="PRIOR",
            section_id=f"§{n}",
            title=f"Prior answer sent to {p['sent_to']}",
            text=f"Q: {p['question']} A: {p['answer']} (sent to {p['sent_to']} on {p['date']})",
            doc_date=date.fromisoformat(p["date"]),
            last_reviewed=date.fromisoformat(p["date"]),
        )
        for n, p in enumerate(items, 1)
    ]


def load_questionnaire(path: str | Path) -> list[Item]:
    return [Item(**q) for q in json.loads(Path(path).read_text(encoding="utf-8"))]


def make_attestation(text: str, attested_by: str, on: date, n: int) -> Section:
    return Section(
        doc_id=f"ATTEST-{n}",
        section_id="§1",
        title="Human attestation",
        text=text,
        doc_date=on,
        last_reviewed=on,
        source_type="HUMAN_ATTESTATION",
        attested_by=attested_by,
    )


def load_corpus(base: str | Path = "data/kestrel") -> list[Section]:
    base = Path(base)
    return (
        load_docs(base / "docs")
        + load_config(base / "iam-config-export.json")
        + load_prior_answers(base / "prior-answers.json")
    )


def index(sections: list[Section]) -> dict[tuple[str, str], Section]:
    return {(s.doc_id, s.section_id): s for s in sections}


def render_for_prompt(sections: list[Section]) -> str:
    blocks = []
    for s in sections:
        header = (
            f"[{s.doc_id} {s.section_id} | {s.title} | date={s.doc_date or 'unknown'} | "
            f"last_reviewed={s.last_reviewed or 'unknown'} | type={s.source_type}]"
        )
        blocks.append(f"{header}\n{s.text}")
    return "\n\n".join(blocks)
