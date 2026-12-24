#!/usr/bin/env python3
# Responsible for: rubric_vote.py. Checks chunk limits, changed-passage checks, quote correction, single votes, scoring, decoy limits and reply validation.

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

import rubric_vote as rv

RUBRICS = "#### WE3 — Concrete\n- body\n\n#### WE4 — Short\n- other\n\n| ID | Rubric |\n|---|---|\n| DX1 | Answer |\n"
LINES = ["# Title", ""] + [f"Sentence number {i} describes what participants did in their own words today." if i % 2 else "" for i in range(81)]


def test_rubric_text_reads_headings_and_rows(tmp_path: Path) -> None:
    f = tmp_path / "r.md"
    f.write_text(RUBRICS)
    assert rv.rubric_text("WE3", [f]) == "#### WE3 — Concrete\n- body"
    assert rv.rubric_text("DX1", [f]) == "| ID | Rubric |\n| DX1 | Answer |"
    with pytest.raises(ValueError):
        rv.rubric_text("ZZ9", [f])


def test_chunks_keep_all_text_within_budget() -> None:
    lines = [("word " * 200).strip() if i % 2 else "" for i in range(40)]
    chunks = rv.make_chunks(lines, 3, set(range(1, 41)))
    assert all(len(c.split()) * 3 <= rv.WORD_BUDGET for c in chunks)
    assert re.findall(r"L(\d+):", "\n".join(chunks)) == [str(i + 1) for i in range(40) if i % 2]
    assert rv.line_numbers("\n".join(rv.make_chunks(lines, 3, {4, 10}))) == {4, 10}
    assert rv.make_chunks(lines, 3, set()) == []


@pytest.mark.parametrize(("yes", "votes", "result"), [(3, 3, "confirmed"), (2, 3, "confirmed"), (1, 3, "rejected"), (0, 3, "rejected"), (1, 2, "tied")])
def test_vote_rule(yes: int, votes: int, result: str) -> None:
    assert rv.decide(yes, votes) == result


def flag(quote: str, **extra: object) -> dict:
    return {"rubric": "WE3", "line": 4, "quote": quote, "problem": "p", "result": "confirmed", "fail_fast": False, **extra}


def test_lowest_score_needs_fail_fast_or_a_pattern(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    asked: list[str] = []

    def fake(name: str, prompt: str) -> tuple[str, dict]:
        asked.append(name)
        return '{"levels": [{"rubric": "WE3", "lowest": true, "reason": ""}]}', {}

    monkeypatch.setattr(rv, "run_model", fake)
    args = ("rubrics", 500, tmp_path / "levels.json", "sonnet")
    assert rv.score(["WE3", "WE4"], [flag("a")], *args) == {"WE3": 3, "WE4": 5}
    assert rv.score(["WE3"], [flag("a", fail_fast=True), flag("b")], *args) == {"WE3": 1}
    assert rv.score(["WE3"], [flag("a", result="tied"), flag("b", result="rejected")], *args) == {"WE3": 5}
    assert asked == []
    assert rv.score(["WE3"], [flag("a"), flag("b")], *args) == {"WE3": 1} and asked == ["sonnet"]


@pytest.mark.parametrize(("confirmed", "total", "ok"), [(0, 0, True), (1, 2, True), (2, 20, True), (2, 19, False), (2, 2, False)])
def test_decoy_limit(confirmed: int, total: int, ok: bool) -> None:
    assert rv.decoys_ok([{"result": "confirmed" if i < confirmed else "rejected"} for i in range(total)]) is ok


def test_carry_over_keeps_only_open_flags_in_unsearched_text() -> None:
    lines = ["Kept sentence here.", "", "Searched sentence here."]
    items = [flag("Kept sentence", line=9), flag("Searched sentence"), flag("Deleted sentence"), flag("Kept sentence", result="rejected"), flag("Kept sentence", rubric="WE4")]
    previous = {"results": [{"bundle": {"scope": "passage"}, "items": items}, {"bundle": {"scope": "section"}, "items": [flag("Kept sentence")]}]}
    kept, closed = rv.carry_over(previous, ["WE3"], lines, {3})
    assert [(x["quote"], x["line"], x["carried"]) for x in kept] == [("Kept sentence", 1, True)]
    assert [x["quote"] for x in closed] == ["Searched sentence", "Deleted sentence"]


@pytest.mark.parametrize(
    ("quote", "scope", "real"),
    [("What Participants did", "passage", True), ("participants … own words", "passage", True), ("invented words", "passage", False), ("", "passage", False), ("", "cross", True), ("...", "passage", False)],
)
def test_quotes_must_exist(quote: str, scope: str, real: bool) -> None:
    checked = rv.check_quote({"quote": quote, "line": 4}, scope, rv.normalize(" ".join(LINES)), LINES)
    assert (checked is not None) is real


def test_misquote_is_corrected_from_its_line() -> None:
    lines = ["First sentence stays. The educators often tested the working demo themselves."]
    wrong = {"quote": "educators tested the working demo", "line": 1}
    fixed = rv.check_quote(wrong, "passage", rv.normalize(lines[0]), lines)
    assert fixed == {"quote": "The educators often tested the working demo themselves.", "line": 1, "misquoted": wrong["quote"]}
    assert rv.check_quote({**wrong, "line": 7}, "passage", rv.normalize(lines[0]), lines) is None


def test_invalid_replies_are_repeated_then_fail(monkeypatch: pytest.MonkeyPatch, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    waits: list[int] = []
    monkeypatch.setattr(rv.time, "sleep", waits.append)
    replies = iter(["junk", '{"verdicts": []}', '{"verdicts": [{"n": 1, "violation": true}]}'])
    monkeypatch.setattr(rv, "run_model", lambda name, prompt: (next(replies), {}))
    assert rv.ask("opus", "p", tmp_path / "a.json", rv.check_verdicts(1))[1]["violation"] is True
    monkeypatch.setattr(rv, "run_model", lambda name, prompt: ("junk", {}))
    with pytest.raises(RuntimeError, match="failed 3 times"):
        rv.ask("opus", "p", tmp_path / "b.json", rv.check_verdicts(1))
    assert waits == [30, 60, 30, 60] and "FAILED 3/3" in capsys.readouterr().out
    with pytest.raises(ValueError, match="Inputs changed"):
        rv.ask("opus", "different", tmp_path / "a.json", rv.check_verdicts(1))


@pytest.mark.parametrize(
    ("finders", "judges", "passes"),
    [(["helium", "haiku", "haiku"], ["sonnet", "haiku", "helium"], 1), (["opus", "astra", "neon", "carbon", "helium", "haiku"], ["opus", "astra", "neon"], 2)],
)
def test_first_check_then_changed_passage_only(finders: list[str], judges: list[str], passes: int,monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """Both judging options: all finders raise the same 30 flags, all are judged; a second run searches only the edited line."""
    sizes: list[int] = []
    searches: list[str] = []

    def fake(name: str, prompt: str) -> tuple[str, dict]:
        if prompt.startswith("Group review flags"):
            groups: dict[int, list[int]] = {}
            for f in json.loads(prompt.split("\n\nFLAGS:\n")[1].split("\n\nReturn")[0]):
                groups.setdefault(f["line"], []).append(f["n"])
            return json.dumps({"groups": [{"flags": ns} for ns in groups.values()]}), {}
        if prompt.startswith("Decide for each rubric"):
            return '{"levels": [{"rubric": "WE3", "lowest": false, "reason": ""}]}', {}
        if "=== FLAGS ===" in prompt:
            rows = prompt.split("=== FLAGS ===\n")[1].split("\n\nReturn")[0].splitlines()
            sizes.append(len(rows))
            assert "helium" not in prompt and "decoy" not in prompt.lower()
            yes = [bool(re.search(r'"Sentence number \d+ .*today\."', row)) for row in rows]
            return json.dumps({"verdicts": [{"n": n, "violation": y, "fail_fast": False, "reason": ""} for n, y in enumerate(yes, 1)]}), {}
        searches.append(name)
        shown = rv.line_numbers(prompt.split("=== DRAFT")[1])
        flags = [{"rubric": "WE3", "line": n, "quote": LINES[n - 1], "problem": "p"} for n in range(4, 63, 2) if n in shown]
        return json.dumps({"flags": flags + [{"rubric": "WE3", "line": 1, "quote": "made up", "problem": "p"}]}), {}

    monkeypatch.setattr(rv, "run_model", fake)
    (tmp_path / "d.md").write_text("\n".join(LINES))
    (tmp_path / "r.md").write_text(RUBRICS)
    config = {
        "draft": str(tmp_path / "d.md"), "end_line": 200, "rubric_files": [str(tmp_path / "r.md")], "context_files": [], "rulings": [],
        "finders": finders, "judges": judges, "passes": passes, "previous": None,
        "workers": {"claude": 2, "codex": 2, "agy": 2}, "bundles": [{"name": "b", "scope": "passage", "rubrics": ["WE3"], "files": []}],
    }  # fmt: skip
    (tmp_path / "config.json").write_text(json.dumps(config))
    monkeypatch.setattr("sys.argv", ["x", "--config", str(tmp_path / "config.json")])
    assert rv.main() == 0
    result = json.loads((tmp_path / "results.json").read_text())["results"][0]
    assert len(result["items"]) == 30 and all(x["yes"] == 3 * passes for x in result["items"])
    assert max(sizes) <= 20 and sum(sizes) == 3 * passes * (30 + 4)
    assert sorted(searches) == sorted(finders) and all(x["found_by"] == [f"{m}#{i}" for i, m in enumerate(finders, 1)] for x in result["items"])
    assert len(result["dropped"]) == len(finders) and result["scores"] == {"WE3": 3}

    second = tmp_path / "second"
    second.mkdir()
    edited = list(LINES)
    edited[3] = "The educators tested every page of their own working demo before sharing it."
    (second / "d.md").write_text("\n".join(edited))
    previous = {"draft": str(tmp_path / "d.md"), "results": str(tmp_path / "results.json")}
    (second / "config.json").write_text(json.dumps({**config, "draft": str(second / "d.md"), "previous": previous}))
    monkeypatch.setattr("sys.argv", ["x", "--config", str(second / "config.json")])
    sizes.clear()
    assert rv.main() == 0
    record = json.loads((second / "results.json").read_text())
    assert record["changed_lines"] == [4] and len(record["results"][0]["closed"]) == 1
    carried = [x for x in record["results"][0]["items"] if x.get("carried")]
    assert len(carried) == 29 and record["results"][0]["scores"] == {"WE3": 3}
