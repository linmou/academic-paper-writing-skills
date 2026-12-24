# File formats for section rubrics

Intent: one layout for every section file this skill reads or writes, so rubrics, examples, grounding, and review logs look the same in every section. Live examples: `methods/rubrics/` and `findings/rubrics/`. Canonical workflow terms live in [glossary.md](../glossary.md).

## Rubric file: `<section>/rubrics/<section>_writing_rubrics.md`

Sections in this order:

1. **Title and intent**: what the rubrics judge, created and revised dates, status line (which tiers were applied or grounded, and when).
2. **Evidence base**: reference papers (IDs), their limits, shared practices with no rubric yet.
3. **Format**: the column table below, and the scope tiers used.
4. **One table per tier**, with these columns:

| Column | Content |
|---|---|
| ID | Tier letter plus number (L1, X2, T3) or a plain number; never reused |
| Rubric | The standard, as a short imperative |
| Applies when | *Always*, or the condition that triggers it |
| Test question | What finders and rubric judges evaluate; one quality. Where a nearby rubric tests a related feature, say so in brackets: "(The counted unit is tested by L9.)" |
| Pass looks like | Reference practice that passes, with paper IDs and short quotes. Several variants: each with its condition. Grounded rubrics give counts ("9 of 18 papers") |
| Check | Mechanical procedure or the file that runs it; `—` if checked by reading |
| Status | Active / excluded / deferred / reinstated, with date; for applied rubrics, when they were applied |

5. **Dependencies** between rubrics, if any (one decides which variant of another applies).
6. **ID changes**: Old | Now | Why, for every merge, split, or rename.
7. **How to use**: reading order, checks, open questions for the author.

Scale: pass/fail per rubric (rubric scores `5` PASS / `3` WARN / `1` FAIL; tier reviews may record Partial). A switch to 1/3/5 levels is the author's decision; then use the `rubric-construction` entry template.

## Sample bank: `<section>/rubrics/rubric_samples.md`

Header: intent, sources (file abbreviations or commit list), status vocabulary, and a *No pair yet* list. Then one subsection per rubric ID, each with this table:

| Negative | Positive | Why | Status |
|---|---|---|---|
| Exact failing text, with source (file or commit, date) | Exact passing text, with source; `—` if none yet | The one feature that differs, named in the rubric's terms | applied / proposed / pos pending / author's call / candidate |

Keep table rows contiguous (no blank line inside a table). A pair belongs under the one rubric whose feature it changes. Values in `{{ }}` are mock; only the form is the model.

## Open warnings: `<section>/rubrics/open_warnings.md`

Warnings that remained when a draft passed the Rubric Regression Gate, kept for later refinement. One row per warning; never delete a row.

| Column | Content |
|---|---|
| Rubric | Rubric ID |
| Quote | Exact text, with the draft's `git hash-object` value |
| Reason | The rubric judges' reasons and the vote (for example, 2 of 3) |
| Repairs tried | Each attempted wording and the rubric that rejected it; `none` if not attempted |
| Run | Run folder that holds the full record |
| Status | open / resolved / accepted by author, with date |

## Grounding record: `<section>/rubrics/grounding_<date>.md` and folder `grounding_<date>/`

- `grounding_<date>/extraction_instructions.md`: purpose (record practice, not grade papers), what to read, each rubric's test, output path and JSON shape.
- `grounding_<date>/papers/<paper_id>.json`:

```json
{
  "paper_id": "HMS001",
  "results_section_title": "...",
  "rubrics": {
    "R1": {
      "verdict": "meets | partly | does_not | not_applicable",
      "practice": "one or two sentences: what the paper does",
      "evidence": [{"quote": "verbatim, max 30 words", "location": "heading or page"}]
    }
  },
  "practices_no_rubric_covers": ["practice with a verbatim quote"],
  "notes": "where a rubric asks more or less than the field accepts"
}
```

Add section-specific fields (for example `results_headings`) as the instructions require.

- `grounding_<date>.md`: **Method** (papers in and out with reasons, extraction, quote verification found / total, rule for changes); **Verdicts per rubric** (Rubric | Meets | Partly | Does not | N/A | Main reason papers fall short | Change; N/A outside the denominator); **Points that need the author** (with the decision appended when made); **Practices no rubric covers**.

## Review run: `<section>/review_runs/<YYYY-MM-DD>-<target-slug>-run<N>/`

| File | Content |
|---|---|
| `config.json` & `results.json` | `rubric_vote.py` configuration and scored output (`calls/` holds raw finder and rubric-judge prompts and replies) |
| `review_round_<k>.md` | Flags of round *k* (`confirmed`, `tied`, `rejected`): id `R<k>-<n>`, rubric ID, location (quoted text, not only a line number), severity `FAIL` / `WARN`, finder `problem` and rubric-judge `reason` |
| `fix_log.md` | One row per fix: flag id, fix class A/B/C, before, after, rubric, logged in the sample bank (yes/no) |
| `decisions.md` | One row per decision point: id, question, options offered, author's response verbatim, date, resulting change (or `pending`) |
| `rubric_check_<candidate>.md` | Rubric Regression Gate record: candidate hash, incumbent vs. candidate scores (`carried over` with prior run when unaffected), quoted evidence, definition checklist |
| `summary.md` | Rounds run, counts found / fixed / open, files changed, open decisions |

A tier-by-tier review held with the author outside a run folder (as in Methods) goes to `<section>/rubrics/review_<tier>_<date>.md`: Summary table (ID | Rubric | Verdict before | Verdict after | Decision or change), item decisions, rubric changes, open items.
