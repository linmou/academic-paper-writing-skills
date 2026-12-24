# Universal Academic Writing & Whole-Manuscript Logic Rubrics

Intent: hard-coded, section-agnostic expression rubrics (`WE1`–`WE9`) and whole-manuscript coherence rubrics (`WM1`–`WM9`) that apply to every academic paper built with `academic-paper-writing`. Section-specific craft, empirical warrant, and domain norms stay in each section's own rubric file.

---

## Part 1 — Universal Expression Rubrics (`WE1`–`WE9`)

### Foundations & Resolved Tensions

`WE1`–`WE9` synthesize two evidence bases: (1) **first-pass human comprehension** (reducing reading friction from compressed syntax, unusual collocations, stacked noun compounds, and opaque personifications) and (2) **academic concept-expression norms** (disciplined concept-coining, calibrated epistemic claims, and claim-first cadence).

Four recurring writing tensions are resolved explicitly:
- **Conceptual economy vs. syntactic explicitness:** cut redundant *ideas*, but spend 3–5 extra words to unpack compressed *syntax* (`WE5`, `WE6`, `WE9`).
- **Claim-first cadence vs. short dependencies:** place the core claim in Sentence 1, and move definitions or qualifications to Sentence 2 rather than nesting them inside Sentence 1 (`WE4`, `WE7`).
- **Disciplined concept-coining vs. unfamiliar collocations:** coin 1–2 focal constructs only when explicitly owned, operationally defined, bounded, and reused; unpack all other invented labels into ordinary prose (`WE1`, `WE2`).
- **Theoretical subjects vs. concrete actors:** keep literal theoretical subjects (*"the demo surfaced assumptions"*), and rewrite only opaque personifications (*"judgment reasserted itself"*) (`WE3`).

### Scale & Editing Rule

All `WE` rubrics use **1 / 3 / 5 scoring** (target **5**; no **1**; any **3** logged for revision). Each rubric tests one independent expression quality—no two rubrics score the same textual flaw.

- **Smallest sufficient edit:** fix the obstacle while preserving every actor, scope, condition, citation, and degree of certainty.
- **No mechanical search-and-replace:** edit only where a real reader would stumble, backtrack, or misread.

### When Rubrics Conflict

Look first for wording that satisfies both rubrics. If there is none, the higher level wins:

1. Author rulings recorded in `decisions.md`.
2. Factual accuracy: the Data Gate, `WM4`, `WE8`, and section rubrics that check claims against data or sources.
3. Other section rubrics.
4. Expression and style: the other `WE` rubrics.

Record each conflict in `decisions.md` with the passage and both rubric IDs. If the same pair conflicts again, propose a revision of the rubrics instead of another exception.

### Group A — Concepts & Lexicon (`WE1`–`WE3`)

#### WE1 — Disciplined Concept-Coining
- **Applies when:** Any passage introduces a new analytic label or theoretical construct.
- **Test question:** Are newly coined terms frugal, explicitly owned, operationally defined, distinguished from nearest neighbors, and reused—rather than dropped casually as one-off `[Adj + Abstract Noun]` labels?
- **Score 5:** Only 1–2 headline constructs are coined per section/paper, following the 5-move discipline: name the gap → own the label (*"what we refer to as..."*) → define operationally in one sentence → distinguish from its nearest existing neighbor → reuse it for analytical payoff. Incidental observations are stated as plain verb clauses rather than nominalized labels.
- **Score 3:** Coined terms are mostly justified, but 1–2 labels are introduced without explicit ownership/bounding, or an incidental label is kept where a plain clause would be clearer.
- **Score 1:** Label inflation: multiple invented `[Adj + Abstract Noun]` terms appear without definition, boundary, or reuse.
- **Fail-fast:** An author-coined label is presented as if it were established literature, or a one-off invented label obscures a simple observable action.
- **Example:** *Fail:* "This loop produced intermittent agency." → *Pass:* "Educators exercised judgment at visible demo checkpoints rather than during code generation."

#### WE2 — Semantic Fit, Prosody, and Single-Label Consistency
- **Applies when:** Always.
- **Test question:** Do word combinations match their semantic type and prosody, avoid misused technical collocations, and use one consistent label per concept?
- **Score 5:** Every modifier matches its noun's semantic type (e.g., not modifying a state/capacity with an event-malfunction word like *intermittent*) and evaluative prosody; specialist collocations match their source literature exactly (e.g., ICAP's *active*, not chemistry's *surface-active*); every key concept keeps one consistent label throughout (`glossary.md`).
- **Score 3:** Mostly accurate, but 1–2 unusual collocations, mild prosody mismatches, or synonym drifts (e.g., *evaluation* vs. *judgment*) appear.
- **Score 1:** Frequent awkward word pairings, unintended negative prosody, misused domain terms, or shifting labels for the same concept.
- **Fail-fast:** A collocation triggers the wrong disciplinary meaning or attributes one tradition's term to another author.

#### WE3 — Concrete Operations Over Opaque Personification and Awkward Verb Conversions
- **Applies when:** Always.
- **Test question:** Are actions expressed with clear, idiomatic verbs—keeping literal inanimate subjects where natural, while replacing opaque personifications and awkward noun-to-verb conversions?
- **Score 5:** Actions state the actual operation plainly. Literal inanimate subjects stay where clear (*"the demo surfaced assumptions"*, *"the server returns a response"*); opaque personifications (*"judgment reasserted itself"*) and awkward noun-to-verb conversions (*"literacies gated entry"*) are replaced with concrete actors and ordinary verbs (*"educators reasserted their judgment"*, *"literacies limited entry"*).
- **Score 3:** Generally clear, but 1–4 mild personifications or jargon verb conversions (*gated*, *scaffolded* overused) remain where ordinary verbs read faster.
- **Score 1:** Pervasive opaque personification of abstract nouns and forced noun-to-verb conversions that obscure who does what.
- **Fail-fast:** Personification hides the actual human or system actor in a way that makes the mechanism ambiguous.

### Group B — Syntax & First-Pass Parsing (`WE4`–`WE6`)

#### WE4 — Short Syntactic Dependencies
- **Applies when:** Always.
- **Test question:** Can a reader parse each sentence on the first pass without holding a subject, verb, or comparative pair (*better…than*) in working memory across long interrupting clauses?
- **Score 5:** Subjects sit close to their main verbs, and verbs close to their objects. Qualifications, examples, and definitions sit after the main clause or in a separate sentence rather than wedged between subject and verb or nested inside parentheses.
- **Score 3:** Mostly readable, but one or more sentences place 12–20 word interrupting clauses (em-dash lists, parentheticals) between subject and verb or split *better…than* / *not only…but also* pairs widely.
- **Score 1:** Frequent 50+ word front-loaded or deeply nested sentences that force repeated backtracking.
- **Fail-fast:** Em-dash interruptions nested inside parentheses, or a 20+ word gap separating a grammatical subject from its main verb.

#### WE5 — Unpacked Noun Compounds
- **Applies when:** Always.
- **Test question:** Are dense 3–4+ word stacked noun compounds unpacked with explicit relations (*for, of, by, about*) while preserving conventional terms the audience already knows?
- **Score 5:** Established multi-word terms stay intact (*computational thinking*, *design-based research*), while dense invented noun stacks (*classroom-adoption uncertainty*, *pre-enactment context probe*, *editor-versus-student view switches*) are unpacked into explicit relational phrases (*uncertainty about classroom adoption*, *a probe for context before enactment*, *switches between editor and student views*).
- **Score 3:** Mostly clear, but 1–5 compressed 3–4 word noun stacks require the reader to guess which modifier attaches to which noun.
- **Score 1:** Heavy noun stacking throughout, turning sentences into compressed strings of hyphenated modifiers.
- **Fail-fast:** An ambiguous 4+ word noun compound where the structural relationship between words can be parsed in two materially different ways.

#### WE6 — Explicit Relativizers and Connectives
- **Applies when:** Complex sentences with relative clauses or multi-clause comparisons.
- **Test question:** Are helpful syntactic cues (*that*, *which*, causal/contrastive connectives) kept wherever omitting them would cause garden-path rereading?
- **Score 5:** Relativizers (*that*, *which*) are restored in long or parallel object-relative clauses (*"the defects that their professional vision made visible and the consequences that they answered for"*); causal and contrastive connectives (*because, whereas, yet*) make inter-clause relations explicit without mechanical padding.
- **Score 3:** Occasional omitted *that* or implicit juxtaposition between sentences forces a brief reread to recover the logical relation.
- **Score 1:** Frequent omitted relativizers in stacked clauses or choppy, disconnected sentences whose logical links are left to the reader to guess.
- **Fail-fast:** Stacked omitted-`that` clauses that create a garden-path parse requiring backtracking.

### Group C — Paragraph Cadence & Register (`WE7`–`WE9`)

#### WE7 — Claim-First Cadence and Theory Restraint
- **Applies when:** Paragraphs introducing a new point or invoking a named theory/framework.
- **Test question:** Does the paragraph open declaratively with its point before explaining, and name any established theory once without textbook re-teaching?
- **Score 5:** Paragraphs lead with a clear, declarative claim (no meta-narration or checklist voice) before elaborating mechanisms, evidence, or bridges. Named theories/models are cited once and applied directly to the paragraph's job without re-defining their components. *(Accepted variant from empirical grounding: a brief 1–2 sentence concession-first foil or Results-bridge opener is acceptable when it directly sets up the paragraph's boundary claim.)*
- **Score 3:** The claim appears after noticeable explain-first buildup, or a named framework receives mild unnecessary exposition before being applied.
- **Score 1:** Explain-first exposition throughout, meta/process openings, or Methods-length re-teaching of an already-introduced framework.
- **Fail-fast:** Opening a paragraph with empty evaluative framing or meta-narration in place of a stated claim, or re-teaching an already-defined framework from scratch. *(Self-praising adjectives attached to an otherwise stated claim are scored by `WE8`, not `WE7`.)*

#### WE8 — Calibrated Epistemic and Causal Language
- **Applies when:** Always. *(Excludes missing bibliography entries for an existing citation, checked by `WM6`, and paragraph openings that omit a stated claim, checked by `WE7`.)*
- **Test question:** Do verbs, hedges, quantifiers, evaluative modifiers, and consensus assertions match the exact strength of the underlying empirical or cited warrant without overclaiming or vague hedging?
- **Score 5:** Causal and generalizing verbs (*caused, drove, determined, proves*) appear only where the design licenses them; observational and self-report claims use precise descriptive or calibrated verbs (*showed, reported, suggested, is consistent with*); concrete scope replaces vague quantifiers (*many, often* when exact patterns are known); zero self-praising hype adjectives (*novel, critical, great, groundbreaking*) describe the paper's own contribution; and zero uncited consensus claims (*widely believed, commonly assumed*) appear without a supporting citation. Where a section rubric asks for pattern-level wording instead of counts, a quantifier passes if it is true of the reported count (*most* means more than half).
- **Score 3:** Mostly calibrated, with 1–2 slightly overstated causal verbs, vague quantifiers, self-praising hype adjectives, or uncited consensus claims.
- **Score 1:** Routine causal overclaiming from observational or self-report data, pervasive vague hedging that obscures what is actually claimed, repeated self-praising hype, or multiple uncited consensus claims.
- **Fail-fast:** Presenting correlation as causation, a stated intention as observed behavior, or a hypothesized mechanism as an observed outcome.

#### WE9 — Conceptual Economy Without Syntactic Compression
- **Applies when:** Always.
- **Test question:** Does every sentence add distinct meaning (zero conceptual repetition or throat-clearing), while keeping enough words for clear syntax?
- **Score 5:** Every sentence advances the paragraph's point; zero throat-clearing, redundant summaries, or filler phrases; clarity-adding words (prepositions, *that*, split sentences) are preserved rather than squeezed out to chase a word count.
- **Score 3:** Generally tight, but 1–2 sentences repeat an immediately prior point or pad an opening without adding meaning.
- **Score 1:** Noticeable repetition, boilerplate filler, or—at the opposite extreme—telegraphic compression that drops relational words to save space.
- **Fail-fast:** Deleting a sentence loses zero meaning, or compressing a sentence drops a material qualification (scope, condition, or uncertainty).

---

## Part 2 — Whole-Manuscript Logic & Coherence Rubrics (`WM1`–`WM9`)

Applied in Stage 5 after every individual section passes its section rubric and `WE1`–`WE9`.

| ID | Rubric | Applies when | Test question | Pass looks like | Check |
|---|---|---|---|---|---|
| **WM1** | Title–Abstract–Introduction–Conclusion spine | Always | Do Title, Highlights (if used), Abstract, Introduction, and Conclusion present the exact same central framing, study design, and scope without overclaiming an intervention or untested outcome? *(Whether the Conclusion adds implications beyond the Abstract is tested by `WM9`.)* | Every front- and back-matter element names the same empirical design and frames any proposed framework/model strictly at its warranted level (e.g., empirically derived design proposition, not validated intervention). | Cross-reading front matter, §1, Discussion, Conclusion |
| **WM2** | Canonical RQ golden thread | Always | Are all research questions worded verbatim identically wherever stated, mapped 1-to-1 to Findings subsections and coding/analytic appendices, and explicitly answered in Discussion? | Identical RQ wording in Introduction and Findings; clean 1-to-1 subsection mapping with zero boundary leaks; every appendix code/variable maps cleanly; Discussion addresses every RQ. | Cross-section grep + reading |
| **WM3** | Cross-section terminology & glossary consistency | Always | Do all sections use identical labels from `glossary.md` (zero prohibited synonyms) and consistent heading capitalization (e.g., sentence case)? | Zero prohibited labels from `glossary.md`; consistent heading case across all H2/H3 headings. | Grep + reading |
| **WM4** | Method–Findings–Discussion–Appendix warrant, no orphan instruments, & Data Gate alignment | Always | Do all counts, denominators, row/column sums, text–table–figure values, names, and caveats agree across Abstract, Method, Findings, Discussion, Conclusion, and Appendices; is every instrument described in Method reported in Findings (or explicitly accounted for); and are zero `[TBD]`/`{{ }}` placeholders replaced by invented data? | Zero arithmetic or text–table–figure–appendix contradictions; zero orphan instruments (every collected measure reported or explicitly declared out of scope); Limitations covers all Method/Findings caveats (design confounds, sampling, duration, self-report vs. observed behavior). | Cross-section verification + figure script check |
| **WM5** | Literature Review ↔ Discussion conceptual continuity | Always | Are core theoretical constructs used in Findings/Discussion properly introduced in Literature Review without redundant re-teaching, and are post-hoc interpretive frameworks introduced cleanly in Discussion? | A priori frameworks appear in Literature Review and are applied (not re-taught) in Discussion; post-hoc interpretive lenses are explicitly introduced in Discussion without pretending they were a priori hypotheses. | Reading Literature Review vs. Discussion |
| **WM6** | Citation, reference, table, figure, and appendix cross-reference integrity | Always | Does every in-text citation have a matching target-style entry in References (and vice versa, zero unused references), are all Tables and Figures numbered sequentially, titled, and cited in prose, and does every appendix pointer resolve to an existing appendix section that includes explanatory prose? | Automated forward citation check passes; reverse check finds 0 unused references; all Tables and Figures are sequential, titled, and cited in text; every `"Appendix X"` pointer resolves and no appendix section is a bare table or plot. | Automated build script + reverse check |
| **WM7** | Manuscript-wide expression & cadence (`WE1`–`WE9`) | Always | Are front matter (Title, Highlights, Abstract), section-to-section transitions, and Appendices free of `WE1`–`WE9` flaws (stacked noun compounds, opaque personifications, overclaimed verbs, abrupt handoffs)? | Smooth transitions across all sections; Abstract, Highlights, and Appendices pass `WE1`–`WE9`. | Reading |
| **WM8** | Venue-ready front matter, self-contained displays, & reference hygiene | Always | Does the Abstract meet target-venue word limits (e.g., ≤250 words), does every Figure and Table carry a self-contained `*Note.*`, and are methodological citations placed where methods are introduced with consistent reference metadata (e.g., DOIs)? | Abstract within venue word limit; every Figure and Table has a self-contained `*Note.*`; methodological citations appear in Method (not only Appendices); consistent reference formatting and DOIs. | Word count + display & reference audit |
| **WM9** | Non-redundant Conclusion | Always | Does the Conclusion go beyond paraphrasing the Abstract by adding interpretive synthesis, implications, or forward-looking discussion? *(Framing/scope alignment is tested by `WM1`; within-section sentence repetition is tested by `WE9`.)* | Key results are restated only briefly as an anchor, and the Conclusion contributes substantive implications, interpretation, or forward-looking takeaways not already stated in the Abstract. | Cross-reading Abstract vs. Conclusion |
