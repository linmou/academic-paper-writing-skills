---
name: academic-paper-writing
description: >-
  Refine a human-written academic paper draft, or a human-written argument outline,
  into a better version while keeping the author's claims, data, and logic. Reviews
  each section against writing rubrics grounded in published papers, fixes confirmed
  problems, rechecks every rewrite so nothing gets worse, then checks the whole
  manuscript and runs a simulated peer review. Use when an author already has a
  draft or a worked-out logic for a paper or section and wants it revised, polished,
  audited, or made consistent across sections. Not for generating a paper from only
  a topic, inventing arguments or findings, or quick proofreading of a few sentences.
metadata:
  requires: build-human-writing-dataset@^1.0.0, rubric-construction@^2.0.0
---

# Academic Paper Writing

Intent: turn a human author's draft or argument outline into a better paper through a reproducible, evidence-grounded pipeline where an orchestrator coordinates parallel section and subsection agents, enforces strict data and terminology integrity, validates human reference baselines before style refinement, and feeds both style-judge signals and peer-review critiques back into non-overlapping rubrics. Canonical workflow terms live in [glossary.md](./glossary.md).

**Required input:** for each section, the author's draft, or an outline that states its claims, their order, and the evidence for each. If a section has neither, ask the author for it before working on that section; do not supply the argument yourself.

## 1. Architecture & Operating Invariants

### Workspace Topology

```text
<paper_root>/
  introduction/        # Section draft, rubrics/, review_runs/
  literature_review/   # Section draft, rubrics/, review_runs/
  methods/             # Section draft, rubrics/, review_runs/
  findings/            # Section draft, rubrics/, review_runs/, figures/
  discussion/          # Section draft, rubrics/, review_runs/, skillopt_runs/
  reference_corpora/   # Shared human-authored corpora & high_quality_baseline_control_set
  manuscript/          # Aggregation-only layer: front/back matter, rubrics/, build_manuscript.py
  output/              # Compiled PDF/DOCX/MD artifacts (git-ignored)
  glossary.md          # Single canonical label & definition per key term
  STATUS.md            # Section readiness, author-reviewed files, open blockers
```

### Non-Negotiable Invariants

1. **Orchestrator Ownership & Disjoint Scopes:** The orchestrator owns `STATUS.md`, `glossary.md`, `manuscript/` compilation, live HTML monitor updates, and git checkpoint commits. Every spawned section or subsection agent receives an explicit, non-overlapping file ownership list. `manuscript/` only aggregates section drafts—never forks section prose.
2. **Data Gate:** Counts, statistics, quotes, and participant evidence come strictly from raw data sources. Unresolved values stay in `{{ }}` or `[TBD]`. Never invent data, silently smooth conflicting counts, or edit raw data sources.
3. **Author-Edit Respect:** Treat files on disk as the current state. If an author edit appears mistaken, flag it and ask—never silently revert or overwrite it.
4. **Glossary Single-Label Discipline:** Every section uses the exact labels in `glossary.md`. Introducing or renaming a key term updates `glossary.md` in the same commit.
5. **Checkpoints & Monitoring:** Commit a git checkpoint at the close of each completed stage or settled review batch, update `STATUS.md`, and refresh the live HTML progress monitor. Keep `output/` out of git tracking.
6. **Rubric Regression Gate:** A rubric pass belongs to the exact text that was scored. Every agent rewrite, in any stage, must have no FAIL, no score of 1, and no score below the incumbent before it counts as passed or replaces the active draft. Remaining warnings do not block; they are recorded in `<section>/rubrics/open_warnings.md`. Protocol: [references/orchestration_and_loops.md](./references/orchestration_and_loops.md) §3, "Rubric Regression Gate".
7. **No Silent Fallback:** When a model, tool, skill, source, or step is unavailable or fails, stop and ask the author, also in unattended runs. State what failed, what is already saved, and the options. Never swap a model, drop a rubric judge, skip a step, or loosen a threshold on your own. Record the author's answer in `decisions.md`.

---

## 2. Five-Stage Whole-Paper Workflow

Execute stages in order; Stages 3 and 4 may run per-section once Stage 1 and Stage 2 gates pass for that section. Detailed protocols live in [references/orchestration_and_loops.md](./references/orchestration_and_loops.md).

### Stage 1 — Reference Corpora & Human Baseline Control

1. Call **`build-human-writing-dataset`** (`mode: "build"`) to build a genre-matched, **100% pre-LLM** (accepted/published pre-late-2022), uniform-citation, copy-edited Version-of-Record corpus in `reference_corpora/<dataset_dir>/`. Require `status: "ready"` before proceeding.
2. **Ask about Stage 4 (optional):** Steps 3–5 serve only Stage 4, so ask the author now whether to include it, and wait for the answer. Explain:
   - *What it does:* style judges try to pick the draft out from human-written samples, and the signals they repeat guide a style rewrite.
   - *What it needs:* a validated human control set, then one or more rounds of style judging, rewriting, and rubric checks.
   - *When to skip it:* the writing already reads naturally, or cost matters more than style. Rubric quality, facts, and logic are covered by Stages 3 and 5 either way.

   Record the answer in `decisions.md`. If the answer is no, skip steps 3–5 and Stage 4.
3. Call **`build-human-writing-dataset`** (`mode: "human_control"`) with the exact `sample_label` used in Stage 4 style-judge packets to build and validate `high_quality_baseline_control_set`.
4. If `human_control` returns `status: "not_ready"`, inspect `gaps` and `control_report`, refine the pool via a modified Request (e.g., updated `sample_ids` or replacement sources via `mode: "build"`), and re-run `mode: "human_control"` (max 3 refinement iterations).
5. **Baseline Control Gate:** Do not enter Stage 4 (Loop 2: Style Refinement) until `build-human-writing-dataset` (`mode: "human_control"`) returns `status: "ready"` (`control_report` `ready: true`, either `strict_uniform` or `low_confidence_calibrated`). An unvalidated pool measures polish or formatting artifacts rather than AI style.

### Stage 2 — Universal & Section Rubrics

1. **Universal Rubrics (Always Active):** Load the hard-coded universal rubrics from [references/universal_rubrics.md](./references/universal_rubrics.md):
   - **`WE1`–`WE9`** (Universal Expression: concepts/lexicon, first-pass syntax, paragraph cadence & epistemic calibration).
   - **`WM1`–`WM9`** (Whole-Manuscript Logic: spine, RQ golden thread, glossary, warrant/Data Gate, LR↔Discussion continuity, citation/display/appendix integrity, cadence, venue hygiene, non-redundant Conclusion).
2. **Section Rubrics:** Derive each section's rubric set from `reference_corpora/` + draft history + author feedback, ensuring explicit coverage across **four dimensions**:
   1. Sentence-level expression (`WE1`–`WE9`, referenced without duplicating).
   2. Inner-section craft & rhetorical structure (section-specific moves and flow).
   3. Cross-section coherence & canonical RQ alignment.
   4. Empirical/theoretical warrant & Data Gate compliance.
3. **Empirical Rubric Grounding:** Spawn parallel reader subagents over `reference_corpora/` to code how published papers handle every candidate rubric, verify verbatim quotes programmatically, and relax/add conditional variants where mainstream published practice legitimately departs.
4. **Rubric IDs and conflicts:** `WE` and `WM` rubrics are universal and live in this skill. Every other ID belongs to one section and is defined in `<section>/rubrics/<section>_writing_rubrics.md`. When two rubrics conflict, follow "When Rubrics Conflict" in [references/universal_rubrics.md](./references/universal_rubrics.md).
5. **Set Audit & Persistence:** Audit every new or revised rubric entry against its sibling set (`WE1`–`WE9` + section rubrics) via **`rubric-construction`**. After `rubric-construction` passes and the author approves, write the rubric directly into `<section>/rubrics/` (or `manuscript/rubrics/`) as the single source of truth.

### Stage 3 (Loop 1: Review-Fix-Recheck) — Parallel Section Orchestration

**Before starting, ask which judging method to use.** Explain both options, wait for the author's choice, and record it in `decisions.md`:

| Option | Find (`finders`) | Vote (`rubric judges`) | Trade-off |
|---|---|---|---|
| **Cost-effective** | 3 finder passes (low-cost models) | 3 low-cost rubric judges, 1 pass each | Far fewer and cheaper calls; its accuracy has not been compared with the other option |
| **Expensive** | 6 finder passes (6 models) | 3 stronger rubric judges, 2 passes each | More chances to notice an issue and steadier votes; one full Discussion check cost about \$33 for Claude alone |

Settings: [references/orchestration_and_loops.md](./references/orchestration_and_loops.md) §3, "Rubric Judging Method".

1. Lock canonical RQs, `glossary.md`, and section interfaces before fan-out.
2. Spawn parallel section agents with disjoint file ownership. Split a section into **subsection agents** whenever it contains **$\ge 3$ distinct empirical or theoretical blocks** (e.g., RQ1/RQ2/RQ3 in Findings, or distinct conceptual pillars in Literature Review/Discussion).
3. Each agent runs the **Review-Fix-Recheck Loop**:
   - **Align:** Load active section rubrics + `WE1`–`WE9` + prior `decisions.md` + `<section>/rubrics/open_warnings.md`.
   - **Review (Round *k*):** Score all applicable rubrics + mandatory count/table/figure/glossary cross-checks, bundling `passage`-scope rubrics at **3 related rubrics per call** (`n_r = 3`, e.g., `WE1`–`WE3`, `WE4`–`WE6`, `WE7`–`WE9`) over contiguous **~550–900 word chunks** so per-call load stays $\le 2{,}800$ word-rubrics ($n_c = \lceil \text{section\_words} \times n_r / 2{,}800 \rceil$); give each rubric a scope (`passage`, `section`, or `cross` for cross-document) and confirm its flags by rubric-judge vote before fixing them ([references/orchestration_and_loops.md](./references/orchestration_and_loops.md) §3, "Rubric Judging Method"); write `review_round_<k>.md` before editing.
   - **Fix by Class:**
     - **Class A (mechanical):** fix directly (arithmetic, undefined terms, broken notes, formatting).
     - **Class B (wording/claim):** fix and log before/after in `fix_log.md` (present diff for author veto unless unattended).
     - **Class C (data-gated / author decision):** never invent or guess; log options + recommendation in `decisions.md` and batch for author decision.
   - **Re-review & Sync:** Recheck only the changed passages and the affected rubrics in a new round file; repeat until the Rubric Regression Gate passes, for at most three rewrites; log remaining warnings in `open_warnings.md`; sync real fail/pass pairs to the sample bank and update `glossary.md`.

### Stage 4 (Optional, Loop 2: Style Refinement)

Run only if the author chose it (Stage 1, step 2); otherwise go to Stage 5. Start after a section's **current text** passes Stage 3 and its Stage 1 `high_quality_baseline_control_set` is `ready: true`:

1. **Balanced Blind Packets:** Render the candidate and length-matched ($\pm 15\%$), metadata-diverse human comparators in uniform `prose-v1` format, balancing the candidate's packet position to neutralize position bias.
2. **Independent Style Judges:** Run fresh, isolated style judges with zero access to manifests, filenames, or answer keys.
3. **Partial-Access Reflection:** Aggregate repeated cross-packet signals ($\ge 2$ packets) without exposing raw dev human samples to the writer.
4. **Complement Rubrics Safely:** Convert durable, generalizable style signals into candidate rubric updates via **`rubric-construction`** (`mode: "construct"` / `"audit"`) against `WE1`–`WE9` + active section rubrics; once `rubric-construction` passes and the author approves, write the additions directly into `<section>/rubrics/` (or `manuscript/rubrics/`) as the single source of truth.
5. **Revise:** Rewrite with **100% claim, term-definition, count, citation, and display preservation**. When a style signal conflicts with an active rubric, the rubric wins.
6. **Rubric Regression Gate:** Run the gate on every rewritten candidate **before** style judging. A candidate that fails returns to step 5 and is not judged.
7. **Promotion Gate:** Promote the candidate **only if** it passed step 6 **and** style-judge detection count or confidence strictly improves; otherwise retain the incumbent and document any structural ceiling.

### Stage 5 — Compilation, Logic Audit & Peer Review

1. **Compile:** Run the aggregation build script (e.g., `python3 manuscript/build_manuscript.py`) to assemble `output/manuscript/` (MD/PDF/DOCX), verifying forward and reverse citation integrity and sequential Table/Figure numbering.
2. **Whole-Manuscript Logic Audit:** Audit the compiled manuscript against **`WM1`–`WM9`** ([references/universal_rubrics.md](./references/universal_rubrics.md)).
3. **Rendered-PDF & Submission Hygiene:** Inspect the compiled PDF and source together for layout defects (widow lines/paragraphs, awkward figure placement, sparse appendix pages), leaked author comments/TODOs, and Abstract/metadata sync with the final PDF.
4. **Simulated External Peer Review:** Run an adversarial external peer reviewer calibrated to the target journal/venue.
5. **Distill & Close Loop:**
   - Distill generalizable peer-review critiques into section or manuscript rubrics via **`rubric-construction`**; once `rubric-construction` passes and the author approves, write them directly into `<section>/rubrics/` (or `manuscript/rubrics/`) as the single source of truth.
   - Apply Class A/B fixes to section drafts, run the Rubric Regression Gate on each changed section, recompile, and log Class C items for the author.
   - Update `STATUS.md`, refresh the live HTML monitor, and commit a clean git checkpoint.

---

## 3. External Skill Integration Map

Invoke external skills solely through their `contract.json` interfaces (never read callee internals or write callee-owned stores directly). Both callees are `high_stakes: true`: before each call, emit a fenced ```` ```skill-request <callee>@<version> ```` JSON block (examples in `references/calls/<skill>/`), and act strictly on the returned `status`. Retry a non-success call (`not_ready`, `needs_input`, `error`) only after changing the Request with missing facts or narrowed inputs—never blindly retry an identical Request.

| Skill & Contract | Declared Range | Stages | Request Notes | `status` Handling & Write Boundary |
|---|---|---|---|---|
| **`build-human-writing-dataset`** ([contract.json](../build-human-writing-dataset/contract.json)) | `^1.0.0` | Stage 1 | `mode: "build"` for Stage 1 step 1; `mode: "human_control"` (with `sample_label`, optional `sample_ids`) for steps 3–4, only if Stage 4 was chosen. Stage 4 may reuse its contract-shared `scripts/sample_format.py` and `scripts/sample_selection.py`. | `ready` → continue; `not_ready` → Baseline Control Gate stays closed, resolve `gaps` with a modified Request; `error` → fix Request from `errors`. Callee owns `reference_corpora/<dataset_dir>/` writes. |
| **`rubric-construction`** ([contract.json](../rubric-construction/contract.json)) | `^2.0.0` | Stages 2, 4, 5 | One rubric per Request (`mode: "construct"` or `"audit"` with `entry`); `set` = `WE1`–`WE9` + active section rubrics; `aggregation` = `"reported separately; any FAIL blocks the section"`. | `ok` → use the entry only if `check.verdict` is `pass`, else narrow or reject it; `needs_input` → log `missing` (including any sibling fix) as Class C in `decisions.md`; `error` → fix Request from `errors`. Read-only capability. |

---

## 4. Reference Documents

- [glossary.md](./glossary.md) — Canonical terms for stages, roles, rubric/voting concepts, and artifacts.
- [references/universal_rubrics.md](./references/universal_rubrics.md) — Hard-coded universal expression rubrics (`WE1`–`WE9`) and whole-manuscript logic rubrics (`WM1`–`WM9`).
- [references/orchestration_and_loops.md](./references/orchestration_and_loops.md) — Detailed orchestrator protocol, Baseline Control Gate loop, Stage 2 rubric grounding, Stage 3 (Loop 1: Review-Fix-Recheck) and Rubric Judging Method, Stage 4 (Loop 2: Style Refinement), and Stage 5 peer-review feedback.
- [references/formats.md](./references/formats.md) — File layouts for rubrics, sample banks, open warnings, grounding records, and review runs.
- [references/origin_summary.md](./references/origin_summary.md) — Empirical origin and lessons learned from the `three_group_comparison` study that shaped this skill.
