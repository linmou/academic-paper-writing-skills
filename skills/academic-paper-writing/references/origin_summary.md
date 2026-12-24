# Origin Summary & Empirical Lessons Learned

Intent: concise provenance record of the `three_group_comparison` manuscript project from initial drafting through orchestrated compilation, simulated peer review, empirical rubric grounding, corpus reorganization, and dynamic baseline control discovery—documenting why each stage of `academic-paper-writing` exists.

---

## 1. Project Progression Timeline

### Phase 1 — Section Drafting, Glossary & Data Gate Discipline (Oct–Nov 2026)
- Established dedicated section directories (`methods/`, `findings/`, `discussion/`, later `introduction/` and `literature_review/`) plus `glossary.md` (single canonical label per concept) and `STATUS.md`.
- Enforced strict **Data Gate** and **Author-Edit Respect** rules (`AGENTS.md`): all empirical numbers trace strictly to raw data sources (`observationData.md`, roster, utterances, score files), unresolved values stay in `[TBD]` / `{{ }}`, and author edits on disk are never silently reverted.
- Generalized section-level Empirical Rubric Grounding and Review-Fix-Recheck workflows into a separate `section-rubric-writing` skill (retired Dec 24, 2026; this skill replaces it).

### Phase 2 — Universal Expression (`WE1`–`WE9`), Section Polishing & Compiled Manuscript (Dec 19, 2026)
- Created universal expression rubrics **`WE1`–`WE9`** (`manuscript/rubrics/paper_writing_rubrics.md`) synthesizing first-pass human comprehension with academic concept-expression norms, and whole-manuscript logic rubrics **`WM1`–`WM8`** (`manuscript/rubrics/whole_manuscript_logic_rubrics.md`).
- Executed the Review-Fix-Recheck Loop + `WE1`–`WE9` across all five sections with logged review runs:
  - **Introduction (`I1`–`I9`):** 3 rounds, 11 fixed.
  - **Literature Review (`LR1`–`LR10`):** 2 rounds, 9 fixed.
  - **Method (`L1`–`L13`, tiers A–D):** 2 rounds, 14 fixed (building on Nov 29 author review round 1).
  - **Findings (canonical RQ1–RQ3):** 2 rounds, 17 fixed.
  - **Discussion (`DL1`–`DW5`, `DP6`, `DX6`):** Run 1 + Run 2 passed with Figure 3 generated.
- Built `manuscript/build_manuscript.py` as an aggregation-only layer compiling section drafts into `output/manuscript/` (MD/PDF/DOCX) with automated citation checks.

### Phase 3 — Simulated External Peer Review & Rubric Distillation (`2026-12-19-peer-review-run2`)
- Ran an anonymous peer review calibrated to *Computers in Human Behavior* / *Computers & Education* on the compiled 557-line manuscript (verdict: Major Revision).
- **Key pattern validated:** Distilling generalizable peer-review critiques directly into rubrics prevents regressions across future sections and papers:
  - Findings gained **Rubric 12** (separate in-session observations from retrospective workplace interviews) and **Rubric 13** (self-contained figure `*Note.*` + complete cross-group prose contrasts).
  - Discussion gained **`DX6`** (framework recommendations must match empirical gaps; separate observed practices from hypothesized mechanisms).
  - Method expanded **`L8`** (human-human IRR, per-code reliability, held-out validation, keyframe sampling) and added **`L12`** (geographic/language/ethics context) and **`L13`** (platform UI affordances and derived-task selection rules).
  - Whole-manuscript rubrics sharpened **`WM4`** (no orphan instruments; strict table arithmetic) and added **`WM8`** (venue Abstract word limit ≤250 words, self-contained figure notes, methodological citations at point of introduction).
- Applied Class A/B fixes (Abstract tightened to ≤245 words, timeline/attribution fixes, Figure 3/Table 9 notes, Stage 3 verification support for IST) while leaving author-edited counts and data-gated `[TBD]` items untouched.

### Phase 4 — Shared Reference Corpora & Empirical Rubric Grounding (Dec 23, 2026)
- Consolidated all human-authored reference corpora into one shared `reference_corpora/` directory (`full_papers/`, `methods_set/`, `discussion_set/`, `discussion_empirical_set/`).
- Grounded Discussion rubrics `DP1`–`DW5` empirically across all 18 excerpts in `reference_corpora/discussion_set/` (`HWD001`–`HWD018M`) using three parallel reader subagents, achieving **161 / 162 (99.4%)** programmatic verbatim quote verification (`discussion/rubrics/grounding_2026-12-23.md`).
- **Key insight:** Published human Discussions legitimately use concession-first foil paragraphs, spiral deepening, uneven paragraph cadence, micro-vignettes, and varied citation weaving. Updating `DP2`, `DP4`, `DP5` with grounded conditional variants and adding **`DP6`** prevented rubrics from enforcing unnatural, uniform prose.

### Phase 5 — Blind-Judge Style Loop & Dynamic Baseline Control Discovery (Dec 23, 2026)
- Ran a 6-round blind 5-judge refinement loop (`discussion/skillopt_runs/20261223_asymmetric_framework/final_report.md`) on the Discussion draft against `discussion_set/`.
  - Surfaced recurring AI-style signals (modular one-theorist-per-paragraph slotting, binary-antithesis clause pairing, setup-and-pivot clichés, self-contained paragraph-ending punchlines/caveats) and folded them into `DP6`.
  - Validated the **strict promotion gate:** because detection plateaued at 5/5 across `v4`–`v6` due to comparator citation/era mismatch and inherent comparative-study binary structure, `v3` remained the active draft while `v6` (100% content/citation preserved) was saved for optional author adoption.
- Built a clean, genre-matched, 100% pre-LLM (2016–2021) APA empirical Discussion corpus (`reference_corpora/discussion_empirical_set/`, `EDD001`–`EDD018`, `validate_dataset_ready.py` PASS) and ran **5 iterative Williams Latin-square all-human controls** (`readiness_report_2026-12-23.md`):
  - **Run 1:** `EDD016` (ACM numeric `[17]` in an APA pool) flagged 17/17 (100% false positive) → replaced with `EDD016M`.
  - **Run 2:** `EDD017` (2006 meta-signposting register) flagged 5/6 (83%) → replaced with `EDD017M`.
  - **Run 3 (mixed polish):** Failed ($\chi^2(5) = 33.2 > 11.07$); polished human prose (`EDD001`, `EDD016M`) drew 80% of false-positive picks against minor-typo/L2 peers (`EDD002`, `EDD005`).
  - **Run 4 (Version-of-Record diagnostic):** Confidence dropped to 12/12 low, zero position bias, but minor grammatical quirks still concentrated picks on two polished papers.
  - **Run 5 (quality-matched high-polish, 30 decisions):** Judge confidence dropped to **30/30 low**, and `EDD006` (4/30) and `EDD016M` (3/30) approached chance (5.0), yet residual topic singularity (`EDD013`, sole AI-topic paper, 15/30), L2/ethnographic anchors (`EDD010`/`EDD014`, 0/30), and last-position bias (`Sample F`, 13/30, $\chi^2_{\text{pos}} = 24.8$) kept source $\chi^2(5) = 32.8 > 11.07$.

### Phase 6 — Rubric Judging Experiment (Dec 23, 2026)
- Compared reviewer teams on `WE3`–`WE5` over one Discussion draft (`experiments/autoscilab_rubric_review_scaling/`): 45 reviews by three models, scored against issues confirmed by the four-judge panel (20 issues, duplicate removed).
  - One Helium and two Haiku reviews at 3 chunks found 68% of confirmed issues (60–80% across five repeats) for about $0.22, but only 50% of their flags were confirmed. This is why a judging step follows the search.
  - Requiring two reviews to agree raised precision to 68% but cut recall to 51% (two Helium, two Haiku).
  - Some issues are found by almost every review and others by almost none: one sentence was flagged in 44 of 45 reviews, another in 4 of 45, yet the judges confirmed both unanimously.
- **Live run** on the Discussion and Conclusion (`discussion/review_runs/2026-12-23-rubric-vote-run1/`; `WE3`–`WE5`, `WE7`–`WE9`, `DX1`–`DX3`): the first search confirmed 41 issues with 12 ties, and none of 14 decoys was confirmed. A second search of `WE7`–`WE9` confirmed 6 more, but repeating searches cost too much, so the method searches once per review round. Gemini 4 Carbon stopped judging after gateway timeouts; on 55 fully voted flags, dropping it changed no confirmed issue.
- **Limits of the comparison:** one draft, three rubrics, and only model-confirmed issues. The experiment's judge prompt asked whether a reader "would stumble, backtrack or misread" instead of applying the rubric's own test question.

---

## 2. Core Design Lessons Encoded Into `academic-paper-writing`

1. **Validate the human baseline control before refining style (Stage 1):** Never treat style-judge detection rates as valid until a quality-matched, uniform-citation, pre-LLM pool passes a position-balanced Williams Latin-square all-human control (`ready: true`).
2. **Match editorial polish in style-refinement comparators:** Including rough/typo-ridden human samples as "diversity" creates a perverse incentive to degrade writing quality; diversify across domain, venue, and author structure instead.
3. **Guard rubric additions with set-level conflict checks (`rubric-construction` `S1`–`S5`):** Style-judge signals (`DP6`) and peer-review updates must be checked against `WE1`–`WE9` and section rubrics so new criteria never silently conflict with syntactic clarity or epistemic calibration.
4. **Enforce strict Promotion Gates and Data Gates:** Never overwrite an incumbent draft when a style candidate does not beat it, and never fill `[TBD]` placeholders or resolve author-edited count conflicts without explicit author confirmation.
5. **Close the peer-review → rubric loop:** Every simulated or real peer-review pass should upgrade the rubric set (not just patch one sentence), compounding quality across sections and future papers.
6. **Tie every rubric pass to the text that was scored (Rubric Regression Gate):** On Dec 23, 2026, style rewrite `v3` (`3f6ad71`) broke up a list that style judges had flagged and lost the definition of *AI builder* it held (`DL3`, `WE1`). The run logged no rubric recheck, `STATUS.md` still showed the Dec 19 pass, and detection stayed at 5/5.
7. **Separate finding from voting (Rubric Judging Method):** Let low-cost finders over-flag in one pass and let a mixed-family panel of rubric judges vote once (Cost-effective judging method). The Phase 6 runs used the Expensive judging method (stronger rubric judges voting twice), which cost too much per rewrite; the Cost-effective method has not been compared with it.
