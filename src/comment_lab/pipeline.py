"""Validate and preserve the identity of every synthetic comment across stages."""
from dataclasses import dataclass
import json
import re
import sqlite3
from typing import Protocol, Sequence


@dataclass(frozen=True)
class Comment:
    id: int
    text: str


@dataclass(frozen=True)
class Analysis:
    input_count: int
    records: tuple[dict, ...]
    excluded: tuple[dict, ...]
    iqr: dict | None
    summary: str | None
    warning: str | None


class TextService(Protocol):
    def moderate(self, comments: Sequence[Comment]) -> Sequence[int]: ...
    def augment(self, comments: Sequence[Comment]) -> Sequence[Comment]: ...
    def summarize(self, comments: Sequence[Comment]) -> str: ...


def normalize(text: str) -> str:
    return " ".join(re.sub(r"[^0-9A-Za-z가-힣\s]", " ", text).split())


def iqr_reference(lengths: list[int]) -> dict | None:
    if len(lengths) < 2:
        return None
    values = sorted(lengths)

    def percentile(fraction):
        index = (len(values) - 1) * fraction
        lower = int(index)
        upper = min(lower + 1, len(values) - 1)
        return values[lower] + (index - lower) * (values[upper] - values[lower])

    q1, q3 = percentile(0.25), percentile(0.75)
    spread = q3 - q1
    return {"q1": q1, "q3": q3, "iqr": spread, "lower": q1 - 1.5 * spread, "upper": q3 + 1.5 * spread}


def analyze(raw: Sequence[str], service: TextService, *, with_summary: bool = False) -> Analysis:
    seen = set()
    candidates = []
    originals = {}
    excluded = []
    for index, original in enumerate(raw):
        if original in seen:
            excluded.append({"id": index, "reason": "duplicate"})
            continue
        if len(seen) == 20:
            break
        seen.add(original)
        cleaned = normalize(original)
        if not 5 <= len(cleaned) <= 76:
            excluded.append({"id": index, "reason": "length"})
            continue
        originals[index] = original
        candidates.append(Comment(index, cleaned))

    blocked = list(service.moderate(candidates)) if candidates else []
    if len(blocked) != len(set(blocked)) or not set(blocked) <= originals.keys():
        raise ValueError("Moderation returned invalid comment IDs.")
    eligible = [item for item in candidates if item.id not in blocked]
    excluded += [{"id": index, "reason": "moderation"} for index in blocked]

    responses = list(service.augment(eligible)) if eligible else []
    expected = {item.id for item in eligible}
    if len(responses) != len(expected) or {item.id for item in responses} != expected:
        raise ValueError("Augmentation must return one response per comment ID.")
    if any(not isinstance(item.text, str) or not item.text.strip() for item in responses):
        raise ValueError("Augmented text is empty.")
    augmented = {item.id: item.text.strip() for item in responses}
    summary = warning = None
    if with_summary and eligible:
        try:
            summary = service.summarize(eligible)
            if not isinstance(summary, str) or not summary.strip():
                raise ValueError("Empty summary")
        except (RuntimeError, ValueError, TimeoutError):
            summary = None
            warning = "Summary unavailable; validated analysis retained."
    records = tuple({"id": item.id, "original": originals[item.id], "cleaned": item.text,
                     "augmented": augmented[item.id]} for item in eligible)
    return Analysis(len(seen), records, tuple(excluded), iqr_reference([len(item.text) for item in candidates]), summary, warning)


def analyze_and_store(db: sqlite3.Connection, raw: Sequence[str], service: TextService, *, with_summary=False) -> Analysis:
    result = analyze(raw, service, with_summary=with_summary)
    with db:
        db.execute("CREATE TABLE IF NOT EXISTS analyses (id INTEGER PRIMARY KEY, payload TEXT NOT NULL)")
        db.execute("INSERT INTO analyses(payload) VALUES (?)", (json.dumps(result.__dict__, ensure_ascii=False),))
    return result
