"""How-to retrieval for the AI assistant: BM25 over the bundled help guides.

Guides are markdown files in ./guides, split on "## " headings. The index is built once
per process; no embeddings, no database, no provider cost.
"""

from __future__ import annotations

import math
import re
from collections import Counter
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

GUIDES_DIR = Path(__file__).parent / "guides"
PORTAL_FILES = {"school-admin": ("school_admin.md",)}

_STOP = frozenset(
    "a an and are as at be by can do does for from how i in into is it its me my of on or our "
    "please show should tell that the this to us we what when where which who why will with you your new want need".split()
)
_SYNONYMS = {
    "circular": "notice",
    "announcement": "notice",
    "announcements": "notice",
    "notices": "notice",
    "sms": "message",
    "whatsapp": "message",
    "broadcast": "message",
    "messages": "message",
    "absent": "attendance",
    "absence": "attendance",
    "present": "attendance",
    "late": "attendance",
    "register": "attendance",
    "test": "exam",
    "tests": "exam",
    "exams": "exam",
    "examination": "exam",
    "schedule": "timetable",
    "period": "timetable",
    "periods": "timetable",
    "clash": "timetable",
    "fee": "fees",
    "payment": "fees",
    "dues": "fees",
    "kids": "student",
    "children": "student",
    "child": "student",
    "students": "student",
    "pupil": "student",
    "teachers": "teacher",
    "staff": "teacher",
    "parents": "parent",
    "guardian": "parent",
    "section": "class",
    "sections": "class",
    "classes": "class",
    "grade": "class",
}


@dataclass(frozen=True)
class Section:
    id: str
    title: str
    text: str
    source: str


def tokens(text: str) -> list[str]:
    out = []
    for raw in re.findall(r"[a-z0-9]+", text.lower()):
        if raw in _STOP or len(raw) < 2:
            continue
        word = _SYNONYMS.get(raw, raw)
        if word not in _SYNONYMS.values() and word.endswith("s") and len(word) > 4 and not word.endswith("ss"):
            word = _SYNONYMS.get(word[:-1], word[:-1])
        out.append(word)
    return out


def split_sections(markdown: str, source: str) -> list[Section]:
    sections: list[Section] = []
    for block in re.split(r"(?m)^## ", markdown)[1:]:
        title, _, body = block.partition("\n")
        title = title.strip()
        slug = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")
        sections.append(Section(id=slug, title=title, text=body.strip(), source=source))
    return sections


@dataclass
class _Index:
    sections: list[Section]
    docs: list[Counter]
    lengths: list[int]
    df: Counter
    avg: float


@lru_cache(maxsize=8)
def _index(portal: str) -> _Index:
    sections: list[Section] = []
    for name in PORTAL_FILES.get(portal, ()):
        path = GUIDES_DIR / name
        sections.extend(split_sections(path.read_text(encoding="utf-8"), name))
    # Title words count triple: a question usually names the task.
    docs = [Counter(tokens(s.title) * 3 + tokens(s.text)) for s in sections]
    df: Counter = Counter()
    for doc in docs:
        df.update(doc.keys())
    lengths = [sum(d.values()) for d in docs]
    avg = (sum(lengths) / len(lengths)) if lengths else 1.0
    return _Index(sections, docs, lengths, df, avg)


def search_help(query: str, portal: str = "school-admin", k: int = 3) -> list[dict]:
    """Top-k guide sections for a how-to question, best first, with a score."""
    index = _index(portal)
    terms = tokens(query)
    if not terms or not index.sections:
        return []
    n = len(index.sections)
    k1, b = 1.4, 0.7
    scored = []
    for i, doc in enumerate(index.docs):
        score = 0.0
        for term in set(terms):
            tf = doc.get(term, 0)
            if not tf:
                continue
            idf = math.log(1 + (n - index.df[term] + 0.5) / (index.df[term] + 0.5))
            score += idf * tf * (k1 + 1) / (tf + k1 * (1 - b + b * index.lengths[i] / index.avg))
        if score > 0:
            # Prefer the section whose title is the task asked about ("add a student").
            title = set(tokens(index.sections[i].title))
            if title:
                score += 3.0 * len(title & set(terms)) / len(title)
            scored.append((score, i))
    scored.sort(reverse=True)
    out = []
    for score, i in scored[: max(1, min(k, 5))]:
        s = index.sections[i]
        out.append({"id": s.id, "title": s.title, "text": s.text[:1800], "source": f"Help guide: {s.title}", "score": round(score, 3)})
    return out
