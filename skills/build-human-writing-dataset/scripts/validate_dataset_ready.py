#!/usr/bin/env python3
# Validate that a human-writing dataset has directly usable sample text files.

import argparse
import csv
import re
import sys
from pathlib import Path

from sample_format import FORMAT_VERSION, author_names, canonical_text, content_hash, presentation_issues


def word_count(text: str) -> int:
    return len(re.findall(r"\b[\w'-]+\b", text))


def normalized_space(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip().lower()


def author_tokens(value: str) -> list[str]:
    tokens = re.findall(r"[A-Z][A-Za-z'-]{2,}", value)
    ignored = {"The", "And", "Et", "Al"}
    return [token.lower() for token in tokens if token not in ignored]


def blind_sample_leaks(text: str, row: dict[str, str]) -> list[str]:
    checks = [
        (r"https?://", "URL"),
        (r"\bwww\.", "URL"),
        (r"\bdoi\b", "DOI"),
        (r"\bdx\.doi\.org\b", "DOI URL"),
        (r"\bdoi\.org\b", "DOI URL"),
        (r"\bissn\b", "ISSN"),
        (r"\bcreative commons\b", "license boilerplate"),
        (r"\bcopyright\b", "copyright boilerplate"),
        (r"\bpublication date\b", "publication metadata"),
        (r"\bpublished in\b", "publisher metadata"),
        (r"\bcorrespondence\b", "correspondence metadata"),
        (r"\breceived\s*:", "received metadata"),
        (r"\baccepted\s*:", "accepted metadata"),
        (r"\bkeywords?\s*:", "keyword metadata"),
        (r"\bimpact factor\b", "publisher metric"),
        (r"\bcitescore\b", "publisher metric"),
        (r"\breview article\b", "article-type metadata"),
        (r"\boriginal research article\b", "article-type metadata"),
        (r"\bpaper title here\b", "template metadata"),
        (r"\bdo not touch this during review process\b", "template metadata"),
        (r"^table\s+\d+\b", "table block"),
        (r"^figure\s+\d+\b", "figure block"),
        (r"^fig\.\s*\d+\b", "figure block"),
    ]
    text_norm = normalized_space(text)
    findings = [label for pattern, label in checks if re.search(pattern, text_norm)]
    title = normalized_space(row.get("source_title", ""))
    authors = author_tokens(author_names(row))
    head = text_norm[:800]
    if title and title[:40] in head and sum(1 for author in authors if author in head) >= 2:
        findings.append("source title/author block")
    if (
        sum(1 for author in authors if author in head) >= 2
        and re.search(r"\buniversity\b|\binstitute\b|\bcollege\b", head)
    ):
        findings.append("source author/affiliation block")
    if (
        sum(1 for author in authors if author in head[:300]) >= 1
        and re.search(r"\buniversity\b|\binstitute\b|\bcollege\b", head[:300])
    ):
        findings.append("source author/affiliation block")
    return findings


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def validate_dataset(root: Path, min_words: int | None = None) -> list[str]:
    metadata = root / "materializable_metadata.csv"
    if not metadata.exists():
        metadata = root / "metadata.csv"
    if not metadata.exists():
        return ["missing metadata.csv or materializable_metadata.csv"]

    rows = read_csv(metadata)
    if not rows:
        return [f"no rows in {metadata.name}"]

    samples_dir = root / "samples"
    if not samples_dir.exists():
        return ["missing samples/ directory"]

    extraction_log = root / "sample_extraction_log.csv"
    if not extraction_log.exists():
        return ["missing sample_extraction_log.csv"]

    log_rows = read_csv(extraction_log)
    log_by_id = {row.get("sample_id", ""): row for row in log_rows}

    failures: list[str] = []
    for row in rows:
        sample_id = row.get("sample_id", "").strip()
        if not sample_id:
            failures.append("metadata row with empty sample_id")
            continue

        sample_file = samples_dir / f"{sample_id}.txt"
        if not sample_file.exists():
            failures.append(f"{sample_id}: missing {sample_file.relative_to(root)}")
            continue

        try:
            text = sample_file.read_bytes().decode("utf-8")
        except UnicodeError:
            failures.append(f"{sample_id}: invalid UTF-8")
            continue
        if text != canonical_text(text):
            failures.append(f"{sample_id}: sample does not use {FORMAT_VERSION} format")
        failures.extend(f"{sample_id}: {issue}" for issue in presentation_issues(text))
        count = word_count(text)
        target = row.get("target_length_words") or row.get("approx_length") or ""
        match = re.fullmatch(r"\s*(\d+)\s*-\s*(\d+)\s*", target)
        if not match:
            failures.append(f"{sample_id}: explicit target_length_words min-max range required")
            continue
        lower_bound, upper_bound = map(int, match.groups())
        if not 0 < lower_bound <= upper_bound:
            failures.append(f"{sample_id}: invalid word range")
            continue
        if min_words is not None:
            lower_bound = max(lower_bound, min_words)

        if count < lower_bound:
            failures.append(f"{sample_id}: {count} words below minimum {lower_bound}")
        if count > upper_bound:
            failures.append(f"{sample_id}: {count} words above maximum {upper_bound}")
        if sample_id not in log_by_id:
            failures.append(f"{sample_id}: missing extraction log row")
        else:
            log = log_by_id[sample_id]
            if (log.get("extraction_status") != "source_reviewed"
                    or log.get("reviewed_sha256") != content_hash(text)
                    or log.get("format_version") != FORMAT_VERSION):
                failures.append(f"{sample_id}: current sample requires source review and matching SHA-256")
            if log.get("word_count") != str(count):
                failures.append(f"{sample_id}: stale extraction word count")
        leaks = blind_sample_leaks(text, row)
        if leaks:
            failures.append(
                f"{sample_id}: sample leaks non-text judgment metadata ({', '.join(leaks)})"
            )

    ids = [row.get("sample_id", "") for row in rows]
    if len(set(ids)) != len(ids):
        failures.append("duplicate metadata sample IDs")
    if len(log_by_id) != len(log_rows):
        failures.append("duplicate extraction log sample IDs")
    if {p.stem for p in samples_dir.glob('*.txt')} != set(ids):
        failures.append("sample files and metadata IDs differ")
    return failures


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate human-writing dataset readiness.")
    parser.add_argument("dataset_dir", type=Path)
    parser.add_argument("--min-words", type=int)
    args = parser.parse_args()
    failures = validate_dataset(args.dataset_dir, args.min_words)
    if failures:
        print("FAIL: dataset is not directly usable")
        for failure in failures:
            print(f"- {failure}")
        return 1

    print("PASS: canonical samples, source-review hashes, length bounds and leakage checks validated")
    return 0


if __name__ == "__main__":
    sys.exit(main())
