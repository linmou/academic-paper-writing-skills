# Orchestration, Baseline Control & Refinement Loops

Intent: operational playbooks for the five stages of `academic-paper-writing`—covering orchestrator coordination, Stage 1 human baseline control, Stage 2 rubric grounding, Stage 3 (Loop 1: Review-Fix-Recheck), Stage 4 (Loop 2: Style Refinement), and Stage 5 compilation and peer-review feedback. Canonical terms are defined in [glossary.md](../glossary.md).

---

## 1. Orchestrator & Workspace Protocol

### Coordination Rules
1. **Lock shared interfaces first:** Before spawning section agents, freeze canonical RQ wording, `glossary.md`, and section boundaries (what belongs in Method vs. Findings vs. Discussion).
2. **Disjoint write ownership:** Assign every agent an explicit list of files it may create or edit. No two concurrent agents may edit the same file.
3. **Subsection fan-out threshold:** Keep a section with one agent when it is short or tightly coupled. Split into parallel **subsection agents** when a section has **$\ge 3$ distinct empirical or theoretical blocks** (e.g., RQ1/RQ2/RQ3 subsections in Findings, or independent conceptual streams in Literature Review/Discussion), with a section-lead pass afterwards to verify transitions and cross-subsection counts.
4. **Aggregation-only `manuscript/`:** Section drafts live in `<section>/`. `manuscript/` holds only front matter (`00_front.md`), references (`07_references.md`), appendices, manuscript-level rubrics, and the build script (`build_manuscript.py`). Compiled outputs go to `output/` (git-ignored).
5. **Live HTML monitor & git checkpoints:** After every completed stage or settled review batch, update `STATUS.md`, regenerate the live HTML progress monitor (showing section status, rubric pass rates, open Class C blockers, and build status), and commit a clean git checkpoint referencing the stage/run ID.

---

## 2. Stage 1 — Human Baseline Control (`high_quality_baseline_control_set`)

### Why Quality Matching Is Mandatory
Empirical control runs proved that mixing rough, typo-ridden, L2, or inconsistently cited human papers with polished peer-reviewed papers breaks blind AI-authorship evaluation: style judges treat typos and roughness as "human" cues and falsely flag clean, well-structured human prose as "AI." Optimizing an AI draft against an unvalidated pool pressures the writer to degrade clarity rather than remove genuine AI tells.

### Dynamic Pruning & Replacement Loop

Run step 1 always and steps 2–5 only if the author chose Stage 4. Run this loop per target genre (e.g., empirical Discussion, Methods) through **`build-human-writing-dataset`**'s `contract.json` (emit a `skill-request build-human-writing-dataset@1.0.0` block before each call):

1. **Build initial quality-matched pool (`mode: "build"`):**
   - Specify 100% **pre-LLM** (accepted/published pre-late-2022), copy-edited **Versions of Record** matching the target manuscript's rhetorical unit, word-count band, and citation style (e.g., APA author–year) in `target` and `constraints`.
   - Proceed only when the Response returns `status: "ready"`; on `not_ready` or `error`, resolve `gaps`/`errors` before continuing.
2. **Run all-human control (`mode: "human_control"`):**
   - Pass `dataset_dir`, `mode: "human_control"`, the exact `sample_label` used in Stage 4 style-judge packets, and optional `sample_ids` for targeted subset refinement.
3. **Diagnose failures systematically (when `status: "not_ready"`):**
   - Inspect `gaps` and the `control_report` returned by the callee (`ready`, `readiness_tier`: `strict_uniform` | `low_confidence_calibrated` | `failed`, `chi_square`, `low_confidence_rate`, `high_confidence_count`, `max_selection_proportion`, `selected_source_count`, and `position_bias_detected`).
   - Do not treat strict $\chi^2$ uniformity as the sole pass signal under forced-choice 1-of-*k* judging: `low_confidence_calibrated` passes when all structural gates hold, $\ge 90\%$ of decisions are `low` confidence, `0` are `high`, no source takes $\ge 50\%$ of picks, and $\ge 2/3$ of sources receive selections.
   - Read style-judge rationales for every over-selected sample (false positive) and every zero-selected sample (unfairly "obviously human" anchor). Common failure modes:
     - *Citation or format mismatch* (e.g., numeric `[17]` inside an APA pool) → replace immediately.
     - *Era or meta-signposting mismatch* (e.g., older textbook-style meta-narration) → replace with contemporary pre-LLM journal prose.
     - *Topic singularity* (e.g., the sole AI-topic paper in a general education pool draws AI-authorship picks) → either match topic across all samples or remove the lone AI-topic outlier.
     - *Editorial roughness / L2 phrasing / source typos* (0% selection anchors that inflate $\chi^2$ by pushing picks onto polished peers) → replace with native-edited Version-of-Record prose.
4. **Prune, replace, and re-test:** Request replacement sources via `mode: "build"` or pass a refined `sample_ids` list to `mode: "human_control"` (never blindly retry an identical Request).
5. **Baseline Control Gate:** Repeat (up to 3 iterations) until `mode: "human_control"` returns `status: "ready"`. Only then designate the pool as `high_quality_baseline_control_set` and unlock Stage 4 (Loop 2).

---

## 3. Stages 2–3 — Rubric Grounding & Review-Fix-Recheck (Loop 1)

### Four Mandatory Rubric Dimensions per Section
Every section's rubric set must cover four explicit dimensions without overlap:
1. **Sentence-level expression:** Inherit `WE1`–`WE9` from [universal_rubrics.md](./universal_rubrics.md) by reference (do not duplicate).
2. **Inner-section craft & structure:** Section-specific rhetorical moves, progression, and subsection jobs.
3. **Cross-section coherence & RQ alignment:** Exact glossary labels, RQ mapping, and clean handoffs to neighboring sections.
4. **Empirical/theoretical warrant & Data Gate:** Count/table/figure agreement, distinction between observed vs. self-reported/hypothesized claims, and zero invented placeholders.

### Derive, Ground & Audit Section Rubrics (Stage 2)
1. **Draft candidate rubrics** from three inputs: `reference_corpora/`, draft failure history (`git log -p`, prior `fix_log.md`), and verbatim author feedback. Common section-craft seeds to consider (always verified against `reference_corpora/` and audited via `rubric-construction`): for Introduction—conflict-driven motivation, an explicit 2–3 sentence contribution statement, and keeping method-level details out of the Introduction; for body sections—one-point-per-paragraph unity (each paragraph summarizable in one short sentence).
2. **Empirical grounding against `reference_corpora/`:**
   - Write `<section>/rubrics/grounding_<date>/extraction_instructions.md` specifying each rubric's test and per-paper JSON schema (`meets | partly | does_not | not_applicable`, practice summary, verbatim quotes).
   - Fan out parallel reader subagents (~5–6 papers each; resume-safe by skipping existing JSONs).
   - Programmatically verify every verbatim quote against raw source text (alphanumeric match) and report verified/total.
   - **Change rule:** If published papers frequently depart for a rhetorically accepted reason (e.g., concession-first foil paragraphs, spiral deepening), relax the rubric or add a conditional variant. If they depart through a genuine flaw (count errors, causal overclaiming), keep the rubric strict and document why.
   - Record results in `<section>/rubrics/grounding_<date>.md`.
3. **Audit via `rubric-construction`:** Emit a `skill-request rubric-construction@2.0.0` block with `set` containing `WE1`–`WE9` + active section rubrics and `aggregation` set to `"reported separately; any FAIL blocks the section"`. Accept the entry only when `status: "ok"` and `check.verdict == "pass"`; on `needs_input`, log `missing` (including any sibling merge/split/drop fix) as a Class C item in `decisions.md`.
4. **Seed sample bank & persist:** Populate real fail/pass pairs from git history/review runs, settle rubric statuses with the author in one batch, and—once `rubric-construction` passes and the author approves—write the settled rubrics directly into `<section>/rubrics/` (or `manuscript/rubrics/`) as the single source of truth.

### Section Review-Fix-Recheck Loop (Stage 3, Loop 1)
1. **Align:** State target draft, active rubrics (`WE1`–`WE9` + section rubrics), and run folder `<section>/review_runs/<YYYY-MM-DD>-<slug>-run<N>/`. Read prior `decisions.md` so settled decisions are not reopened, and `<section>/rubrics/open_warnings.md` for repairs already tried.
2. **Review (Round *k*) — Chunk & Bundle Sizing:**
   - **Per-call cognitive-load budget (`passage`-scope rubrics):** Bundle **3 related rubrics per finder call** ($n_r = 3$, e.g., `WE1`–`WE3`, `WE4`–`WE6`, `WE7`–`WE9`, and 3-rubric bundles for `passage`-scope section rubrics) and partition the section into contiguous, paragraph/table-intact chunks so $\text{chunk\_words} \times n_r \le 2{,}800$ word-rubrics:
     $$n_c = \left\lceil \frac{\text{section\_words} \times n_r}{2{,}800} \right\rceil \quad (\approx 550\text{–}900\text{ words per chunk at } n_r = 3)$$
     *(Rule of thumb: $n_c = 1$ for ~600w Intro, $n_c = 2$ for ~1,400w Literature Review, $n_c = 4\text{–}5$ for ~2,900–3,400w Methods/Findings/Discussion.)* Avoid $n_r = 1$ (triples calls without improving F1) and overloaded bundles ($\text{load} > 3{,}600$ word-rubrics, where recall collapses toward a salient-issue floor).
   - **Rubric scope:** Decide what each rubric's finder must see, then find and confirm flags with the Rubric Judging Method below. The word budget applies to `passage` scope only.
   - Before calling FAIL, check the grounding record: if the draft matches legitimate mainstream practice, log a Class C "revise rubric" item rather than forcing a bad draft edit. Write `review_round_<k>.md` before editing.
3. **Fix by Class:**
   - **Class A (mechanical):** Fix directly (arithmetic, missing note, undefined term, broken reference).
   - **Class B (wording/claim):** Fix and log before/after in `fix_log.md`; show diff for author veto unless running unattended.
   - **Class C (data-gated / author decision):** Do not edit; add options + recommendation to `decisions.md` and ask in one batch per round.
4. **Re-review & Sync:** In Rounds 2+, check only the changed passages and the affected rubrics, as the Rubric Regression Gate describes, and record results in `review_round_<k+1>.md`. Stop when the gate passes or one of its stop conditions applies. Sync applied before/after pairs into the sample bank, update `glossary.md`, rebuild displays/manuscript, and write `summary.md`.

### Rubric Judging Method (All Rubrics)

Real issues are easy to confirm but hard to notice, so several **finders** search once in parallel, and a blind panel of **rubric judges** votes on what they find. Run it with [scripts/rubric_vote.py](../scripts/rubric_vote.py); its `config.json` lists the draft, the previous check, `finders`, `judges`, `passes`, `bundles`, scopes, companion files, and author rulings.

**Judging method:** use the option the author chose before Stage 3. If no choice is recorded in `decisions.md`, ask first.

| Config key | Cost-effective | Expensive |
|---|---|---|
| `finders` | `["helium", "haiku", "haiku"]` | `["opus", "astra", "neon", "carbon", "helium", "haiku"]` |
| `judges` (rubric judges) | `["sonnet", "haiku", "helium"]` | `["opus", "astra", "neon"]` |
| `passes` (votes per rubric judge) | `1` | `2` |
| `confirmed` / `tied` / `rejected` | 2–3 / none / 0–1 of 3 | 4–6 / 3 / 0–2 of 6 |

Compare a candidate only with an incumbent scored by the same judging method. If the author changes the method, score the incumbent again first. The exact model calls are in `MODELS` in the script.

**What to check:**
- **First check of a section:** the whole text against all active rubrics, with `previous` set to `null`.
- **After a rewrite:** only the changed passages and the affected rubrics. Set `previous` to the last scored draft and its `results.json`. The script then searches only paragraphs that changed and carries over open flags in the rest. In `config.json`, list every `passage`-scope rubric, plus only those `section` and `cross` rubrics that the edit could affect. A rubric is affected when the edit changes something it tests, such as a definition, a claim, a count, a heading, paragraph order, or a companion file. A rubric that is not listed keeps its last score, marked `carried over`.

**First, give every active rubric a scope** by asking what a finder must see to notice a violation, and list the scopes in the run folder. A rubric that fits two rows is checked at both.

| Scope (`config.json`) | The violation is | Finder sees | Examples |
|---|---|---|---|
| `passage` | visible inside one sentence or paragraph | one chunk | `WE3`–`WE6`; a section rubric on how a paragraph opens |
| `section` | something missing, repeated, or inconsistent within the section | the whole section | `WE1`, `WE2`, and `WE7`–`WE9` (also `passage`); a section rubric on overlap between subsections |
| `cross` (cross-document) | a mismatch with, or an omission from, another file | the whole section plus the companion files the rubric names | `WM3`; a section rubric that checks claims against Findings |

Check deterministic mechanical rules by script first before spending LLM finder calls; finders handle what a script cannot decide:
- Counts, citations, glossary labels, and first-use abbreviation expansion.
- Structural & formatting hygiene: no lone subsections (a section containing only one subsection), contractions (`don't` → `do not`), `i.e.`/`e.g.` punctuation, inconsistent hyphenation/naming (`pre-training` vs. `pretraining`), mixed numeric precision (`81.23%` vs. `81.2%`), and excessive bolding or dashes.
- Dedicated caption pass (captions are edited late and easily missed during body-prose chunking).
- *(LaTeX sources only)* `\citet` vs. `\citep` grammatical check and missing space before citations.

1. **Find:** Bundle up to 3 rubrics of the same scope per call. For `passage` scope, split the section so that chunk words × 3 ≤ 2,800. Every finder checks every bundle (and chunk) independently. Each flag gives `rubric`, `line`, an exact `quote`, and a one-sentence `problem`; a problem spanning a paragraph is quoted by its first sentence and line range. Keep every flag, including those only one finder raised.
   - At `section` and `cross` scope, tell the finders to report only what a single chunk cannot show. When something is missing there is nothing to quote, so leave `quote` empty and state in `problem` what is missing and where it belongs.
2. **Pool:** Build one list per bundle.
   - Check every quote against its source file by script. Correct a misquote from its line; drop and log a flag whose passage does not exist.
   - Within one rubric, have the first rubric judge merge flags that describe the same problem, even when they quote different parts of the sentence. Keep a passage flagged under two rubrics as two flags.
3. **Vote:** Each rubric judge votes on every flag, once per pass, with the flags in a different order for each rubric judge and pass. Rubric judges vote alone and never see each other's votes or reasons. Skip a bundle with no flags to judge.
   - **Isolation:** Run every rubric judge in a new empty folder. Claude runs without tools or project settings (`--tools "" --setting-sources ""`). A Codex reply that used a tool is discarded. The Gemini CLI does not report tool use, so the empty folder is its only safeguard.
   - **Per call:** one bundle of at most 3 rubrics and 20 items: up to 18 flags plus 2 decoys, which are clean passages nobody flagged (`passage` scope only). **Judge every flag: split a longer list across as many calls as it needs.** Include the full text of those rubrics, the author's earlier rulings, the `glossary.md` terms, the whole section, and, for `cross` rubrics, the companion files the finders saw. The word budget does not apply here, because rubric judges check specific flags instead of searching the text.
   - Withhold who raised a flag, how often, and which items are decoys.
   - Ask whether the flag is a real violation of the rubric's own test question, reading the full sentence around the quote. "The meaning is clear from context" does not excuse a violation: "Once an idea cleared those literacy thresholds" breaks `WE3` because the educators, not the idea, cleared them.
   - Each verdict gives `violation` (`true`/`false`), a one-sentence `reason`, and, when `true`, whether the rubric's `fail_fast` or `FAIL` rule applies.
4. **Decide by majority of all votes:** Fix a `confirmed` flag by class. Log a `tied` flag as Class C with both sides' reasons for the author to rule on. An author ruling overrides any vote. Record it in `decisions.md` and pass it to the rubric judges in later rounds.
5. **Score each rubric from its confirmed flags:** none = `5` (`PASS`); at least one = `3` (`WARN`); `1` (`FAIL`) when most `yes` votes on any confirmed flag say `fail_fast` applies, or when the first rubric judge finds that the confirmed flags together match its Score 1 description.
6. **Check the run:** An unreadable or incomplete reply is a failed call: repeat it, never read it as "no issues". A confirmed decoy may be a real issue the finders missed, so log it as Class C. If two or more decoys, and more than one in ten, are confirmed, the rubric judges accept too much: the script marks the run invalid (`valid: false`). Do not use its scores; ask the author.
7. **Record:** Save the pool, prompts, replies, and vote counts in the run folder (`results.json` and `calls/`), and list `confirmed`, `tied`, and `rejected` flags in `review_round_<k>.md`.

If a model fails three times, the script stops and keeps the finished calls. Ask the author whether to wait, replace the model, or continue with fewer rubric judges; change `finders` or `judges` in `config.json` only after the answer. Evidence and limits: [origin_summary.md](./origin_summary.md), Phase 6.

### Rubric Regression Gate (Every Rewrite, All Stages)

Run once per rewrite batch. Commit the draft before rewriting it (including any uncommitted author edits), and commit the rewrite only after the gate passes.

1. **Check the incumbent's record:** Compare `git hash-object <draft>` with the hash in its latest `rubric_check_*.md`. If they differ or no record exists, score the incumbent first; it is the comparison baseline.
2. **Score what changed:** Run the Rubric Judging Method on the changed passages and the affected rubrics, with `previous` pointing to the incumbent's check. The active set is `WE1`–`WE9`, every section rubric, and `WM3`. A rubric added since the incumbent's check has no earlier score, so check it once on the whole section in a separate run with `previous` null. A flag newly confirmed in text the rewrite left unchanged counts against the incumbent too, so a lucky find is not mistaken for a regression. Apply each rubric's full test question by reading; a grep in its "check" column is only an aid.
3. **Check definitions:** List every term the incumbent defines and every `glossary.md` term the candidate uses that this section must define. Each needs an explicit definition at its first use in the candidate.
4. **Verdict:** Pass with no FAIL, no score of 1, and no rubric scored below the incumbent. Warnings may remain. Otherwise return the failed rows to the writer and repeat. Stop without a pass when:
   - **three rewrites have failed**;
   - **the structure is the problem:** the remaining failures need an overall rewrite of the section, not local repairs; or
   - **several regressions are tradeoffs:** for more than one pair of rubrics, repairs that raise one keep lowering the other, and you cannot find wording that satisfies both.

   On stopping, `git restore <draft>` and log the reason as Class C in `decisions.md`, with the rubrics involved and the repairs that show it. If the author edited the draft during the rewrite, ask before restoring.
5. **Record:** Write `rubric_check_<candidate>.md` in the run folder with the candidate's hash, one row per rubric (`rubric | incumbent | candidate | quoted evidence`), and the definition list. Mark a rubric the edit did not affect as `carried over` with the run that scored it. A rubric with neither a score nor a carried score counts as FAIL.
6. **Keep evidence of remaining warnings:** Add each open warning to `<section>/rubrics/open_warnings.md` ([formats.md](./formats.md)): the quote, the rubric judges' reasons, the repairs tried and why each failed. Mark a row `resolved` when a later check clears it. Later rounds start from this list, and a rubric that keeps warning across rounds is a candidate for revision.
7. **Update `STATUS.md`:** Store the pass with the scored hash. When the draft's hash no longer matches, set the section to `needs recheck`. Author edits stay in place; they only trigger the recheck.

---

## 4. Stage 4 (Loop 2: Style Refinement — Style Judge → Complement Rubrics → Revise Draft)

**Optional:** Run this loop only if the author chose Stage 4 after hearing what it does, what it needs, and when to skip it (`SKILL.md`, Stage 1, step 2). If no answer is recorded in `decisions.md`, ask first.

**Prerequisite:** The section's current text passed Stage 3 (Loop 1; its hash matches the latest `rubric_check_*.md`) AND Stage 1 `high_quality_baseline_control_set` is `ready: true`.

1. **Build balanced blind packets:**
   - Select length-matched ($\pm 15\%$) human comparators from `high_quality_baseline_control_set` using `build-human-writing-dataset`'s contract-shared `scripts/sample_selection.py` (requiring diversity on $\ge 2$ metadata dimensions).
   - Render the AI candidate and all human comparators through `build-human-writing-dataset`'s contract-shared `scripts/sample_format.py` (`prose-v1`: plain UTF-8 prose, no headings, no metadata, uniform typography).
   - Place the candidate across **balanced packet positions** (e.g., 5 packets with the candidate in positions A, B, C, D, E) to cancel style-judge position bias.
2. **Run independent style judges:**
   - Spawn one fresh, isolated style judge per packet with neutral labels (`Sample A`–`Sample F`) and zero access to manifests, paths, or prior rounds.
   - Each style judge returns its chosen sample, confidence (`low | medium | high`), and concrete stylistic rationales.
3. **Partial-access reflection & signal aggregation:**
   - The writer **never reads raw dev human samples**—only the aggregated style-judge feedback, detection counts, and current rubrics.
   - Filter out single-packet noise; extract stylistic tells recurring across **$\ge 2$ packets** (e.g., modular one-theorist-per-paragraph slotting, relentless binary-antithesis syntax, setup-and-pivot clichés, formulaic paragraph-ending scope caveats).
4. **Complement rubrics safely (Conflict Check):**
   - Formulate durable, generalizable style signals as candidate rubric additions or refinements.
   - Pass every candidate through **`rubric-construction`** (`skill-request rubric-construction@2.0.0`, with `set` containing `WE1`–`WE9` + the section's active rubrics and `aggregation: "reported separately; any FAIL blocks the section"`). Use the entry only if `status: "ok"` and `check.verdict == "pass"`; reject or narrow any candidate that conflicts with `WE1`–`WE9`, and log `needs_input` in `decisions.md`.
   - Write author-approved additions (after `rubric-construction` passes) directly into `<section>/rubrics/` (or `manuscript/rubrics/`) as the single source of truth.
5. **Revise draft:** Apply the complemented rubrics while verifying **100% preservation** of claims, term definitions, counts, citations, tables, figures, and Data Gate placeholders. When breaking up a flagged structure (e.g., a numbered list), carry over any definition it holds. When a style signal conflicts with an active rubric, the rubric wins.
6. **Run the Rubric Regression Gate (§3)** on the candidate. Send only passing candidates to style judges.
7. **Enforce Promotion Gate:**
   - Re-evaluate in a fresh blind round. **Promote** the candidate to the active section draft **only if** it has a passing `rubric_check_<candidate>.md` **and** style-judge detection count or confidence strictly improves over the incumbent. If detection plateaus (e.g., due to inherent study structure), keep the incumbent, preserve the clean candidate for optional author adoption, and stop rather than looping indefinitely.

---

## 5. Stage 5 — Compilation, Logic Audit & Peer Review

1. **Compile from section folders:** Run `python3 manuscript/build_manuscript.py` (or project equivalent) to assemble Markdown, PDF, and DOCX into `output/manuscript/`. Run automated forward and reverse citation checks and verify sequential Table/Figure numbering.
2. **Whole-manuscript logic audit (`WM1`–`WM9`):** Audit the compiled manuscript against all 9 criteria in [universal_rubrics.md](./universal_rubrics.md). Fix Class A/B issues in the owning section files (never only in `output/`), run the Rubric Regression Gate (§3) on each changed section, and recompile.
3. **Rendered-PDF & submission hygiene pass:** Inspect the compiled PDF and final source together for layout and release defects that text-only passes miss: widow lines/paragraphs, awkward figure placement, sparse appendix pages holding a single small figure, spacing glitches, leaked author comments/TODOs, and Abstract/metadata sync between the submission portal and the final PDF.
4. **Simulated external peer review:** Spawn an independent peer reviewer adopting the target journal's standards (e.g., *Computers in Human Behavior* / *Computers & Education*) to produce a structured Major/Minor comment report.
5. **Distill peer review back into rubrics:**
   - Separate every comment into:
     - **Generalizable principle** → draft/update the relevant section or manuscript rubric via **`rubric-construction`** (`skill-request rubric-construction@2.0.0`), and—once it passes and the author approves—write the additions directly into `<section>/rubrics/` (or `manuscript/rubrics/`) as the single source of truth.
     - **Class A/B manuscript fix** → apply to the owning section draft, log in `fix_log.md`, run the Rubric Regression Gate (§3) on the changed section, and recompile.
     - **Class C data-gated or author-decision item** → record in `decisions.md` and `STATUS.md` without altering author-edited data or inventing missing values.
6. **Close & checkpoint:** Update `STATUS.md`, refresh the HTML progress monitor, and commit a checkpoint with the peer-review run ID and rubric updates listed in the commit message.
