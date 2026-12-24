#!/usr/bin/env python3
"""Shared presentation rules for human and AI academic prose samples."""

import hashlib
import re
import unicodedata


FORMAT_VERSION = "prose-v1"


GLYPHS: dict[str, str | int | None] = {
    "\u2018": "'", "\u2019": "'", "\u201c": '"', "\u201d": '"',
    "\ufb00": "ff", "\ufb01": "fi", "\ufb02": "fl", "\ufb03": "ffi", "\ufb04": "ffl",
    "\ufeff": "",
}


def normalize_glyphs(text: str) -> str:
    # Quotes and ligatures only; keeps line structure, so source text stays searchable by plain cues.
    return unicodedata.normalize("NFC", text).translate(str.maketrans(GLYPHS))


def canonical_text(text: str) -> str:
    text = normalize_glyphs(text).replace("\u00ad", "")
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    paragraphs = [re.sub(r"\s+", " ", p).strip() for p in re.split(r"\n\s*\n", text)]
    return "\n\n".join(p for p in paragraphs if p) + "\n"


def _first(row: dict[str, str], fields: tuple[str, ...]) -> str:
    return next((row[f].strip() for f in fields if (row.get(f) or "").strip()), "")


def author_names(row: dict[str, str]) -> str:
    # Names drive the author/affiliation leak checks. Legacy ledgers used
    # `authors_or_author_type` (usually names) or a single `author_or_author_type`.
    return _first(row, ("authors", "authors_or_author_type", "author_or_author_type"))


def author_type(row: dict[str, str]) -> str:
    # The author category ("single academic author", "practitioner") drives diversity checks.
    return _first(row, ("author_type", "author_or_author_type", "authors_or_author_type"))


def word_count(text: str) -> int:
    return len(re.findall(r"\b[\w'-]+\b", text))


def content_hash(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def presentation_issues(text: str) -> list[str]:
    """Detect mechanical cues; source fidelity and rhetorical unit need review."""
    issues: list[str] = []
    checks = [
        (r"\ufffd|[\x00-\x08\x0b\x0c\x0e-\x1f\x7f\u200b-\u200f\u202a-\u202e\u2060]", "encoding/control artifact"),
        (r"(?m)^\s*(?:#{1,6}\s|```|[-*+]\s|\d+[.)]\s|\|)", "heading/list/table markup"),
        (r"\*\*|__|`|<[^>]+>|\[[^\]]+\]\([^)]+\)", "inline markup"),
        (r"(?im)^\s*(?:\d+(?:\.\d+)*[.)]?\s+)?(?:abstract|keywords|introduction|background|literature review|theoretical framework|definitions|methods?|methodology|materials and methods|research design|participants|procedures?|measures|materials|instruments?|data (?:collection|analysis|sources)|results|findings|discussion|limitations|implications|conclusions?|references|acknowledge?ments|appendix)\s*[:.]?\s*$", "section heading"),
        (r"(?m)^\s*\d+(?:\.\d+)+\.?\s+\S", "numbered heading"),
        (r"(?i)\b(?:fig(?:ure)?\.?|tab(?:le)?\.?)\s*\d+", "figure/table apparatus"),
        (r"(?i)\bsee (?:section|appendix|supplementary)|\bsection \d|\bin the (?:introduction|results|discussion|methods?|findings) section\b", "cross-reference outside excerpt"),
        (r"(?i)https?://|www\.|\bdoi\b|\bdownloaded (?:by|from)\b|[\w.+-]+@[\w.-]+\.[a-z]{2,}", "source metadata"),
        (r"\bHWD\d+\w*\b|\[sample-id\]|(?:samples|source_artifacts)/", "source identifier"),
        (r"(?m)^\s*\d+\s*$", "page number"),
        (r"\w-\n\w", "unresolved line-end hyphenation"),
    ]
    for pattern, label in checks:
        if re.search(pattern, text):
            issues.append(label)
    clean = canonical_text(text).strip()
    if not clean:
        issues.append("empty prose")
    elif not re.search(r"[.!?][\"'\u2019\u201d)\]]*$", clean):
        issues.append("incomplete final sentence")
    # Any subsection heading ("Data Sources", "Context of the Study") left between paragraphs.
    if any(
        word_count(p) <= 10 and not re.search(r"[.!?:][\"'\u2019\u201d)\]]*$", p)
        for p in clean.split("\n\n")[:-1]
    ):
        issues.append("heading-like short paragraph")
    if word_count(clean) >= 600 and "\n\n" not in clean:
        issues.append("long sample without paragraph breaks; review against source")
    return issues
