#!/usr/bin/env python3
# Extract directly usable sample text files from materialized human-writing artifacts.

from __future__ import annotations

import argparse
import csv
import html
import re
import statistics
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass
from datetime import date
from pathlib import Path

from sample_format import (
    FORMAT_VERSION, author_names, canonical_text, normalize_glyphs, presentation_issues, word_count,
)


METADATA_PATTERNS = [
    r"https?://",
    r"\bwww\.",
    r"\bdoi\b",
    r"\bdx\.doi\.org\b",
    r"\bdoi\.org\b",
    r"\bissn\b",
    r"\bcreative commons\b",
    r"\bcopyright\b",
    r"\bpublication date\b",
    r"\bpublished in\b",
    r"\bcorrespondence\b",
    r"\breceived\s*:",
    r"\baccepted\s*:",
    r"\bkeywords?\s*:",
    r"\bimpact factor\b",
    r"\bcitescore\b",
    r"\beditor\s+name\b",
    r"\breview article\b",
    r"\boriginal research article\b",
    r"\bpaper title here\b",
    r"\bdo not touch this during review process\b",
]

NON_PROSE_START_PATTERNS = [
    r"^table\s+\d+\b",
    r"^figure\s+\d+\b",
    r"^fig\.\s*\d+\b",
    r"^note\.\s+the\s+light\s+gray\s+shading\b",
]

SAMPLE_LOG_FIELDS = [
    "sample_id",
    "sample_file",
    "source_artifact",
    "section_name",
    "start_cue",
    "end_cue",
    "word_count",
    "target_word_range",
    "extraction_date",
    "extraction_status",
    "notes",
    "reviewed_sha256",
    "format_version",
]


@dataclass(frozen=True)
class SampleTask:
    sample_id: str
    source_artifact: Path
    artifact_kind: str
    target_min: int
    target_max: int
    excerpt_unit: str
    source_title: str
    authors: str
    # Manual span mode: "||"-separated cue phrases from the manifest; empty means automatic.
    start_cue: str
    end_cue: str
    drop_patterns: str


@dataclass(frozen=True)
class SampleResult:
    sample_id: str
    sample_file: str
    source_artifact: str
    section_name: str
    start_cue: str
    end_cue: str
    word_count: int
    target_word_range: str
    extraction_date: str
    extraction_status: str
    notes: str
    reviewed_sha256: str
    format_version: str


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def write_csv(path: Path, rows: list[SampleResult]) -> None:
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=SAMPLE_LOG_FIELDS)
        writer.writeheader()
        for row in rows:
            writer.writerow(row.__dict__)


def sample_result_from_row(row: dict[str, str]) -> SampleResult:
    return SampleResult(
        sample_id=row["sample_id"],
        sample_file=row["sample_file"],
        source_artifact=row["source_artifact"],
        section_name=row["section_name"],
        start_cue=row["start_cue"],
        end_cue=row["end_cue"],
        word_count=int(row["word_count"]),
        target_word_range=row["target_word_range"],
        extraction_date=row["extraction_date"],
        extraction_status=row["extraction_status"],
        notes=row["notes"],
        reviewed_sha256=row.get("reviewed_sha256", ""),
        format_version=row.get("format_version", ""),
    )


def parse_range(value: str) -> tuple[int, int]:
    match = re.fullmatch(r"\s*(\d+)\s*-\s*(\d+)\s*", value)
    if match:
        lower, upper = map(int, match.groups())
        if 0 < lower <= upper:
            return lower, upper
    raise ValueError("explicit positive target_length_words min-max range required")


def words(text: str) -> list[str]:
    return re.findall(r"\b[\w'-]+\b", text)


def normalized_space(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip().lower()


def normalize_text(text: str) -> str:
    text = html.unescape(text)
    text = text.replace("\r\n", "\n").replace("\r", "\n").replace("\f", "\n")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def strip_page_furniture(text: str) -> str:
    # Page numbers and running headers/footers repeat across pages; body lines do not.
    lines = text.splitlines()
    counts: dict[str, int] = {}
    for line in lines:
        key = line.strip()
        if key and len(words(key)) <= 20:
            counts[key] = counts.get(key, 0) + 1
    # Section headings may legitimately repeat (e.g. "Method" in each experiment).
    section_keys = {heading_key(a) for aliases in SECTION_ALIASES.values() for a in aliases}
    kept = [
        line for line in lines
        if not re.fullmatch(r"\s*\d{1,4}\s*", line)
        and (counts.get(line.strip(), 0) < 3 or heading_key(line) in section_keys)
    ]
    return "\n".join(kept)


def extract_pdf_text(path: Path) -> str:
    result = subprocess.run(
        ["pdftotext", str(path), "-"],
        check=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    return strip_page_furniture(normalize_text(result.stdout))


def extract_html_text(path: Path) -> str:
    raw = path.read_text(encoding="utf-8", errors="replace")
    raw = re.sub(r"(?is)<script.*?</script>", " ", raw)
    raw = re.sub(r"(?is)<style.*?</style>", " ", raw)
    raw = re.sub(r"(?is)<nav.*?</nav>", " ", raw)
    raw = re.sub(r"(?is)<header.*?</header>", " ", raw)
    raw = re.sub(r"(?is)<footer.*?</footer>", " ", raw)
    raw = re.sub(
        r"(?is)</?(p|br|div|section|article|h[1-6]|li|ul|ol|blockquote|tr|table)[^>]*>",
        "\n\n",
        raw,
    )
    raw = re.sub(r"(?is)<[^>]+>", " ", raw)
    return normalize_text(raw)


def author_tokens(value: str) -> list[str]:
    tokens = re.findall(r"[A-Z][A-Za-z'-]{2,}", value)
    ignored = {"The", "And", "Et", "Al"}
    return [token.lower() for token in tokens if token not in ignored]


def looks_like_metadata_or_non_prose(paragraph: str, task: SampleTask) -> bool:
    paragraph_norm = normalized_space(paragraph)
    title_norm = normalized_space(task.source_title)

    authors = author_tokens(task.authors)
    if authors and sum(1 for author in authors if author in paragraph_norm) >= 2:
        head = paragraph_norm[:400]
        if (title_norm and title_norm[:40] in head) or any(
            re.search(pattern, head) for pattern in METADATA_PATTERNS
        ):
            return True
        if re.search(r"\buniversity\b|\binstitute\b|\bcollege\b", head):
            return True
    if authors and sum(1 for author in authors if author in paragraph_norm[:300]) >= 1:
        if re.search(r"\buniversity\b|\binstitute\b|\bcollege\b", paragraph_norm[:300]):
            return True

    if any(re.search(pattern, paragraph_norm) for pattern in METADATA_PATTERNS):
        return True

    if any(re.search(pattern, paragraph_norm) for pattern in NON_PROSE_START_PATTERNS):
        return True

    return False


# Common spellings of each section type. An excerpt_unit such as "Discussion or
# implications section" resolves to every unit it names; an unknown unit falls
# back to its literal text.
SECTION_ALIASES = {
    "abstract": {"abstract"},
    "introduction": {"introduction", "background"},
    "literature review": {
        "literature review", "review of the literature", "related work",
        "theoretical framework", "conceptual framework",
    },
    "methods": {
        "method", "methods", "methodology", "materials and methods", "material and methods",
        "methods and materials", "research design", "research methods", "study design",
        "design and method", "design and methods", "research design and methods",
    },
    "results": {"results", "findings"},
    "discussion": {
        "discussion", "discussions", "general discussion", "results and discussion",
        "discussion and conclusion", "discussion and conclusions",
    },
    "conclusion": {"conclusion", "conclusions", "concluding remarks"},
    "implications": {"implications", "practical implications", "theoretical implications"},
    "limitations": {"limitations", "limitations and future research", "limitations and future directions"},
}
BACK_MATTER = {
    "references", "bibliography", "acknowledgments", "acknowledgements", "appendix",
    "funding", "declarations", "author contributions", "conflict of interest",
    "data availability", "notes",
}
NUMBERING = re.compile(r"^(?:\d+(?:\.\d+)*[.)]?|[IVXLC]+[.)])\s*(?:\|\s*)?")
SENTENCE_END = re.compile(r"[.?!:;,\"'”’)\]]$")
PARAGRAPH_END = re.compile(r"[.?!:][\"'”’)\]]*$")


def heading_key(value: str) -> str:
    # Ignores numbering ("2.1.", "3 |", "IV."), case, punctuation and letter-spaced caps.
    stripped = NUMBERING.sub("", value.strip())
    return re.sub(r"[^a-z]", "", stripped.lower().replace("&", "and"))


def wanted_headings(unit: str) -> set[str]:
    unit_norm = unit.strip().lower()
    unit_key = heading_key(unit_norm)
    matched = [
        name for name, aliases in SECTION_ALIASES.items()
        if unit_key in {heading_key(a) for a in aliases}
        or re.search(rf"\b{re.escape(name)}\b", unit_norm)
    ]
    if not matched:
        return {unit_key}
    return {heading_key(a) for name in matched for a in SECTION_ALIASES[name]}


def is_heading_line(line: str, previous: str, typical: float) -> bool:
    # A short, capitalized, unpunctuated line after a sentence end (or a numbered line)
    # is a heading; wrapped body lines are near full width or end with a hyphen.
    text = line.strip()
    # Both branches require a short line: a full-width body line can also start with a
    # number and a capital ("2016) Teachers in ...").
    if (not text or len(words(text)) > 10 or len(text) >= 0.6 * typical
            or SENTENCE_END.search(text) or text[-1] in "-‐‑"):
        return False
    if NUMBERING.match(text) and re.match(r"[A-Z]", NUMBERING.sub("", text)):
        return True
    after_sentence = not previous.strip() or bool(SENTENCE_END.search(previous.strip()))
    return after_sentence and text[0].isupper()


def body_paragraphs(
    lines: list[str], vocabulary: set[str], protected: set[int]
) -> tuple[list[str], int, list[str]]:
    # Rebuild paragraphs from PDF/HTML lines: headings and blank lines break paragraphs,
    # short sentence-final lines end them, and line-end hyphens are resolved against
    # spellings used elsewhere in the same document. Lines in `protected` are never
    # treated as headings (e.g. a manual span that starts mid-line).
    widths = [len(line) for line in lines if len(line.strip()) > 20]
    typical = statistics.median(widths) if widths else 80
    paragraphs: list[str] = []
    current = ""
    headings = 0
    ambiguous: list[str] = []
    previous = ""
    for index, line in enumerate(lines):
        text = line.strip()
        if not text and current and not PARAGRAPH_END.search(current):
            continue  # blank line from a page break inside a sentence
        if not text or (index not in protected and is_heading_line(text, previous, typical)):
            headings += bool(text)
            if current:
                paragraphs.append(current)
            current, previous = "", ""
            continue
        if current.endswith("­"):
            current = current[:-1] + text
        elif (left := re.search(r"([A-Za-z0-9]+)[-‐‑]$", current)) and (right := re.match(r"[a-z]+", text)):
            joined = (left.group(1) + right.group(0)).lower()
            hyphenated = f"{left.group(1)}-{right.group(0)}".lower()
            if left.group(1)[-1].isdigit() or (hyphenated in vocabulary and joined not in vocabulary):
                current += text
            else:
                if joined not in vocabulary:
                    ambiguous.append(hyphenated)
                current = current[:-1] + text
        else:
            current = f"{current} {text}" if current else text
        previous = text
        if PARAGRAPH_END.search(text) and len(line) < 0.75 * typical:
            paragraphs.append(current)
            current, previous = "", text
    if current:
        paragraphs.append(current)
    return paragraphs, headings, ambiguous


def build_passage(text: str, task: SampleTask) -> tuple[str, str, str]:
    unit = task.excerpt_unit.strip()
    if not unit:
        raise ValueError("excerpt_unit is required; select a source passage manually")
    wanted = wanted_headings(unit)
    stops = {
        heading_key(a) for aliases in SECTION_ALIASES.values() for a in aliases
    } | {heading_key(b) for b in BACK_MATTER}
    stops -= wanted
    lines = text.splitlines()
    start = None
    section_name = ""
    end = len(lines)
    for index, line in enumerate(lines):
        key = heading_key(line) if len(words(line)) <= 10 else ""
        if start is None and key in wanted:
            start, section_name = index + 1, line.strip()
        elif start is not None and key in stops:
            end = index
            break
    if start is None:
        raise ValueError(f"cannot locate a {unit!r} heading; manually select and review the passage")
    vocabulary = set(re.findall(r"[a-z]+(?:-[a-z]+)*", text.lower()))
    paragraphs, _, ambiguous = body_paragraphs(lines[start:end], vocabulary, set())

    def usable(paragraph: str) -> bool:
        # A lowercase or punctuation start is a fragment split off by a float or column break.
        if not re.match(r"[A-Z0-9\"'“‘]", paragraph) or len(words(paragraph)) < 3:
            return False
        issues = [i for i in presentation_issues(paragraph) if not i.startswith("long sample")]
        return not issues and not looks_like_metadata_or_non_prose(paragraph, task)

    # First run of contiguous clean paragraphs that fits the range; apparatus
    # (tables, captions, figure references) breaks a run instead of the section.
    for first in range(len(paragraphs)):
        selected: list[str] = []
        count = 0
        for paragraph in paragraphs[first:]:
            if not usable(paragraph) or count + word_count(paragraph) > task.target_max:
                break
            selected.append(paragraph)
            count += word_count(paragraph)
            if count >= task.target_min:
                raw_passage = "\n\n".join(selected)
                issues = presentation_issues(raw_passage)
                if issues:
                    raise ValueError("manual source review needed: " + "; ".join(issues))
                inside = [h for h in ambiguous if h.replace("-", "") in raw_passage.lower().replace("-", "")]
                notes = f"skipped {first} leading paragraph(s)"
                if inside:
                    notes += "; check line-end hyphen joins: " + ", ".join(sorted(set(inside)))
                return canonical_text(raw_passage).strip(), section_name, notes
    raise ValueError("no contiguous clean run of paragraphs meets the word range; manually select or replace source")


def cue_regex(cue_text: str) -> re.Pattern[str]:
    # Cue words may be split across PDF lines (any whitespace run matches); case is
    # ignored because reviewers often capitalize a reused sentence start.
    tokens = normalize_glyphs(cue_text).split()
    return re.compile(r"\s+".join(re.escape(token) for token in tokens), re.IGNORECASE)


def build_manual_passage(text: str, task: SampleTask) -> tuple[str, str, str]:
    """Cut the source between agent-chosen cue phrases (manual span mode).

    Several "||"-separated start/end pairs are joined in the order given, which
    restores source order when PDF columns or floats scramble the text. Page
    furniture, subheadings and line-end hyphens get the same cleanup as automatic
    mode. The result is a draft: remaining presentation issues are listed in the
    log notes for hand repair, not raised.
    """
    starts = [c.strip() for c in task.start_cue.split("||")]
    ends = [c.strip() for c in task.end_cue.split("||")]
    if len(starts) != len(ends) or not all(starts) or not all(ends):
        raise ValueError("start_cue and end_cue need the same number of non-empty '||'-separated parts")
    source = normalize_glyphs(text)
    drops = [re.compile(p) for p in task.drop_patterns.split("||") if p.strip()]
    lines: list[str] = []
    protected: set[int] = set()
    for start_text, end_text in zip(starts, ends):
        hits = list(cue_regex(start_text).finditer(source))
        if len(hits) != 1:
            raise ValueError(f"start cue {start_text!r} matches {len(hits)} times; use a longer, unique phrase")
        end_hit = cue_regex(end_text).search(source, hits[0].end())
        if end_hit is None:
            raise ValueError(f"end cue {end_text!r} not found after start cue {start_text!r}")
        span = source[hits[0].start():end_hit.end()]
        if len(words(span)) > 3 * task.target_max:
            # A mistyped end cue would otherwise silently swallow pages of the source.
            raise ValueError(
                f"span from {start_text!r} to {end_text!r} has {len(words(span))} words, "
                f"over 3x the {task.target_max}-word maximum; check the end cue"
            )
        piece = [line for line in span.splitlines() if not any(p.search(line) for p in drops)]
        protected.add(len(lines))
        lines += piece + [""]
    vocabulary = set(re.findall(r"[a-z]+(?:-[a-z]+)*", source.lower()))
    paragraphs, headings, ambiguous = body_paragraphs(lines, vocabulary, protected)
    passage = canonical_text("\n\n".join(paragraphs)).strip()
    notes = f"manual span ({len(starts)} piece(s), {headings} heading line(s) dropped)"
    if ambiguous:
        notes += "; check line-end hyphen joins: " + ", ".join(sorted(set(ambiguous)))
    issues = presentation_issues(passage)
    if issues:
        notes += "; repair before review: " + ", ".join(issues)
    return passage, "manual span", notes


def cue(text: str, end: bool) -> str:
    sample_words = words(text)
    selected = sample_words[-12:] if end else sample_words[:12]
    return " ".join(selected)


def infer_artifact_kind(path: Path, manifest_value: str) -> str:
    kind = manifest_value.strip().lower()
    if kind:
        return kind
    suffix = path.suffix.lower()
    if suffix == ".pdf":
        return "pdf"
    if suffix in {".html", ".htm"}:
        return "html"
    return suffix.removeprefix(".")


def artifact_path_from_row(row: dict[str, str]) -> Path:
    for field in ("selected_local_artifact", "local_artifact_path", "source_artifact"):
        value = row.get(field, "").strip()
        if value:
            return Path(value)
    raise ValueError(f"{row.get('sample_id', '<missing sample_id>')}: missing artifact path")


def load_tasks(root: Path, metadata_file: Path, artifact_manifest: Path) -> list[SampleTask]:
    metadata = {row["sample_id"]: row for row in read_csv(metadata_file)}
    tasks: list[SampleTask] = []
    for row in read_csv(artifact_manifest):
        sample_id = row.get("sample_id", "").strip()
        if not sample_id:
            continue
        if sample_id not in metadata:
            raise ValueError(f"{sample_id}: artifact row has no metadata row")
        meta = metadata[sample_id]
        source_artifact = artifact_path_from_row(row)
        target = meta.get("target_length_words") or meta.get("approx_length") or ""
        target_min, target_max = parse_range(target)
        tasks.append(
            SampleTask(
                sample_id=sample_id,
                source_artifact=source_artifact,
                artifact_kind=infer_artifact_kind(
                    source_artifact, row.get("artifact_kind", "")
                ),
                target_min=target_min,
                target_max=target_max,
                excerpt_unit=meta.get("excerpt_unit", ""),
                source_title=meta.get("source_title", ""),
                authors=author_names(meta),
                start_cue=row.get("start_cue", "").strip(),
                end_cue=row.get("end_cue", "").strip(),
                drop_patterns=row.get("drop_patterns", "").strip(),
            )
        )
    return tasks


def extract_source_text(root: Path, task: SampleTask) -> str:
    source_path = root / task.source_artifact
    if task.artifact_kind == "pdf":
        return extract_pdf_text(source_path)
    if task.artifact_kind == "html":
        return extract_html_text(source_path)
    raise ValueError(f"unsupported artifact kind: {task.artifact_kind}")


def process_task(
    root: Path,
    task: SampleTask,
    resume: bool,
    overwrite: bool,
    previous_results: dict[str, SampleResult],
) -> SampleResult:
    sample_path = root / "samples" / f"{task.sample_id}.txt"
    # Overwrite is an explicit per-row request (main() requires --ids), so it beats resume.
    if not overwrite and resume and sample_path.exists() and task.sample_id in previous_results:
        return previous_results[task.sample_id]
    if sample_path.exists() and not overwrite:
        # Existing files may hold manual repairs; never replace them silently.
        raise ValueError(f"{sample_path.name} already exists; pass --overwrite to replace it")

    text = extract_source_text(root, task)
    manual = bool(task.start_cue)
    if manual:
        passage, section_name, selection_notes = build_manual_passage(text, task)
    else:
        passage, section_name, selection_notes = build_passage(text, task)
    sample_path.write_text(passage + "\n", encoding="utf-8")
    word_total = len(words(passage))
    return SampleResult(
        sample_id=task.sample_id,
        sample_file=str(sample_path.relative_to(root)),
        source_artifact=str(task.source_artifact),
        section_name=section_name,
        # Manual cues are logged verbatim so the selection can be re-cut later.
        start_cue=task.start_cue if manual else cue(passage, end=False),
        end_cue=task.end_cue if manual else cue(passage, end=True),
        word_count=word_total,
        target_word_range=f"{task.target_min}-{task.target_max}",
        extraction_date=date.today().isoformat(),
        extraction_status="extracted_manual_span" if manual else "extracted",
        notes=f"Requested unit: {task.excerpt_unit}; {selection_notes}",
        reviewed_sha256="",
        format_version=FORMAT_VERSION,
    )


def existing_results(path: Path) -> dict[str, SampleResult]:
    if not path.exists():
        return {}
    return {
        row["sample_id"]: sample_result_from_row(row)
        for row in read_csv(path)
        if row.get("sample_id")
    }


def default_metadata_file(root: Path) -> Path:
    materializable = root / "materializable_metadata.csv"
    if materializable.exists():
        return materializable
    return root / "metadata.csv"


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Extract sample text files from local human-writing artifacts."
    )
    parser.add_argument("dataset_dir", type=Path)
    parser.add_argument("--metadata-file", type=Path)
    parser.add_argument("--artifact-manifest", type=Path)
    parser.add_argument("--num-workers", type=int, default=4)
    parser.add_argument("--resume", action="store_true")
    parser.add_argument("--ids", nargs="+", help="process only these sample ids")
    parser.add_argument("--overwrite", action="store_true",
                        help="replace existing sample files of the --ids rows (discards manual repairs)")
    args = parser.parse_args()
    if args.overwrite and not args.ids:
        # A dataset-wide overwrite would replace every hand-repaired, reviewed sample.
        parser.error("--overwrite requires --ids naming the rows to re-cut")

    root = args.dataset_dir
    metadata_file = args.metadata_file or default_metadata_file(root)
    artifact_manifest = args.artifact_manifest or root / "local_artifact_manifest.csv"
    log_file = root / "sample_extraction_log.csv"

    if not metadata_file.exists():
        print(f"FAIL: missing metadata file: {metadata_file}", file=sys.stderr)
        return 1
    if not artifact_manifest.exists():
        print(f"FAIL: missing artifact manifest: {artifact_manifest}", file=sys.stderr)
        return 1

    (root / "samples").mkdir(exist_ok=True)
    tasks = load_tasks(root, metadata_file, artifact_manifest)
    if args.ids:
        unknown = set(args.ids) - {task.sample_id for task in tasks}
        if unknown:
            print(f"FAIL: ids not in artifact manifest: {', '.join(sorted(unknown))}", file=sys.stderr)
            return 1
        tasks = [task for task in tasks if task.sample_id in set(args.ids)]
    previous = existing_results(log_file)
    results: list[SampleResult] = []
    failures: list[str] = []

    with ThreadPoolExecutor(max_workers=max(1, args.num_workers)) as executor:
        future_map = {
            executor.submit(process_task, root, task, args.resume, args.overwrite, previous): task
            for task in tasks
        }
        completed = 0
        for future in as_completed(future_map):
            task = future_map[future]
            completed += 1
            try:
                result = future.result()
                results.append(result)
                print(f"[{completed}/{len(tasks)}] {task.sample_id}: {result.word_count} words")
            except Exception as exc:
                failures.append(f"{task.sample_id}: {exc}")
                print(f"[{completed}/{len(tasks)}] {task.sample_id}: FAILED {exc}")

    # Keep log rows of samples this run did not (re)extract, e.g. manual selections.
    merged = {**previous, **{row.sample_id: row for row in results}}
    write_csv(log_file, [merged[key] for key in sorted(merged)])
    if failures:
        print("Failures:")
        for failure in failures:
            print(f"- {failure}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
