#!/usr/bin/env python3
# Purpose: select human-writing samples with recorded coverage diversity.

from __future__ import annotations

import csv
from pathlib import Path

from sample_format import author_type


DIVERSITY_FIELDS = (
    "domain",
    "venue_type",
    "author_type",
    "excerpt_unit",
    "language",
    "formality",
)


def load_sample_profiles(samples_dir: Path, metadata_file: Path | None = None) -> dict[str, dict[str, str]]:
    metadata_file = metadata_file or next(
        (
            candidate
            for candidate in (
                samples_dir.parent / "materializable_metadata.csv",
                samples_dir.parent / "metadata.csv",
            )
            if candidate.exists()
        ),
        None,
    )
    if metadata_file is None:
        raise ValueError("human sample metadata is required for diversity-controlled packets")
    with metadata_file.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    profiles = {
        row.get("sample_id", "").strip(): {**row, "author_type": author_type(row)}
        for row in rows
        if row.get("sample_id", "").strip()
    }
    missing = [path.stem for path in samples_dir.glob("*.txt") if path.stem not in profiles]
    if missing:
        raise ValueError(f"metadata is missing sample IDs: {', '.join(sorted(missing))}")
    return profiles


def diversity_dimensions(paths: list[Path], profiles: dict[str, dict[str, str]]) -> int:
    return sum(
        len(
            {
                profiles[path.stem].get(field, "").strip().lower()
                for path in paths
                if profiles[path.stem].get(field, "").strip()
            }
        )
        >= 2
        for field in DIVERSITY_FIELDS
    )


def select_diverse_humans(
    sample_paths: list[Path],
    profiles: dict[str, dict[str, str]],
    packet_index: int,
    humans_per_packet: int,
    min_diverse_dimensions: int = 2,
) -> list[Path]:
    if len(sample_paths) < humans_per_packet:
        raise ValueError(f"need at least {humans_per_packet} human samples")
    offset = packet_index % len(sample_paths)
    ordered = sample_paths[offset:] + sample_paths[:offset]
    selected: list[Path] = []
    while len(selected) < humans_per_packet:
        best = max(
            (path for path in ordered if path not in selected),
            key=lambda path: (
                sum(
                    bool(profiles[path.stem].get(field, "").strip())
                    and profiles[path.stem].get(field, "").strip().lower()
                    not in {
                        profiles[item.stem].get(field, "").strip().lower()
                        for item in selected
                    }
                    for field in DIVERSITY_FIELDS
                ),
                -ordered.index(path),
            ),
        )
        selected.append(best)
    dimensions = diversity_dimensions(selected, profiles)
    if dimensions < min_diverse_dimensions:
        raise ValueError(
            f"selected human samples cover only {dimensions} diversity dimensions; "
            f"need at least {min_diverse_dimensions}"
        )
    return selected
