#!/usr/bin/env python3
# Tests scripts/extract_samples.py manual span mode and scripts/record_review.py: cue matching,
# multi-piece column restoration, error cases, verbatim cue logging, and review-hash recording.

import csv
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from extract_samples import SampleTask, build_manual_passage, process_task  # noqa: E402
from record_review import record  # noqa: E402
from sample_format import content_hash  # noqa: E402
from validate_dataset_ready import validate_dataset  # noqa: E402


def manual(start, end, drops="", path=Path("src.html"), kind="html"):
    return SampleTask("HWD001", path, kind, 10, 900, "methods", "", "", start, end, drops)


SOURCE = "\n".join([
    "Running Header Of The Journal",
    "We recruited forty teachers from six schools and interviewed",
    "each of them twice during the ﬁrst semester.",
    "Fig. 2. A caption that interrupts the column.",
    "The interviews were transcribed and coded by two researchers who",
    "met weekly to resolve disagreements.",
    "Data analysis",
    "Codes were grouped into themes using constant comparison.",
    "Later text that is not wanted.",
])


def test_cue_matches_across_line_breaks_ligatures_and_quotes():
    passage, section, _ = build_manual_passage(SOURCE, manual("forty teachers from six schools and interviewed each", "first semester."))
    assert passage == "forty teachers from six schools and interviewed each of them twice during the first semester."
    assert section == "manual span"


def test_cue_matching_ignores_case():
    passage, _, _ = build_manual_passage(SOURCE, manual("Each Of Them Twice", "FIRST SEMESTER."))
    assert passage == "each of them twice during the first semester."


def test_pieces_are_joined_in_given_order_and_skip_interleaved_caption():
    task = manual("We recruited forty || The interviews were", "to resolve disagreements.".join(["during the first semester. || met weekly ", ""]))
    passage, _, notes = build_manual_passage(SOURCE, task)
    assert "Fig. 2" not in passage and "caption" not in passage
    assert passage.startswith("We recruited") and passage.endswith("resolve disagreements.")
    assert "2 piece(s)" in notes


def test_piece_ending_mid_sentence_joins_next_piece_into_one_paragraph():
    task = manual("We recruited forty || each of them twice", "and interviewed || first semester.")
    passage, _, _ = build_manual_passage(SOURCE, task)
    assert passage == "We recruited forty teachers from six schools and interviewed each of them twice during the first semester."


def test_subheading_inside_span_is_dropped_but_short_piece_start_is_kept():
    passage, _, notes = build_manual_passage(SOURCE, manual("met weekly", "constant comparison."))
    assert "Data analysis" not in passage and passage.startswith("met weekly")
    assert "1 heading line(s) dropped" in notes


def test_drop_patterns_remove_residue_lines():
    passage, _, _ = build_manual_passage(SOURCE, manual("each of them", "resolve disagreements.", r"^Fig\. \d"))
    assert "caption" not in passage


def test_remaining_issues_are_reported_not_raised():
    passage, _, notes = build_manual_passage(SOURCE, manual("each of them", "resolve disagreements."))
    assert "Fig. 2" in passage and "repair before review: " in notes and "figure/table apparatus" in notes


@pytest.mark.parametrize("start,end,message", [
    ("the", "semester.", "matches"),                       # ambiguous start
    ("Nonexistent phrase here", "semester.", "matches 0"),  # missing start
    ("We recruited forty", "no such ending", "not found"),
    ("We recruited || The interviews", "semester.", "same number"),
])
def test_bad_cues_raise(start, end, message):
    with pytest.raises(ValueError, match=message):
        build_manual_passage(SOURCE, manual(start, end))


def test_process_task_logs_cues_verbatim_and_manual_status(tmp_path):
    (tmp_path / "samples").mkdir()
    (tmp_path / "src.html").write_text("<p>" + SOURCE.replace("\n", "</p><p>") + "</p>")
    result = process_task(tmp_path, manual("We recruited forty", "first semester."), False, False, {})
    assert result.start_cue == "We recruited forty" and result.end_cue == "first semester."
    assert result.extraction_status == "extracted_manual_span"


def write_dataset(tmp_path, text):
    (tmp_path / "samples").mkdir()
    (tmp_path / "samples/HWD001.txt").write_text(text)
    (tmp_path / "metadata.csv").write_text("sample_id,target_length_words\nHWD001,5-900\n")
    (tmp_path / "local_artifact_manifest.csv").write_text("sample_id,selected_local_artifact\nHWD001,source_artifacts/a.pdf\n")


def log_rows(tmp_path):
    return list(csv.DictReader((tmp_path / "sample_extraction_log.csv").open()))


def test_record_review_creates_row_and_passes_validator(tmp_path):
    write_dataset(tmp_path, "We   recruited forty teachers.\n\n\nThey were interviewed twice.")
    assert record(tmp_path, ["HWD001"], "checked against PDF p. 4") == []
    row = log_rows(tmp_path)[0]
    text = (tmp_path / "samples/HWD001.txt").read_text()
    assert text == "We recruited forty teachers.\n\nThey were interviewed twice.\n"
    assert row["reviewed_sha256"] == content_hash(text) and row["extraction_status"] == "source_reviewed"
    assert row["source_artifact"] == "source_artifacts/a.pdf" and row["notes"] == "checked against PDF p. 4"
    assert validate_dataset(tmp_path) == []


def test_record_review_refuses_sample_with_issues_and_records_nothing(tmp_path):
    write_dataset(tmp_path, "We recruited forty teachers (see Table 2).")
    problems = record(tmp_path, ["HWD001"], "")
    assert problems and "figure/table apparatus" in problems[0]
    assert log_rows(tmp_path) == []


def test_record_review_keeps_existing_cues_and_appends_note(tmp_path):
    write_dataset(tmp_path, "We recruited forty teachers.\n")
    with (tmp_path / "sample_extraction_log.csv").open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=["sample_id", "start_cue", "end_cue", "notes", "section_name"])
        writer.writeheader()
        writer.writerow({"sample_id": "HWD001", "start_cue": "We recruited", "end_cue": "teachers.",
                         "notes": "manual span (1 piece(s))", "section_name": "manual span"})
    record(tmp_path, ["HWD001"], "removed run-in heading")
    row = log_rows(tmp_path)[0]
    assert row["start_cue"] == "We recruited" and row["section_name"] == "manual span"
    assert row["notes"] == "manual span (1 piece(s)); removed run-in heading"


def test_edit_after_review_invalidates_hash(tmp_path):
    write_dataset(tmp_path, "We recruited forty teachers.\n")
    record(tmp_path, ["HWD001"], "")
    (tmp_path / "samples/HWD001.txt").write_text("We recruited fifty teachers.\n")
    assert any("SHA-256" in issue for issue in validate_dataset(tmp_path))
