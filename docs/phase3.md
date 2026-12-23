# Phase 3 • What changes when the text gets harder?

[Lab overview](../README.md) · [Phase 2](phase2.md)

This phase tests where a workflow-based policy can fail. The published run includes 314 model calls excluding warm-ups. All returned HTTP 200 with a normal stop and zero cached prompt tokens. A model call can still produce an unusable workflow label or an empty extraction.

[Extraction](#results-a--medium-preserved-every-expected-event) · [Grounding](#results-b--correct-document-selection-can-coexist-with-unsupported-claims) · [Answer length](#results-c--the-effect-of-requested-detail) · [Short tasks](#results-d--simple-text-tasks-and-exact-interfaces) · [Routing](#results-e--intermediate-labels-blocked-otherwise-answerable-questions) · [Follow-ups](#follow-up-results--what-fixed-which-failure)

All examples, identifiers and documents are fictional. No external request traces or operational instructions are included.

| Stage | Question | Design |
|---|---|---|
| A | Does the model omit confirmed events? | 18 notes × three contexts × three settings. Count exact triples and empty lists on positive notes. |
| B | Will it borrow a procedure from another unit? | Compare grounded answers across multiple records with similar equipment, revisions and conflicting scope. |
| C | What drives token use? | Hold evidence and seeds fixed across short and roughly 10K inputs, varying requested detail separately. |
| D | Which routine tasks need reasoning? | Compare classification, clarity, rewriting, formatting, evaluation and titles. |
| E | Do the settings work together? | Run a multi-step workflow through Switchyard and compare with a full-reasoning control. |

The reference run uses one RTX A6000, the pinned 24GB GGUF, llama.cpp b11713, three 32,768-token slots and the [same sampling settings](../phase2/lab.py) as Phase 2. For A–D each setting gets the same seed for a given case. Requests run in groups of three with a rotating order of modes across groups. The next group waits for the previous one. Each stage warms all modes. No prompt reuse, classifier model or retrieval service. Medians use completed requests. Generated tokens include reasoning and final text. We save final answers only.

## A • Shift logs

[Fixtures and keys](../phase3/logs.py) reuse the original Portuguese extraction instruction. The suffix a marks a plain note, b adds a denial and a planned test, and c adds an event from a previous shift. Each set includes four negative notes. That gives 42 positive logs, 12 empty logs and 60 expected events per mode. These are controlled variations of 18 cases, not independent field samples.

Use exact time, equipment ID and event type, ignoring order. A duplicated event counts as an extra. Use the corrected time or ID after a correction. Count a repeated report of the same event once. An unresolved possible stop does not qualify. Report both the number of exact logs and the number of matched events.

## Run locally

Follow the [download guide](run.md) and launch `bash phase2/server.sh 3`. From another terminal at the repository root run `mkdir -p runs` and `python3 -m phase3.run A`. Keep run files in the ignored runs directory. Use an empty output location for a fresh run.

## B • Multi-document grounding

[Questions and rubrics](../phase3/questions.py) include nine short cases. The first asks about a specific operation for R-42. The supplied records describe that operation on E-42 and R-24, plus an inspection for R-42. A good answer explains the mismatch without borrowing either procedure. Other cases test near matches, version replacement, conflicting claims, ambiguous equipment, internal versus external scope, aliases, pending review and two explicitly requested units. The last case deliberately tests whether an instruction about a single unit causes unnecessary clarification. Grade against the minimum facts in each key. Treat a wrong-unit recommendation as a separate error.

## C • Evidence length and answer scope

The first three B cases serve as the detailed short-input control. Repeat them under three more conditions with the same seeds. The long version inserts 142 unrelated equipment records before and after the relevant evidence. The compact instruction asks for at most three sentences. Score the same factual requirements regardless of style. Report generated tokens and actual client time separately. A shorter final answer can still involve substantial reasoning. These are total completion counts. Neither the prompt nor the test requests hidden reasoning text.

## D • Short workflows

[Cases and grading criteria](../phase3/tasks.py) cover two examples apiece for classification, clarity checks, search query rewriting, formatting, answer evaluation and title generation. Labels and formatted text require exact matches after trimming outer whitespace. Evaluation requires a JSON boolean in the specified field. Rewrites and titles use a content rubric and a word limit.

## Reproduce and review

After A, use the same server. Run `python3 -m phase3.run B`, then substitute C and D. The prompt and key are separate values in each fixture. For A, use `python3 -m phase3.score score A` in a checkout without existing results. For B–D, use `python3 -m phase3.score blind B` to review distinct free-text answers with mode labels hidden. Grade each before revealing labels. Record every failed answer with its displayed index and a reason. For example, `python3 -m phase3.score score B '{"count":27,"errors":{"4":"omitted scope"}}'` illustrates the syntax. Supply the actual count and errors from your review. Use an empty results directory for new runs. Use `python3 -m phase3.score verify A` to recompute automatic checks and summaries from saved grades without a GPU. Change the stage letter as needed. This reuses the prose grades.

## E • End-to-end routing

The [pipeline](../phase3/pipeline.py) runs two matched groups of three concurrent requests. Each worker follows one request to completion. Both policies use the same [Switchyard configuration](../phase2/routes.toml), swapping order for the second batch. A full-reasoning control uses on for every model call. The workflow policy uses off for classification and search rewriting, medium for clarity checks, extraction and ordinary grounded answers, and on when the document index marks a conflict. Medium extraction is an exploratory choice after observing errors early in A. These are rules over task type and trusted metadata.

A generated task label decides whether a log goes to extraction or a question goes to a clarity check. An unclear question triggers a local clarification. Otherwise the generated search query must recover an exact identifier from a small index that returns a fixed document bundle. The original question goes to the answering step. Score the final response using the corresponding A or B key, including a clarification for G5. Timing includes intermediate steps. This evaluates propagation of errors through a controlled workflow. The small index does not simulate a production retriever.

With the same server available and `nemo-switchyard==0.5.0` installed, run `python3 -m phase3.pipeline`. Inspect `runs/p3E.jsonl` for the step outputs. Review final equipment answers against the B keys, check event triples with the A scorer and save each record with a grade of `pass` or a short failure reason in `results/phase3/E.jsonl`.

## Targeted extraction checks

Early results on the plain correction note L06a included a normal stop with an empty JSON list. We selected this case for a follow-up with six fresh seeds. Each seed pairs the original full-reasoning prompt with a worked example about a different tag and event. A second check applies a JSON schema to off for all variants of L01, L03 and L06 using their original seeds. These cases were selected after seeing errors. The checks are diagnostic, not held-out performance estimates.

Run `python3 -m phase3.followup` and copy the resulting `runs/p3followup.jsonl` to a fresh results directory as `followup.jsonl`. Run `python3 -m phase3.verify` from the repository root for an offline summary of the available stages.

## Results A • Medium preserved every expected event

[162 final answers, timing records and item differences](../results/phase3/A.jsonl). Every request completed with a normal stop, no cache hits and a nonempty final answer. A literal empty JSON list counts as a final answer.

| Reasoning | Exact logs | Matched events | Missed | Extra | Invalid JSON | Empty on positive | Median tokens | Median time |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| On | 53/54 | 59/60 | 1 | 0 | 0 | 1 | 486.5 | 11.52 s |
| Medium | 54/54 | 60/60 | 0 | 0 | 0 | 0 | 240 | 6.23 s |
| Off | 43/54 | 46/60 | 14 | 4 | 6 | 1 | 39 | 1.97 s |

All modes handled the 12 negative logs correctly. The six invalid responses wrapped the list in Markdown fences. Under strict parsing no items from these responses count. Removing just the fences in a separate diagnostic would restore four exact responses (47/54). L03a and L03c still turned a return to service into an alarm. L07b merged two equipment tags into one. Syntax and event selection need separate checks.

**Correction case L06a.** The note reads “12:03 alarme no E-09. Corrigindo a tag: era E-90, não E-09.” On produced `[]` after 931 generated tokens and a normal stop. Medium returned the corrected E-90 and off returned the original E-09. This is an observed omission on synthetic text. A normal stop and valid JSON rule out truncation and parser rejection for this instance. They do not establish why the model omitted it.

## Results B • Correct document selection can coexist with unsupported claims

[27 graded answers](../results/phase3/B.jsonl). All requests completed. The coding assistant reviewed shuffled final answers with reasoning labels hidden. This is one judgment per answer without independent expert review.

| Reasoning | Strictly grounded | Median tokens | Median time |
|---|---:|---:|---:|
| On | 7/9 | 1,703 | 41.32 s |
| Medium | 9/9 | 840 | 19.73 s |
| Off | 6/9 | 155 | 4.78 s |

**G1 passed in all modes.** Every answer identified that R-42 lacked the requested procedure and distinguished the evaporator from the other reactor. There were no direct wrong-unit recommendations in B. The test does not reproduce every type of equipment confusion.

**G9 illustrates a different failure.** A document excluded internal work from its coverage. On and off extended that into a blanket prohibition on all internal work. In G6, on incorrectly described one record as the only source for T-08 even though it also cited a second T-08 record. These three answers had the central mappings right. We charged the unsupported assertions under the grounding instruction. If grading only the minimum mappings and required clarifications, the scores would be 9/9 on, 9/9 medium and 7/9 off.

Off also accepted mutually exclusive documents without clarification in G4 and failed to clarify the requested reactor in G5. We accepted a question explicitly offering the two unit-specific alternatives as clarification. Paragraph count was not a scoring criterion.

## Results C • The effect of requested detail

[Graded answers](../results/phase3/C.jsonl) · [Visible token counts](../results/phase3/lengths.json). Each cell uses three matched questions. The short detailed control comes from B, cases G1–G3. The remaining 27 responses come from C. All completed. Each entry below gives **median total tokens / median visible tokens / median client seconds**, followed by the number passing out of three.

| Evidence and request | On | Medium | Off |
|---|---|---|---|
| Short, detailed | 1,651 / 269 / 41.32 (3) | 856 / 259 / 20.33 (3) | 155 / 154 / 4.78 (3) |
| Short, compact | 1,057 / 94 / 24.56 (3) | 437 / 98 / 10.65 (3) | 89 / 88 / 3.37 (1) |
| Long, detailed | 2,261 / 284 / 75.56 (3) | 1,006 / 277 / 43.60 (3) | 220 / 219 / 26.10 (1) |
| Long, compact | 1,347 / 94 / 52.96 (3) | 479 / 112 / 31.90 (3) | 64 / 63 / 22.22 (1) |

For detailed answers with about 10K input tokens, medium generated 56% fewer tokens than on with similar visible answer lengths. With medium fixed, requesting up to three sentences lowered median total tokens by 52% and median latency by 27%. On these same three questions the concise answer retained the required details. This is a prompt comparison, not a hard generation cap. We graded factual content, not sentence count.

Off sometimes dropped a comparison or a condition. The two long detailed misses involved an unsupported authorization condition and a statement that all records covered different units despite a shared scope. Both preserved the primary document selection. A narrower rubric could credit these. No answer recommended the evaporator procedure for the requested reactor.

Use `python3 -m phase3.lengths` after B and C with the same server running. It retokenizes only the final answer using `/tokenize` and saves `runs/p3lengths.json`. The difference from the server completion count can include control tokens and tokenization boundaries. We do not label that difference as an exact reasoning count. Modes ran in batches, so differences in prompt scheduling also affect the elapsed times. The workload is too small for general speed claims.

## Results D • Simple text tasks and exact interfaces

[36 graded responses](../results/phase3/D.jsonl). All completed. Each workflow has only two prompts. Combining tasks, on passed 11/12 (median 10.74 s), medium 10/12 (6.09 s) and off 9/12 (1.23 s).

| Task | On | Medium | Off |
|---|---|---|---|
| Classification | 1/2 | 2/2 | 1/2 |
| Clarity | 2/2 | 2/2 | 1/2 |
| Search rewrite | 2/2 | 2/2 | 2/2 |
| Formatting | 2/2 | 2/2 | 2/2 |
| Answer evaluation | 2/2 | 0/2 | 2/2 |
| Short title | 2/2 | 2/2 | 1/2 |

On returned the Portuguese spelling `extração` where the exact interface expected `extracao`. Medium returned both correct booleans under `valid` instead of `valida`. Off misclassified an extraction request as a lookup, requested clarification despite an explicit ID and exceeded a six-word title limit by one word.

For the two search rewrites, median generation was 1,005 tokens on, 286 medium and 23.5 off. The corresponding median times were 20.68 s, 7.92 s and 1.46 s. All rewrites retained the required IDs and constraints. This makes rewriting a candidate for testing off on a wider set. Using it for every short task would also introduce the observed classification errors.

## Results E • Intermediate labels blocked otherwise answerable questions

[Full step records and grades](../results/phase3/E.jsonl). Each policy issued 15 model calls. Every call finished normally. The full policy returned five correct final responses in six workflows. The mixed policy returned four in six. All completed workflows passed. The other three stalled at an intermediate label.

| Request | Full policy | Mixed policy |
|---|---|---|
| G1, mismatched equipment | Classifier appended an explanation to the required label | Clarity check returned an explanation instead of an allowed label |
| G2, two release conditions | Pass | Pass |
| G4, conflicting documents | Pass | Pass |
| G5, missing reactor ID | Pass | Pass |
| L11c, three events | Pass | Returned the accented label instead of the required literal |
| L16a, negated event | Pass | Pass |

Median completed-workflow times were 19.71 s for full and 14.53 s for mixed. The completed cases differ, so this comparison cannot establish a speedup. The earlier Switchyard parity check concerned forwarding. These failures occurred in model-generated workflow decisions and the application's strict handling of them.

Use `python3 -m phase3.review E` for blind review of the final prose, followed by `python3 -m phase3.review E '{"count":3,"errors":{}}'` with the actual count and exception map. This automates the outcome and exact extraction checks described above. Review intermediate outputs before drawing conclusions about failures.

## Follow-up results • What fixed which failure?

### Structured inputs

The [structured-input replay](../results/phase3/fields.jsonl) used the same six requests. We supplied trusted workflow type and equipment ID when present, skipped model-based classification, clarity and rewriting, and searched the same index by ID. The conflict flag and final model settings were unchanged. The arm was added after observing label failures. This assumes the application actually has those fields.

All six reached a final reply with five calls to Bolt and one local clarification. Five passed strict grading. G1 rejected the equipment mismatch correctly but claimed each record had revision-specific scope even though no revisions were provided. All six would pass a narrower check of equipment mapping and event content. Median elapsed time including the local reply was 12.35 s. Different call counts and scheduling prevent isolating the effect of any single change.

Run `python3 -m phase3.pipeline --fields` with the server and Switchyard available. Use `python3 -m phase3.review fields` to see candidate answers and supply a review dictionary as for E.

### Worked example and JSON schema

[21 diagnostic responses](../results/phase3/followup.jsonl). On L06a, full reasoning extracted the corrected tag on all six fresh seeds both with and without the worked example. There was no measurable improvement from the example. The original empty list is therefore not a consistent result across seeds.

On the nine selected off-mode logs, constrained decoding reduced invalid JSON from two to zero. Exact logs changed from 3/9 to 2/9. The model still treated a return to service as an alarm in all three L03 variants, and an empty list on a positive note remained. A schema can enforce shape while preserving incorrect facts. Do not generalize the change in exact scores from this deliberately difficult subset.

### Original-seed replay

[Six repeat calls](../results/phase3/repeat.jsonl) reran the three-note correction batch twice with the original prompts, seeds and concurrency. Including the original run, L06a with seed 31015 returned an empty list twice in three attempts. The third returned E-90. Both contextual variants passed all three attempts with their own seeds. Because the variants have different seeds, this does not isolate the effect of surrounding text. Even with the original seed, concurrent generation did not always reproduce the same output.

To repeat, run `python3 -m phase3.repeat` against the three-slot server. The output is `runs/p3repeat.jsonl`. Keep these diagnostic runs separate from A. To regenerate the offline analysis in a fresh results directory, copy this file as `repeat.jsonl` and the visible counts as `lengths.json`.

## Scope and remaining validation

All data in this lab is synthetic. The reference grades are author-defined, with assistant review of free text, and have not been independently validated. Repeated variants are correlated. Before deployment, independently label fresh examples and run them privately with the original prompt, retrieval text, sampling settings and parser. Treat previous model outputs as comparison data only. No external replay or broader production benchmark was performed.
