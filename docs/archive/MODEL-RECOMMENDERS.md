# Model recommenders vs the fx504 lab

*2026-12-06. Takes the models that hardware-fit recommender tools suggested, checks each one against the llama.cpp lab
shortlist, and picks the new ones worth a smoke test. The use case is the local model behind OpenCode. What matters, in
order: reliable tool calls, then prompt speed on ~5k-token prompts, then generation speed. It must fit the ~12 GB of free RAM
and the 2 GB GTX 1050.*

Lab shortlist at the time: Qwen3-1.7B Q5_K_M (baseline), Qwen3-4B-Instruct-2507 Q4_K_M, Qwen3.5-4B Q4_K_M, Gemma 4 E4B QAT q4_0,
gpt-oss-20b MXFP4, LFM2.5-24B-A2B Q4_K_M. Reserves: Qwen3.6-35B-A3B UD-IQ3_XXS, Gemma 4 26B-A4B QAT q4_0, granite-4.2-3b,
LFM2.5-8B-A1B.

## Verdict

- **Don't trust the recommender tools' rankings on this box.** I used them only as a list of names to check. All three
  get a 2 GB card with CPU offload wrong:
  - **llmfit** defaults to Q8_0 and assumes MoE experts sit in VRAM.
  - **whichllm** suggests far too few GPU layers for dense models and never applies `--cpu-moe` to gpt-oss or Qwen3.6.
  - **llm-checker** ignores offload altogether.

  None of them checks tool calling, and none counts thinking tokens, which cost minutes per turn at 5–10 tok/s.
- **The tools suggested about 180 distinct models (196 repo IDs). Four new ones are worth a lab slot**, and they are
  downloading now (15.1 GB in total):

| # | Model | Why | File (Q4_K_M) | Size |
|---|---|---|---|---|
| 1 | **Mellum2.1-12B-A2.5B-Instruct** (JetBrains, Nov 2026) | MoE trained with RL inside real repositories using shell and file tools. Answers without a chain of thought, so it generates fewer tokens. Fits RAM easily. | `Mellum2.1-12B-A2.5B-Instruct-Q4_K_M.gguf` | 8.07 GB |
| 2 | **MiniCPM5-2B** (OpenBMB, Sep 2026) | Highest published tool-use scores of any small model I found (vendor claims). The whole model runs on the GPU. | `MiniCPM5-2B-Q4_K_M.gguf` | 1.56 GB |
| 3 | **Qwen3.5-2B** (Qwen, Feb 2026) | Speed fallback for the shortlisted Qwen3.5-4B. Same tool-call format and parser, and it runs entirely on the GPU. | `Qwen3.5-2B-Q4_K_M.gguf` | 1.28 GB |
| 4 | **granite-4.0-h-tiny** (IBM, Oct 2025) | The tools' strongest new pick: whichllm put it in its top 6 in every coding run. A non-thinking MoE with only 1B active parameters. | `granite-4.0-h-tiny-Q4_K_M.gguf` | 4.23 GB |

- **Added by the later whatmodel pass:** **Spark-X2.6-4B** (SparkLLM / iFLYTEK, Oct 2026).
  - It is whatmodel's #1 among the models that fit, on both its agent-task and coding boards.
  - A 4.4B dense, agent-tuned model. Its tool-use numbers are vendor-only (BFCL v4 71.8), so treat them as unverified.
  - File: `Spark-X2.6-4B-Q4_K_M.gguf`, 3.54 GB. Downloaded after the four above; sha256 OK.
  - Details are in the whatmodel section at the end. The llm-checker and whatmodel passes found no other new model
    worth a slot.
- **Next in line, not downloaded:** LFM2.5-2.6B, then K2-Horizon-3.7B (section 3b).
- **Where I overrule the tools:**
  - **LFM2.5-8B-A1B** is whichllm's #1 in every run and is already a reserve. It fits, but the evidence conflicts. Liquid
    reports τ²-Telecom 88. OpenBMB's comparison table has it at τ²-Telecom 16 and near zero on multi-step agentic
    benchmarks (SWE-bench Verified 0.4, Claw-Gym 2.7). It also thinks before every answer. Keep it a reserve; don't
    promote it ahead of the four above.
  - **Mellum2.1** is in none of the tools' catalogs. llm-checker only knows its weaker predecessor, Mellum2.
  - **MiniCPM5-2B**: whichllm ranks it around #50 and suggests `-ngl 5–15`, but all 42 layers fit on the GPU at 16k.
- **Two fixes to the lab list:**
  - **LFM2.5-24B-A2B:** the Q4_K_M on disk needs 13.1–13.8 GiB of RAM even with `--cpu-moe`. The quant whichllm suggested,
    unsloth `UD-Q3_K_XL` (10.95 GB), needs about 10.2 GiB with `--cpu-moe -ub 256`. That is the only way this model fits
    the RAM budget.
  - **Qwen3.6-35B-A3B (reserve):** the tools pointed at 1–3-bit quants. The sensible one in that range is unsloth
    `UD-IQ2_M` (11.52 GB; my pick, not a tool's), which needs about 10.1 GiB with `--cpu-moe -ub 256`. That fits where the
    reserve's `UD-IQ3_XXS` does not, at the cost of 2-bit quality.
- **Smoke test status:**
  - Every download is checked against the sha256 that Hugging Face publishes, and its GGUF header is read: architecture,
    layer count, and whether the chat template has tool-call markup.
  - No inference was run here. The lab owns the GPU, and RAM is close to the limit while it runs.
  - The inference smoke test for the lab is in section 5.

## 1. Tools

| Tool | Version | Verdict on fx504 |
|---|---|---|
| [llmfit](https://github.com/AlexsJones/llmfit) | v1.1.22 | **Least useful.** It defaults to Q8_0 and treats MoE experts as if they sit in VRAM. Its catalog is mostly community fine-tunes. |
| [whichllm](https://github.com/Andyyyy64/whichllm) | v0.6.9 | **Best of the three.** It found three of the four picks, but its dense `-ngl` suggestions are far too low and it never applies `--cpu-moe` to gpt-oss or Qwen3.6. Its catalog stops before Mellum2.1. |
| [llm-checker](https://github.com/signerless/llm-checker) | v3.8.2 | **Not usable here.** GPU mode rates the box "ULTRA LOW" and offers 0.5B or 1-bit models. CPU-only mode treats MoE models as dense. |
| [gguf-parser-go](https://github.com/gpustack/gguf-parser-go) | v0.29.0 | **The fit numbers below come from this one.** It reads remote GGUF headers only. Calibrated against live lab processes (method in section 7). |
| [hf-mem](https://github.com/alvarobartt/hf-mem) | 1.1.3 | Cross-check for total size and KV-cache size only, since it assumes the whole model is on the GPU. |

The first pass ran all five tools. This pass re-ran only gguf-parser: a 370-row sweep over 10 new candidates, plus
about 40 spot checks. llmfit and whichllm run a RAM-bandwidth probe on every call, and that probe disturbs the lab's
timings.

## 2. What each tool suggested (models not on the lab list)

- **llmfit** (about 100 IDs):
  - Its auto `fit` run returned 25 rows, all Q8_0: DeepSeek-R1-0528-Qwen3-8B and R1-Distill-Qwen-7B/14B with their
    fine-tunes, plus Qwen3.5-4B/9B and gemma-4-E4B community fine-tunes.
  - Its coding + tool-use runs gave Qwen2.5-Coder-7B-Instruct and about a dozen of its fine-tunes, FluentlyQwen3-Coder-4B,
    Qwen3.5-9B "agentic coder" fine-tunes, and Qwen3-Coder-30B-A3B at Q2_K (claimed 34.5 tok/s).
  - Its `fit` run with the fx504 profile added Phi-4-reasoning(-plus), Phi-4-mini-flash-reasoning, Qwen3-VL-8B,
    gemma-3n-E4B, paligemma2, granite-embedding and others.
- **whichllm** (71 IDs; general and coding profiles at 4k/8k/16k, mostly with a 12 GB RAM budget):
  - Top of its coding lists: LFM2.5-8B-A1B (#1 everywhere), Qwen3.5-0.8B, Qwen3.5-2B, granite-4.0-h-tiny, gemma-3-270m,
    GLM-5.3-Flash (via the WARP engine), Qwen3.5-4B, LFM2.5-1.2B, gemma-4-E2B, LFM2.5-2.6B and Phi-4-mini.
  - Lower down: Ling-3.0-tiny, K2-Horizon-3.7B, Nemotron-3-Nano-4B, Qwen3.5-9B, gemma-4-12B, MiniCPM5-2B (~#50) and Olmo-3-7B.
  - Its general #1 was Qwen3.8-Flash-Next (180B), streamed from the SSD with WARP.
  - The 4k run's #1 was Qwen3-Coder-30B-A3B Q4_0 through the "colibri" engine, which isn't installed.
  - It also returned one bogus row: "Qwen4-35B-A3B-16GB".
- **llm-checker** (28 IDs):
  - GPU mode: Phi-4-mini TQ1_0 (1-bit), Qwen2-0.5B/1.5B, Qwen2.5-Coder-1.5B, Qwen3-4B and Qwen3-VL-4B at IQ1_S, and
    Hermes-3-Llama-3.2-3B at IQ2_M.
  - CPU-only mode: Qwen2.5-Coder-14B Q6_K, GigaChat3.1-10B-A1.8B Q6_K, Mellum2-12B-A2.5B-Instruct Q8_0,
    Hermes-4.3-36B IQ2_XXS, DeepSeek-Coder-V2-Lite, Hermes-2-Pro-Mistral-7B and a few community coders.
  - `check` mode: Ollama tags `codeqwen`, `sqlcoder` and `wizardcoder`.

## 3. Reconciliation

**How to read the tables:**
- **Fit** is a gguf-parser estimate at 16k context with q8_0 KV and `-fa on`.
- **VRAM** is the "actual" figure: the raw estimate minus 250 MiB. The budget is ≤ 1850 MiB.
- **RAM** is the `--no-mmap` estimate, against a budget of about 11.2 GiB.
- **Benchmarks** are vendor-reported and unverified unless stated otherwise.
- **"OpenBMB table" and "IFM table"** are the comparison tables in the MiniCPM5-2B and K2-Horizon-3.7B model cards. They
  cover competitors' models but are not independent.

### 3a. Picked and downloading

| | Mellum2.1-12B-A2.5B-Instruct | MiniCPM5-2B | Qwen3.5-2B | granite-4.0-h-tiny |
|---|---|---|---|---|
| Suggested by | llm-checker (as Mellum2; 2.1 is the newer release of the same line) | whichllm #49–53 | whichllm #2–3 | whichllm #4–6 |
| GGUF (repo@commit) | `JetBrains/Mellum2.1-12B-A2.5B-Instruct-GGUF`@a7b5953 (official) | `openbmb/MiniCPM5-2B-GGUF`@8ad02b7 (official) | `unsloth/Qwen3.5-2B-GGUF`@f6d5376 | `ibm-granite/granite-4.0-h-tiny-GGUF`@240a43d (official) |
| Size | 8,071,294,048 B | 1,561,318,368 B | 1,280,835,840 B | 4,230,976,352 B |
| Params | 12.1B total, 2.5B active. 64 experts, 8 active. Sliding-window attention on 21 of 28 layers. | 2.5B dense (Llama architecture, 42 layers, 2 KV heads) | 2.3B dense (1.9B text-only in the GGUF). 18 linear-attention (Gated DeltaNet) + 6 full-attention layers. | 7B total, 1B active. 36 Mamba-2 + 4 attention layers. |
| Tool-call format → llama.cpp | `<tool_call>{json}` (Hermes style), handled by llama.cpp's template auto-parser | XML `<function name=…><param name=…>` with CDATA, dedicated `minicpm5` parser | XML `<tool_call><function=…>`, dedicated Qwen3-Coder parser (same as Qwen3.5-4B) | `<tool_call>{json}`, template auto-parser |
| Tool-use evidence | SWE-bench Verified 40.4 without CoT (open shell+file harness), BFCL v4 46.5, ToolHop 51.4, Terminal-Bench 2.1 8.2 | Thinking mode: BFCL v4 66.6, τ²-Telecom 97.1, SWE-bench Verified 46.4, Terminal-Bench 2.1 8.6, Claw-Gym 59.2. The same table gives Qwen3.5-4B 56.8 / 92.1 / 33.6 / 25.8 / 51.6. | Qwen, thinking mode: BFCL-V4 43.6, TAU2 48.8. Qwen3-4B-2507 in the same table: 39.9 / 43.2. OpenBMB table: SWE-bench Verified 5.0. | IBM: BFCL v3 57.65. No multi-step agentic numbers. |
| Thinking | No (direct answers) | On by default; can be switched off | Optional | No |
| License | Apache-2.0 | Apache-2.0 | Apache-2.0 | Apache-2.0 |
| Fit (16k) | `-ngl 99 --n-cpu-moe 25`: VRAM ≈1742 MiB, RAM ≈6.9 GiB. With `--cpu-moe`: ≈915 MiB, 7.7 GiB. | Whole model on the GPU: ≈1805 MiB (≈1603 at 8k). RAM ≈0.9 GiB. | Whole model on the GPU: ≈1448 MiB. RAM ≈1.6 GiB. | `-ngl 99 --n-cpu-moe 30`: ≈1672 MiB, RAM ≈3.3 GiB. With `--cpu-moe`: ≈775 MiB, 4.1 GiB. |
| Rough speed guess (to plan, not a result) | Gen ~10–15 tok/s. Prompt ~40–60 tok/s on Vulkan if expert matmuls stay on the CPU; CUDA may do better. | Prompt ~120–160 tok/s, gen ~25 tok/s | Prompt ~150–200 tok/s, gen ~30–40 tok/s | Gen ~20–30 tok/s. Prompt unknown: Mamba-2 plus CPU experts. |
| Main risk | Prompt speed with CPU experts | Vendor claims are unusually high for 2B. Its llama.cpp tool parser is only a few months old. | Likely too weak for multi-step work if Qwen3.5-4B already struggles | Older generation; weaker at multi-step tasks |

The speed guesses are scaled from the lab's first pass, which the lab has since discarded and is re-measuring:
- Qwen3-1.7B entirely on the GPU: roughly 160–210 tok/s prompt and 40 tok/s gen.
- 4B models at `-ngl 17`: about 100 tok/s prompt and 8 tok/s gen.
- gpt-oss-20b with `--cpu-moe` on Vulkan: about 30 tok/s prompt and 5 tok/s gen.

### 3b. Next in line (not downloaded; exact files given)

| Model | Suggested by | GGUF · file · size | Params | Evidence | License | Fit (est.) | Why not now |
|---|---|---|---|---|---|---|---|
| LFM2.5-2.6B (Liquid) | whichllm #11–12 | `LiquidAI/LFM2.5-2.6B-GGUF` · `LFM2.5-2.6B-Q4_K_M.gguf` · 1.67 GB (sha256 02a8b7e1…) | 2.7B dense (22 conv + 8 attention layers) | Vendor: BFCLv4 56.9, ToolSandbox 77.8, RL inside agent harnesses (Hermes, OpenClaw, Pi). OpenBMB table: BFCL v4 61.1, τ²-Telecom 90.4, SWE-bench Verified 6.0. | LFM Open License v1.0 | 8k: whole model on the GPU, ≈1768 MiB. 16k: `-ngl 29`, ≈1812 MiB. RAM ≈1.2 GiB. | Always thinks. Its tool calls are Python-style, which risks escaping errors in multi-line edit/write arguments. Liquid says it is "not recommended for agentic coding". First alternate if MiniCPM5-2B fails to parse. |
| K2-Horizon-3.7B (IFM) | whichllm #19–25 | `IFM/K2-Horizon-3.7B-GGUF` · `K2-Horizon-4B-Q4_K_M.gguf` · 3.16 GB | 3.7B dense (5.1B with embeddings) | IFM, at high reasoning effort: SWE-bench Verified 68.6, Terminal-Bench 2.1 25.1, BFCL v4 50.9 (Qwen3.5-4B scores 55.7 in the same table). The GGUF card says it was "evaluated only on non-agent tasks". | Apache-2.0, open data | 8k: `-ngl 16` of 36, ≈1844 MiB, RAM 3.6 GiB. 16k: under 14 layers fit (large KV). | Dense and reasoning-heavy, so slow here. No tool-call edge over Qwen3.5-4B. |

### 3c. Rejected vendor models

| Model | Suggested by | GGUF checked · Q4-class size | Params | Tool-use evidence | License | Fit (est., 16k) | Reason |
|---|---|---|---|---|---|---|---|
| NVIDIA-Nemotron-3-Nano-4B | whichllm #21–27 | `nvidia/NVIDIA-Nemotron-3-Nano-4B-GGUF` · 2.84 GB | 4.0B dense, hybrid Mamba-2 | NVIDIA: BFCL v3 61.1, τ² 25–40 per domain. IFM table: BFCL v4 36.8, SWE-bench Verified 1.8. | NVIDIA Open Model | `-ngl 23` of 42, ≈1845 MiB, 2.5 GiB | Same speed class as Qwen3.5-4B, weaker tool-use numbers |
| Ling-3.0-tiny (inclusionAI) | whichllm #13–36 (community `bloomer010` quants) | official `inclusionAI/Ling-3.0-tiny-GGUF` · 4.82 GB | 7.9B total, 1.3B active (whichllm's "3.5B active" is wrong) | Artificial Analysis Agentic Index 16 (vendor-cited). Thinking on by default. llama.cpp has a `ling3` parser. | MIT | `--n-cpu-moe 18`, ≈1727 MiB, 3.9 GiB | Low agentic score |
| GigaChat3.1-10B-A1.8B (Sber) | llm-checker CPU-only (Q6_K) | `ai-sage/GigaChat3.1-10B-A1.8B-GGUF` · 6.47 GB | 10.7B total, 1.8B active (DeepSeek-V3-style) | Function calling supported (own format; llama.cpp `gigachat-v3` parser), but no tool benchmark published. Its own card trails Qwen3-4B-2507: MMLU-Pro 0.62 vs 0.69, HumanEval+ 0.73 vs 0.88. | MIT | `--n-cpu-moe 23`, ≈1718 MiB, 5.5 GiB | No tool-use evidence; Russian-first; weaker than a shortlisted model |
| gemma-4-E2B-it | whichllm #9–12; llmfit (vLLM-only AutoRound) | `google/gemma-4-E2B-it-qat-q4_0-gguf` · 3.35 GB | 5.1B including per-layer embeddings (~2B effective) | Google: Tau2 24.5% (E4B: 42.2%). OpenBMB table: BFCL v4 36.6, SWE-bench Verified 2.0. | Apache-2.0 | Whole model on the GPU, ≈1581 MiB, 1.5 GiB | Weakest tool use of the small models |
| Qwen3.5-9B | whichllm #7–33 (Q3_K_M) | `unsloth/Qwen3.5-9B-GGUF` · 5.68 GB | 9.7B dense | Qwen: BFCL-V4 66.1, TAU2 79.1, the best tool-use scores that fit in RAM | Apache-2.0 | About 5 of 32 layers on the GPU (`-ngl 6`), RAM ≈6.1 GiB | Mostly runs on the CPU: expect ~3–5 tok/s gen. This is the quality ceiling if speed ever stops mattering. |
| Qwen3-Coder-30B-A3B-Instruct | llmfit (Q2_K), whichllm (#1 at 4k via colibri; #18/#48) | `unsloth/Qwen3-Coder-30B-A3B-Instruct-GGUF` · UD-IQ2_M 10.84 GB, UD-Q2_K_XL 11.79 GB | 30.5B total, 3.3B active | Trained for agentic coding (qwen3_coder XML) | Apache-2.0 | `--cpu-moe`: UD-IQ2_M ≈1745 MiB and 10.2 GiB; UD-Q2_K_XL 11.1 GiB | Fits only at 2-bit. With 3.3B active parameters on the CPU, prompt speed would be gpt-oss-like. Superseded by the Qwen3.6-35B-A3B reserve. |
| LFM2.5-1.2B-Instruct | whichllm #8 | `LiquidAI/LFM2.5-1.2B-Instruct-GGUF` · 0.73 GB | 1.2B | Vendor: BFCLv3 49.1. Vendor says it is not for programming. | LFM Open v1.0 | Whole model on the GPU, ≈916 MiB | Too small for OpenCode's 15-tool prompt; Qwen3-1.7B already fills that slot |
| Qwen3.5-0.8B | whichllm #2 | `unsloth/Qwen3.5-0.8B-GGUF` · 0.53 GB | 0.9B | Qwen: BFCL-V4 25.3, TAU2 11.6 | Apache-2.0 | Whole model on the GPU | Too weak |
| GLM-5.3-Flash (Z.ai) | whichllm #3–6 (WARP engine) | `unsloth/GLM-5.3-Flash-GGUF` · ~200 GB in 6 parts | 321B | — | MIT | Streams 112–133 GB from the SSD | Impractical; the engine isn't installed |
| Qwen3.8-Flash-Next | whichllm general #1 (WARP) | unsloth GGUF; IQ3 pack ≈124 GB | 180B total, 10.4B active | — | Qwen Community 1.0 | Streams from the SSD | Impractical. There is no small Qwen3.8; the "Qwen3.8-2B/4B" repos are community distills. |
| Qwen3-Coder-Next | llmfit (community MLX quants) | `Qwen/Qwen3-Coder-Next-GGUF` · Q4_K_M 48.4 GB | 79.7B MoE | Qwen agentic coder | Apache-2.0 | ~4× the RAM budget | Too big |
| Qwen3.8-27B | llmfit (community variants) | `unsloth/Qwen3.8-27B-GGUF` · 16.6 GB | 27.8B dense | — | Apache-2.0 | Over the RAM budget | Too big and slow |
| KAT-Coder-V2.5-Dev (Kwaipilot) | whichllm #42–44 | community `Myric/…-MTP-APEX-GGUF` · 12.7 GB | 34.7B (Qwen3.6-35B-A3B fine-tune) | Coding fine-tune | Apache-2.0 | Same problem as the Qwen3.6 reserve | Community quant only; RAM |
| Hermes-4.3-36B (Nous) | llm-checker (IQ2_XXS) | `bartowski/NousResearch_Hermes-4.3-36B-GGUF` · Q4_K_M 21.8 GB | 36B dense | Hermes tool format | Apache-2.0 | Even IQ2_XXS (9.2 GB) runs at ~1–3 tok/s | Dense 36B |
| gemma-4-12B-it | whichllm #26–31 (Q2/Q3) | `google/gemma-4-12B-it-qat-q4_0-gguf` · 6.98 GB | 12B dense | Google: Tau2 69% | Apache-2.0 | Mostly on the CPU | Dense 12B, ~2–4 tok/s |
| Phi-4-reasoning / -plus, Phi-4-reasoning-vision-15B, Phi-4-mini-flash-reasoning | llmfit | `unsloth/Phi-4-reasoning-plus-GGUF` 9.05 GB. Vision: community Q8_0 only, 16 GB. Flash: no GGUF found. | 14.7B / 15B / 3.9B | Math and reasoning only; no tool training claimed | MIT | Dense 15B, mostly on the CPU | Wrong job and too slow |
| Phi-4-mini-instruct | whichllm #10–16; llm-checker (1-bit TQ1_0) | `unsloth/Phi-4-mini-instruct-GGUF` · 2.49 GB | 3.8B dense | Own `<\|tool\|>` format, no current scores | MIT | Large KV: about 12 of 32 layers on the GPU (`-ngl 13`), RAM ≈3.8 GiB | Feb 2025; Qwen3.5-4B supersedes it |
| DeepSeek-R1-0528-Qwen3-8B; R1-Distill-Qwen-1.5B/7B/14B | llmfit `fit` top 25 (with many fine-tunes); whichllm; llm-checker | unsloth GGUFs · 5.03 / 1.12 / 4.68 / 8.99 GB | 8.2B / 1.8B / 7.6B / 14.8B dense | Reasoning distills; tool calling not a training target | MIT | 8B: about 7 of 36 layers on the GPU (`-ngl 8`), RAM ≈5.7 GiB | Long chains of thought at ≤5 tok/s |
| DeepSeek-Coder-V2-Lite-Instruct | llm-checker CPU-only | `bartowski/…-GGUF` · Q4_K_M 10.36 GB | 15.7B total, 2.4B active | Jun 2024, weak tool calling | DeepSeek license | RAM-heavy | Outdated |
| Qwen2.5-Coder-1.5B/3B/7B/14B-Instruct, Qwen2.5-1.5B/3B-Instruct, Qwen2-0.5B/1.5B-Instruct, CodeQwen1.5-7B-Chat | llmfit, whichllm, llm-checker | Official `Qwen/…-GGUF` · 0.40–9 GB | 0.5–14.8B | 2024 generation; Qwen2.5-Coder's tool calls are unreliable | Apache-2.0 / Qwen-research (3B models) / Tongyi | — | Outdated; Qwen3.5 supersedes |
| Qwen3-VL-4B/8B-Instruct, Qwen3-4B (original, 1-bit) | llm-checker, llmfit | `unsloth/Qwen3-VL-4B-Instruct-GGUF` 2.50 GB; `Qwen/Qwen3-VL-8B-Instruct-GGUF` 5.03 GB | 4–8.8B | Vision models | Apache-2.0 | — | Qwen3.5 (shortlisted) replaces them. 1-bit quants are unusable. |
| Llama-3.2-1B/3B-Instruct, Llama-3.1-8B-Instruct, Llama-3.2-11B-Vision | whichllm, llmfit | `bartowski` Q4_K_M · 0.81 / 2.02 / 4.92 GB; 11B-Vision community GGUF only | 1–11B | 2024, weak at multi-step tool use | Llama 3.x | — | Outdated |
| Hermes-3-Llama-3.2-3B, Hermes-2-Pro-Mistral-7B, Mistral-7B-Instruct-v0.3 | llm-checker, whichllm | Q4_K_M · 2.02 / 4.37 / 4.37 GB | 3–7B | 2024 Hermes/Mistral tool formats | Llama 3 / Apache-2.0 | — | Outdated |
| Nemotron-Mini-4B-Instruct, granite-3.3-2b-instruct | whichllm | `bartowski/…` 2.70 GB; `ibm-granite/…-GGUF` 1.55 GB | 4B / 2.5B | — | NVIDIA / Apache-2.0 | — | Superseded by Nemotron 3 Nano and Granite 4.x |
| Olmo-3-7B-Instruct (Ai2) | whichllm | `bartowski/allenai_Olmo-3-7B-Instruct-GGUF` · 4.47 GB | 7.3B dense | Trained for function calling | Apache-2.0 | About 4 of 32 layers on the GPU (`-ngl 5`), RAM ≈6.3 GiB | Dense 7B, too slow |
| DR-Tulu2-4B (Ai2) | whichllm | `bartowski/allenai_DR-Tulu2-4B-GGUF` · 2.74 GB | 4.5B (RL on Qwen3.5-4B) | A deep-research agent; its card says it is not meant for other agent work | Apache-2.0 | Like Qwen3.5-4B | Specialised for search |
| gemma-3-270m/1b/4b-it, gemma-2-2b-it, gemma-3n-E4B, medgemma-4b-it, t5gemma, paligemma2 | whichllm, llmfit | Gemma-licensed GGUFs, 0.25–4.54 GB (t5gemma: none) | 0.27–7.8B | — | Gemma / HAI-DEF | — | Older, medical, encoder-decoder or vision-only. Gemma 4 E4B (shortlisted) supersedes them. |
| TwIL-LM3-Pro (webAI) | whichllm | `webAI-Official/TwIL-LM3-Pro` · 2.24 GB | 3.7B (granite-4.2-3b fine-tune) | — | Non-commercial | — | License; use granite-4.2-3b itself |
| deepseek-coder-1.3b-base, Qwen2.5-Coder-7B (base), granite-embedding-* | llmfit | — | — | Base or embedding models | — | — | Not chat models |
| `codeqwen`, `sqlcoder`, `wizardcoder` | llm-checker `check` | Ollama tags | — | 2023–24 | — | — | Ollama-only and outdated |
| Mellum2-12B-A2.5B-Instruct | llm-checker CPU-only (Q8_0, 12.0 GB) | `JetBrains/Mellum2-12B-A2.5B-Instruct-GGUF-Q4_K_M` · 8.07 GB | 12B total, 2.5B active | SWE-bench Verified 20.2 | Apache-2.0 | Same as 2.1 | Superseded by Mellum2.1 (picked) |

### 3d. Other quants of models already on the lab list

| Suggested | By | Lab has | Verdict |
|---|---|---|---|
| LFM2.5-24B-A2B `UD-Q3_K_XL` (unsloth, 10,947,100,928 B) | whichllm (general #4, coding #17–19) | Q4_K_M (14.5 GB, over budget) | **Use it if LFM2.5-24B stays in the lab.** With `--cpu-moe` at 16k: about 1057 MiB VRAM and 10.45 GiB RAM, or 10.18 GiB with `-ub 256`. Not downloaded here because it isn't a new model. |
| LFM2.5-24B "Turbo-Brilliance NEO" IQ4_XS (DavidAU) | whichllm | Q4_K_M | Community re-quant; reject |
| gpt-oss-20b Q4_K_M | whichllm | MXFP4 | No gain: MXFP4 is the model's native format |
| Qwen3.6-35B-A3B Q2_K / UD-Q3_K_M / MTP UD-Q2_K_XL / UD-IQ1_M | llmfit / whichllm / llm-checker | UD-IQ3_XXS (13.2 GB, at or over the limit) | If the reserve is ever tried: unsloth `UD-IQ2_M` (11,522,702,304 B). With `--cpu-moe -ub 256` at 16k: about 1636 MiB VRAM and 10.07 GiB RAM. Reject 1-bit. |
| gemma-4-26B-A4B UD-Q3_K_M | whichllm | QAT q4_0 (doesn't fit) | Not re-estimated; park it with the reserve |
| gemma-4-E4B Q3_K_S; Qwen3.5-4B Q3_K_M/Q5_K_M; Qwen3-1.7B Q3_K_M/Q6_K/Q8_0 | whichllm, llmfit, llm-checker | QAT q4_0; Q4_K_M; Q5_K_M | Keep the lab's quants |
| Granite-4.2-3B-BE (taronaeo) | whichllm | granite-4.2-3b (reserve) | Big-endian (s390x) build that won't load on x86; use `ibm-granite/granite-4.2-3b-GGUF` |
| LFM2.5-8B-A1B Q5_K_M | whichllm #1 | reserve | If tested, use `LiquidAI/LFM2.5-8B-A1B-GGUF` · `LFM2.5-8B-A1B-Q4_K_M.gguf` (5,155,564,768 B) with `--n-cpu-moe 19–20`: about 1.6–1.8 GiB VRAM and 4.2–4.4 GiB RAM. Not downloaded here (reserve). |

### 3e. Community fine-tunes and re-quants: all rejected

About 90 of the suggested IDs are community uploads:
- About a dozen Qwen2.5-Coder-7B fine-tunes, including heretic, Ghidra, DPO-Python, uncensored, manim, pandas,
  abliterated and Malay variants.
- DeepSeek-R1 Qwen3-8B and Qwen-7B derivatives.
- Qwen3.5-4B/9B fine-tunes: "Qwenputer", "QwenPU", SkillGym, two "Agentic-Coder" builds, Sushi-Coder, 3D/web coders,
  CyberSec, SWQ, and several reasoning distills of proprietary models.
- Qwen3-Coder-30B variants: abliterated, Kubernetes, W4A16, "Westernized".
- "Qwen3.8" distills and 27B re-quants.
- Gemma 4 E2B/E4B fine-tunes: Artemis, uncensored, translate, distills, AutoRound.
- A REAP-pruned "Qwen4-35B-A3B-16GB" (0 downloads, uploaded the same day) and a "Qwen3.5-2B-MoE-A1.3B" franken-MoE.
- Bitnet/ternary 14B–27B experiments, Qwopus3.5-9B-Coder, OxCoder-9B, and tiny 0.8B coders.

**Why all are rejected:**
- No tool-call evaluation.
- Often uncensored or distilled from other vendors' outputs, so the licensing is unclear.
- Many have zero downloads.
- Several aren't GGUF at all (MLX, bnb-4bit, vLLM AutoRound).

## 4. Tool picks vs the lab shortlist

| Lab model | llmfit (fx504 profile, 16k) | whichllm (coding, 16k, 12 GB) | llm-checker | gguf-parser fit (16k) |
|---|---|---|---|---|
| Qwen3-1.7B (baseline) | Q8_0, 21 tok/s; Q3_K_M entirely on the GPU at 8k | Not listed: its Qwen3.5-2B "stands in for" Qwen3-1.7B | Q6_K (CPU-only "General") | `-ngl 22–23`, ≈1.85 GiB |
| Qwen3-4B-Instruct-2507 | Q8_0, 9.8 tok/s | Folded into Qwen3.5-4B | — | `-ngl 15–16` |
| Qwen3.5-4B | Q8_0, 9.0 tok/s, score 73 | #7–9, but Q3_K_M at `-ngl 1` | — | `-ngl 16–17` |
| Gemma 4 E4B | Q8_0, 4.9 tok/s | #43–48, Q3_K_S at `-ngl 3` | — | `-ngl 21–24` (24 measured OK) |
| gpt-oss-20b | "Too Tight" (assumes experts in VRAM) | #23–28, Q4_K_M at `-ngl 0–1` | — | `--cpu-moe` fits, RAM at the limit |
| LFM2.5-24B-A2B | "Good", 14.3 tok/s | UD-Q3_K_XL with `--cpu-moe`, 18.8 tok/s | — | Q4_K_M over the RAM budget |
| Qwen3.6-35B-A3B (reserve) | Top score at Q2_K | #12–28 at Q2/Q3 | UD-IQ1_M | At the limit on both VRAM and RAM |
| Gemma 4 26B-A4B (reserve) | "Too Tight" | #20–24 at `-ngl 0` | — | Doesn't fit |
| granite-4.2-3b (reserve) | Q8_0, 11.4 tok/s | Only a big-endian community build | — | `-ngl 24–26` |
| LFM2.5-8B-A1B (reserve) | MoE, 13.2 tok/s | #1 in every run | — | `--n-cpu-moe 19–20` |

**Where they agree:**
- Apart from LFM2.5-24B at Q4_K_M and Gemma 26B, everything on the lab list physically fits.
- All three tools and the lab treat 2–4B dense models and MoE models with ~1–2.5B active parameters as the realistic
  space. 7B+ dense models are too slow here.
- whichllm's two new picks, Qwen3.5-2B and granite-4.0-h-tiny, hold up and were downloaded.

**Where they disagree, and why:**
1. **What gets optimized.** The tools rank by estimated tok/s times a generic quality index. OpenCode needs tool calls
   that parse and that are right. None of the tools checks whether llama.cpp can parse the model's tool-call format,
   looks at function-calling benchmarks, or notices that a model thinks before every answer, which is the dominant
   cost at 5–10 tok/s.
2. **Catalog lag.** Mellum2.1 (Nov 2026) is missing from all three. MiniCPM5-2B sits around #50 in whichllm, behind
   2024 Llama and Mistral models, although it has the strongest tool-use claims. llmfit's catalog is mostly community
   fine-tunes.
3. **Memory model.**
   - llmfit's Q8_0 bias and experts-in-VRAM assumption hide the MoE options.
   - whichllm's `-ngl` values are far too low (MiniCPM5-2B at `-ngl 5–15`, although all 42 layers fit), and it never
     tries `--cpu-moe` on gpt-oss.
   - llm-checker considers only models that fit entirely in 2 GB, hence 0.5B and 1-bit picks.
4. **LFM2.5-8B-A1B**, the tools' consensus #1, is covered in the verdict: conflicting tool-use evidence, and a reasoning
   model. Test it after the four new picks.
5. **gpt-oss-20b.** The tools rank it low for the wrong reason (no `--cpu-moe`), but they may be right about the outcome.
   The lab's first pass measured about 30 tok/s prompt processing with `--cpu-moe` on Vulkan, so the first 5k-token turn
   takes about 3 minutes, with RAM at the limit and swap growing. The CUDA image and the lab's re-run will settle it.

## 5. Lab queue for the new files

Use the same flags as the lab (`--jinja -fa on -ctk q8_0 -ctv q8_0 -np 1`) and the isolation rules in
[TOOLCALL-TEST.md](../TOOLCALL-TEST.md). Suggested order, from the most to the least likely to pass the tool-call test:

1. **Mellum2.1-12B-A2.5B-Instruct-Q4_K_M.gguf**:
   - Flags: `-ngl 99 --n-cpu-moe 25 -c 16384`. If VRAM is short, use `--n-cpu-moe 26–28` or `--cpu-moe`.
   - Measure prompt speed on both the Vulkan and CUDA images, because the experts' matmuls are the bottleneck. The
     `--moe-cache-mib` flag from [REPO-EVALUATION.md](REPO-EVALUATION.md) is worth an A/B test.
   - This is a sliding-window model. If turn 2 re-processes the whole prompt (check the server log), add `--swa-full`.
   - JetBrains' sampling is temperature 0.6, top_p 0.95, top_k 20. Record it if it differs from the lab's fixed setting.
2. **MiniCPM5-2B-Q4_K_M.gguf**:
   - Flags: `-ngl 99 -c 16384`. If it doesn't load, use `-c 12288` or `-ngl 40`.
   - Add `--min-p 0`: the vendor says llama.cpp's default of 0.05 can cause loops.
   - Thinking is on by default. Run a second pass with `--chat-template-kwargs '{"enable_thinking":false}'`.
3. **Qwen3.5-2B-Q4_K_M.gguf**:
   - Flags: `-ngl 99 -c 16384`.
   - Same template and parser as Qwen3.5-4B. Test with thinking on and off.
4. **granite-4.0-h-tiny-Q4_K_M.gguf**:
   - Flags: `-ngl 99 --n-cpu-moe 30 -c 16384`, or `--n-cpu-moe 28` at 8k.
   - Check the load log: the Mamba-2 ops must run on the GPU, with no CPU-fallback warnings.
5. **Spark-X2.6-4B-Q4_K_M.gguf** (added by the whatmodel pass):
   - Flags: `-ngl 16 -c 16384`. By the section-3 method that is ≈1848 MiB VRAM and ≈3.3 GiB RAM; use `-ngl 17` at 8k.
     The alternative `-ngl 99 -ot 'blk\.[0-9]+\.ffn_(up|down|gate)\.=CPU'` keeps attention and KV on the GPU
     (≈1777 MiB, 2.7 GiB).
   - Thinking is on by default. Test it with `--chat-template-kwargs '{"enable_thinking":false}'` and with
     `'{"reasoning_effort":"low"}'`, which is the vendor's advice for tool calls.
   - Tool calls are GLM style (`<tool_call>name<arg_key>…</arg_key><arg_value>…</arg_value></tool_call>`), and llama.cpp
     has no dedicated parser for them. The quick parser test below must return a structured `tool_calls` entry, not raw
     markup in `content`.

**Quick parser smoke test before the full 30-run test.** Run this against the lab server once a model is loaded. It
passes if `tool_calls[0].function.name` is `bash` and the arguments contain `df`:

```bash
curl -s http://127.0.0.1:8091/v1/chat/completions -H 'Content-Type: application/json' -d '{
  "messages": [{"role": "user", "content": "How much free space is on /var/mnt/storage? Use the bash tool."}],
  "tools": [{"type": "function", "function": {"name": "bash", "description": "Run a shell command",
    "parameters": {"type": "object", "properties": {"command": {"type": "string"}}, "required": ["command"]}}}],
  "temperature": 0, "max_tokens": 1024, "cache_prompt": false}' | jq '.choices[0].message | {content, tool_calls}'
```

## 6. Downloads and smoke checks

- **Log:** `/var/mnt/storage/models/.downloads-recommenders.log`. It has timestamps for each start, finish and
  verification, so the lab can spot runs that overlapped with download activity.
- **Script:** `~/.local/share/model-downloads/download-recommenders.sh`.
  - Each file is downloaded with `curl -sSL --fail --retry 5 -C - -o <file>.part <url> && mv <file>.part <file>`, at
    nice 10 and ionice idle, one at a time, from URLs pinned to the repo commit.
  - Re-running it resumes any `.part` file, skips finished ones, and leaves alone a `.part` that another process is
    writing.
  - It drops the page cache for the files it writes, so the downloads don't push the lab's model out of RAM.
- **Checks after each download:**
  - sha256 against the LFS oid published by Hugging Face, at nice 19.
  - The GGUF header: architecture, layer count, and whether the chat template has tool-call markup. This reads
    metadata only: no model load, no GPU, no inference.
- **Started** 2026-12-06 23:47 at about 9 MB/s. The total is 15,144,424,608 bytes (15.1 GB / 14.1 GiB), against 840 GB
  free.

| File | Bytes | sha256 (prefix) | Status when this was written |
|---|---|---|---|
| `Qwen3.5-2B-Q4_K_M.gguf` | 1,280,835,840 | aaf42c8b7c3cab2b | Done, sha256 OK. Header: `qwen35`, 24 blocks, template has `<tool_call><function=` |
| `MiniCPM5-2B-Q4_K_M.gguf` | 1,561,318,368 | ec2d5801640099e9 | Done, sha256 OK. Header: `llama`, 42 blocks, template has `<function name=` |
| `granite-4.0-h-tiny-Q4_K_M.gguf` | 4,230,976,352 | 5a38b08c441ae1ad | Done, sha256 OK. Header: `granitehybrid`, 40 blocks, 64 experts / 6 used, template has `<tool_call>` |
| `Mellum2.1-12B-A2.5B-Instruct-Q4_K_M.gguf` | 8,071,294,048 | 38bddfb1d61e8a57 | Done 00:13, sha256 OK (from the log). Header: `mellum`, 28 blocks, 64 experts / 8 used, template has `<tool_call>` |
| `Spark-X2.6-4B-Q4_K_M.gguf` (whatmodel pass) | 3,543,441,312 | 91cb2811aebb47ac | Done 00:18, sha256 OK. Header: `spark2_5`, 36 blocks, template has `<tool_call>`. Downloaded after Mellum2.1 by a separate script, `download-recommenders-whatmodel.sh`, in the same folder: same checks, commit-pinned URL, log lines tagged `[whatmodel pass]`. |

**llama.cpp support:** checked on ggml-org/llama.cpp master. The lab's images are build b13024 (2026-12-06), which is
newer than every item below.

| Model | Architecture (added) | Tool-call parser |
|---|---|---|
| Mellum2.1 | `mellum` (2026-06-02, #23966) | Template auto-parser |
| MiniCPM5-2B | `llama` | Dedicated `minicpm5`, present since ≤2026-09-08 |
| Qwen3.5 | `qwen35` | Qwen3-Coder |
| granite-4.0-h-tiny | `granitehybrid` | Template auto-parser |
| Spark-X2.6-4B (whatmodel pass) | `spark2_5` (needs ≥ b10828, per the vendor) | Template auto-parser (GLM-style `<arg_key>`/`<arg_value>`) |

## 7. Method and sources

- **Fit estimates:** gguf-parser v0.29.0 on remote GGUF headers.
  - Flags: `-c 8192/16384 -fa on -ctk q8_0 -ctv q8_0 --no-mmap`, with `-ngl` sweeps for dense models and `--cpu-moe` /
    `--n-cpu-moe` sweeps for MoE models.
  - **Calibration** (first pass, against live lab processes): VRAM is the raw estimate minus 250 MiB, which is still
    0–125 MiB conservative on Vulkan. RAM can read about 0.5 GiB low against the real RSS.
  - The full sweep (370 rows) is in `~/.local/share/model-downloads/fit-sweep-2026-12-06.tsv`, generated by `fit-sweep.sh`
    in the same folder.
- **GGUF availability and sizes:** from the Hugging Face `api/models/<repo>/tree/main` endpoint, in
  `~/.local/share/model-downloads/gguf-lookup-2026-12-06.tsv`.
- **Benchmarks:** from the model cards, all self-reported. The OpenBMB (MiniCPM5-2B) and IFM (K2-Horizon-3.7B) comparison
  tables include competitors' models but are not independent.
- **Raw output from the first tool pass:** `/tmp/hwfit/out/`. It is lost on reboot.

## llm-checker (signerless/llm-checker)

*Second, sandboxed pass (2026-12-06 23:20–23:40). It adds to sections 1–4, which already summarise this tool.*

**What it is.** A Node.js CLI (`npm i llm-checker`). It detects the hardware and ranks models with a deterministic
Quality/Speed/Fit/Context score. It is built around Ollama, but since v3.7 it also ships a packaged multi-source
registry snapshot (Hugging Face, ModelScope, Ollama, Docker Hub and GPT4All; 10,965 repos and 55,064 exact files;
seeded 2026-10-04). Its `--runtime llama.cpp` mode returns exact HF GGUF files. Licence NPDL-1.0 (free use, no paid
redistribution). Author Pavelevich (GitHub `signerless`), about 3.1k stars, 230+ commits, actively released.

**Version and integrity.** npm `llm-checker@3.8.2` = git tag `v3.8.2` = commit `2aa176be96d7` (2026-10-13). I reused
the copy in `~/.local/share/llm-checker` after checking it:
- the npm sha512 matches the registry and the lockfile;
- the registry tarball is byte-identical to the installed files;
- `bin/`, `src/` and `analyzer/` are identical to the GitHub tag;
- the only install script is an `echo`, and every dependency comes from registry.npmjs.org.

**How it was run.**
- Analysis commands only: `hw-detect`, `recommend`, `check` and `registry-recommend`.
- Inside `unshare --user --map-current-user --net`, so it had no network at all. It could not reach
  127.0.0.1:8090/8091, Ollama, ollama.com or HF.
- With a private HOME, and logging stubs in place of the GPU and display probes.
- Not run: `sync`, `smart-recommend` (it syncs automatically), `ai-run`, `toolcheck` and any benchmark.

> **Lab caution:** default detection runs `nvidia-smi` and, through the `systeminformation` library, `clinfo --raw`.
> `clinfo` creates OpenCL contexts on the GTX 1050. Over this pass the stubs blocked 24 `nvidia-smi` and 14 `clinfo`
> calls. The GPU-mode results in sections 1–2 mean the first pass ran these probes. That is harmless once, but repeat
> it only in a sandbox like this one, or when the lab is idle.

**What it detected (GPU probes blocked).**
- CPU: i5-8300H, 4 cores / 8 threads, AVX2 (correct).
- RAM: 23.3 GB. Backend: CPU. Tier: MEDIUM-LOW.
- Budget: 70 % of RAM = 16 GB, so its "max model size" is 14 GB.
- The GTX 1050 was seen only through lspci, with VRAM misread as 0.25 GB (the PCI BAR size).

Describing the real card with its own flags (`--gpu "GTX 1050" --vram 2 --ram 24 --cpu "Intel Core i5-8300H"`) switches it
to a CUDA plan that must fit in 2 GB. It then picks Qwen2-0.5B Q8_0, Phi-4-mini TQ1_0 and Qwen3-4B UD-IQ1_S, and it also
misreads the CPU as 6 cores at 3.5 GHz.

**Its recommendations** (CPU backend, `--runtime llama.cpp`, 32k target context; sizes from the HF tree API):

| Command / category | Pick: HF repo / file | Size | Comment |
|---|---|---|---|
| `recommend` General; `registry-recommend --category general` #1 | `unsloth/Qwen3-1.7B-GGUF` / `Qwen3-1.7B-Q6_K.gguf` | 1.42 GB | The lab baseline (the lab uses Q5_K_M) |
| `recommend` Coding; registry coding #1 | `Qwen/Qwen2.5-Coder-14B-Instruct-GGUF` / `qwen2.5-coder-14b-instruct-q6_k.gguf` (registry: `…-q5_0.gguf`, 10.27 GB) | 12.12 GB | Dense 14B; its own estimate is 5.2 tok/s. Rejected in 3c |
| `recommend` Reasoning; registry reasoning #1 | `bartowski/DeepSeek-Coder-V2-Lite-Instruct-GGUF` / `…-Q5_K_S.gguf` (registry: `…-IQ4_XS.gguf`, 8.57 GB) | 11.14 GB | 2024 MoE. Rejected in 3c |
| `recommend` Reasoning (llama.cpp runtime) | `MrFuzzihead/Qwen3.8-35B-A3B-Distill-APEX-GGUF` / `…-I-Micro.gguf` | 10.90 GB | Community distill. Rejected (3e) |
| `recommend` Multimodal | `unsloth/Qwen3.6-35B-A3B-GGUF` / `Qwen3.6-35B-A3B-UD-IQ1_M.gguf` | 10.05 GB | The lab reserve at 1-bit; see 3d |
| `recommend` Best overall / Chat | `ollama pull qwen2.5:1.5b-instruct-q8_0` → `Qwen/Qwen2.5-1.5B-Instruct-GGUF` / `qwen2.5-1.5b-instruct-q8_0.gguf` | 1.89 GB | Outdated |
| registry coding #6 | `ai-sage/GigaChat3.1-10B-A1.8B-GGUF` / `GigaChat3.1-10B-A1.8B-q6_K.gguf` (q4_K_M 6.47 GB) | 8.78 GB | Rejected in 3c |
| registry coding #13 | `JetBrains/Mellum2-12B-A2.5B-Instruct-GGUF-Q4_K_M` / `Mellum2-12B-A2.5B-Instruct-Q4_K_M.gguf` | 8.07 GB | Its successor Mellum2.1-Instruct is picked (3a) |
| registry coding, other rows | Hermes-3-Llama-3.1-8B Q6_K (6.60 GB), Hermes-2-Pro-Mistral-7B, Qwen2.5-Coder-1.5B Q8_0, plus 0.5–1.5B community fine-tunes and 1-bit/ternary uploads | — | Noise (3c/3e) |
| `check --use-case coding` (old Ollama catalog) | `codeqwen`, `sqlcoder`, `wizardcoder` (~4.5 GB, "6 tok/s") | — | 2023–24 |

**How it scores the lab shortlist** (`registry-recommend "<name>" --category general --runtime llama.cpp`, 32k):

| Model | Score | Quant it picks / outcome |
|---|---|---|
| Qwen3-1.7B | 85.2 | Q6_K |
| Qwen3.5-4B | 76 | UD-IQ3_XXS |
| granite-4.2-3b | 75.2 | Q2_K |
| Qwen3-4B-Instruct-2507 | 73.7 | Q3_K_M |
| Gemma-4-E4B | 66.3 | IQ3_XXS (the QAT Q4_0 scores 65.9) |
| gpt-oss-20b | — | Dropped at 32k because it is sized as a dense 20.9B model (`isMoE=false`). At 8k it scores 62.7 (Q6_K, "3.5 tok/s"). It does flag Mellum2 and GigaChat as MoE, so the MoE mistake is model-specific. |
| Qwen3.6-35B-A3B | — | Appears only as the multimodal pick, at IQ1_M |
| Gemma-4-26B-A4B | — | Only a broken "projector" shard row |
| LFM2.5-8B-A1B | — | Only a community merge |
| LFM2.5-24B-A2B | — | Not in its registry at all |

**Verdict.** It adds nothing new for OpenCode.
- It has no tool-calling signal; its `toolcheck` needs Ollama and running models.
- It prefers extreme low-bit quants and community merges, and gets gpt-oss-20b's size wrong.
- Its snapshot predates LFM2.5-24B-A2B and Mellum2.1.
- `--category` doesn't filter `recommend`, and `check` falls back to a 2024-era catalog.

How it compares with the shortlist:
- *Agrees:* Qwen3-1.7B is its top general pick. Qwen3.5-4B, granite-4.2-3b and Qwen3-4B-2507 all score 74–85.
- *Disagrees:* it would lead with dense Qwen2.5-Coder-14B and DeepSeek-Coder-V2-Lite, both too slow or dated here.
  It underrates gpt-oss-20b and can't see LFM2.5-24B-A2B.
- *New candidates:* none beyond what is already in 3a/3c. Mellum2 leads to the picked Mellum2.1, and GigaChat3.1 is
  rejected for having no tool-use evidence.

## whatmodel (jakemanger/whatmodel)

*Sandboxed pass, 2026-12-06 23:30–23:45. This tool was not part of the first pass.*

**What it is.** The open leaderboard behind whatmodel.sh. A TypeScript ranking engine plus data (code MIT, data
CC BY-SA 4.0). It scores 910 models with a one-factor latent model fitted to 37,800 published benchmark results, filters
by memory, and prints a `llama-server -hf …` or `ollama run …` command per model. It has per-task boards, including
**agent tasks** (BFCL v3/v4, τ/τ²/τ³-bench, Terminal-Bench, SWE-bench, MCP-Atlas/MCPMark and others) and coding.
Single maintainer (Merlinsbeard Pty Ltd), 54 stars, created 2026-09, data refreshed 2026-11-14.

The repo also ships `bench.sh`/`bench.py`, a benchmark runner. It can install runtimes (it pipes the Ollama and llama.app
install scripts after a confirmation), download models and open result issues. **Not run.**

**Version used.** git `main` @ `177471dfed7b` (2026-11-16); its data says "Updated 2026-11-14 09:19 UTC".

**How it was run.**
- `node scripts/board.ts "<query>"`, the repo's documented offline equivalent of `curl whatmodel.sh/?…`. Node 26; no
  `npm install` needed.
- In the same no-network sandbox as llm-checker. I audited it first: `board.ts` and `lib/` import only local TS/JSON, with
  no `child_process`, fetch or file writes.
- Board mode doesn't detect hardware, so I gave it the specs. The README's one-liner would call `nvidia-smi`; I didn't use it.
- Views:
  - `ram=24&gpu=card&vram=2` (this box) and `ram=24&gpu=none`.
  - `ram=19&gpu=none`, which gives about 12.4 GB usable (the real headroom), because it reserves 8 GB of RAM for the OS.
  - Each with `max=0` (local models only), and with `task=agents` and `task=coding`.

**What it assumed.**
- "24GB RAM · 2GB graphics card → ~2GB fast": 1.65 GB fast plus 17.8 GB of spill into RAM, so every model is
  "local (slow)".
- Neither the GTX 1050 nor the i5-8300H is in its hardware table, so its speed column shows speeds measured on other
  machines. It means nothing here.
- It only models 4-bit-or-better variants.

**Its recommendations.**
- **Overall, 24 GB + 2 GB:** Qwen3.8 27B (71), Muse Glimmer 30B (68), Qwen3.6 27B (68) and Qwen3.5 27B (67). Each needs
  about 19 GB at 4-bit, which is over the budget. Next come Spark-X2.6 4B, Spark-X2.5 4B, MiMo-V2.6-Distill-Qwen-9B,
  Gemma 4 26B-A4B QAT, MiniCPM5 2B, Gemma 4 12B QAT and Qwen3.5 9B.
- **Agent tasks, ~12 GB usable**, in order, with the agent score:

  | # | Model | Score |
  |---|---|---|
  | 1 | Spark-X2.6 4B | 59.7 ± 2 |
  | 2 | SmolLM3 3B | 58.9 ± 10.8 (one result) |
  | 3 | MiMo-V2.6-Distill-Qwen-9B | 53.5 |
  | 4 | Spark-X2.5 4B | 53.5 |
  | 5 | MiniCPM5 2B | 52.9 |
  | 6 | Spark-X2.6 1.7B | 52.6 |
  | 7 | Qwen3.5 9B | 48.8 |
  | 8 | Mellum2.1 12B-A2.5B Thinking | 48.1 |
  | 9 | Gemma 4 12B QAT | 46.8 |
  | 10 | Granite 4.2 8B | 45.9 |
  | 11 | Qwen3.5 4B | 45.8 |

  Ranks 1–6 and Mellum2.x have only maker-reported results; whatmodel marks them "no independently run results".
- **Coding, ~12 GB:** Spark-X2.6 4B 63, MiMo-Distill 9B 60, Gemma 4 12B QAT 59, Spark-X2.5 4B 58, Phi-4-reasoning 14B 57,
  Ministral 3 8B Reasoning 57, MiniCPM5 2B 56, Mellum2.1 Thinking 55.

| whatmodel pick | Exact GGUF (repo / file, from its command + HF tree API) | Size | Verdict |
|---|---|---|---|
| Spark-X2.6 4B | `XHToken/Spark-X2.6-4B-GGUF` / `Spark-X2.6-4B-Q4_K_M.gguf` | 3.54 GB | **New, added** (below) |
| MiniCPM5 2B | `openbmb/MiniCPM5-2B-GGUF` / `MiniCPM5-2B-Q4_K_M.gguf` | 1.56 GB | Already picked (3a). whatmodel ranks it far higher than whichllm does. |
| Mellum2.1 12B-A2.5B Thinking | `JetBrains/Mellum2.1-12B-A2.5B-Thinking-GGUF` / `…-Q4_K_M.gguf` (MXFP4_MOE 7.03 GB) | 8.07 GB | Same model line as the picked Instruct (3a). The thinking variant costs tokens. |
| MiMo-V2.6-Distill-Qwen-9B (Xiaomi) | `bartowski/MiMo-V2.6-Distill-Qwen-9B-GGUF` / `…-Q4_K_M.gguf` | 5.84 GB | Reject: dense 9.4B, so as slow as Qwen3.5-9B (3c), and only maker-reported |
| Qwen3.5 9B | `lmstudio-community/Qwen3.5-9B-GGUF` / `Qwen3.5-9B-Q4_K_M.gguf` | 5.63 GB | Already in 3c (quality ceiling, too slow) |
| Granite 4.2 8B | `ibm-granite/granite-4.2-8b-GGUF` / `granite-4.2-8b-Q4_K_M.gguf` | 5.35 GB | Reject: dense 8.8B, only maker-reported; the granite-4.2-3b reserve covers the line |
| SmolLM3 3B | `ggml-org/SmolLM3-3B-GGUF` / `SmolLM3-Q4_K_M.gguf` | 1.92 GB | Reject: a single result (± 10.8), from 2025 |
| Spark-X2.5 4B / Spark-X2.6 1.7B | `XHToken/Spark-X2.5-4B-GGUF` / `Spark-X2.5-4B-Q4_K_M.gguf`; `XHToken/Spark-X2.6-1.7B-GGUF` / `Spark-X2.6-1.7B-Q4_K_M.gguf` | 2.60 / 1.77 GB | Older release, or the small sibling. Try the 1.7B only if the 4B passes but is too slow. |
| LFM2.5 2.6B | `LiquidAI/LFM2.5-2.6B-GGUF` / `LFM2.5-2.6B-Q4_K_M.gguf` | 1.67 GB | Already next in line (3b) |
| Gemma 4 12B QAT | `google/gemma-4-12B-it-qat-q4_0-gguf` / `gemma-4-12b-it-qat-q4_0.gguf` | 6.98 GB | Already in 3c |
| Qwen3.8 27B / Qwen3.6 27B / Muse Glimmer 30B (overall #1–3) | `unsloth/Qwen3.8-27B-GGUF` / `Qwen3.8-27B-UD-Q4_K_M.gguf`; `unsloth/Qwen3.6-27B-GGUF` / `Qwen3.6-27B-Q4_K_M.gguf`; `meta-models/Muse-Glimmer-30B-GGUF` / `Muse-Glimmer-30B-KQuant-17GB-Q4_K_M.gguf` | 16.56 / 16.82 / 16.76 GB | Too big. Dense 27–30B would run at ~1–2 tok/s even at IQ3 (10.9–12.0 GB). |
| Devstral Small 2 24B; GLM-4.7-Flash | `lmstudio-community/Devstral-Small-2-24B-Instruct-2512-GGUF` / `Devstral-Small-2-24B-Instruct-2512-Q4_K_M.gguf`; `lmstudio-community/GLM-4.7-Flash-GGUF` / `GLM-4.7-Flash-Q4_K_M.gguf` | 14.33 / 18.13 GB | Too big. GLM-4.7-Flash (30B-A3B) is in the same class as the Qwen3.6-35B-A3B reserve and would fit only at ~2-bit. |

**Where the lab shortlist lands** (agent score / overall score):

| Model | Agent | Overall | Note |
|---|---|---|---|
| Qwen3.6-35B-A3B | 59.5 | 66.4 | Excluded because it needs 22 GB at 4-bit. whatmodel can't model the 2–3-bit route in 3d. |
| Gemma 4 26B-A4B | 46.4 | 63.1 | 18 GB |
| Qwen3.5 4B | 45.8 | 59.7 | |
| Granite 4.2 3B | 43.5 | 56.8 | |
| gpt-oss-20b | 41.1 | 57.9 | 13 GB |
| LFM2.5 8B-A1B | 39.4 | 52.0 | |
| Qwen3 4B Instruct 2507 | 39.2 | 55.0 | |
| Qwen3 1.7B | 37.5 | 44.2 | |
| Gemma 4 E4B | 37.5 | 52.4 | |
| LFM2.5 24B-A2B | — | — | Listed but unscored (no results in its data) |

**Verdict.** More useful than the first-pass tools for this job. It has an agent-task ranking, data from November 2026,
and exact llama.cpp commands. But it ignores CPU and offload speed on this box and treats 4-bit as the floor. Its
best-fitting picks rest on maker-reported scores that look optimistic, so only the smoke test settles them.
- *Agrees with the lab:* Qwen3.5-4B is the best-ranked shortlist model that fits. MiniCPM5-2B and the Mellum2.x line,
  both already picked, rank high. Qwen3.6-35B-A3B and Gemma-4-26B-A4B are rated highly as reserves.
- *Disagrees:* it puts Gemma-4-E4B and Qwen3-1.7B near the bottom for agent work, and gpt-oss-20b mid-table. Its overall
  leaders are dense 27–30B models that don't fit.

### llm-checker vs whatmodel

- **Both** surface JetBrains **Mellum2 12B-A2.5B**: llm-checker the Mellum2 Instruct Q4_K_M, whatmodel the Mellum2.1
  Thinking and the Mellum2 Instruct. That is independent support for the 3a pick, Mellum2.1-Instruct (2026-11-18), which
  postdates both catalogs.
- **Both** rate Qwen3.5-4B and granite-4.2-3b well. Both underweight gpt-oss-20b: llm-checker through the dense-size
  mistake, whatmodel at 41 on agent tasks. Neither has data for LFM2.5-24B-A2B.
- **They disagree** on what to run:
  - llm-checker's top coding picks are dense or old (Qwen2.5-Coder-14B, DeepSeek-Coder-V2-Lite), with 1-bit quants of
    large models.
  - whatmodel's top picks are small agent-tuned models (Spark-X2.6 4B, MiniCPM5 2B) and dense 27B models that don't fit.
- **Only in llm-checker:** GigaChat3.1-10B-A1.8B (rejected in 3c). **Only in whatmodel:** Spark-X2.6 4B (added),
  MiMo-V2.6-Distill-Qwen-9B and Granite 4.2 8B (both rejected).

### New candidate from this pass: Spark-X2.6-4B (added to the list above and to sections 5–6)

| | Spark-X2.6-4B |
|---|---|
| Suggested by | whatmodel: #1 of the models that fit, on both the agent-task and coding boards |
| GGUF (repo@commit) | `XHToken/Spark-X2.6-4B-GGUF`@8e2c9cd · `Spark-X2.6-4B-Q4_K_M.gguf` · 3,543,441,312 B · sha256 `91cb2811…`. Publisher: HF org "SparkLLM" (unverified; whatmodel attributes it to iFLYTEK), GGUF released 2026-10-19, ~975k downloads in 30 days |
| Params | 4.4B dense (`spark2_5` architecture, 36 layers, 4 KV heads); 1M context |
| Tool-call format → llama.cpp | `<tool_call>name<arg_key>…</arg_key><arg_value>…</arg_value></tool_call>` (GLM style). There is no dedicated parser, so the template auto-parser handles it. `spark2_5` needs llama.cpp ≥ b10828 (lab: b13024). The vendor card reports working llama.cpp + Cline tool calls. |
| Tool-use evidence | Vendor only, from its benchmark chart: BFCL v4 71.8, τ²-bench 86.9, SWE-bench Verified 62.8, SWE-bench Pro 54.3. These are even less plausible at 4B than MiniCPM5-2B's numbers, so treat them as unverified. |
| Thinking | On by default. The vendor suggests turning it off (`enable_thinking:false`) or setting `reasoning_effort` to "low" for tool calls. |
| License | Apache-2.0 |
| Fit (16k, same gguf-parser method as section 3) | `-ngl 16` of 36: VRAM ≈1848 MiB, RAM ≈3.3 GiB. Or `-ngl 99` with FFN weights on the CPU: ≈1777 MiB, 2.7 GiB. At 8k: `-ngl 17`, ≈1780 MiB. Same speed class as Qwen3.5-4B. |
| Main risk | Self-reported scores; an unverified publisher org; a new architecture, with tool parsing that depends on the auto-parser |

## Engine flags to test (from REPO-EVALUATION.md, 2026-12-07)
- **`--moe-cache-mib N`** (llama.cpp b13024): VRAM cache for MoE experts kept in RAM — try it for gpt-oss-20b and other MoE picks with `--cpu-moe` on the 2 GB card (sweep N to what fits).
- **Prompt cache** is on by default in this build (8 GiB RAM cache, 32 checkpoints): keep it ON in the production config (saves ~23–50 s per OpenCode turn on 4B models, ~165 s on gpt-oss-20b), but use `cache_prompt: false` for timed benchmark runs.
- Three-way split GTX + iGPU + CPU: `--device Vulkan0,Vulkan1 --tensor-split …`.
