#!/usr/bin/env python3
# Tests scripts/build_human_control_packets.py and evaluate_human_control.py: all-human control
# construction (position-balanced Williams Latin square), diversity selection, label requirement,
# and empirical uniformity evaluation with design-balance and position-bias checks.

import json
import subprocess
import sys
from collections import Counter
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from build_human_control_packets import build_human_control_packets, williams_square  # noqa: E402
from evaluate_human_control import evaluate_control  # noqa: E402

LABEL = "academic methods"


def prose(words=35, paragraphs=20):
    return "\n\n".join(" ".join(["evidence"] * words) + "." for _ in range(paragraphs)) + "\n"


def make_pool(root: Path, count=6, homogeneous=False):
    samples = root / "samples"
    samples.mkdir()
    rows = ["sample_id,domain,venue_type,author_or_author_type,excerpt_unit,language,formality"]
    for index in range(count):
        sample_id = f"HWD{index + 1:03d}"
        (samples / f"{sample_id}.txt").write_text(prose(), encoding="utf-8")
        if homogeneous:
            rows.append(f"{sample_id},same,same,same,methods,en,formal")
        else:
            rows.append(f"{sample_id},domain{index % 3},venue{index % 3},author{index % 2},methods,en,formal")
    (root / "metadata.csv").write_text("\n".join(rows) + "\n", encoding="utf-8")
    return samples


def load_keys(output: Path):
    return [json.loads(line) for line in (output / "answer_keys.jsonl").read_text().splitlines()]


def write_results(path: Path, rows):
    path.write_text("\n".join(json.dumps(row) for row in rows) + "\n")
    return path


def build(tmp_path, **kwargs):
    output = tmp_path / "control"
    build_human_control_packets(make_pool(tmp_path), output, LABEL, **kwargs)
    return output, load_keys(output)


def choose(keys, picker, repeats=6):
    # picker(key) -> index of the chosen entry in that packet's display order
    return [{"packet_id": key["packet_id"], "chosen_sample": key["ordered_private_labels"][picker(key)]["label"]}
            for key in keys for _ in range(repeats)]


@pytest.mark.parametrize("size", [2, 4, 6, 8])
def test_williams_square_balances_positions_and_neighbours(size):
    square = williams_square(size)
    assert all(sorted(row) == list(range(size)) for row in square)
    assert all(sorted(column) == list(range(size)) for column in zip(*square))
    pairs = Counter((row[i], row[i + 1]) for row in square for i in range(size - 1))
    assert set(pairs.values()) == {1} and len(pairs) == size * (size - 1)


def test_control_is_one_packet_per_position_and_each_source_fills_each_position_once(tmp_path):
    output, keys = build(tmp_path)
    assert len(keys) == 6
    assert all(key["design"] == "williams_latin_square" for key in keys)
    assert f"anonymized {LABEL} samples" in Path(keys[0]["packet_file"]).read_text()
    assert all(key["diversity_dimensions"] >= 2 for key in keys)
    placements = Counter((entry["source_id"], entry["label"]) for key in keys for entry in key["ordered_private_labels"])
    assert len(placements) == 36 and set(placements.values()) == {1}


def test_seed_changes_assignment_but_not_balance(tmp_path):
    orders = []
    for seed in (0, 1):
        (tmp_path / str(seed)).mkdir()
        _, keys = build(tmp_path / str(seed), seed=seed)
        placements = Counter((e["source_id"], e["label"]) for key in keys for e in key["ordered_private_labels"])
        assert set(placements.values()) == {1}
        orders.append([key["human_sample_ids"] for key in keys])
    assert orders[0] != orders[1]


def test_position_only_bias_passes_source_test_and_is_reported(tmp_path):
    # A judge that always picks the last sample: balanced design spreads the picks evenly.
    output, keys = build(tmp_path)
    report = evaluate_control(output / "answer_keys.jsonl",
                              write_results(tmp_path / "r.jsonl", choose(keys, lambda key: 5)))
    assert report["selection_counts"] == {f"HWD{index:03d}": 6 for index in range(1, 7)}
    assert report["ready"] is True
    assert report["position_bias_detected"] is True


def test_source_bias_fails(tmp_path):
    output, keys = build(tmp_path)
    target = keys[0]["human_sample_ids"][0]
    results = choose(keys, lambda key: key["human_sample_ids"].index(target))
    report = evaluate_control(output / "answer_keys.jsonl", write_results(tmp_path / "r.jsonl", results))
    assert report["ready"] is False
    assert report["chi_square"] > report["chi_square_critical_p05"]
    assert report["degrees_of_freedom"] == 5


def test_unbalanced_design_is_not_ready_even_with_uniform_picks(tmp_path):
    output, keys = build(tmp_path)
    for key in keys:  # the same display order in every packet
        key["ordered_private_labels"] = sorted(key["ordered_private_labels"], key=lambda entry: entry["source_id"])
        for label, entry in zip("ABCDEF", key["ordered_private_labels"]):
            entry["label"] = f"Sample {label}"
    (output / "answer_keys.jsonl").write_text("\n".join(json.dumps(key) for key in keys) + "\n")
    results = [{"packet_id": key["packet_id"], "chosen_sample": f"Sample {label}"} for key in keys for label in "ABCDEF"]
    report = evaluate_control(output / "answer_keys.jsonl", write_results(tmp_path / "r.jsonl", results))
    assert report["position_balanced_design"] is False
    assert report["ready"] is False


def test_unequal_decisions_per_packet_is_not_ready(tmp_path):
    output, keys = build(tmp_path)
    results = choose(keys, lambda key: 0) + choose(keys[:1], lambda key: 1, repeats=6)
    report = evaluate_control(output / "answer_keys.jsonl", write_results(tmp_path / "r.jsonl", results))
    assert report["packets_equally_judged"] is False
    assert report["ready"] is False


def test_control_with_too_few_decisions_is_not_ready(tmp_path):
    output, keys = build(tmp_path)
    report = evaluate_control(output / "answer_keys.jsonl",
                              write_results(tmp_path / "r.jsonl", choose(keys, lambda key: 0, repeats=1)))
    assert report["decision_count"] == 6
    assert report["ready"] is False


def test_control_rejects_homogeneous_pool(tmp_path):
    samples = make_pool(tmp_path, homogeneous=True)
    with pytest.raises(ValueError, match="diversity dimensions"):
        build_human_control_packets(samples, tmp_path / "control", LABEL)


def test_control_rejects_too_few_samples(tmp_path):
    with pytest.raises(ValueError, match="at least 6"):
        build_human_control_packets(make_pool(tmp_path, count=5), tmp_path / "control", LABEL)


def test_control_cli_requires_sample_label_and_has_no_packet_count(tmp_path):
    samples = make_pool(tmp_path)
    script = ROOT / "scripts/build_human_control_packets.py"
    result = subprocess.run([sys.executable, str(script), "--samples-dir", str(samples),
                             "--output-dir", str(tmp_path / "control")], capture_output=True, text=True)
    assert result.returncode != 0
    assert "--sample-label" in result.stderr
    result = subprocess.run([sys.executable, str(script), "--samples-dir", str(samples), "--output-dir",
                             str(tmp_path / "control"), "--sample-label", LABEL, "--packet-count", "5"],
                            capture_output=True, text=True)
    assert result.returncode != 0


def build_skewed_results(keys, target_counts, confidence="low"):
    # Distribute target_counts (dict[source_id, int]) evenly across packets (sum/6 per packet).
    sources = sorted(target_counts)
    pool = [sid for sid in sources for _ in range(target_counts[sid])]
    rows = []
    for idx, sid in enumerate(pool):
        key = keys[idx % len(keys)]
        label = next(e["label"] for e in key["ordered_private_labels"] if e["source_id"] == sid)
        rows.append({"packet_id": key["packet_id"], "chosen_sample": label, "confidence": confidence})
    return rows


def test_low_confidence_calibrated_passes_despite_chi_square_skew(tmp_path):
    output, keys = build(tmp_path)
    sids = sorted(keys[0]["human_sample_ids"])
    # 13, 8, 6, 2, 1, 0 -> chi_square = 24.8 > 11.07, max=43.3% < 50%, 5/6 sources, 100% low confidence
    counts = dict(zip(sids, [13, 8, 6, 2, 1, 0]))
    report = evaluate_control(output / "answer_keys.jsonl",
                              write_results(tmp_path / "r.jsonl", build_skewed_results(keys, counts, "low")))
    assert report["ready"] is True
    assert report["readiness_tier"] == "low_confidence_calibrated"
    assert report["low_confidence_rate"] == 1.0
    assert report["high_confidence_count"] == 0


def test_low_confidence_calibrated_rejects_majority_outlier(tmp_path):
    output, keys = build(tmp_path)
    sids = sorted(keys[0]["human_sample_ids"])
    # 15/30 = 50% majority outlier -> fails even at 100% low confidence
    counts = dict(zip(sids, [15, 6, 5, 4, 0, 0]))
    report = evaluate_control(output / "answer_keys.jsonl",
                              write_results(tmp_path / "r.jsonl", build_skewed_results(keys, counts, "low")))
    assert report["ready"] is False
    assert report["readiness_tier"] == "failed"


def test_low_confidence_calibrated_rejects_narrow_spread(tmp_path):
    output, keys = build(tmp_path)
    sids = sorted(keys[0]["human_sample_ids"])
    # Only 3/6 sources selected (< 4 required) -> fails
    counts = dict(zip(sids, [12, 10, 8, 0, 0, 0]))
    report = evaluate_control(output / "answer_keys.jsonl",
                              write_results(tmp_path / "r.jsonl", build_skewed_results(keys, counts, "low")))
    assert report["ready"] is False
    assert report["readiness_tier"] == "failed"


def test_high_confidence_false_positive_fails_even_if_uniform(tmp_path):
    output, keys = build(tmp_path)
    rows = [{"packet_id": key["packet_id"], "chosen_sample": key["ordered_private_labels"][5]["label"],
             "confidence": "high" if i == 0 else "low"}
            for i, key in enumerate(keys) for _ in range(5)]
    report = evaluate_control(output / "answer_keys.jsonl", write_results(tmp_path / "r.jsonl", rows))
    assert report["chi_square"] <= report["chi_square_critical_p05"]
    assert report["high_confidence_count"] == 5
    assert report["ready"] is False
    assert report["readiness_tier"] == "failed"


def test_low_confidence_rate_below_threshold_fails(tmp_path):
    output, keys = build(tmp_path)
    sids = sorted(keys[0]["human_sample_ids"])
    counts = dict(zip(sids, [13, 8, 6, 2, 1, 0]))
    rows = build_skewed_results(keys, counts, "low")
    for row in rows[:4]:  # 26/30 = 86.7% < 90%
        row["confidence"] = "medium"
    report = evaluate_control(output / "answer_keys.jsonl", write_results(tmp_path / "r.jsonl", rows))
    assert report["ready"] is False
    assert report["readiness_tier"] == "failed"


def test_invalid_confidence_value_is_flagged(tmp_path):
    output, keys = build(tmp_path)
    rows = [{"packet_id": key["packet_id"], "chosen_sample": key["ordered_private_labels"][0]["label"],
             "confidence": "certain"} for key in keys for _ in range(5)]
    report = evaluate_control(output / "answer_keys.jsonl", write_results(tmp_path / "r.jsonl", rows))
    assert report["ready"] is False
    assert report["invalid_results"]
