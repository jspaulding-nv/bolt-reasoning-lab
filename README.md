# Bolt reasoning lab

> **This is an experimental, author-maintained lab demonstrating NVIDIA Nemotron 3.5 Bolt. It is not an official NVIDIA demo or product.** The author's employment at NVIDIA and use of an `@nvidia.com` email address do not imply NVIDIA endorsement, sponsorship, or official support for this lab.

Can a model answer faster and still notice when a document describes the wrong machine? Does the same reasoning setting work for extracting events from a shift log?

This lab compares three reasoning settings on one model, using 18 fictional examples across two phases in Brazilian Portuguese. Each request contains all the evidence the model gets. You can review the answers and reproduce the scores without a GPU.

**Start here** · [Read the cases](docs/cases.md) · [Check the scores](#verify-the-scores-without-a-gpu) · [Run the model](docs/run.md) · [Explore Phase 2](docs/phase2.md)

## Phase 2 findings

**Medium matched full reasoning on all 36 short equipment requests** after we asked Bolt to check the ID and seek clarification. Median latency dropped from 8.37 to 3.13 seconds. The gain shrank to 18% with three simultaneous 10K-token requests, below our 25% target.

**The same Python rules worked directly and through NeMo Switchyard.** All 36 paired model calls returned identical text. The rules answered 18 more requests locally per path. A generic local reply missed a required distinction three times, leaving both paths at 51/54. We tested a more specific reply separately and kept the original scores.

[Read the experiments and results](docs/phase2.md) · [Inspect the rules](phase2/router.py) · [See the Switchyard routes](phase2/routes.toml) · [Downloadable records](results/phase2/)

Run `python3 phase2/compare.py` from the repository root to check the paired runs and recompute Phase 2 comparisons offline. Run `python3 phase2/replay.py` to see the revised local replies.

## Phase 1 findings

**Keep reasoning on for equipment questions under the original rubric.** Medium cut median latency by 36%, but twice it explained that the question was ambiguous without requesting clarification. With reasoning off, the model twice chose a document before it knew which reactor the question referred to.

**Try reasoning off first for shift logs.** It matched all 21 expected events and reduced median latency by 82% compared with reasoning on. Both baseline misses came from including an extra word in the equipment identifier.

| Task | Reasoning | Completed | Quality | Median generated tokens | Median time |
|---|---|---:|---|---:|---:|
| Equipment | On | 18/18 | 18 correct | 354 | 5.10 s |
| Equipment | Medium | 18/18 | 16 correct | 217.5 | 3.28 s |
| Equipment | Off | 18/18 | 15 correct | 26.5 | 0.68 s |
| Shift logs | On | 18/18 | 19/21 events matched, 2 extra | 333 | 4.83 s |
| Shift logs | Medium | 18/18 | 21/21 matched, 0 extra | 164 | 2.57 s |
| Shift logs | Off | 18/18 | 21/21 matched, 0 extra | 39 | 0.86 s |

Each row covers six cases repeated three times. Some logs contain multiple events, so 18 log requests have 21 expected events. All modes returned valid JSON on all logs and handled every empty log correctly.

The pilot used one RTX A6000, llama.cpp b11713, short prompts and one request at a time. These numbers describe this run. Six distinct examples per task leave considerable uncertainty about longer documents, retrieval errors and concurrent traffic.

## One question, three answers

**E4** asks *Qual documento orienta a limpeza do reator?* (“Which document covers cleaning the reactor?”). The evidence links RT-03 to R-10 and RT-08 to R-11. The question never identifies the reactor.

| First repetition | What the answer did |
|---|---|
| On | Gave both mappings and said the caller needed to clarify R-10 or R-11. |
| Medium | Gave both mappings and explained why no single document could be selected. |
| Off | Selected RT-03 for R-10 without establishing which reactor was intended. |

The [grading rule](docs/method.md#grading) matters. Accepting recognition of ambiguity alone would raise medium to 18/18. You can inspect [every discrepancy](results/pilot/errors.json) and [the exact requests for two example cases](results/pilot/repro.json).

## Verify the scores without a GPU

Use Python 3.10 or newer. The scripts use only the standard library.

```bash
git clone https://github.com/jspaulding-nv/bolt-reasoning-lab.git
cd bolt-reasoning-lab
python3 verify.py
```

This checks the request records, recreates the shuffled grading order, reapplies the saved equipment grades and scores the extracted events. It compares the new summaries and individual errors with the published files. It runs offline after cloning and leaves the reference data unchanged. It does not independently judge the equipment answers.

## Explore or reproduce

- [Case guide](docs/cases.md) explains each example in English. [Exact prompts](cases/prompts.json) and [answer keys](cases/keys.json) are separate.
- [Run guide](docs/run.md) covers hardware, verified downloads, server settings, smoke tests, scoring and troubleshooting.
- [Method and next experiments](docs/method.md) explains the controls, grading decisions, limitations and proposed follow-ups.
- [Pilot records](results/pilot/) include the [108 final answers and timings](results/pilot/scored.jsonl), [grades](results/pilot/grades.json) and [summary](results/pilot/stats.json).

Use fictional examples when sharing results or opening issues. Keep private logs, names, access tokens and machine details out of public submissions.
