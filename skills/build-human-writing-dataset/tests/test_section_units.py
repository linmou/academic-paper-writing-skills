#!/usr/bin/env python3
# Tests scripts/extract_samples.py, sample_format.py and build_human_control_packets.py for
# section-agnostic extraction: unit aliases, PDF-style headings and hyphenation, apparatus
# handling, overwrite safety and the control-packet genre label.

import csv
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from extract_samples import (  # noqa: E402
    SampleTask, build_passage, heading_key, process_task, strip_page_furniture, wanted_headings,
)
from sample_format import presentation_issues  # noqa: E402
from build_human_control_packets import render_control_packet  # noqa: E402


def sentence_lines(n_lines, width=12):
    # PDF-like body: full-width lines, last line short and sentence-final.
    body = [" ".join(["data"] * width) for _ in range(n_lines - 1)]
    body[0] = "Data" + body[0][4:]
    return body + ["data data end."]


def pdf_section(heading, paragraphs=6, lines=8):
    out = [heading]
    for _ in range(paragraphs):
        out += sentence_lines(lines)
    return out


def task(unit, minimum=150, maximum=400):
    return SampleTask("HWD001", Path("x.pdf"), "pdf", minimum, maximum, unit, "", "", "", "", "")


@pytest.mark.parametrize("heading", ["Method", "Methods", "2. Methodology", "3 | METHODS",
                                     "Materials and methods", "Materials & Methods", "M ETHO DS"])
def test_methods_heading_spellings_are_found(heading):
    text = "\n".join(["Introduction"] + sentence_lines(8) + pdf_section(heading) + ["Results"] + sentence_lines(8))
    passage, section, _ = build_passage(text, task("methods"))
    assert section == heading and passage


def test_compound_unit_matches_every_named_unit():
    assert heading_key("Implications") in wanted_headings("Discussion or implications section")
    assert heading_key("General discussion") in wanted_headings("Discussion or implications section")


def test_unknown_unit_falls_back_to_literal_heading():
    assert wanted_headings("Case narrative") == {heading_key("Case narrative")}


def test_roman_numeral_strip_does_not_eat_words():
    assert heading_key("Introduction") == "introduction"
    assert heading_key("IV. Results") == "results"


def test_section_stops_at_next_section_not_at_own_subheading():
    text = "\n".join(pdf_section("Method", 2) + ["Research design"] + sentence_lines(8)
                     + ["Results"] + ["RESULTSTEXT " * 12 + "."])
    passage, _, _ = build_passage(text, task("methods", 150, 1000))
    assert "RESULTSTEXT" not in passage


def test_glued_subheadings_are_dropped_not_kept_in_sample():
    lines = ["Method"] + sentence_lines(8) + ["2.1. Participants"] + sentence_lines(8) + ["Data analysis"] + sentence_lines(8) + ["Results"]
    passage, _, _ = build_passage("\n".join(lines), task("methods", 250, 400))
    assert "Participants" not in passage and "Data analysis" not in passage
    assert passage.count("\n\n") == 2


def test_wrapped_short_line_mid_paragraph_is_not_treated_as_heading():
    lines = ["Method", "Data " + "data " * 10 + "and", "the coding scheme", "data " * 11 + "end."] + sentence_lines(30) + ["Results"]
    passage, _, _ = build_passage("\n".join(lines), task("methods", 100, 600))
    assert "the coding scheme" in passage


def test_apparatus_breaks_run_but_later_clean_run_is_used():
    lines = (["Method"] + sentence_lines(4)[:-1] + ["see Table 2 for details."] + sentence_lines(8) * 4 + ["Results"])
    passage, _, notes = build_passage("\n".join(lines), task("methods", 150, 400))
    assert "Table" not in passage and "skipped 1 leading" in notes


def test_no_clean_run_raises():
    lines = ["Method"] + ["data " * 11 + "(Fig. 1) end."] * 40 + ["Results"]
    with pytest.raises(ValueError, match="no contiguous clean run"):
        build_passage("\n".join(lines), task("methods"))


def test_missing_heading_raises():
    with pytest.raises(ValueError, match="cannot locate"):
        build_passage("\n".join(sentence_lines(40)), task("methods"))


def test_hyphen_resolution_uses_document_spellings():
    body = sentence_lines(8)
    lines = (["Method", "The small-group format and an inter-",
              "view study " + "data " * 10 + "with small-",
              "group talk " + "data " * 9 + "end."] + body * 5 + ["Results", "an interview again."])
    passage, _, notes = build_passage("\n".join(lines), task("methods", 150, 400))
    assert "interview study" in passage and "small-group talk" in passage
    assert "check line-end hyphen" not in notes


def test_unknown_hyphen_join_is_flagged_for_review():
    lines = ["Method", "A sample with a co-", "herent claim " + "data " * 10 + "end."] + sentence_lines(8) * 5 + ["Results"]
    passage, _, notes = build_passage("\n".join(lines), task("methods", 150, 400))
    assert "coherent" in passage and "co-herent" in notes


def test_lowercase_fragment_is_not_used_as_run_start():
    lines = ["Method", "condition. " + "data " * 10, "data data end."] + sentence_lines(8) * 5 + ["Results"]
    passage, _, _ = build_passage("\n".join(lines), task("methods", 150, 400))
    assert not passage.startswith("condition")


def test_page_break_blank_line_inside_sentence_does_not_split_paragraph():
    lines = ["Method", "Data " + "data " * 11 + "for the", "", "beginning teachers " + "data " * 9 + "end."] + sentence_lines(8) * 5 + ["Results"]
    passage, _, _ = build_passage("\n".join(lines), task("methods", 150, 400))
    assert "for the beginning teachers" in passage


def test_repeated_method_heading_survives_furniture_stripping():
    text = "\n".join(["Experiment 1", "Method"] + sentence_lines(30) + ["Results", "x.", "Method", "y.", "Method", "z."])
    assert strip_page_furniture(text).count("Method") == 3


@pytest.mark.parametrize("ref", ["see Section 2.2 for details", "as shown in the Results section",
                                 "see Appendix A", "see supplementary materials"])
def test_cross_references_are_flagged(ref):
    assert "cross-reference outside excerpt" in presentation_issues("evidence " * 40 + ref + ".")


def test_unicode_hyphen_line_break_is_resolved():
    lines = ["Method", "A 13‐", "month programme " + "data " * 10 + "end."] + sentence_lines(8) * 5 + ["Results", "13-month again."]
    passage, _, _ = build_passage("\n".join(lines), task("methods", 150, 400))
    assert "13‐month programme" in passage


def test_parenthesis_fragment_is_not_used_as_run_start():
    lines = ["Method", "(including details) " + "data " * 10, "data data end."] + sentence_lines(8) * 5 + ["Results"]
    passage, _, _ = build_passage("\n".join(lines), task("methods", 150, 400))
    assert not passage.startswith("(")


def test_page_furniture_is_removed():
    header = "Journal of Things 12 (2020) 1-20"
    text = "\n".join([header, "body line one.", "12", header, "body line two.", header])
    assert strip_page_furniture(text) == "body line one.\nbody line two."


@pytest.mark.parametrize("artifact", ["\n\nData Sources\n\n", "\n\nContext of the Study\n\n", "\n\nProcedure\n\n",
                                      "\n\n2.1 Participants were recruited online.\n\n"])
def test_methods_subheadings_are_flagged(artifact):
    prose = "evidence " * 40 + "end."
    assert presentation_issues(prose + artifact + prose)


def test_short_complete_sentence_paragraph_is_not_flagged():
    prose = "evidence " * 40 + "end."
    assert presentation_issues(prose + "\n\nThis was expected.\n\n" + prose) == []


def test_existing_sample_is_not_overwritten(tmp_path):
    (tmp_path / "samples").mkdir()
    sample = tmp_path / "samples/HWD001.txt"
    sample.write_text("manual repair\n")
    with pytest.raises(ValueError, match="--overwrite"):
        process_task(tmp_path, task("methods"), False, False, {})
    assert sample.read_text() == "manual repair\n"


def test_control_packet_uses_requested_label():
    rendered = render_control_packet("p1", [{"label": "Sample A", "text": "t."}], "academic methods")
    assert "anonymized academic methods samples" in rendered and "discussion" not in rendered


def test_log_rows_of_untouched_samples_are_preserved(tmp_path):
    import subprocess
    (tmp_path / "samples").mkdir()
    (tmp_path / "samples/HWD002.txt").write_text("manual\n")
    fields = ["sample_id", "sample_file", "source_artifact", "section_name", "start_cue", "end_cue",
              "word_count", "target_word_range", "extraction_date", "extraction_status", "notes",
              "reviewed_sha256", "format_version"]
    with (tmp_path / "sample_extraction_log.csv").open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerow({**{f: "" for f in fields}, "sample_id": "HWD002", "word_count": "1",
                         "extraction_status": "source_reviewed"})
    (tmp_path / "metadata.csv").write_text("sample_id,target_length_words,excerpt_unit\nHWD001,150-400,methods\n")
    (tmp_path / "local_artifact_manifest.csv").write_text("sample_id,selected_local_artifact,artifact_kind\nHWD001,src.html,html\n")
    (tmp_path / "src.html").write_text("<h2>Methods</h2>" + "".join(f"<p>Data {'data ' * 50}end.</p>" for _ in range(5)))
    result = subprocess.run([sys.executable, str(ROOT / "scripts/extract_samples.py"), str(tmp_path)],
                            capture_output=True, text=True)
    assert result.returncode == 0, result.stdout + result.stderr
    ids = [row["sample_id"] for row in csv.DictReader((tmp_path / "sample_extraction_log.csv").open())]
    assert ids == ["HWD001", "HWD002"]
