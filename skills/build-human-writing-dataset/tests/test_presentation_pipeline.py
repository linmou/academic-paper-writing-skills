#!/usr/bin/env python3
# Tests extraction and readiness scripts for processing artifacts and review-hash integrity.

import csv
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from sample_format import canonical_text, content_hash, presentation_issues, word_count
from extract_samples import SampleTask, build_passage, extract_html_text, parse_range
from validate_dataset_ready import validate_dataset


def prose(words=35, paragraphs=20):
    return "\n\n".join("Evidence " + " ".join(["evidence"] * (words - 1)) + "." for _ in range(paragraphs)) + "\n"


def task(path, minimum=600, maximum=800):
    return SampleTask("HWD001", path, "html", minimum, maximum, "discussion", "", "", "", "", "")


def write_csv(path, rows):
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def test_html_extraction_review_and_readiness_cli(tmp_path):
    source = tmp_path / "source.html"
    source.write_text("<h2>Discussion</h2>" + "".join(f"<p>{p}</p>" for p in prose().split("\n\n"))
                      + "<h2>References</h2><p>Excluded references.</p>", encoding="utf-8")
    (tmp_path / "samples").mkdir()
    metadata, logs = [], []
    for index in range(1, 6):
        sample_id = f"HWD{index:03d}"
        text, section, _ = build_passage(extract_html_text(source), task(source))
        text = canonical_text(text)
        (tmp_path / "samples" / f"{sample_id}.txt").write_text(text, encoding="utf-8")
        metadata.append({"sample_id": sample_id, "target_length_words": "600-800",
                         "domain": ["education", "hci", "medicine"][index % 3],
                         "venue_type": ["journal", "report", "conference"][index % 3],
                         "author_or_author_type": "academic", "excerpt_unit": "discussion",
                         "language": "en", "formality": "formal"})
        logs.append({"sample_id": sample_id, "word_count": str(word_count(text)),
                     "extraction_status": "source_reviewed", "reviewed_sha256": content_hash(text),
                     "format_version": "prose-v1", "section_name": section})
    write_csv(tmp_path / "metadata.csv", metadata)
    write_csv(tmp_path / "sample_extraction_log.csv", logs)
    assert validate_dataset(tmp_path) == []
    result = subprocess.run([sys.executable, str(ROOT / "scripts/validate_dataset_ready.py"), str(tmp_path)],
                            capture_output=True, text=True)
    assert result.returncode == 0, result.stdout + result.stderr
    # A modified sample no longer matches its review hash.
    (tmp_path / "samples/HWD001.txt").write_text(text.replace("evidence", "finding", 1))
    assert any("SHA-256" in issue for issue in validate_dataset(tmp_path))
    result = subprocess.run([sys.executable, str(ROOT / "scripts/validate_dataset_ready.py"), str(tmp_path)],
                            capture_output=True, text=True)
    assert result.returncode != 0


@pytest.mark.parametrize("text", [prose(), "Introduction\n\n" + prose(), "Discussion\n\nBrief text."])
def test_uncertain_section_or_insufficient_length_stops(text, tmp_path):
    with pytest.raises(ValueError):
        build_passage(text, task(tmp_path / "source.html"))


def test_extraction_preserves_continuity_and_does_not_word_slice(tmp_path):
    text = "Discussion\n\n" + prose(400, 2)
    with pytest.raises(ValueError):
        build_passage(text, task(tmp_path / "source.html", 600, 700))


@pytest.mark.parametrize("artifact", ["\ufffd", "\x0c", "Fig. 2", "HWD001", "\n\n## Heading", "\n\n3 Participants"])
def test_mechanical_artifacts_are_flagged(artifact):
    assert presentation_issues(prose() + artifact + ".")


def test_normalization_is_idempotent_and_preserves_paragraphs():
    raw = "‘A’\tﬁnding.\r\n\r\nAnother\u00a0finding.\r\n"
    clean = canonical_text(raw)
    assert clean == "'A' finding.\n\nAnother finding.\n"
    assert canonical_text(clean) == clean


@pytest.mark.parametrize("value", ["", "700", "900-600", "0-100", "about 600-800"])
def test_extraction_rejects_ambiguous_or_invalid_ranges(value):
    with pytest.raises(ValueError):
        parse_range(value)


def test_unreviewed_canonical_sample_fails_readiness(tmp_path):
    (tmp_path / "samples").mkdir()
    (tmp_path / "samples/HWD001.txt").write_text(prose())
    write_csv(tmp_path / "metadata.csv", [{"sample_id": "HWD001", "target_length_words": "600-800"}])
    write_csv(tmp_path / "sample_extraction_log.csv", [{"sample_id": "HWD001", "word_count": "700",
                "extraction_status": "extracted", "format_version": "prose-v1", "reviewed_sha256": ""}])
    assert any("source review" in issue for issue in validate_dataset(tmp_path))
