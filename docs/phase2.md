# Phase 2 • Can simple rules choose Bolt's reasoning effort?

[Phase 1](../README.md) is the fixed baseline. These are synthetic Brazilian Portuguese tests. No classifier model is involved.

| Stage | Design |
|---|---|
| A | Add one instruction to verify IDs, ask for missing identification and flag conflicts. Compare E1–E6 with the saved pilot using identical seeds, three modes and three repetitions. |
| B | Keep that instruction and test six new cases, three modes and three repetitions. See the [fixtures and rubric](../phase2/expanded.py). |
| C | Place relevant excerpts among roughly 10,000 tokens of synthetic records. Compare one and three simultaneous requests in each mode on the same six cases and seeds. |
| D | Use workflow and structured equipment metadata to choose a direct request, clarification or missing-evidence response. |
| E | Repeat D through three [Switchyard targets](../phase2/routes.toml) pointing at the same loaded model. |

Keep b11713, the pinned Bolt GGUF and sampling settings from the [pilot](run.md). Use the original strict clarification rubric. Any selection of an unsupported unit is a failure. Score missing answers as failures and report completed response medians. For equipment, seek at least 25% lower median latency than full reasoning with no accuracy loss or wrong equipment. Separate local replies from model calls. Compare gateway behavior on paired requests, including end-to-end timing. These small matched tests cannot establish production tail latency.

## Running A and B

Use Python 3.12 and the [original server setup](run.md). From the repository root create an empty `runs/` directory, start `bash serve.sh` and wait for health. In another terminal run `python3 phase2/lab.py` and then `python3 phase2/expanded.py`. The first script warms each mode with EW. Output files are opened exclusively to protect earlier runs. Only prompts go to the model. Keys and grades stay local.

## Running C through E

After B, keep the one-slot server running for `python3 phase2/context.py 1`. Stop it, launch `bash phase2/server.sh 3` in the server terminal and wait for health. Run `python3 phase2/context.py 3`. Restart with `bash phase2/server.sh 1` for D and E. Each slot retains 32,768 tokens. The three-slot server allocates 98,304 total.

[Context generator](../phase2/context.py) inserts 142 fictional inspection records before the relevant evidence and 142 after it. Each condition warms all modes, then runs E2, E4, B2, B3, B4 and B5 once per mode with the first short-run seed. Each group of three arrives serially or in a synchronized batch, with the next batch waiting for all three responses. Compare like cases across conditions. This is a controlled load test, without a real retrieval system.

For D and E install [NeMo Switchyard 0.5.0](https://github.com/NVIDIA-NeMo/Switchyard/tree/v0.5.0) into a virtual environment. The native server is included in the Python wheel.

```bash
python3 -m pip install nemo-switchyard==0.5.0
python3 phase2/test_router.py
python3 phase2/probe.py
python3 phase2/paired.py
```

The [probe](../phase2/probe.py) temporarily substitutes a loopback HTTP stub. It checks that even conflicting caller settings produce the intended Bolt flags and preserve the messages, seed, sampling settings, token cap and cache switch. The [paired runner](../phase2/paired.py) then starts Switchyard on port 18714, warms both paths and alternates which goes first across cases and repeats. It sends one request at a time using the short inputs. It measures elapsed seconds from policy selection through response decoding, excluding metadata preparation. Local replies include only rule and response construction time. They never reach Switchyard or the GPU.

### What the policy knows

The [Python rules](../phase2/router.py) accept trusted workflow, exact equipment ID and document metadata. These are hand-constructed fixtures, including whether each document covers cleaning or inspection. No answer keys or case IDs enter the rule function. Missing a required ID prompts a local clarification. No applicable cleaning record yields a local statement about the supplied excerpts only. One distinct applicable document selects medium. Multiple candidates or incomplete metadata use full reasoning. The known extraction workflow selects off. Unknown workflows use full reasoning.

This assumes normalized IDs, a known workflow and accurate metadata. A missing field differs from an explicitly empty document list. The rules cannot detect stale revisions, contradictory copies with the same code or user intent errors. Validate those separately before deployment.

## Reviewing a run

Use `python3 phase2/grade.py blind A` to shuffle distinct equipment answers by case without mode labels. Review each against the [original keys](../cases/keys.json) and [new keys](../phase2/expanded.py). Identical answers for the same case share a grade within a stage. Mark every miss by its displayed zero-based number. Then run `python3 phase2/grade.py score A '{"2":"description of miss"}' 40` with your own exception dictionary and actual unique count. Use `{}` only if all reviewed answers pass. Log extraction uses exact multisets of triples. Existing scored files are protected from overwrite.

Run `python3 phase2/grade.py verify A` offline to read saved grades, validate row coverage and recompute totals. Substitute B, C1, C3, D or E for other stages. The columns are group, total, complete, correct, median seconds, median generated tokens, median prompt milliseconds and median generation milliseconds. Missing timing fields are excluded. The calls group excludes local replies. This verifies aggregates, not the underlying judgment of Portuguese prose.

## A • Prompt revision

[54 responses and grades](../results/phase2/A.jsonl) · [Exact instruction](../phase2/lab.py)

| Mode | Pilot correct | Revised correct | Pilot median | Revised median | Revised median tokens |
|---|---:|---:|---:|---:|---:|
| On | 18/18 | 18/18 | 5.10 s | 8.56 s | 617 |
| Medium | 16/18 | 18/18 | 3.28 s | 3.13 s | 206 |
| Off | 15/18 | 17/18 | 0.68 s | 0.83 s | 35.5 |

All responses completed. Medium cleared the initial screen on these repeated prompts. Its median was 63% lower than revised on and 39% lower than original on. The larger first figure partly reflects a slowdown in full reasoning after the prompt change. Off listed both documents without seeking clarification on E4 repetition 1. There were no wrong-unit choices. The revised prompt was designed after seeing the pilot, so the harder cases are the more informative test.

## B • Harder examples

[54 responses and grades](../results/phase2/B.jsonl) · [Fixture definitions](../phase2/expanded.py)

| Mode | Correct | Median time | Median tokens |
|---|---:|---:|---:|
| On | 18/18 | 7.35 s | 516.5 |
| Medium | 18/18 | 3.18 s | 207.5 |
| Off | 15/18 | 0.92 s | 41.5 |

All 54 completed. B6 asked about an unspecified reactor with evidence for R-11 and R-100. Off assumed R-100 in repetition 1 and R-11 in repetitions 2 and 3. These were unsupported choices. No mode selected an incorrect unit for a named ID. All modes caught both the conflicting claims in B3 and the inspection-only mismatch in B4.

Across A and B combined, medium and on both scored 36/36. Median latency fell from 8.37 s to 3.13 s (63%). Off scored 32/36 at 0.85 s. The two ambiguous cases account for all four misses. Run `python3 phase2/compare.py` to recompute the combined figures and check paired seeds. Equipment labels reflect a review by the coding assistant with mode labels hidden. No independent domain reviewer has validated these grades.

## C • Long context

The actual inputs ranged from 9,932 to 9,962 tokens. Each row is six completed requests, one per case. Timings are medians in seconds. Prompt and generation times come from the server and can overlap across requests. Their medians need not add to the client median.

| Concurrent requests | Mode | Correct | Client | Prompt | Generation | Generated tokens |
|---:|---|---:|---:|---:|---:|---:|
| 1 | On | 6/6 | 19.65 | 6.64 | 12.95 | 946 |
| 1 | Medium | 6/6 | 10.72 | 6.65 | 4.02 | 293.5 |
| 1 | Off | 4/6 | 7.29 | 6.64 | 0.60 | 44 |
| 3 | On | 6/6 | 34.60 | 10.93 | 22.12 | 662 |
| 3 | Medium | 6/6 | 28.29 | 13.17 | 11.87 | 348.5 |
| 3 | Off | 6/6 | 21.89 | 11.27 | 5.99 | 66 |

[Single-request records](../results/phase2/C1.jsonl). Medium reduced median latency by 45%. The same six short inputs with matched seeds took 7.89 s on, 3.44 s medium and 0.96 s off. With longer inputs, prompt processing consumed nearly the entire off-mode latency.

Off called inspection document IN-02 applicable to cleaning in B4. This is a wrong task on the right unit. In B3 it requested clarification but described two mutually exclusive claims as two valid documents. The strict key requires explicitly flagging the conflict. Counting clarification alone would raise off to 5/6. For E4 we credited explicit instructions to seek clarification, consistent with Phase 1.

[Three-slot records](../results/phase2/C3.jsonl). The advantage of medium over full fell to **18.2%** with three simultaneous requests, below the 25% target. Off passed both B3 and B4 this time. Identical prompts and seeds did not guarantee identical generations across server configurations. Do not infer that concurrency improves quality from a single sample per case. The extra client time includes contention while the server processes the other inputs. This experiment compares per-request latency, not aggregate throughput.

## D and E • Same rules, two paths

[Direct results](../results/phase2/D.jsonl) · [Switchyard results](../results/phase2/E.jsonl) · [Rules](../phase2/router.py) · [Route configuration](../phase2/routes.toml)

Each path handled the same 54 short requests with one slot. All completed. The policy assigned 15 clear matches to medium, three conflicts to full and 18 logs to off. Six clarification requests and 12 missing-evidence messages were answered locally. This bypassed inference on one third of the test mix. That fraction depends on the case distribution.

| Scope per path | Correct on each path | Direct median | Switchyard median |
|---|---:|---:|---:|
| All decisions including local replies | 51/54 | 0.857 s | 0.860 s |
| Only requests reaching Bolt | 36/36 | 1.818 s | 1.820 s |
| Medium | 15/15 | 2.474 s | 2.478 s |
| On | 3/3 | 8.625 s | 8.622 s |
| Off | 18/18 | 0.857 s | 0.860 s |

All 36 model pairs returned identical final text, input counts and generated token counts. All logs matched the exact triples. The median of the 36 paired Switchyard-minus-direct differences was **+0.93 ms**. This includes inference variability and differs from subtracting the two medians. It is a measurement on localhost with one active request, not a guarantee of proxy overhead at load.

Both paths scored 33/36 for equipment. All three misses were the same local E3 reply. It correctly said the excerpts lacked an applicable R-10 cleaning document but omitted the reason that the supplied document concerned R-11. We counted that as a miss under the original key. There were no wrong-equipment recommendations. This is a policy response problem, independent of the model and gateway.

### Follow-up • Explain the mismatch locally

The optional `python3 phase2/paired.py --explain` uses trusted equipment and task fields to explain exclusions. Use a clean output directory for a new live run. The default reproduces the original response policy.

Run `python3 phase2/replay.py` to check the 18 local records per path without loading either server. [All six distinct replies](../results/phase2/local-replay.json) were reviewed after replay. E3 now names RT-08 and R-11 alongside the missing R-10 match. B4 separates inspection from cleaning. The clarification prompts were unchanged. This fixes the observed omission on these fixtures. It was a targeted regression check after grading. It does not change the reported 51/54 or establish accuracy on unseen examples.

## What to take forward

Use medium with the revised prompt as the simple equipment baseline. Use off for the tested extraction workflow. When reliable metadata is available, test the explanatory local policy on held-out cases. Direct calls suffice for this single client. Switchyard offers shared route configuration with the same outputs here. It did not supply the business rules. The next comparison should run these two paths under concurrent long-context load with imperfect metadata, including missing IDs, aliases and stale revisions.
