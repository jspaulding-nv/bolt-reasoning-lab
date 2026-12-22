# Run the benchmark

[Results](../README.md) · [Case guide](cases.md) · [Scoring](method.md)

For a quick check, run `python3 verify.py` from the repository root. The following instructions run new inference requests and keep them separate from the published pilot.

## 1. Check the machine

The reference system ran Ubuntu 24.04 x86-64, one RTX A6000 with ECC enabled (46,068 MiB reported), and the 595.99.02 open driver. The binary bundle uses CUDA 12.8. Use Python 3.10+, Bash, curl, tar, sha256sum and a compatible GPU driver. Allow roughly 30 GB of free disk space. The GGUF alone is about 22 GB.

```bash
nvidia-smi --query-gpu=name,driver_version,memory.total --format=csv
python3 --version
df -h .
```

If the GPU is missing, check `lspci -nn` and the host driver before starting. On the reference machine, `ubuntu-drivers devices` recommended `nvidia-driver-595-open`. The matching kernel modules and driver were installed through Ubuntu packages, then `nvidia_uvm` was loaded and `nvidia-smi` verified the card. Use the driver appropriate for your host. The scripts make no system package changes.

## 2. Download and start the server

From the repository root, review the [model card and terms](https://huggingface.co/nvidia/NVIDIA-Nemotron-3.5-Bolt-74B-A9B-24GB-GGUF/tree/e0fecb69cb3e5e4c5e8a056fa2aec98c78e91246) and [llama.cpp release](https://github.com/ggml-org/llama.cpp/releases/tag/b11713) before downloading.

```bash
bash download.sh
bash serve.sh
```

[download.sh](../download.sh) checks SHA-256 digests for the text GGUF and both Ubuntu CUDA archives. Downloads and extracted binaries stay under ignored `assets/`. The server build is b11713, commit `2744e48d1e88d7416224e92bf58d4ffedda4a205`. No vision projector or speculative draft model is used.

[serve.sh](../serve.sh) binds only to 127.0.0.1 on port 18713. Leave this terminal open. One slot has 32,768 tokens, default f16 keys and values, flash attention, embedded Jinja template, all layers requested on GPU and prompt reuse disabled. Confirm the server is ready before continuing.

## 3. Verify how each prompt is rendered

In another terminal, start at the repository root.

```bash
curl -fsS http://127.0.0.1:18713/health
mkdir -p runs/local
cd runs/local
python3 ../../pilot.py preflight
```

Compare `renders.json` with [the original renders](../results/pilot/renders.json). The preflight checks the rendered E1 input for the markers below. A successful HTTP response alone cannot tell you whether a setting works.

| Mode | Top-level chat_template_kwargs | Expected change |
|---|---|---|
| On | `{"enable_thinking":true}` | Opens the thinking block |
| Medium | `{"enable_thinking":true,"medium_effort":true}` | Adds `{reasoning effort: efficient}` and opens the block |
| Off | `{"enable_thinking":false}` | Closes the block immediately |

## 4. Warm up, inspect and run

Stay in `runs/local` for all remaining commands.

```bash
python3 ../../pilot.py smoke
wc -l warmup.jsonl smoke.jsonl
head -n 1 smoke.jsonl
```

Expect six warm-ups and 12 smoke responses. Check for a final answer, normal stop, nonzero timing and token counts, zero cached tokens and empty flags. When satisfied, run

```bash
python3 ../../pilot.py scored
wc -l scored.jsonl
python3 ../../blind.py
```

Expect 108 scored rows. For a fresh run use another directory under `runs/`. Repeating the same stage in an interrupted run skips recorded case, mode and repetition combinations, including recorded failures. Resume only with identical settings and inputs. Stop the server with Ctrl+C when inference is finished.

## 5. Grade and summarize

Read `blind.txt` with [the rubric](method.md#grading) and the local `keys.json`. Keep `mapping.json`, console output and `scored.jsonl` away from the grader until grades are final. In `grades.json`, fill all 54 numbered values with `pass`, `wrong equipment`, or a short description of another error. Use the exact lowercase labels. Never reuse reference grades for newly generated answers.

```bash
python3 ../../report.py
```

Review `stats.json` for totals, `errors.json` for individual failures and `evaluated.json` for the annotated records. Compare with [the reference totals](../results/pilot/stats.json). Different kernels, sampling behavior and system load can change outputs and timings.

## Troubleshooting

- **Checksum mismatch** — Move the affected file out of `assets/` and rerun the download. Check the pinned source before changing a digest.
- **Unexpected template** — Inspect the three renders and check the build, model revision and Jinja flag. Keep runs from changed builds separate.
- **Smoke failure** — Check server output and the recorded flags. After fixing the configuration, use a fresh run directory.
- **Truncated response** — Inspect `finish` and `answer`. Reasoning and final output share the generation budget. Keep the failure in the run and record any budget change as a separate experiment.
