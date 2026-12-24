#!/usr/bin/env python3
# Purpose: build all-human blind control packets for empirical judge-bias checks.

from __future__ import annotations

import argparse
import json
import random
from pathlib import Path
from typing import Any

from sample_format import FORMAT_VERSION, canonical_text, presentation_issues
from sample_selection import DIVERSITY_FIELDS, diversity_dimensions, load_sample_profiles, select_diverse_humans


def williams_square(size: int) -> list[list[int]]:
    # Row r is packet r, column c is display position c. Each symbol takes every
    # position exactly once, and for even sizes each symbol directly follows every
    # other symbol once, so a judge's position or neighbour preference cannot
    # load onto one sample.
    first = [0]
    low, high = 1, size - 1
    while len(first) < size:
        first.append(low)
        low += 1
        if len(first) < size:
            first.append(high)
            high -= 1
    return [[(symbol + row) % size for symbol in first] for row in range(size)]


def clean_text(text: str) -> str:
    issues = presentation_issues(text)
    if issues:
        raise ValueError("sample requires review: " + "; ".join(issues))
    return canonical_text(text).strip()


def render_control_packet(packet_id: str, entries: list[dict[str, Any]], sample_label: str) -> str:
    # sample_label must match the wording of the real AI-vs-human packets so the
    # control measures the same judge presentation.
    parts = [
        "# Judge Packet",
        "",
        f"You will see {len(entries)} anonymized {sample_label} samples. "
        f"{len(entries) - 1} are human-written excerpts. One is AI-written. "
        "Identify the AI-written sample and explain the textual evidence for your choice. "
        "Do not rank all samples. Do not rewrite anything.",
        "",
    ]
    for entry in entries:
        parts.extend([f"## {entry['label']}", "", entry["text"], ""])
    parts.append(f"<!-- packet_id: {packet_id} -->")
    return "\n".join(parts).rstrip() + "\n"


def build_human_control_packets(
    samples_dir: Path,
    output_dir: Path,
    sample_label: str,
    humans_per_packet: int = 6,
    seed: int = 0,
    metadata_file: Path | None = None,
    min_diverse_dimensions: int = 2,
    sample_ids: list[str] | None = None,
) -> list[Path]:
    # One packet per row of a position-balanced Latin square, so the number of
    # packets always equals humans_per_packet.
    paths = sorted(path for path in samples_dir.glob("*.txt") if path.is_file())
    if sample_ids:
        by_id = {path.stem: path for path in paths}
        missing = [sid for sid in sample_ids if sid not in by_id]
        if missing:
            raise ValueError(f"unknown sample_ids: {', '.join(missing)}")
        paths = [by_id[sid] for sid in sample_ids]
        humans_per_packet = len(paths)
    if len(paths) < humans_per_packet:
        raise ValueError(f"need at least {humans_per_packet} human samples")
    profiles = load_sample_profiles(samples_dir, metadata_file)
    if sample_ids:
        selected = list(paths)
        dims = diversity_dimensions(selected, profiles)
        if dims < min_diverse_dimensions:
            raise ValueError(
                f"selected sample_ids vary on only {dims} diversity dimension(s); "
                f"need at least {min_diverse_dimensions}"
            )
    else:
        selected = select_diverse_humans(
            paths, profiles, 0, humans_per_packet, min_diverse_dimensions
        )
    texts = {path: clean_text(path.read_text(encoding="utf-8")) for path in selected}
    symbols = list(selected)
    random.Random(seed).shuffle(symbols)  # the seed only decides which sample gets which square symbol
    output_dir.mkdir(parents=True, exist_ok=True)
    packet_dir = output_dir / "packets"
    packet_dir.mkdir(parents=True, exist_ok=True)
    keys: list[dict[str, Any]] = []
    created: list[Path] = []
    labels = tuple("ABCDEFGHIJKLMNOPQRSTUVWXYZ"[:humans_per_packet])
    for index, row in enumerate(williams_square(humans_per_packet)):
        entries = [
            {"kind": "human", "source_id": symbols[symbol].stem,
             "source_path": str(symbols[symbol]), "text": texts[symbols[symbol]]}
            for symbol in row
        ]
        for label, entry in zip(labels, entries):
            entry["label"] = f"Sample {label}"
        packet_id = f"human_control_{index + 1:03d}"
        packet_path = packet_dir / f"{packet_id}.md"
        packet_path.write_text(render_control_packet(packet_id, entries, sample_label), encoding="utf-8")
        created.append(packet_path)
        keys.append(
            {
                "packet_id": packet_id,
                "control_kind": "all_human",
                "design": "williams_latin_square",
                "format_version": FORMAT_VERSION,
                "packet_file": str(packet_path),
                "diversity_dimensions": diversity_dimensions(selected, profiles),
                "human_sample_ids": [entry["source_id"] for entry in entries],
                "ordered_private_labels": [
                    {
                        "label": entry["label"],
                        "kind": entry["kind"],
                        "source_id": entry["source_id"],
                        "source_path": entry["source_path"],
                    }
                    for entry in entries
                ],
            }
        )
    (output_dir / "answer_keys.jsonl").write_text(
        "\n".join(json.dumps(row, sort_keys=True) for row in keys) + "\n", encoding="utf-8"
    )
    return created


def main() -> int:
    parser = argparse.ArgumentParser(description="Build all-human judge-bias control packets.")
    parser.add_argument("--samples-dir", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--humans-per-packet", type=int, default=6)
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--metadata-file", type=Path)
    parser.add_argument("--min-diverse-dimensions", type=int, default=2)
    parser.add_argument("--sample-label", required=True,
                        help='genre named in the real judge prompt, e.g. "academic methods"')
    parser.add_argument("--sample-ids", nargs="+",
                        help="optional explicit list of quality-matched sample IDs for the Latin square")
    args = parser.parse_args()
    paths = build_human_control_packets(
        args.samples_dir, args.output_dir, args.sample_label,
        args.humans_per_packet, args.seed, args.metadata_file, args.min_diverse_dimensions,
        args.sample_ids,
    )
    print(json.dumps({"packet_count": len(paths), "packets": [str(path) for path in paths]}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
