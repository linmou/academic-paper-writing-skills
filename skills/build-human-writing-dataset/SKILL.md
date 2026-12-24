---
name: build-human-writing-dataset
description: Build broad, justified, directly usable datasets of human-authored writing samples for style inspection, benchmark construction, detector evaluation, academic style comparison, or human-writing reference corpora. Use when the user asks to collect, curate, expand, balance, materialize, access-check, extract, package, or document a test dataset made from human works, especially when coverage breadth, source accessibility, sample files, and a concrete inclusion reason for every data point matter.
---

# Build human writing dataset

## Core purpose

Construct a directly usable dataset of human-authored writing samples with broad distributional coverage. Optimize for coverage, traceability, materializability, extractability, and justified inclusion. Do not stop at a manifest or source-artifact cache when the user asks to build or construct a dataset. If a source cannot be obtained or cannot yield a usable sample, replace it with a high-quality accessible source that preserves the coverage function as much as possible. Do not build a scoring rubric. Do not design a human-vs-synthetic separation workflow unless the user explicitly asks for synthetic controls; the default dataset contains only human works.

When the dataset will be used as a comparator for AI-authorship judgments, the dataset itself owns two additional quality controls: metadata-driven diversity when selecting comparator subsets, and an all-human false-positive control using the same judge presentation. These controls assess reference-set validity; AI-versus-human packet orchestration belongs to the calling workflow.

## Call interface

Another skill calls this one through [contract.json](contract.json) and gets its Response JSON back. `mode: build` is the workflow below up to step 17; `mode: human_control` is step 18. A direct user request needs no Request or Response JSON.

## Non-goals

- Do not create Rubrics/Rubiks, rating scales, or quality scores unless requested.
- Do not add a separate human-authored vs synthetic/control-sample split; assume the dataset target is human-authored samples only.
- Do not spend process budget on licensing review unless the user asks. Follow active platform instructions when source text extraction or quoting is requested.
- Do not use paywall-circumvention or unauthorized access routes. Prefer open-access publisher pages, author-hosted PDFs, institutional repositories, ERIC, PubMed Central, arXiv, OSF, DOAJ-listed journals, government/institutional reports, and public web pages.
- Do not pad the dataset with famous or convenient works if they do not improve coverage.
- Do not call a dataset complete when only a manifest exists.
- Do not ask the user to retrieve inaccessible sources. The skill owns the replacement loop.

## Workflow

1. Restate the dataset target: domain, language, genre, unit size, intended use, and any hard constraints.
2. Define coverage axes before collecting samples.
3. Draft a coverage matrix with desired variation across axes.
4. Add candidates only when each candidate fills a coverage need.
5. Distinguish canonical source identity from practical access route.
6. Verify materialization status before finalizing.
7. Cache or link selected source artifacts when possible.
8. Extract one usable sample text file per included data point. If active instructions or source conditions prevent extraction from a candidate, replace that candidate with a source that can be extracted.
9. Record a sample ledger row for every included data point.
10. Inspect distribution gaps, access gaps, extraction gaps, and near-duplicates.
11. Replace unavailable or non-extractable samples by coverage function, not by shallow topic match.
12. Repeat materialization, extraction, and replacement until every included row has a usable sample file.
13. Use `scripts/extract_samples.py <dataset_dir> --num-workers <N> --resume` when local artifacts are available. For rows it cannot extract, add `start_cue`/`end_cue` to the manifest and rerun with `--ids <those rows>` to cut them in manual span mode (see Extraction).
14. Manually inspect every `samples/*.txt` before readiness validation. Check the opening, middle, and ending text for mid-sentence starts, wrong-section extraction, section/page headers, numbered subsection markers, figure/table/caption references, OCR residue, table/list residue, source metadata, extraction notes, and any phrase that reveals the sample category or source context. Repair the sample by direct text editing or replace the source; do not encode these small judgment calls as new extractor heuristics.
15. Run a body-only leakage scan after manual inspection. Treat any hit as a blocker until manually reviewed and either repaired or explicitly judged harmless in the readiness report.
16. Record each source-checked sample with `scripts/record_review.py <dataset_dir> --ids <ID ...> --note "<check or repair>"`.
17. Run `scripts/validate_dataset_ready.py <dataset_dir>`.
18. When the dataset is used for AI-authorship judgment, run `scripts/build_human_control_packets.py --sample-label "<genre named in the real judge prompt>"` (required) and collect repeated judge decisions with the ordinary blind prompt (recording `confidence: "low" | "medium" | "high"` on every decision). The builder lays the packets out as a Williams Latin square: one packet per sample, every sample shown once in every position, and every sample directly after every other sample once. Judges often prefer a position (for example, the last sample), so with random shuffles a sample that happens to land in that position more often looks "AI-like" for reasons unrelated to its text. Give every packet the same number of fresh, independent calls (6 packets × 6 calls = 36 decisions by default, or >=30 decisions = 5 per packet) so the balance survives. Run `scripts/evaluate_human_control.py` on the private answer key and judge results, passing `--expected-sources` if the packets did not use the default six humans. Require at least 30 decisions, a position-balanced design, equal decisions per packet, and zero `high`-confidence false positives, passing under one of two tiers: **`strict_uniform`** (`chi_square <= critical` at `alpha = .05`, `df = sources - 1`) or **`low_confidence_calibrated`** (for forced-choice 1-of-*k* judging where mild tie-breaking skews `chi_square`, but `>= 90%` of decisions are `low` confidence, `0` are `high`, no single source takes `>= 50%` of picks, and at least two-thirds of sources receive selections). Report `position_bias_detected` as well: with a balanced design a position preference adds noise but cannot bias the source test, yet real AI-vs-human packets must balance the candidate's position for the same reason. For writing-optimization comparators, apply the **Dynamic High-Quality Baseline Control Loop** below to iteratively prune irrelevant-cue or low-quality outliers until convergence (`ready: true`), or document any residual failure transparently in `high_quality_baseline_control_set.json` and the readiness report. A failed control blocks claiming a calibrated baseline in authorship evaluation.
19. Output the dataset files, readiness report, access status, exclusion notes, and remaining gaps.

## Completion gate

A dataset is complete only when it passes this gate:

- `samples/<sample_id>.txt` exists for every included row.
- `samples/<sample_id>.txt` contains only the judgment-facing writing sample, not article titles, author names as source metadata, venue names, DOI/URL strings, publisher boilerplate, license text, article-page headers, abstract/keyword metadata, table blocks, extraction notes, coverage labels, sample ids, file paths, or category labels.
- `samples/<sample_id>.txt` does not contain article apparatus that can cue source extraction: numbered headings such as `2.1`, `3 Participants`, visible section labels such as `Introduction`, `Definitions`, `Abstract`, `References`, figure/table references such as `Fig. 1`, `Table 3`, caption fragments, page headers, page numbers, or downloaded-by/library strings.
- Samples come from the requested rhetorical unit (discussion, conclusion, methods, results, introduction, literature review, reflection, argument, ...) or a clearly equivalent body-prose passage. Text from any other section is wrong even when it reaches the target length: a discussion dataset rejects methods and participant descriptions, a methods dataset rejects introductions, hypotheses and results, and every dataset rejects tables, captions, and reference-adjacent text.
- Samples should look like ordinary prose excerpts. A long one-line paragraph, embedded table text, list-like residue, or abrupt internal heading is a blocker for judgment-facing samples unless the requested genre itself calls for that form.
- Each sample's word count lies inside its `target_length_words` range; the validator enforces the bounds exactly, so widen a row's range deliberately rather than accepting a near miss.
- Each sample has extraction metadata in `sample_extraction_log.csv`.
- The agent has manually inspected every sample file as body-only prose and resolved visible extraction artifacts before declaring readiness.
- Each included row has a concrete inclusion reason and a selected local source artifact or stable source path.
- `readiness_report_YYYY-MM-DD.md` says the dataset is ready.

Manifest files, access checks, and local source artifacts are intermediate work products, not terminal deliverables. Never imply readiness from `metadata.csv` alone.

Use `scripts/validate_dataset_ready.py <dataset_dir>` as the final gate. If it fails, continue extraction or replacement. Do not answer as if the dataset is complete.

Use `scripts/extract_samples.py <dataset_dir> --num-workers <N> --resume` as the standard extraction path once `local_artifact_manifest.csv` is ready. Run it before any manual selection, even when you expect rows to fail: its per-row failure reasons are the recorded justification for selecting those rows by hand. Do not predict failure from reading the code. Hand-picked passages go through the same script in manual span mode, and reviews are recorded with `scripts/record_review.py`. Dataset-local extraction scripts should be wrappers or provenance copies only; do not write span cutters or log builders for each test set unless the sample unit genuinely needs custom parsing.

## Manual body-only audit

The extractor is allowed to be rough; the final dataset is not. Before declaring readiness, manually open every sample file and perform this audit:

- Confirm the first sentence starts naturally and is not a section title, mid-sentence fragment, abstract opener, introduction opener, or metadata residue.
- Skim the middle of the sample, not only the first and last lines. Look for internal article apparatus: `Fig.`, `Figure`, `Table`, `Tab.`, numbered headings, participant tables, appendix mentions, downloaded-by strings, page headers, journal headers, reference-list fragments, and caption flow.
- Check whether the passage matches the requested rhetorical unit. Excerpts from a neighbouring section are wrong even if they are human-authored and well written (for example, method or participant text in a discussion dataset, or aims and hypotheses in a methods dataset).
- Remove run-in headings ("Statistical analysis. We ran ...") and cross-references that point outside the excerpt ("see Section 2.2", "Table S1", "in the Results section", "see Appendix"). Anonymized self-citations ("Author, 2016") and footnote markers are source cues too.
- For two-column PDFs, confirm the reading order against the PDF; floats can interleave the columns in `pdftotext` output.
- Check paragraph shape. If a PDF extraction produced one very long paragraph, restore natural paragraph breaks from the source text or select a cleaner passage.
- Check obvious extraction/OCR joins and broken words. Repair small artifacts directly; replace the sample if artifacts are dense.
- After every manual repair, run `scripts/record_review.py <dataset_dir> --ids <ID> --note "<repair>"`. Do not hand-edit the log: the script recomputes the word count and hash, and keeps the cues.
- After repairs, rerun the body-only leakage scan and the readiness validator. Do not rely on a previous pass after editing files.

For academic section datasets, a practical leakage scan should include at least: numbered heading patterns, run-in headings, `Section N` and `Appendix` cross-references, `Fig.`, `Figure`, `Tab.`, `Table`, `Abstract`, `Keywords`, `Introduction`, `Definitions`, `References`, `Acknowledg`, DOI/URL/email strings, publisher or journal headers, downloaded-by strings, sample ids, file paths, and known OCR artifacts seen during inspection. The scan is a tripwire, not the judge; all hits require manual review.

## Coverage axes

Select axes that matter for the user task. Prefer a small set of meaningful axes over exhaustive bookkeeping.

Common axes:

- Genre: article, essay, dissertation, discussion section, review, blog, speech, report, memo, textbook, fiction, forum post.
- Domain: education, HCI, CS, medicine, law, policy, humanities, business, journalism, personal writing.
- Venue type: peer-reviewed journal, conference, book, institutional report, magazine, newspaper, personal site.
- Audience: specialist, practitioner, policymaker, student, general public.
- Formality: highly edited, moderately edited, informal, conversational.
- Author profile: academic, professional practitioner, journalist, student, independent writer.
- Time period: historical, pre-LLM-era contemporary, post-LLM-era contemporary.
- Region and language variety: country, dialect, first-language/non-native academic English when relevant.
- Rhetorical function: argument, synthesis, methods explanation, interpretation, critique, reflection, instruction.
- Length and granularity: sentence, paragraph, section, full article, excerpt.
- Access/materialization: direct PDF, open HTML, repository landing page, manual-only, blocked, timeout, local file.
- Extraction readiness: extracted text sample, source artifact only, section locator only, blocked by source, blocked by active instruction, needs manual section selection.

For human-writing style datasets, prioritize axes that change prose texture, not only topic labels.

## Inclusion rule

Each data point must earn its place. Include a sample only if it adds one of the following:

- Coverage of an underrepresented genre, domain, author type, venue, time period, register, or rhetorical function.
- A useful contrast with existing samples.
- A boundary case that prevents the dataset from becoming too clean or narrow.
- A representative example of a common human writing pattern.
- A needed negative case inside the human-only distribution, such as awkward, formulaic, translated, highly edited, or bureaucratic human writing (for general detector-evaluation benchmarks; see the writing-optimization rule below).

If the reason is merely "available," "well-known," or "looks good," reject or replace it.

### Quality-matched peer selection (writing-optimization comparators)

When the dataset serves as a **writing-optimization comparator** (where the goal is to produce polished, publication-grade prose rather than evaluate an AI detector across all human registers), **match all comparator samples to the target's editorial quality and structural polish**:

- Select uniformly polished, copy-edited peer-reviewed texts (preferring versions of record over unedited accepted manuscripts) with clean structure, uniform citation style (e.g., APA author–year), and no source typos or non-native grammatical quirks.
- Do **not** include awkward, typo-ridden, or weakly edited human samples as "negative cases" in a writing-optimization comparator set. Mixing rough human samples with polished ones causes blind judges to treat typos and grammatical roughness as "human" cues and falsely flag clean, well-structured human prose as "AI," which invalidates the all-human control and pressures writers to downgrade quality.
- Preserve comparator diversity across **content and authorship axes** (domain, journal/venue, author count/team structure, rhetorical focus) rather than across editorial roughness.

### Dynamic High-Quality Baseline Control Loop (`high_quality_baseline_control_set`)

The task of a writing-optimization control set is to provide **baselines of high-quality human writing about the same section on a similar topic**, so final AI-assisted writing is never distinguished by high writing quality or cues irrelevant to writing style. Rather than locking an initial 6-sample control subset statically, refine it dynamically from blind judge evidence:

1. **Seed selection**: Pick 6 uniformly polished, pre-LLM, same-genre, similar-topic samples (matching citation convention, citation density, paragraph structure, and editorial polish while preserving `>= 2` metadata diversity dimensions).
2. **Archive & build**: Archive any prior `human_control/` directory and generate a position-balanced Williams Latin square via `scripts/build_human_control_packets.py --sample-label "<genre>" --seed <N> --sample-ids <6 IDs>`.
3. **Fast 12-decision diagnostic** (2 batches of 6 fresh independent blind judge calls, 2 per packet): Inspect both selection counts and judge textual reasons before committing to 30+ decisions.
   - **Prune over-picked irrelevant-cue outliers**: If any sample receives `>= 6/12` picks (or `>= 4/6` in Batch 1) because of a cue irrelevant to writing style—such as a lone AI/LLM topic, numeric vs. author–year citations, sparse citation density (e.g., 1 citation vs. 9–12 in peers), or an explicit meta-summary opener—remove it.
   - **Prune low-quality / roughness anchors**: If any sample receives `0/12` picks *specifically because judges cite source typos, punctuation slips, L2 syntax quirks, or distinctive ethnographic/named-interviewee anchors* to rule it out as human, remove it.
   - **Replace & iterate**: Replace pruned samples with better quality-matched, same-genre/similar-topic high-polish baselines from the corpus (or add 1–2 verified pre-LLM open-access sources via `extract_samples.py`, `record_review.py`, and `validate_dataset_ready.py`) and start the next iteration (up to 3 iterations).
4. **Full convergence gate (`>= 30` decisions, balancing confidence and uniformity)**: Once the 12-decision diagnostic shows no extreme outlier (`<= 5/12`) and no low-quality roughness anchor, complete Batches 3–5 (`>= 30` balanced decisions, equal decisions per packet, every row recording `confidence`) and run `scripts/evaluate_human_control.py`. Do not rely on strict `chi_square` uniformity alone under forced-choice 1-of-*k* judging: when all samples are uniformly polished human prose, judges signal uncertainty via `low` confidence while still breaking forced-choice ties on weak cues. `evaluate_human_control.py` therefore evaluates two passing tiers (`ready: true`):
   - **`strict_uniform`**: passes all structural gates (`decisions >= 30`, `position_balanced_design: true`, `packets_equally_judged: true`, `invalid_results: []`), `chi_square <= critical` at `alpha = .05`, and `high_confidence_count == 0`.
   - **`low_confidence_calibrated`**: passes all structural gates and, despite forced-choice `chi_square` skew, satisfies all four calibration guardrails: (a) confidence reported on 100% of decisions, (b) `low_confidence_rate >= 0.90` and `high_confidence_count == 0`, (c) no single sample dominates (`max_selection_proportion < 0.50`), and (d) broad spread (`selected_source_count >= ceil(expected_sources * 2 / 3)`, e.g. `>= 4/6`).
   - **`failed` (`ready: false`)**: fails any structural gate, triggers any `high`-confidence false positive, drops below 90% `low` confidence, allows a single sample `>= 50%` of picks, or concentrates picks on fewer than two-thirds of sources. If `failed` persists after 3 iterations, stop, never fabricate or cherry-pick judge outputs, and record the exact `chi_square`, `selection_counts`, `position_chi_square`, and confidence distribution transparently.
5. **Formalize**: Save the resulting baseline set in `<dataset_dir>/high_quality_baseline_control_set.json` (formal name `high_quality_baseline_control_set`, included sample IDs, validated reserve, excluded samples with judge-evidenced reasons, refinement history, final `evaluate_human_control.py` statistics, and any structural-limit note) and update `readiness_report_YYYY-MM-DD.md` and `dataset_card.md`.

Check the version and date of every source. When the user asks for accepted or published work, use the version of record or an author-accepted manuscript. Exclude "For Peer Review" watermarked submissions and line-numbered pre-proofs: their text may differ from the accepted version, and the watermark residue damages extraction. When the dataset serves as a human comparator for AI-authorship judgments, record received, revised and accepted dates. Treat text finalized after widely available LLM writing tools (late 2022) as possibly AI-assisted: exclude it, or include it only as a flagged boundary case.

## Access and materialization

When the user wants actual test-set files, or when internet/library access is weak, do not stop at DOI or citation metadata. A DOI is a canonical identifier, not proof that the sample can be materialized.

Maintain two concepts:

- `canonical_url`: DOI, publisher record, book record, archive record, or other stable scholarly identity.
- `materialization_url`: the practical route used to obtain the sample, such as an author PDF, open HTML page, ERIC PDF, institutional repository, arXiv, PubMed Central, OSF, or local path.

Use access tiers:

- `direct_pdf`: command-line or browser can retrieve a PDF.
- `open_html`: page text is openly reachable and can be sampled manually or with an HTML extractor.
- `repository_page`: landing page is reachable but the file route may need manual follow-up.
- `local_file`: user supplied or already present in the workspace.
- `blocked`: reachable but blocked by paywall, anti-bot, login, or access control.
- `timeout`: not reachable from the current environment.
- `unknown`: not checked.

For low-access environments, produce an access check file such as `access_check_YYYY-MM-DD.md` with counts by tier and row-level status. Do not say a dataset is materialized if it is only a citation list.

When source artifacts are cached locally, produce `local_artifact_manifest.csv` with one selected artifact per included row. If diagnostic or stale downloads remain, mark them as non-selected so downstream users do not consume the wrong file.

### Replacement rule for inaccessible sources

If a sample is blocked, timeout-prone, manual-only, too short, metadata-only, or cannot yield a usable sample file, replace it. The agent must keep searching and replacing until the dataset passes the completion gate.

Prefer replacements in this order:

1. same source through an author-hosted PDF or repository;
2. same author/source family through an open copy;
3. same coverage axis and rhetorical function from a different open source;
4. same domain and audience from a high-quality open source;
5. a boundary-case replacement only if the coverage axis is already well represented.

Mark replacements explicitly, for example with an `M` suffix (`HWD004M`), and record what was preserved: topic, domain, venue type, audience, rhetorical function, or prose texture.

Do not over-optimize for direct PDFs. Open HTML can be a valid materialization route when it preserves a needed coverage axis better than an irrelevant PDF.

Prefer high-quality open sources for replacements:

- peer-reviewed open-access journals and proceedings;
- author-hosted accepted manuscripts from reputable venues;
- university or institutional repositories;
- ERIC, PubMed Central, arXiv, OSF, DOAJ-indexed journals, government or public institutional reports;
- well-maintained scholarly project pages with complete article text.

Avoid low-quality replacements that only match keywords. If exact distribution preservation is impossible, preserve the most important axes first: genre, rhetorical function, domain, audience, and prose texture.

## Extraction

### Shared presentation and source review

Intent: prevent extraction and presentation artifacts from becoming authorship cues.

Use `scripts/sample_format.py` as the common `prose-v1` format for human excerpts and AI comparison text. Its `canonical_text` function writes UTF-8 prose with LF newlines, one blank line between source paragraphs, normalized whitespace, typographic quotes and common PDF ligatures. Preserve paragraph boundaries, wording, citations and substantive punctuation. Resolve line-end hyphenation against the source before normalization. Keep metadata in the ledger. Export Markdown candidates as body prose before judging; unresolved markup fails validation.

Supply an explicit `target_length_words` range such as `700-900` and an `excerpt_unit` for every sample. Set the range for the unit: methods subsections are often shorter than discussion sections. The extractor resolves the unit through common heading spellings ("Method", "Methodology", "Materials and methods", "3 | METHODS", "General discussion", and so on; see `SECTION_ALIASES`). A unit text such as "Discussion or implications section" matches every unit it names. It drops subsection headings inside the section and selects the first contiguous run of clean, complete paragraphs that fits the range, so tables, captions and figure references end a run but do not end the section. Line-end hyphens are resolved against spellings found elsewhere in the document; the remaining guesses are listed in the log notes for manual checking. Missing headings, no clean run of paragraphs, or incompatible lengths require manual span selection or replacement.

**Manual span mode** replaces one-off span cutters. For a row the automatic mode cannot handle, read the source, choose the passage, and put two short, unique phrases in the manifest: `start_cue` (the passage's first words) and `end_cue` (its last words). Then rerun the extractor for those rows: `extract_samples.py <dataset_dir> --ids <ID ...>`, adding `--overwrite` if a draft already exists. `--overwrite` requires `--ids`, so a re-cut never touches other rows' reviewed samples. It cuts the verbatim span with the same cleanup as automatic mode and logs the cues, so the selection is reproducible. If PDF columns or floats scramble the reading order, give several pieces in source order separated by `||` in both columns, and the extractor joins them. Use `drop_patterns` (`||`-separated regexes) for any line-level residue that cleanup misses, such as an odd running header. Manual drafts are logged as `extracted_manual_span`, with any remaining presentation issues listed in the notes. Sentence-level judgment calls stay hand edits in the sample file: deleting a "see Table 2" sentence, a run-in heading or a self-citation, or fixing a damaged glyph. Describe each such edit in the review note.

After checking the entire excerpt against the source for section, continuity, sentence boundaries, paragraph breaks, OCR and citation fidelity, run `scripts/record_review.py <dataset_dir> --ids <ID ...> --note "<what was checked or repaired>"`. It canonicalizes the sample and refuses any sample that still has presentation issues. It records `extraction_status=source_reviewed`, `format_version=prose-v1`, the word count, and the UTF-8 SHA-256 in `reviewed_sha256`, keeping earlier log fields and appending the note. A changed sample invalidates its review hash, so rerun it after every edit. The hash records which text was reviewed; it does not perform the review, so call it only for samples actually compared with the source.

Run `validate_dataset_ready.py` after review. It enforces the format, exact length bounds, review hashes and mechanical leakage checks. Semantic section correctness and subtle OCR damage still require source comparison. Paired authorship judgments must render every human and AI sample through `scripts/sample_format.py` and match human excerpt length to the candidate within a recorded tolerance. Collect matching excerpts when the pool is insufficient.

Before releasing packets, inspect all rendered samples together for comparable citation conventions, section function and excerpt boundaries. Record these checks in the readiness report; typography normalization alone cannot establish a fair comparison. Preserve natural variation in paragraph and sentence structure.

For a directly usable text dataset, create `samples/<sample_id>.txt` for each included row.

The standard extractor expects:

```text
dataset/
  materializable_metadata.csv or metadata.csv
  local_artifact_manifest.csv
  source_artifacts/
```

`local_artifact_manifest.csv` should include `sample_id`, an artifact path field such as `selected_local_artifact`, and `artifact_kind` when the suffix is not enough. Add the optional `start_cue`, `end_cue` and `drop_patterns` columns for manual span mode. The extractor supports PDF via `pdftotext` and open HTML via a conservative tag stripper. It has `--num-workers`, progress output, and `--resume`; when `sample_extraction_log.csv` already exists, `--resume` keeps already extracted samples. Existing sample files are never replaced without `--overwrite`, because they may hold manual repairs, and log rows for samples a run does not touch are preserved.

Treat extraction scripts as helpers, not as the authority on final sample quality. For small body-prose issues, use manual inspection and direct text repair or source replacement instead of adding special-case code.

Each extracted sample should:

- be continuous unless the user explicitly asks for stitched excerpts;
- target the requested length range;
- come from the requested rhetorical unit, such as discussion, conclusion, methods, results, reflection, critique, or argument;
- avoid passages from other sections (for example, introductions and methods in a discussion dataset, or aims and results in a methods dataset);
- avoid reference lists, captions, tables, figure/table callouts, author bios, boilerplate navigation text, and metadata-only landing pages;
- be blind for judgment: do not include source titles, author blocks, venue strings, DOI/URL strings, publisher headers, copyright/license boilerplate, abstract/keyword metadata, or extraction notes;
- be packaged for judgment with neutral labels only; do not expose `HWD...` ids, dataset paths, filenames, manifests, extraction logs, answer keys, source artifacts, or directory names that reveal the sample category;
- preserve the original text enough for style analysis while trimming only irrelevant page artifacts.

Maintain `sample_extraction_log.csv` with:

```text
sample_id:
sample_file:
source_artifact:
section_name:
start_cue:
end_cue:
word_count:
target_word_range:
extraction_date:
extraction_status:
notes:
reviewed_sha256:
format_version:
```

If a source cannot yield a usable sample, replace it by coverage function. Do not silently leave `samples/` empty and do not hand the replacement task to the user.

## Sample ledger

Maintain a row for each included data point:

```text
sample_id:
source_title:
authors:                 # names; the extractor and validator use them to catch author/affiliation leaks
author_type:             # category, e.g. single academic author, practitioner; used for comparator diversity
year:
source_version:          # version of record, accepted manuscript, ...
received_accepted_dates: # required when the dataset is an AI-authorship comparator
source_url_or_location:
canonical_url:
materialization_url:
materialization_type:
access_status:
language:
genre:
domain:
venue_type:
formality:
excerpt_unit:
target_length_words:     # explicit min-max range, e.g. 450-900
coverage_axes_filled:
inclusion_reason:
known_limitations:
replacement_for:
local_artifact_path:
sample_file:
sample_word_count:
extraction_status:
notes:
```

Keep inclusion reasons concrete:

- Good: "Adds in-service practitioner report style; contrasts with peer-reviewed education discussion sections."
- Good: "Adds awkward but human-authored institutional prose; prevents dataset from overfitting to polished journals."
- Bad: "Good writing."
- Bad: "Famous author."

## Distribution checks

Before finalizing, inspect:

- Overrepresented venues, authors, countries, domains, or genres.
- Too many polished academic samples (for general detector benchmarks; **skip** this check for writing-optimization comparators, where all samples should be uniformly polished peer-reviewed prose).
- Too many samples from one source family.
- Missing informal, bureaucratic, practitioner, translated, or weak human writing if those matter to the use case (exclude these from writing-optimization comparators; see Quality-matched peer selection).
- Near-duplicates in topic, author, venue, or rhetorical function.
- Samples whose inclusion reason duplicates another sample.
- Access failures that cluster in one coverage axis.
- Empty `samples/` directories or sample files that only contain extraction instructions.
- Sample files below the minimum target length.
- Landing pages mistakenly saved as papers.
- Overdependence on one publisher platform, repository, journal family, or file format.
- Direct-PDF-only bias that silently removes important open HTML sources.

When adding a new sample, compare it against the current ledger. If it does not change the coverage matrix, do not include it.

### Comparator-subset diversity

For each judge packet comparator subset, use `scripts/sample_selection.py` with the metadata ledger. Consider domain, venue type, author type (`author_type`), excerpt unit, language and formality. Require at least two dimensions with at least two values among the selected human samples. Reject homogeneous subsets because they make a new human sample an avoidable outlier. Preserve equal exposure when building the all-human control so selection frequency can be interpreted: equal exposure means equal counts per position as well as per packet, which the Latin-square builder guarantees.

## Access impact analysis

If some candidate samples cannot be downloaded, materialized, or extracted, analyze whether the failed rows are random or structural before selecting replacements:

- Which coverage axes lose all or most samples?
- Does the remaining dataset overrepresent easy-to-download PDFs?
- Are key target-section arguments left without human-written comparators?
- Is the damage low, medium, or high for the intended use?

Use the analysis to guide replacement. Example: "Both AI-literacy rows failed, so choose two high-quality open AI-literacy or teacher-education AI sources before adding more professional-vision samples."

## Output format

Return:

1. Dataset scope and assumptions.
2. Coverage axes used.
3. Coverage matrix or concise distribution table.
4. Sample ledger.
5. Local artifact manifest or source availability map.
6. Sample extraction log.
7. Readiness report with pass/fail status.
8. Excluded candidates with short reasons.
9. Remaining gaps and suggested next searches.

If the user wants actual dataset files, produce a clear file layout:

```text
dataset/
  samples/
    <sample_id>.txt
  metadata.csv
  materializable_metadata.csv
  local_artifact_manifest.csv
  sample_extraction_log.csv
  access_check_YYYY-MM-DD.md
  readiness_report_YYYY-MM-DD.md
  dataset_card.md
  human_control/
    packets/
    answer_keys.jsonl
    control_report.json
```

The dataset card should state the dataset purpose, inclusion logic, coverage axes, access assumptions, known gaps, and how to add future samples without narrowing the distribution.

If a source cannot be used for `samples/`, replace it with a source that can. Do not present an artifact-backed package or manifest as the final result unless the user explicitly changes the task away from building a directly usable dataset.
