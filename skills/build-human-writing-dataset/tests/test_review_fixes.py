#!/usr/bin/env python3
# Tests the 2026-10-26 review fixes in scripts/extract_samples.py, sample_format.py, sample_selection.py,
# validate_dataset_ready.py, record_review.py and evaluate_human_control.py: --ids/--overwrite safety,
# author names vs author type, numbered-line heading false positives, manual span length bound,
# configurable control size, and leak checks before recording a review.

import csv
import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from evaluate_human_control import evaluate_control  # noqa: E402
from extract_samples import SampleTask, body_paragraphs, build_manual_passage  # noqa: E402
from record_review import record  # noqa: E402
from sample_format import author_names, author_type  # noqa: E402
from sample_selection import load_sample_profiles  # noqa: E402
from validate_dataset_ready import blind_sample_leaks  # noqa: E402

EXTRACT = ROOT / "scripts/extract_samples.py"


def html_dataset(tmp_path, ids=("HWD001", "HWD002")):
    (tmp_path / "metadata.csv").write_text(
        "sample_id,target_length_words,excerpt_unit\n" + "".join(f"{i},20-400,methods\n" for i in ids))
    rows = ["sample_id,selected_local_artifact,artifact_kind,start_cue,end_cue"]
    for n, i in enumerate(ids):
        marker = ["Alpha", "Beta", "Gamma"][n]  # sample ids themselves would trip the leak check
        (tmp_path / f"{i}.html").write_text(
            "<h2>Methods</h2>" + "".join(f"<p>{marker} data {'data ' * 30}end.</p>" for _ in range(3)))
        rows.append(f"{i},{i}.html,html,,")
    (tmp_path / "local_artifact_manifest.csv").write_text("\n".join(rows) + "\n")


def run(tmp_path, *args):
    return subprocess.run([sys.executable, str(EXTRACT), str(tmp_path), *args], capture_output=True, text=True)


# Finding 1: --overwrite is per-row and beats --resume.
def test_overwrite_without_ids_is_refused(tmp_path):
    html_dataset(tmp_path)
    result = run(tmp_path, "--overwrite")
    assert result.returncode != 0 and "--overwrite requires --ids" in result.stderr


def test_ids_overwrite_recuts_only_named_row_and_keeps_reviewed_sample(tmp_path):
    html_dataset(tmp_path)
    assert run(tmp_path).returncode == 0
    reviewed = tmp_path / "samples/HWD002.txt"
    reviewed.write_text("Hand repaired and reviewed.\n")
    first = tmp_path / "samples/HWD001.txt"
    first.write_text("stale draft\n")
    result = run(tmp_path, "--resume", "--ids", "HWD001", "--overwrite")
    assert result.returncode == 0, result.stdout + result.stderr
    assert first.read_text().startswith("Alpha data")  # overwrite beat resume
    assert reviewed.read_text() == "Hand repaired and reviewed.\n"
    ids = [row["sample_id"] for row in csv.DictReader((tmp_path / "sample_extraction_log.csv").open())]
    assert ids == ["HWD001", "HWD002"]


def test_unknown_id_fails(tmp_path):
    html_dataset(tmp_path)
    result = run(tmp_path, "--ids", "HWD999")
    assert result.returncode != 0 and "HWD999" in result.stderr


# Finding 2: names drive leak checks, type drives diversity; legacy columns still work.
@pytest.mark.parametrize("row,names,kind", [
    ({"authors": "Kim and Klassen", "author_type": "academic team"}, "Kim and Klassen", "academic team"),
    ({"authors_or_author_type": "Kim and Klassen", "author_or_author_type": "academic team"},
     "Kim and Klassen", "academic team"),
    ({"author_or_author_type": "Kim and Klassen"}, "Kim and Klassen", "Kim and Klassen"),
    ({}, "", ""),
])
def test_author_names_and_type_resolution(row, names, kind):
    assert author_names(row) == names and author_type(row) == kind


@pytest.mark.parametrize("column", ["authors", "authors_or_author_type", "author_or_author_type"])
def test_leak_check_sees_author_names_in_any_supported_column(column):
    text = "Kim and Klassen, University of York, examined teachers. " * 3
    assert "source author/affiliation block" in blind_sample_leaks(text, {column: "Kim and Klassen"})


def test_diversity_profile_uses_author_type_not_names(tmp_path):
    (tmp_path / "samples").mkdir()
    (tmp_path / "samples/HWD001.txt").write_text("x.\n")
    (tmp_path / "metadata.csv").write_text(
        "sample_id,authors_or_author_type,author_or_author_type\nHWD001,Kim and Klassen,academic team\n")
    assert load_sample_profiles(tmp_path / "samples")["HWD001"]["author_type"] == "academic team"


# Finding 3: a full-width body line starting with a number and a capital is not a heading.
def test_body_line_starting_with_year_is_kept():
    lines = (["Data " + "data " * 11 + "as noted by Kim (", "2016) Teachers in rural schools and towns",
              "reported data data data data data data data data end."]
             + ["Data " + "data " * 11] * 6 + ["data end."])
    paragraphs, headings, _ = body_paragraphs(lines, set(), set())
    assert headings == 0 and "2016) Teachers in rural schools" in " ".join(paragraphs)


def test_short_numbered_heading_is_still_dropped():
    lines = ["Data " + "data " * 11 + "end of a sentence.", "2.1 Participants"] + ["Data " + "data " * 11] * 4 + ["data end."]
    _, headings, _ = body_paragraphs(lines, set(), set())
    assert headings == 1


# Finding 4: a manual span far beyond the target range is an error, not a silent cut.
def test_overlong_manual_span_raises():
    source = "Start here " + "word " * 500 + "finish now."
    task = SampleTask("HWD001", Path("x.html"), "html", 10, 100, "methods", "", "", "Start here", "finish now.", "")
    with pytest.raises(ValueError, match="over 3x"):
        build_manual_passage(source, task)


# Finding 6: control size is configurable and df follows it.
def five_source_key(tmp_path):
    # Five rotated packets (each source in each position once), judged once per position.
    keys = [{"packet_id": f"p{n}", "ordered_private_labels": [
        {"label": f"Sample {c}", "kind": "human", "source_id": f"S{(i + n) % 5}", "source_path": ""}
        for i, c in enumerate("ABCDE")]} for n in range(5)]
    (tmp_path / "keys.jsonl").write_text("\n".join(json.dumps(k) for k in keys) + "\n")
    results = [{"packet_id": f"p{n}", "chosen_sample": f"Sample {c}"} for n in range(5) for c in "ABCDE" for _ in range(2)]
    (tmp_path / "results.jsonl").write_text("\n".join(json.dumps(r) for r in results) + "\n")
    return tmp_path / "keys.jsonl", tmp_path / "results.jsonl"


def test_five_source_control_passes_with_matching_expected_sources(tmp_path):
    report = evaluate_control(*five_source_key(tmp_path), expected_sources=5)
    assert report["ready"] is True and report["degrees_of_freedom"] == 4
    assert report["chi_square_critical_p05"] == 9.488


def test_five_source_control_fails_against_default_six(tmp_path):
    assert evaluate_control(*five_source_key(tmp_path))["ready"] is False


@pytest.mark.parametrize("value", [1, 17])
def test_unsupported_expected_sources_raise(tmp_path, value):
    with pytest.raises(ValueError, match="expected_sources"):
        evaluate_control(*five_source_key(tmp_path), expected_sources=value)


# Finding 7: record_review applies the validator's leak checks before hashing.
def test_record_review_refuses_author_affiliation_leak(tmp_path):
    (tmp_path / "samples").mkdir()
    (tmp_path / "samples/HWD001.txt").write_text("Kim and Klassen, University of York, examined teachers.\n")
    (tmp_path / "metadata.csv").write_text("sample_id,target_length_words,authors\nHWD001,5-900,Kim and Klassen\n")
    problems = record(tmp_path, ["HWD001"], "")
    assert problems and "author/affiliation" in problems[0]
    assert list(csv.DictReader((tmp_path / "sample_extraction_log.csv").open())) == []
