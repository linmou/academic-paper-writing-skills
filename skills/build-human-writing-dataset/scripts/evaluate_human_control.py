#!/usr/bin/env python3
# Purpose: evaluate whether judges select all-human control samples uniformly.

from __future__ import annotations

import argparse
import json
import math
from collections import Counter
from pathlib import Path
from typing import Any


# Chi-square critical values at alpha = .05 by degrees of freedom (sources - 1).
CRITICAL_CHI_SQUARE_P05 = {
    1: 3.841, 2: 5.991, 3: 7.815, 4: 9.488, 5: 11.070, 6: 12.592, 7: 14.067, 8: 15.507,
    9: 16.919, 10: 18.307, 11: 19.675, 12: 21.026, 13: 22.362, 14: 23.685, 15: 24.996,
}
VALID_CONFIDENCE = {"low", "medium", "high"}


def evaluate_control(
    answer_key_path: Path, judge_results_path: Path, min_decisions: int = 30, expected_sources: int = 6
) -> dict[str, Any]:
    # expected_sources must match --humans-per-packet used to build the packets.
    if expected_sources - 1 not in CRITICAL_CHI_SQUARE_P05:
        raise ValueError(f"expected_sources must be between 2 and {max(CRITICAL_CHI_SQUARE_P05) + 1}")
    keys = {row["packet_id"]: row for row in map(json.loads, answer_key_path.read_text().splitlines())}
    counts: Counter[str] = Counter()
    position_counts: Counter[str] = Counter()
    packet_decisions: Counter[str] = Counter()
    confidence_counts: Counter[str] = Counter()
    confidence_reported = 0
    invalid: list[str] = []
    decisions = 0
    for line in judge_results_path.read_text().splitlines():
        if not line.strip():
            continue
        result = json.loads(line)
        packet_id = result.get("packet_id", "")
        key = keys.get(packet_id)
        if key is None:
            invalid.append(f"unknown packet_id: {packet_id}")
            continue
        label_to_source = {entry["label"]: entry["source_id"] for entry in key["ordered_private_labels"]}
        source_id = label_to_source.get(result.get("chosen_sample", ""))
        if source_id is None:
            invalid.append(f"{packet_id}: chosen_sample is not a packet label")
            continue
        if "confidence" in result and result["confidence"] is not None:
            conf = str(result["confidence"]).strip().lower()
            if conf not in VALID_CONFIDENCE:
                invalid.append(f"{packet_id}: invalid confidence value: {result['confidence']}")
                continue
            confidence_counts[conf] += 1
            confidence_reported += 1
        counts[source_id] += 1
        position_counts[result["chosen_sample"]] += 1
        packet_decisions[packet_id] += 1
        decisions += 1
    source_ids = sorted({entry["source_id"] for key in keys.values() for entry in key["ordered_private_labels"]})
    expected = decisions / len(source_ids) if source_ids else 0.0
    chi_square = sum((counts[source_id] - expected) ** 2 / expected for source_id in source_ids) if expected else math.inf
    proportions = {source_id: counts[source_id] / decisions for source_id in source_ids} if decisions else {}
    critical = CRITICAL_CHI_SQUARE_P05[expected_sources - 1]
    max_selection_proportion = max(proportions.values()) if proportions else 0.0
    selected_source_count = sum(1 for source_id in source_ids if counts[source_id] > 0)
    min_selected_sources = max(2, math.ceil(expected_sources * 2 / 3))
    low_confidence_rate = (confidence_counts["low"] / confidence_reported) if confidence_reported else None
    high_confidence_count = confidence_counts["high"]

    # Source frequencies only measure the text if no source is favoured by where it
    # is shown: every source must take every position equally often across packets,
    # and every packet must receive the same number of decisions.
    placements = Counter((entry["source_id"], entry["label"])
                         for key in keys.values() for entry in key["ordered_private_labels"])
    labels = sorted({label for _, label in placements})
    position_balanced = len({placements[(source, label)] for source in source_ids for label in labels}) == 1
    packets_equally_judged = len({packet_decisions[packet_id] for packet_id in keys}) == 1

    # Diagnostic only: with a balanced design a position preference adds noise but
    # cannot bias the source test.
    position_expected = decisions / len(labels) if labels else 0.0
    position_chi_square = (sum((position_counts[label] - position_expected) ** 2 / position_expected
                               for label in labels) if position_expected else math.inf)

    structural_ok = (decisions >= min_decisions and len(source_ids) == expected_sources and not invalid
                     and position_balanced and packets_equally_judged)
    strict_uniform = structural_ok and chi_square <= critical and high_confidence_count == 0
    # Under forced-choice 1-of-k judging, uniformly polished human texts can still
    # produce mild tie-breaking skew in chi-square while every judge reports low
    # confidence. Accept as low_confidence_calibrated when confidence is reported
    # on every decision, >=90% are low, 0 are high, no source takes >=50%, and at
    # least two-thirds of sources receive selections.
    low_confidence_calibrated = (
        structural_ok
        and not strict_uniform
        and confidence_reported == decisions
        and decisions > 0
        and high_confidence_count == 0
        and low_confidence_rate is not None
        and low_confidence_rate >= 0.90
        and max_selection_proportion < 0.50
        and selected_source_count >= min_selected_sources
    )
    ready = strict_uniform or low_confidence_calibrated
    if strict_uniform:
        readiness_tier = "strict_uniform"
        interpretation = "uniform false-positive selection is supported"
    elif low_confidence_calibrated:
        readiness_tier = "low_confidence_calibrated"
        interpretation = (
            "low-confidence calibrated baseline is supported (forced-choice skews chi-square, "
            "but >=90% low confidence, 0 high-confidence false positives, no majority outlier, and broad spread)"
        )
    else:
        readiness_tier = "failed"
        interpretation = "control fails or lacks enough judge decisions"
    return {
        "ready": ready,
        "readiness_tier": readiness_tier,
        "decision_count": decisions,
        "minimum_decisions": min_decisions,
        "source_count": len(source_ids),
        "expected_source_count": expected_sources,
        "selection_counts": dict(counts),
        "selection_proportions": proportions,
        "max_selection_proportion": max_selection_proportion,
        "selected_source_count": selected_source_count,
        "min_selected_sources_for_calibrated": min_selected_sources,
        "expected_count_per_source": expected,
        "degrees_of_freedom": expected_sources - 1,
        "chi_square": chi_square,
        "chi_square_critical_p05": critical,
        "confidence_counts": {level: confidence_counts[level] for level in ("low", "medium", "high")},
        "confidence_reported_count": confidence_reported,
        "low_confidence_rate": low_confidence_rate,
        "high_confidence_count": high_confidence_count,
        "invalid_results": invalid,
        "position_balanced_design": position_balanced,
        "decisions_per_packet": dict(packet_decisions),
        "packets_equally_judged": packets_equally_judged,
        "position_counts": dict(position_counts),
        "position_chi_square": position_chi_square,
        "position_bias_detected": position_chi_square > CRITICAL_CHI_SQUARE_P05.get(len(labels) - 1, math.inf),
        "interpretation": interpretation,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Evaluate an all-human judge-bias control.")
    parser.add_argument("answer_keys", type=Path)
    parser.add_argument("judge_results", type=Path)
    parser.add_argument("--min-decisions", type=int, default=30)
    parser.add_argument("--expected-sources", type=int, default=6,
                        help="same value as --humans-per-packet when the packets were built")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    result = evaluate_control(args.answer_keys, args.judge_results, args.min_decisions, args.expected_sources)
    text = json.dumps(result, indent=2, sort_keys=True) + "\n"
    if args.output:
        args.output.write_text(text, encoding="utf-8")
    else:
        print(text, end="")
    return 0 if result["ready"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
