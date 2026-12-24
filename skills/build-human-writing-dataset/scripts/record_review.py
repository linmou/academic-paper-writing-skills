#!/usr/bin/env python3
# Record that samples were checked against their sources: canonical text, word count, cues and review hash in the extraction log.
"""Usage: record_review.py DATASET_DIR (--ids ID [ID ...] | --all) [--note TEXT]

Run only after a person or agent has compared each named sample with its
source. The hash records *which* text was reviewed; it does not perform the
review. Editing a sample afterwards invalidates the hash, so rerun this and the
validator after every edit.

Samples with remaining presentation issues or source-metadata leaks (the
validator's own checks) are refused, so a hash is never
recorded for text the validator would reject. Existing log fields (section,
cues, notes) are kept; a missing log row is created from the artifact manifest.
"""

from __future__ import annotations

import argparse
import csv
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from extract_samples import (  # noqa: E402
    SAMPLE_LOG_FIELDS, artifact_path_from_row, cue, default_metadata_file, read_csv,
)
from sample_format import FORMAT_VERSION, canonical_text, content_hash, presentation_issues, word_count  # noqa: E402
from validate_dataset_ready import blind_sample_leaks  # noqa: E402


def record(root: Path, ids: list[str], note: str) -> list[str]:
    log_path = root / "sample_extraction_log.csv"
    log = {row["sample_id"]: row for row in read_csv(log_path)} if log_path.exists() else {}
    manifest_path = root / "local_artifact_manifest.csv"
    manifest = {row["sample_id"]: row for row in read_csv(manifest_path)} if manifest_path.exists() else {}
    metadata_path = default_metadata_file(root)
    metadata = {row["sample_id"]: row for row in read_csv(metadata_path)} if metadata_path.exists() else {}
    problems: list[str] = []
    for sample_id in ids:
        sample = root / "samples" / f"{sample_id}.txt"
        if not sample.exists():
            problems.append(f"{sample_id}: missing {sample.relative_to(root)}")
            continue
        text = canonical_text(sample.read_text(encoding="utf-8"))
        # Same mechanical checks as validate_dataset_ready, so no hash is recorded for text it rejects.
        issues = presentation_issues(text) + blind_sample_leaks(text, metadata.get(sample_id, {}))
        if issues:
            problems.append(f"{sample_id}: repair first ({', '.join(issues)})")
            continue
        sample.write_text(text, encoding="utf-8")
        row = log.get(sample_id) or {
            "sample_id": sample_id,
            "sample_file": f"samples/{sample_id}.txt",
            "source_artifact": str(artifact_path_from_row(manifest[sample_id])) if sample_id in manifest else "",
            "section_name": "manual selection",
            "target_word_range": metadata.get(sample_id, {}).get("target_length_words", ""),
            "notes": "",
        }
        row.update({
            "start_cue": row.get("start_cue") or cue(text, end=False),
            "end_cue": row.get("end_cue") or cue(text, end=True),
            "word_count": str(word_count(text)),
            "extraction_date": date.today().isoformat(),
            "extraction_status": "source_reviewed",
            "notes": "; ".join(part for part in (row.get("notes", ""), note) if part),
            "reviewed_sha256": content_hash(text),
            "format_version": FORMAT_VERSION,
        })
        log[sample_id] = row
    with log_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=SAMPLE_LOG_FIELDS, extrasaction="ignore")
        writer.writeheader()
        for key in sorted(log):
            writer.writerow({field: log[key].get(field, "") for field in SAMPLE_LOG_FIELDS})
    return problems


def main() -> int:
    parser = argparse.ArgumentParser(description="Record source review of sample files.")
    parser.add_argument("dataset_dir", type=Path)
    target = parser.add_mutually_exclusive_group(required=True)
    target.add_argument("--ids", nargs="+")
    target.add_argument("--all", action="store_true")
    parser.add_argument("--note", default="", help="what was checked or repaired, e.g. 'removed Table 2 reference'")
    args = parser.parse_args()
    root = args.dataset_dir
    ids = args.ids or sorted(path.stem for path in (root / "samples").glob("*.txt"))
    problems = record(root, ids, args.note)
    for problem in problems:
        print(f"NOT RECORDED {problem}")
    print(f"recorded {len(ids) - len(problems)} of {len(ids)} samples as source_reviewed")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
