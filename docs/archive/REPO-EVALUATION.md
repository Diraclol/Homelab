# Evaluated repos (2026-12-06) — what helps fx504 (GTX 1050 2 GB Pascal + UHD 630 + i5-8300H + 24 GB)

Full per-repo write-ups were scratch notes and are not kept.

## Verdicts
| Repo | Runs here? | Verdict |
|---|---|---|
| llama.cpp | Yes — in use | Keep. Has everything needed: Vulkan on Pascal + iGPU, MoE/SSD offload, prompt caching |
| Ollama | Yes | No gain on fx504 (llama.cpp underneath, less control). Fine as an easy provider on the Windows ThinkPad |
| vLLM, SGLang, TensorRT-LLM, MLX, Triton | No | Need compute capability ≥7.5/8.0, Apple silicon or AMX Xeons |
| FlashAttention (Dao-AILab) | No | Ampere+. Production's `-fa on` is llama.cpp's own kernel, which works on Pascal |
| DeepSpeed, Megatron-LM, NVIDIA Dynamo | No / useless | Training or datacenter serving |
| Unsloth | Training no | Its GGUF dynamic quants are used indirectly (Qwen3.5-4B, Qwen3.6 IQ3) |
| bitsandbytes, LMCache | No | PyTorch / vLLM-only — but LMCache's idea (reuse the KV cache of repeated prompts) is already built into llama.cpp, see below |
| **airllm** | Not usefully | **Skip.** 70B: out of memory on the 2 GB GPU; on CPU ~4–6 min per token. llama.cpp mmap + expert offload covers the useful part |
| **awesome-local-ai** | — | **Skip** (last updated 2024-11, many dead links; every runnable entry wraps an older llama.cpp). One pick: **Jan** as a GUI local provider on the Windows ThinkPad (`http://127.0.0.1:1337/v1`) |
| **caveman** (JuliusBrussee) | Prompt text, yes | **Adapt the idea, skip the upstream install** (it rewrites global OpenCode config, adds a plugin, sends telemetry by default, and its rules made reasoning models think much longer — one produced no answer 3/3). A 67-word "terse" block cut answer tokens ~74% (total output ~66%) on gpt-oss-120b with small quality loss. Use per role: web-orch Checker/Advisor terse, Main normal; optional OpenCode "terse" agent for tool loops. Name it something else (trademark) |
| llm-checker, whatmodel | Being run | Results go into `MODEL-RECOMMENDERS.md` |

## Prompt-cache reuse (the LMCache/SGLang idea) — already on
The llama.cpp build in production (b13024) enables prompt caching by default, with an 8 GiB RAM prompt cache and 32 context checkpoints.
For OpenCode turns 2..n only the new tokens are processed instead of the ~4.8k-token system prompt + history: about **23–50 s saved per
turn** on 1.7B–4B models and **~165 s** on gpt-oss-20b with `--cpu-moe`. Extra flags (`--cache-reuse`, checkpoints) add guardrails, not speed.
Benchmarks must still use `cache_prompt: false` for timed runs (see TOOLCALL-TEST.md isolation rules).

## New llama.cpp flags worth testing on this box
- `--moe-cache-mib N` — VRAM cache for MoE experts that live in RAM (cache misses run on the CPU). Promising for gpt-oss-20b / LFM2.5
  with `--cpu-moe` on a 2 GB card.
- `--n-cpu-ffn`, `--lazy-mode`, `--load-mode dio` — finer offload / loading control.
- Three-way split stays a Vulkan job: `--device Vulkan0,Vulkan1 --tensor-split …` (GTX + iGPU), CPU for the rest.
