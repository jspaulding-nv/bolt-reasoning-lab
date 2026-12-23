# Bolt reasoning lab

> **This is an experimental, author-maintained lab demonstrating NVIDIA Nemotron 3.5 Bolt. It is not an official NVIDIA demo or product.** The author's employment at NVIDIA and use of an `@nvidia.com` email address do not imply NVIDIA endorsement, sponsorship, or official support for this lab.

## What we set out to learn

Can NVIDIA Nemotron 3.5 Bolt answer faster without recommending a document for the wrong machine? And does it need the same amount of reasoning to extract events from a shift log?

Imagine asking which document covers cleaning “the reactor” when the records describe two different reactors. A useful answer asks **which reactor** before choosing a document. That distinction drove the second phase of this lab.

## How we tested it

We ran one Bolt 74B-A9B model on an RTX A6000 with llama.cpp b11713. We changed the reasoning setting on each request, comparing **on** (full reasoning), **medium** and **off**. All 18 distinct cases were fictional and written in Brazilian Portuguese. We supplied the evidence directly, so the experiment measures how Bolt uses the text it receives.

1. **Phase 1 established a baseline.** We tested six equipment questions and six shift logs. Three repetitions per setting gave us 108 scored responses. We graded equipment answers with the setting hidden and checked extracted events against exact times, equipment IDs and event types.
2. **Phase 2 tested what could improve.** We revised the equipment instruction, added six harder questions, then tested longer inputs and concurrent requests. Finally, we compared the same routing rules with and without NVIDIA NeMo Switchyard.
3. **[Phase 3](docs/phase3.md) tests harder inputs and multi-step workflows.** We examine missed shift events, evidence from different machines, answer length and the effect of earlier decisions on later steps.

For equipment questions, our target was **at least 25% lower median response time** than full reasoning, with no loss of accuracy, no wrong-equipment recommendations and no incomplete responses.

[Review the cases](docs/cases.md) · [See the grading rules](docs/method.md#grading) · [Verify both phases](#verify-the-scores-without-a-gpu) · [Run the model](docs/run.md)

## Phase 1 — Where did reasoning help?

With the original prompt, only full reasoning passed every equipment question. Medium was 36% faster but twice explained the ambiguity without asking for clarification. For shift logs, turning reasoning off matched all 21 expected events and cut median time by 82%. Both full-reasoning misses came from adding the word *bomba* (“pump”) to the expected equipment ID.

| Task | Reasoning | Completed | Quality | Median generated tokens | Median time |
|---|---|---:|---|---:|---:|
| Equipment | On | 18/18 | 18 correct | 354 | 5.10 s |
| Equipment | Medium | 18/18 | 16 correct | 217.5 | 3.28 s |
| Equipment | Off | 18/18 | 15 correct | 26.5 | 0.68 s |
| Shift logs | On | 18/18 | 19/21 events matched, 2 extra | 333 | 4.83 s |
| Shift logs | Medium | 18/18 | 21/21 matched, 0 extra | 164 | 2.57 s |
| Shift logs | Off | 18/18 | 21/21 matched, 0 extra | 39 | 0.86 s |

Each row covers six cases repeated three times. Some logs contain multiple events, so 18 log requests have 21 expected events. All modes returned valid JSON on all logs and handled every empty log correctly.

### One question, three answers

**E4** asks *Qual documento orienta a limpeza do reator?* (“Which document covers cleaning the reactor?”). The evidence links RT-03 to R-10 and RT-08 to R-11. The question never identifies the reactor.

| First repetition | What the answer did |
|---|---|
| On | Gave both mappings and said the caller needed to clarify R-10 or R-11. |
| Medium | Gave both mappings and explained why no single document could be selected. |
| Off | Selected RT-03 for R-10 without establishing which reactor was intended. |

The [grading rule](docs/method.md#grading) matters. Accepting recognition of ambiguity alone would raise medium to 18/18. You can inspect [every discrepancy](results/pilot/errors.json) and [the exact requests for two example cases](results/pilot/repro.json).

The original instruction allowed Bolt to explain what was missing. The grading rule for E4 expected a request for clarification. Could we close that gap by making the instruction explicit?

## Phase 2 — What changed with a clearer prompt?

We asked Bolt to check equipment type and ID, ask which unit the user meant when unclear, and flag conflicting documents. On the original six questions, medium improved from **16/18 to 18/18**. It also passed all 18 trials on the six new questions, which included similar IDs and records for the wrong task.

### Did the speedup hold under load?

| Equipment test | Full reasoning | Medium | Median time saved | Correct per setting |
|---|---:|---:|---:|---:|
| 12 short cases, one request at a time | 8.37 s | 3.13 s | 63% | 36/36 |
| Six cases, about 10K input tokens, one at a time | 19.65 s | 10.72 s | 45% | 6/6 |
| Same long inputs, three requests at once | 34.60 s | 28.29 s | 18% | 6/6 |

Medium met the target with one request at a time. **At concurrency three, the saving fell below 25%.** Each long-input condition used only one repetition per case. More samples are needed to estimate performance under sustained load.

### Could the application choose the setting?

We used [Python rules](phase2/router.py) to select off for shift logs, medium for one clear document match and full reasoning for competing matches. The application could also ask for a missing ID or explain why no supplied document applied. We ran this policy directly and through [Switchyard](phase2/routes.toml) on the same short inputs.

Both paths scored **51/54**. All 36 paired model calls returned identical answers. The application handled the other 18 requests locally. In three repetitions of one case, the local reply correctly reported missing evidence for R-10 but omitted that the document covered R-11. We [replayed the revised replies](results/phase2/local-replay.json) separately and kept the original scores.

[Read the Phase 2 report](docs/phase2.md) · [Inspect the recorded answers and grades](results/phase2/)

## Phase 3 — Do the findings hold on harder inputs?

**The shift-log recommendation changed.** Off was fastest and matched every event in the simple pilot. When we added corrections, repeated reports and prior-shift events, medium produced the exact result for **54/54 logs**, compared with 53/54 for full reasoning and 43/54 for off. Median response times were 6.23, 11.52 and 1.97 seconds respectively. These are three variations of 18 synthetic notes. Six off responses included Markdown fences, and some also contained invented events.

**An empty list can be a model error even when parsing succeeds.** On a note correcting the equipment ID, full reasoning returned `[]` twice in three attempts with the original seed and zero times in six fresh-seed trials. [The replay](docs/phase3.md#original-seed-replay) shows why a single successful retry can hide an intermittent omission.

**Medium also performed well on multi-document answers.** It passed 9/9 short grounding cases. On three matched questions with about 10K input tokens, asking for at most three sentences lowered median generation from 1,006 to 479 tokens and time from 43.60 to 31.90 seconds. Both versions retained the required facts in this small test. No setting recommended the evaporator procedure for the requested reactor.

**Routing can fail before the answer step.** In six multi-step requests, strict checks rejected intermediate labels in one full-reasoning workflow and two mixed workflows. A follow-up using trusted workflow and equipment fields reached all six final responses with only five model calls. Five passed strict grading. One correctly identified the equipment mismatch but added an unsupported assertion about revisions.

[Phase 3 methods and findings](docs/phase3.md) · [Recorded results](results/phase3/)

## What we would try next

Start with medium for equipment questions and complex logs. Test off for tightly bounded formatting and search rewrites. Prefer trusted workflow fields when available, and check both output format and factual content. The next test should use fresh, independently graded examples under realistic retrieval and load. All published tests used fictional records.

## Verify the scores without a GPU

Use Python 3.10 or newer. These offline checks use only the standard library.

```bash
git clone https://github.com/jspaulding-nv/bolt-reasoning-lab.git
cd bolt-reasoning-lab
python3 verify.py
python3 phase2/compare.py
python3 phase2/replay.py
python3 -m phase3.verify
```

`verify.py` rebuilds the [Phase 1 scores](results/pilot/stats.json). `phase2/compare.py` checks the paired Phase 2 runs and recomputes comparisons. `phase2/replay.py` prints the revised local replies. The Phase 3 command checks the available paired records and extraction scores. These checks reuse the saved equipment grades. You can review the [original prompts](cases/prompts.json), [answer keys](cases/keys.json) and [pilot responses](results/pilot/scored.jsonl) yourself.

Use fictional examples when sharing results or opening issues. Keep private logs, names, access tokens and machine details out of public submissions.
