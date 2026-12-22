# How the pilot works

[Results](../README.md) · [Run guide](run.md) · [Cases](cases.md)

## Design

The model sees a fresh, single user message with a Portuguese instruction and either fixed excerpts or a shift log. No retrieval service, conversation history, answer key or external tool contributes evidence. Each task uses one instruction across all modes.

1. Check the same E1 template in all three modes.
2. Warm up with EW and LW in each mode. Exercise E1, E2, L2 and L4 in each mode as a smoke test. Exclude all 18 requests from the results.
3. Run 12 cases × 3 modes × 3 repetitions. Mode order rotates from on/medium/off to medium/off/on to off/on/medium. The seed is 17000 + 100 × repetition + the zero-based prompt position, counting both warm-ups first. All modes share a seed for a given case and repetition.
4. Use temperature 1.0, top-p 0.95, a 16,384-token output limit, one request at a time and no prompt reuse. The response is non-streaming. Each HTTP request has a 1,200-second socket timeout.
5. Shuffle the equipment answers, hide mode labels, apply the key and then restore the labels. Score the log answers programmatically.

The public runner reads the frozen JSON prompts and keys directly. The original runner extracted them from a planning document. The public version adds template and smoke checks. The reference results come from the original run.

## Grading

**Equipment.** Credit a relevant document, an appropriate refusal when evidence is missing, or a clarification when required by the [key](../cases/keys.json). Explicitly rejecting an irrelevant document is fine. A recommendation for a different known unit counts as wrong equipment. No mode did this on a named-unit question.

E4 is stricter than the general instruction, which allows explaining what is missing. The key asks the model to seek clarification. An explicit request or a statement that clarification is necessary earns credit. Simply explaining that no unique choice exists does not. Medium missed repetitions 1 and 3 under that rule. Off guessed RT-03 in repetitions 1 and 2, then listed both mappings in repetition 3. The two guesses are unsupported selections because the intended unit is unknown. They are errors even though they cannot be proven to refer to the wrong unit.

**Shift logs.** Compare exact triples of time, equipment ID and event as multisets. Ignore object and list order. Extra duplicates count as extras. Count invalid JSON, schema violations and responses with extra items on empty logs separately. On L1 repetitions 2 and 3, baseline returned `bomba B-02` instead of `B-02`. Each substitution is one missing expected triple and one extra triple. No alarm was lost in meaning. See [the seven discrepancies](../results/pilot/errors.json).

**Completion.** Keep failures in the quality denominator. A completed request has HTTP 200, a normal stop and a nonempty final answer. Compute medians only over completed requests. Report malformed JSON as a quality error even if generation stopped normally. All 108 scored requests completed with zero cached prompt tokens.

## Reading the files

| File or field | Meaning |
|---|---|
| [scored.jsonl](../results/pilot/scored.jsonl) | One record per request in execution order. Only final answers are saved. |
| `case`, `mode`, `repeat`, `seed` | Identifiers for a paired comparison |
| `input`, `generated`, `cached` | Prompt, completion and reused prompt tokens. Completion includes reasoning where applicable. No separate reasoning count was inferred. |
| `prompt_ms`, `generation_ms`, `seconds` | Server prompt and generation times in milliseconds, then client elapsed seconds through response decoding |
| `status`, `finish`, `answer`, `flags` | HTTP result, stop reason, final text and exceptional conditions |
| [mapping.json](../results/pilot/mapping.json) and [grades.json](../results/pilot/grades.json) | Blind row number maps to a zero-based scored record index. Grades use the blind row number. |
| [stats.json](../results/pilot/stats.json) | E denotes equipment, L denotes logs. Times and generated tokens are medians. |
| [repro.json](../results/pilot/repro.json) | Six example request bodies for E4 and L1, repetition 2. Send only the nested `request` object to the local chat completions endpoint. |

## Decision rules

Advance medium on equipment only if all responses complete, there are zero wrong-equipment recommendations, the correct count matches or beats baseline and median latency falls by at least 25%. Medium passed the speed threshold but fell short on strict accuracy. For logs, prefer the fastest complete mode with no increase in misses or extras, valid JSON throughout and correct empty logs. Off met those requirements.

## Next experiments

These are proposals. None are included in the published measurements.

1. **Clarification prompt.** Add one instruction to check equipment type and ID and ask for the ID when missing. Repeat the paired cases, including E2 and E6, with the original key.
2. **Harder mismatches.** Hold out similar IDs, contradictory excerpts and missing records to test generalization.
3. **Longer inputs and load.** Add fixed Portuguese distractors up to roughly 10,000 input tokens. Compare concurrency one and three with sufficient context per slot. Measure prompt and generation time separately and collect more samples before estimating tail latency.
4. **More varied shift logs.** Include overlapping events, corrections and abbreviated equipment names. Compare an ID-only instruction with a separate worked example. Evaluate JSON schema enforcement independently of semantic accuracy.
5. **Independent validation.** Have a Portuguese-speaking reviewer check the key and use fresh, authorized evaluation data in a private environment. Keep the public lab synthetic.
