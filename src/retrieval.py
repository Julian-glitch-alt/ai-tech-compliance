"""Select the document sections that matter for one questionnaire item.

The engine used to put the whole corpus into every prompt. That works for a
handful of documents but not for a company's full policy library, so when the
rendered corpus is larger than a character budget we pick sections per item.

The selection is tuned for recall of contradicting or limiting evidence, not
for returning the single best passage:

- Lexical BM25 over section title + text, with prefix matching so inflections
  ("retain"/"retention", "train"/"training") and a small compliance synonym
  map still match.
- Structural sources are always shown when they fit: CONFIG exports and prior
  answers are where contradictions and conflicts hide, and human attestations
  must be visible to the re-check flow.
- Whole-document expansion: if any section of a document scores, the other
  sections of that document are strong candidates too, because policies state
  a rule in one section and its scope limit or exception in the next.
- Sections with limiting language ("except", "excluded", "opt-in", "plans
  to", ...) get a small score boost.

Everything is deterministic, stdlib-only, and costs no model calls.
"""

import math
import re
from dataclasses import dataclass

from src import corpus
from src.schema import Item, Section

DEFAULT_BUDGET_CHARS = 24_000
# Share of the budget spent on one best section per matching document.
DIVERSITY_SHARE = 0.6

_STOPWORDS = frozenset(
    """
    a about above after again against all also am an and any are as at be because been before being
    below between both but by can could did do does doing down during each few for from further had
    has have having he her here hers herself him himself his how i if in into is it its itself just
    me more most my myself no nor not now of off on once only or other our ours ourselves out over
    own same she should so some such than that the their theirs them themselves then there these
    they this those through to too under until up very was we were what when where which while who
    whom why will with would you your yours yourself yourselves
    """.split()
)

# General compliance vocabulary, not tied to one questionnaire. Each key maps to
# terms a policy might use instead of the customer's wording.
_SYNONYMS = {
    "train": ("training", "fine-tune", "finetune", "model"),
    "training": ("train", "fine-tune", "finetune", "model"),
    "finetune": ("train", "training", "model"),
    "mfa": ("multifactor", "authentication", "authentication"),
    "multifactor": ("mfa", "authentication"),
    "authentication": ("mfa", "multifactor"),
    "subprocessor": ("provider", "vendor", "third-party"),
    "subprocessors": ("provider", "vendor", "third-party"),
    "provider": ("subprocessor", "vendor"),
    "breach": ("incident", "notify", "notification"),
    "notify": ("notification", "notice", "breach"),
    "notification": ("notify", "notice", "breach"),
    "encrypted": ("encryption", "encrypt", "aes", "tls"),
    "encryption": ("encrypted", "encrypt", "aes", "tls"),
    "retained": ("retention", "retain", "delete", "deletion"),
    "retention": ("retained", "retain", "delete", "deletion"),
    "delete": ("deletion", "retention", "retained"),
    "deletion": ("delete", "retention", "retained"),
    "penetration": ("pentest", "testing"),
    "certified": ("certification", "certificate"),
    "certification": ("certified", "certificate"),
    "certificate": ("certified", "certification"),
    "residency": ("region", "processing", "stored", "location"),
    "llm": ("model", "ai"),
    "ai": ("model", "llm", "artificial"),
    "review": ("reviews", "reviewed"),
    "reviews": ("review", "reviewed"),
    "sub": ("subprocessor", "provider"),
    "processor": ("subprocessor", "provider"),
}

_LIMITING = re.compile(
    r"\b(except|unless|excluding|excluded|outside the scope|out of scope|not included|does not|"
    r"do not|opt[- ]in|opt[- ]out|superseded|deprecated|archived?|plans? to|targeting|target of|"
    r"not (?:currently|yet|hold)|recommends?|recommended|should|caveat|limitation|only when|"
    r"previous version|residual|separate|however|but)\b",
    re.IGNORECASE,
)

_WORD = re.compile(r"[a-z0-9]+")


def _tokens(text: str) -> list[str]:
    """Lowercase word tokens; hyphenated compounds also match joined and split forms."""
    lowered = text.lower()
    joined = re.sub(r"[-/]", "", lowered)
    out = []
    for match in _WORD.finditer(lowered):
        tok = match.group(0)
        if len(tok) >= 2 and tok not in _STOPWORDS:
            out.append(tok)
    for match in _WORD.finditer(joined):
        tok = match.group(0)
        if len(tok) >= 2 and tok not in _STOPWORDS:
            out.append(tok)
    return out


def _query_terms(item: Item) -> dict[str, float]:
    """Weighted query terms: item text + topic (1.0), general synonyms (0.4)."""
    terms: dict[str, float] = {}
    for tok in _tokens(f"{item.text} {item.topic}"):
        terms[tok] = 1.0
    for tok in list(terms):
        for syn in _SYNONYMS.get(tok, ()):
            for syn_tok in _tokens(syn):
                terms.setdefault(syn_tok, 0.4)
    return terms


def _prefix_match(q: str, t: str) -> bool:
    if q == t:
        return True
    return len(q) >= 5 and len(t) >= 5 and q[:5] == t[:5]


@dataclass
class _Index:
    section_tokens: list[list[str]]
    doc_freq: dict[str, int]
    lengths: list[int]
    avg_len: float


def _build_index(sections: list[Section]) -> tuple[_Index, list[dict[str, int]]]:
    section_tokens: list[list[str]] = []
    doc_freq: dict[str, int] = {}
    tfs: list[dict[str, int]] = []
    for s in sections:
        toks = _tokens(f"{s.doc_id} {s.title} {s.text}")
        section_tokens.append(toks)
        tf: dict[str, int] = {}
        for term in toks:
            tf[term] = tf.get(term, 0) + 1
        tfs.append(tf)
        for term in tf:
            doc_freq[term] = doc_freq.get(term, 0) + 1
    lengths = [len(t) for t in section_tokens]
    avg_len = (sum(lengths) / len(lengths)) if lengths else 1.0
    return _Index(section_tokens, doc_freq, lengths, avg_len), tfs


def _bm25_scores(item: Item, sections: list[Section], index: _Index,
                 tfs: list[dict[str, int]] | None = None) -> list[float]:
    k1, b = 1.5, 0.75
    n = len(sections)
    query = _query_terms(item)
    # Map each query term to the index terms it matches, with IDF weights.
    matched: list[tuple[str, float]] = []  # (index term, query weight * idf)
    seen: set[str] = set()
    for q, weight in query.items():
        for term, df in index.doc_freq.items():
            if term in seen or not _prefix_match(q, term):
                continue
            idf = math.log(1.0 + (n - df + 0.5) / (df + 0.5))
            if idf <= 0:
                continue
            seen.add(term)
            matched.append((term, weight * idf))
    if tfs is None:
        tfs = []
        for toks in index.section_tokens:
            tf: dict[str, int] = {}
            for t in toks:
                tf[t] = tf.get(t, 0) + 1
            tfs.append(tf)
    scores: list[float] = []
    for i, tf in enumerate(tfs):
        norm = 1 - b + b * (index.lengths[i] / index.avg_len if index.avg_len else 1.0)
        score = 0.0
        for term, qidf in matched:
            f = tf.get(term)
            if f:
                score += qidf * (f * (k1 + 1)) / (f + k1 * norm)
        if score > 0 and _LIMITING.search(sections[i].text):
            score *= 1.15
        scores.append(score)

    # Second hop: a top-scoring section often names the thing a contradicting
    # section talks about under different words (a sub-processor claim matches
    # the sub-processor list, which names "Nuvora AI"; the AI architecture
    # section names the same provider). Sections sharing rare terms with the
    # top seeds get a bounded boost.
    if not scores or max(scores) <= 0:
        return scores
    top = max(scores)
    seed_count = 6
    seeds = sorted((i for i in range(n) if scores[i] > 0), key=lambda i: (-scores[i], i))[:seed_count]
    rare_cap = max(3, n // 10)
    query_tokens = set(query)
    seed_terms: dict[str, float] = {}
    for i in seeds:
        for term in tfs[i]:
            if len(term) < 4 or term in query_tokens:
                continue
            df = index.doc_freq.get(term, 0)
            if 0 < df <= rare_cap:
                idf = math.log(1.0 + (n - df + 0.5) / (df + 0.5))
                weight = idf * (scores[i] / top)
                if weight > seed_terms.get(term, 0.0):
                    seed_terms[term] = weight
    if seed_terms:
        hops = []
        for i, tf in enumerate(tfs):
            hop = sum(w for term, w in seed_terms.items() if term in tf and i not in seeds)
            hops.append(hop)
        max_hop = max(hops, default=0.0)
        if max_hop > 0:
            for i in range(n):
                if hops[i] > 0:
                    scores[i] += 0.6 * top * (hops[i] / max_hop)

    # Sibling floor: a section of a document that scored well stays a strong
    # candidate even when its own wording differs, because scope limits and
    # exceptions often sit in the neighbouring section of the same policy.
    doc_max: dict[str, float] = {}
    for i, s in enumerate(sections):
        if scores[i] > doc_max.get(s.doc_id, 0.0):
            doc_max[s.doc_id] = scores[i]
    for i, s in enumerate(sections):
        floor = 0.5 * doc_max.get(s.doc_id, 0.0)
        if floor > scores[i]:
            scores[i] = floor
    return scores


def _is_mandatory(s: Section) -> bool:
    # "PRIOR-2" etc. when several prior-answer files are uploaded (api._sections dedupes ids).
    return s.source_type in ("CONFIG", "HUMAN_ATTESTATION") or s.doc_id == "PRIOR" or s.doc_id.startswith("PRIOR-")


def _cost(s: Section) -> int:
    """Exact number of characters this section adds to the prompt."""
    return len(corpus.render_for_prompt([s]))


@dataclass
class Selection:
    """Result of selecting sections for one item."""

    sections: list[Section]
    retrieved: bool
    total_chars: int
    selected_chars: int

    @property
    def selected_ids(self) -> list[tuple[str, str]]:
        return [(s.doc_id, s.section_id) for s in self.sections]


class Retriever:
    """Holds one corpus and reuses its lexical index across questionnaire items."""

    def __init__(self, sections: list[Section], *, budget_chars: int = DEFAULT_BUDGET_CHARS):
        self.sections = list(sections)
        self.budget_chars = budget_chars
        self._total = sum(_cost(s) for s in self.sections)
        self._index: _Index | None = None
        self._tfs: list[dict[str, int]] | None = None

    def select(self, item: Item, *, budget_chars: int | None = None) -> Selection:
        budget = self.budget_chars if budget_chars is None else budget_chars
        if self._total <= budget:
            return Selection(list(self.sections), False, self._total, self._total)
        if self._index is None:
            self._index, self._tfs = _build_index(self.sections)
        sections = self.sections
        scores = _bm25_scores(item, sections, self._index, self._tfs)

        selected: set[int] = set()
        used = 0

        def add(i: int) -> bool:
            nonlocal used
            if i in selected:
                return True
            c = _cost(sections[i])
            if used + c > budget:
                return False
            selected.add(i)
            used += c
            return True

        # 1. Structural sources first: config exports, prior answers, attestations.
        mandatory = [i for i, s in enumerate(sections) if _is_mandatory(s)]
        mandatory.sort(key=lambda i: (-scores[i], i))
        for i in mandatory:
            add(i)

        # 2. Document diversity: the best section of every matching document,
        # best documents first, before any document adds a second section. In
        # uploads, prior answers and config exports arrive as ordinary files; a
        # few near-duplicate documents must not crowd out the one that conflicts.
        best_of_doc: dict[str, int] = {}
        for i, s in enumerate(sections):
            j = best_of_doc.get(s.doc_id)
            if scores[i] > 0 and (j is None or scores[i] > scores[j]):
                best_of_doc[s.doc_id] = i
        for i in sorted(best_of_doc.values(), key=lambda i: (-scores[i], i)):
            if used >= DIVERSITY_SHARE * budget:
                break
            add(i)

        # 3. Remaining sections by score (siblings of top documents already carry
        # a score floor from _bm25_scores, so they are interleaved naturally).
        ranked = sorted(
            (i for i in range(len(sections)) if scores[i] > 0),
            key=lambda i: (-scores[i], i),
        )
        for i in ranked:
            add(i)

        mandatory_out = [sections[i] for i in sorted(selected) if _is_mandatory(sections[i])]
        other_out = [sections[i] for i in sorted(selected) if not _is_mandatory(sections[i])]
        return Selection(mandatory_out + other_out, True, self._total, used)


def select_sections(
    item: Item,
    sections: list[Section],
    *,
    budget_chars: int = DEFAULT_BUDGET_CHARS,
) -> Selection:
    """Return the sections to show the model for one item.

    If the whole corpus fits in ``budget_chars`` it is returned unchanged, in
    corpus order. Otherwise sections are chosen by the rules in the module
    docstring and returned as: mandatory sources first (corpus order), then the
    retrieved sections (corpus order).
    """
    return Retriever(sections, budget_chars=budget_chars).select(item)
