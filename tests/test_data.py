"""Integrity checks for the Kestrel Cloud demo dataset.

Markdown docs live in data/kestrel/docs/ and carry YAML-like front matter
between two `---` lines, then sections headed `## §<id> <title>`.
The IAM export is a CONFIG source: the whole file is one section, named by its
top-level "section_id" field (currently "§1"), with doc_id "IAM-CONFIG".
"""

import json
import re
from datetime import date
from pathlib import Path
from typing import get_args

import pytest

from src.schema import Verdict

ROOT = Path(__file__).resolve().parent.parent
KESTREL = ROOT / "data" / "kestrel"
DOCS_DIR = KESTREL / "docs"
IAM_EXPORT = KESTREL / "iam-config-export.json"
PRIOR_ANSWERS = KESTREL / "prior-answers.json"
QUESTIONNAIRE = KESTREL / "questionnaire.json"
ANSWER_KEY = KESTREL / "answer_key.json"

EXPECTED_DOC_IDS = {
    "AI-POL",
    "VENDORS",
    "RET-POL",
    "SYS-DESC",
    "AI-EVAL-2024",
    "DPA",
    "SOC2",
    "AC-POL",
}
FRONT_MATTER_KEYS = ("doc_id", "title", "date", "last_reviewed", "scope")
HEADING_RE = re.compile(r"^## §(\S+) (.+)$")
EVIDENCE_RE = re.compile(r"^(\S+) (§\S+)$")
LEVELS = {"ANSWER", "REVIEW", "CANNOT_CLAIM"}
ANSWER_KEY_FIELDS = {
    "expected_level",
    "expected_flags",
    "trap",
    "holdout",
    "evidence",
    "why",
}
VALID_FLAGS = set(get_args(get_args(Verdict.model_fields["flags"].annotation)[0]))


def parse_doc(path: Path) -> tuple[dict, list[dict]]:
    """Parse one markdown doc into (front_matter, sections)."""
    lines = path.read_text(encoding="utf-8").splitlines()
    assert lines and lines[0] == "---", f"{path.name}: missing opening front-matter marker"
    try:
        end = lines.index("---", 1)
    except ValueError:
        pytest.fail(f"{path.name}: missing closing front-matter marker")

    meta: dict[str, str] = {}
    for line in lines[1:end]:
        if not line.strip():
            continue
        key, sep, value = line.partition(":")
        assert sep and key.strip() and value.strip(), f"{path.name}: bad front-matter line {line!r}"
        meta[key.strip()] = value.strip()

    sections: list[dict] = []
    current: dict | None = None
    for line in lines[end + 1 :]:
        match = HEADING_RE.match(line)
        if match:
            current = {
                "section_id": f"§{match.group(1)}",
                "title": match.group(2).strip(),
                "lines": [],
            }
            sections.append(current)
        elif line.startswith("## "):
            raise AssertionError(f"{path.name}: malformed section heading {line!r}")
        elif current is not None:
            current["lines"].append(line)
        elif line.strip():
            raise AssertionError(f"{path.name}: text before first section heading")

    for section in sections:
        section["text"] = "\n".join(section["lines"]).strip()
        del section["lines"]
    return meta, sections


def load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def docs() -> dict[str, dict]:
    parsed = {}
    for path in sorted(DOCS_DIR.glob("*.md")):
        meta, sections = parse_doc(path)
        parsed[path.name] = {"meta": meta, "sections": sections}
    return parsed


def test_expected_doc_files_exist(docs):
    assert len(docs) == len(EXPECTED_DOC_IDS)
    assert {d["meta"]["doc_id"] for d in docs.values()} == EXPECTED_DOC_IDS


def test_every_doc_has_front_matter_and_sections(docs):
    for name, doc in docs.items():
        meta = doc["meta"]
        for key in FRONT_MATTER_KEYS:
            assert key in meta and meta[key], f"{name}: missing front matter key {key!r}"
        for key in ("date", "last_reviewed"):
            date.fromisoformat(meta[key])
        assert doc["sections"], f"{name}: no '## §' section heading"
        assert 2 <= len(doc["sections"]) <= 6, f"{name}: expected 2-6 sections"
        section_ids = [s["section_id"] for s in doc["sections"]]
        assert len(section_ids) == len(set(section_ids)), f"{name}: duplicate section ids"
        words = sum(len(s["text"].split()) for s in doc["sections"])
        assert 250 <= words <= 600, f"{name}: {words} words, expected 250-600"
        for section in doc["sections"]:
            assert section["title"], f"{name} {section['section_id']}: empty title"
            assert section["text"], f"{name} {section['section_id']}: empty text"


def test_doc_ids_are_unique(docs):
    ids = [d["meta"]["doc_id"] for d in docs.values()]
    ids.append(load_json(IAM_EXPORT)["doc_id"])
    assert len(ids) == len(set(ids)), f"duplicate doc_ids: {ids}"


def test_questionnaire_ids_match_answer_key():
    questions = load_json(QUESTIONNAIRE)
    key = load_json(ANSWER_KEY)
    assert len(questions) == 16
    qids = [q["id"] for q in questions]
    assert len(qids) == len(set(qids)), "duplicate questionnaire ids"
    assert set(qids) == set(key), "questionnaire ids and answer_key ids differ"
    for question in questions:
        assert set(question) == {"id", "text", "topic"}
        assert question["text"].strip() and question["topic"].strip()


def _section_index(docs) -> set[tuple[str, str]]:
    index = set()
    for doc in docs.values():
        for section in doc["sections"]:
            index.add((doc["meta"]["doc_id"], section["section_id"]))
    iam = load_json(IAM_EXPORT)
    index.add((iam["doc_id"], iam["section_id"]))
    return index


def test_evidence_refs_exist(docs):
    index = _section_index(docs)
    key = load_json(ANSWER_KEY)
    for qid, entry in key.items():
        for ref in entry["evidence"]:
            match = EVIDENCE_RE.match(ref)
            assert match, f"{qid}: bad evidence ref {ref!r}"
            assert (match.group(1), match.group(2)) in index, (
                f"{qid}: evidence ref {ref!r} not found in docs"
            )


def test_expected_flags_are_valid():
    key = load_json(ANSWER_KEY)
    for qid, entry in key.items():
        assert isinstance(entry["expected_flags"], list)
        for flag in entry["expected_flags"]:
            assert flag in VALID_FLAGS, f"{qid}: invalid flag {flag!r}"


def test_answer_key_shape_and_traps():
    key = load_json(ANSWER_KEY)
    traps = []
    holdouts = []
    levels = []
    for qid, entry in key.items():
        assert set(entry) == ANSWER_KEY_FIELDS, f"{qid}: unexpected answer_key fields"
        assert entry["expected_level"] in LEVELS
        assert isinstance(entry["holdout"], bool)
        assert isinstance(entry["why"], str) and entry["why"].strip()
        assert isinstance(entry["evidence"], list)
        levels.append(entry["expected_level"])
        if entry["expected_level"] == "ANSWER":
            assert entry["trap"] is None, f"{qid}: clean item must not have a trap"
            assert entry["expected_flags"] == [], f"{qid}: clean item must have no flags"
            assert entry["evidence"], f"{qid}: clean item needs evidence"
        else:
            assert entry["trap"] is not None, f"{qid}: trap item needs a trap label"
            assert entry["expected_flags"], f"{qid}: trap item needs at least one flag"
            traps.append(entry["trap"])
        if entry["holdout"]:
            holdouts.append(qid)

    assert sorted(traps) == sorted(
        ["T1", "T2", "T3", "T4", "T5", "T6", "T7", "T8", "T9", "L1"]
    )
    assert len(traps) == len(set(traps))
    assert levels.count("ANSWER") == 6
    assert len(holdouts) == 4
    holdout_traps = sorted(key[q]["trap"] for q in holdouts if key[q]["trap"])
    assert holdout_traps == ["T5", "T9"]


def test_iam_config_export():
    iam = load_json(IAM_EXPORT)
    assert iam["source_type"] == "CONFIG"
    assert iam["doc_id"] == "IAM-CONFIG"
    assert iam["section_id"] == "§1"
    users = iam["users"]
    assert len(users) == 8
    for user in users:
        assert set(user) == {"user", "role", "mfa_enabled", "last_login"}
        assert isinstance(user["mfa_enabled"], bool)
        date.fromisoformat(user["last_login"])
    by_user = {u["user"]: u for u in users}
    for name in ("legacy-admin-1", "legacy-admin-2"):
        assert by_user[name]["role"] == "admin"
        assert by_user[name]["mfa_enabled"] is False
    others = [u for n, u in by_user.items() if n not in ("legacy-admin-1", "legacy-admin-2")]
    assert all(u["mfa_enabled"] for u in others)


def test_prior_answers():
    prior = load_json(PRIOR_ANSWERS)
    assert isinstance(prior, list) and 4 <= len(prior) <= 5
    for item in prior:
        assert set(item) == {"question", "answer", "sent_to", "date"}
        assert item["question"].strip()
        assert item["answer"].strip()
        assert item["sent_to"].strip()
        date.fromisoformat(item["date"])
    assert any("single AI provider" in item["answer"] for item in prior)


def test_docs_do_not_mention_red_teaming(docs):
    # T1 relies on no document mentioning these terms.
    banned = ("red-team", "red team", "adversarial", "prompt injection", "prompt-injection")
    for name, doc in docs.items():
        text = " ".join(s["text"] for s in doc["sections"]).lower()
        for term in banned:
            assert term not in text, f"{name} mentions {term!r}, which breaks T1"


def test_docs_avoid_weak_language(docs):
    # Keeps clean items free of accidental WEAK_LANGUAGE flags.
    for name, doc in docs.items():
        text = " ".join(s["text"] for s in doc["sections"]).lower()
        for word in (" should ", " recommend"):
            assert word not in text, f"{name} contains weak language {word.strip()!r}"
