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
