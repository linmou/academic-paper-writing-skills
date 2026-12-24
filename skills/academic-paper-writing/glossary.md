# Academic Paper Writing Glossary

Intent: single canonical label and meaning for every recurring stage, role, rubric/voting concept, and artifact in `academic-paper-writing`, so all skill docs and `scripts/rubric_vote.py` speak the same language.

## Workflow & Stages

| Term | Meaning | Avoid / Former aliases |
|---|---|---|
| **Stage 1 — Reference Corpora & Human Baseline Control** | Build a pre-LLM reference corpus and, if Stage 4 is enabled, validate `high_quality_baseline_control_set`. | Dynamic High-Quality Baseline Control (as stage name) |
| **Stage 2 — Universal & Section Rubrics** | Load `WE1`–`WE9` / `WM1`–`WM9`, derive section rubrics, ground them empirically against `reference_corpora/`, and audit via `rubric-construction`. | Hard-Coded Universal Rubrics + Derived Section Rubrics |
| **Stage 3 (Loop 1: Review-Fix-Recheck)** | Parallel section/subsection refinement using the Rubric Judging Method, Class A/B/C fixes, and the Rubric Regression Gate. | Rubric-Based Refining, Loop 1 (alone, when conflated with Stage 2 grounding) |
| **Stage 4 (Loop 2: Style Refinement)** | Optional blind style-judge loop that converts repeated AI-style signals into rubrics and revises drafts under the Rubric Regression Gate and Promotion Gate. | Blind-Judge Style Loop, blind-judge optimization |
| **Stage 5 — Compilation, Logic Audit & Peer Review** | Compile `manuscript/` into `output/`, audit `WM1`–`WM9`, check rendered PDF hygiene, run simulated peer review, and distill critiques into rubrics. | — |
| **Rubric Judging Method** | Two-step check in `scripts/rubric_vote.py`: **Find** (parallel finders raise flags) then **Vote** (isolated rubric judges confirm, tie, or reject each flag). | Search & Vote, review panel |
| **Judging method** | Either **Cost-effective** (3 finder passes; 3 rubric judges, 1 pass each) or **Expensive** (6 finder passes; 3 rubric judges, 2 passes each). | low-cost panel, stronger panel |
| **Rubric Regression Gate** | Mandatory check on every rewrite in any stage: no `FAIL`, no score of `1`, and no rubric scored below the incumbent. | recheck gate |
| **Data Gate** | Rule that all counts, statistics, quotes, and evidence come strictly from raw data sources; unresolved values stay in `{{ }}` or `[TBD]`. | — |
| **Baseline Control Gate** | Stage 1 hard gate requiring `build-human-writing-dataset` (`mode: "human_control"`) to return `status: "ready"` before Stage 4 starts. | Stage 1 hard gate |
| **Promotion Gate** | Stage 4 gate: promote a candidate only if it passes the Rubric Regression Gate and strictly improves style-judge detection count or confidence over the incumbent. | — |

## Roles

| Term | Meaning | Avoid / Former aliases |
|---|---|---|
| **Author** | The human researcher who owns the paper's claims, edits, rulings, and workflow decisions (including Stage 4 opt-in, judging method, and failure recovery). | human operator, operator |
| **Orchestrator** | Top-level agent owning `STATUS.md`, paper `glossary.md`, `manuscript/` compilation, HTML monitor updates, and git checkpoints. | superagent |
| **Section agent** | Agent with exclusive write ownership of one section directory during Stage 3. | — |
| **Subsection agent** | Agent owning one subsection when a section has $\ge 3$ distinct empirical or theoretical blocks. | subsection subagent |
| **Writer** | The agent revising a draft during Stage 3 or Stage 4 (in Stage 4, never sees raw dev human samples). | writer/reflector |
| **Reader subagent** | Parallel Stage 2 subagent that codes how papers in `reference_corpora/` handle candidate rubrics. | — |
| **Finder** | A model pass in the Rubric Judging Method (`finders` in `rubric_vote.py`) that searches a chunk or section and emits flags. | reviewer, reviews, Search |
| **Rubric judge** | A model on the blind voting panel (`judges` in `rubric_vote.py`) that votes `yes`/`no` on whether each flag violates its rubric. | judge (unqualified) |
| **Style judge** | An isolated blind subagent in Stage 1 (`human_control`) and Stage 4 that tries to pick the AI draft out of a packet of human comparators. | blind judge, judge subagent |
| **Peer reviewer** | Independent Stage 5 agent producing simulated external journal peer-review comments. | reviewer (unqualified) |

## Rubric, Flag & Voting Concepts

| Term | Meaning | Avoid / Former aliases |
|---|---|---|
| **Universal rubrics** | Hard-coded skill rubrics: **`WE1`–`WE9`** (Universal Expression) and **`WM1`–`WM9`** (Whole-Manuscript Logic). | — |
| **Section rubrics** | Section-specific rubrics in `<section>/rubrics/<section>_writing_rubrics.md`, covering 4 dimensions and referencing `WE1`–`WE9` without duplication. | derived rubrics |
| **Scope** | What a finder must see to spot a violation: **`passage`** (one chunk), **`section`** (whole section), or **`cross`** (whole section plus named companion files). | cross-document (as config value; use `cross`) |
| **Bundle** | Up to 3 related rubrics of the same scope reviewed together in one finder/judge call (`bundles` in `rubric_vote.py`). | rubric group |
| **Flag** | A potential rubric violation emitted by a finder, with fields `rubric`, `line`, `quote`, and `problem`. | finding (in review runs), `reason` (on finder flags) |
| **Verdict (`reason`, `fail_fast`)** | One rubric judge's vote on a flag: `violation` (`true`/`false`), one-sentence `reason`, and whether the rubric's `fail_fast` / `FAIL` rule applies. | `problem` (on judge verdicts) |
| **Flag result** | Majority outcome across all rubric-judge votes: **`confirmed`** (strict majority `yes`), **`tied`** (exact 50/50 split; logged as Class C), or **`rejected`** (minority `yes`). | — |
| **Rubric score** | **`5` (`PASS`)**: no confirmed flags; **`3` (`WARN`)**: confirmed flags without `FAIL`; **`1` (`FAIL`)**: any confirmed flag has majority `fail_fast`, or flags together match Score 1. | — |
| **Decoy** | A clean passage nobody flagged, mixed into `passage`-scope rubric-judge batches (2 per batch of up to 18 flags). If $\ge 2$ and $> 10\%$ are confirmed, the run is **invalid** (`valid: false`). | — |
| **Carried over** | (1) On a rubric in `rubric_check_<candidate>.md`: unaffected by the edit, keeping the incumbent's score. (2) On a `passage`-scope flag (`carried: true`): an earlier non-rejected flag in unchanged text kept without re-searching. | — |
| **Fix class** | **Class A** (mechanical, fix directly), **Class B** (wording/claim, fix and log in `fix_log.md`), **Class C** (data-gated or author decision, log in `decisions.md` without editing). | — |
| **Incumbent** | The currently active, committed draft (and its scored `rubric_check_*.md` / `results.json`) used as the baseline for comparison. | active draft (when comparing) |
| **Candidate** | A rewritten draft under evaluation by the Rubric Regression Gate or Stage 4 style judges before promotion. | — |
| **Author ruling** | An explicit author decision in `decisions.md` (passed via `rulings` in `rubric_vote.py`) that overrides any rubric or rubric-judge vote. | — |

## Artifacts & Files

| Term | Meaning | Avoid / Former aliases |
|---|---|---|
| **`<paper_root>/glossary.md`** | Single canonical label and definition per domain concept in the paper being written. | — |
| **`STATUS.md`** | Tracks each section's readiness, scored draft hash (`git hash-object`), author-reviewed files, and open Class C blockers. | — |
| **`reference_corpora/`** | Shared pre-LLM, genre-matched human reference corpora. | — |
| **`high_quality_baseline_control_set`** | Validated all-human control pool (`status: "ready"`, tier `strict_uniform` or `low_confidence_calibrated`) required for Stage 4. | baseline pool |
| **`<section>/rubrics/<section>_writing_rubrics.md`** | Single source of truth for a section's rubrics. | — |
| **`<section>/rubrics/rubric_samples.md`** | Sample bank of real negative/positive text pairs per rubric. | — |
| **`<section>/rubrics/open_warnings.md`** | Log of `WARN` flags still open after passing the Rubric Regression Gate (`open`, `resolved`, or `accepted by author`). | — |
| **`<section>/rubrics/grounding_<date>.md`** | Empirical grounding report (with per-paper JSONs in `grounding_<date>/`). | — |
| **`<section>/review_runs/<YYYY-MM-DD>-<slug>-run<N>/`** | Run folder holding `config.json`, `results.json`, `calls/`, `review_round_<k>.md`, `fix_log.md`, `decisions.md`, `rubric_check_<candidate>.md`, and `summary.md`. | — |
| **`manuscript/`** | Aggregation-only layer (`build_manuscript.py`, front/back matter, `manuscript/rubrics/`); never forks section prose. | — |
| **`output/`** | Compiled MD/PDF/DOCX artifacts (git-ignored). | — |
