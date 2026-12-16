# Model lab 2: hard digital-design tasks (2026-12-11)

Why: the CEG 3155 lab test (2026-12-09/10) failed labs 1-4 with MAIN on Nemotron 3 Ultra. The earlier ranking
([FREELLMAPI-RANKING.md](archive/FREELLMAPI-RANKING.md)) scored the top seven models all 9/9, so it could not tell them apart.
This lab uses harder tasks taken from what the lab test actually got wrong, graded by simulation.

## Method

- Five tasks, each in a fresh conversation with the same prompt, temperature 0:
  - H1: sequential signed 4x4 multiplier (Booth or shift-add, no `*` operator). Grader: all 256 input pairs.
  - H2: sequential signed 4/4 divider (truncating; no `/`, `rem` or `mod`). Grader: 239 pairs plus 16 divide-by-zero.
  - H3: PS/2 receiver (LSB-first frame, odd parity, synchronised inputs). Grader: 15 frames, 3 with bad parity.
  - H4: traffic light controller (min-green, car sensor, fixed yellows). Grader: 5 exact timing scenarios plus
    a hang check.
  - H5: checker judgement. Six GHDL logs with an agent's claim: assertion error followed by "passed", a delta-cycle
    hang at 0 ms, checks that never ran, a bit-reversed PS/2 byte, and two genuine passes (one with a harmless
    metavalue warning). The answer must be PASS or FAIL.
- Design tasks allow up to two repair rounds. The model sees only GHDL analysis/elaboration errors, never the
  hidden grader. A rule break (`*` in H1, `/`/`rem`/`mod` in H2) scores 0.
- Every grader was checked first. A reference design scores full marks, and deliberately broken copies (unsigned
  multiply, floor-division remainder, MSB-first PS/2, no parity check, 3-tick yellow, no car wait) lose marks.
- FreeLLMAPI models were called directly (`127.0.0.1:8082`, streaming). local-deep was called through llama-swap
  (production flags, thinking off as the CHECKER runs it). Files are in
  `/var/mnt/storage/tmp-lab/model-lab-2026-12-11/` (`lab.py`, `tasks/`, `grader/`, `runs/`).

## Results (score per task; total = sum of fractions, max 5)

| Total | Model | H1 /256 | H2 /255 | H3 /15 | H4 /5 | H5 /6 | Time |
|---:|---|---:|---:|---:|---:|---:|---:|
| **4.83** | **gemini-3.6-flash** | **256** | **255** | **15** | **5** | 5 (1 call failed on quota) | 6 min |
| 3.40 | nemotron-3-ultra-550b (current MAIN) | 22 | 80 | 15 | 5 | 6 | 16 min |
| 3.12 | gpt-oss-120b | 31 | 255 | 0 | 5 | 6 | 4 min |
| 3.0 | glm-5.3-flash | 256 | cut off | cut off | 5 | 6 | |
| 3.0 | minimax-m3.1-flash (no tool calls) | 256 | timeout | timeout | timeout | 6 | |
| 2.06 | qwen3.8-27b (Groq) | 0 | 16 | 0 | 5 | 6 | 1 min |
| 2.00 | gemini-3-flash-preview (old MAIN #1) | 0 | 0 | 0 | 5 | 6 | 8 min |
| 1.52 | local-deep (current CHECKER) | 31 | 0 | 0 | 2 | **6** | 72 min |
| 1.12 | glm-4.7-flash | 31 | n/a | 0 | 0 | 6 | 7 min |
| 1.00 | nemotron-3.5-lightning-30b-a3b | 0 | 0 (uses `/`) | 0 | 0 | 6 | 17 min |

Not measured (free-tier keys paused for hours during the run): gemini-3.5/3.7/3.8-flash, mistral-large-4,
mistral-code, codestral-2508, gemma-4-31b, mistralai large 1T, nemotron-3-super-120b, qwen-3.8-27b (Cloudflare),
step-5-preview. All OpenCode Zen free models were also blocked: "Free usage limit reached", both directly and
through OpenCode. The ADVISOR (`tier:zen`) has therefore been running on its `gpt-oss-120b` fallback.

## Findings

1. **Gemini 3.6 Flash is the only model that solved every design task**: all 256 products, all 255 divisions,
   15/15 PS/2 frames, 5/5 traffic scenarios. It needed one round each and took 6 minutes in total. Every other model
   failed at least two of the four designs.
2. The current MAIN (Nemotron 3 Ultra) is second (3.40). Its multiplier and divider are wrong (22/256, 80/255),
   the same weakness the lab test showed.
3. Most models judge well (H5 6/6), so false passes in the lab test came from the agent loop, not from bad
   judgement. The CHECKER needs to see tool results (simulation logs) to catch them.
4. local-deep is a good CHECKER (6/6, about 10 s per judgement, no false FAIL on the benign warning) and a weak
   designer. Keep it as CHECKER.
5. NVIDIA-hosted GLM 5.3 Flash cut long streamed answers off after 3-5 minutes ("stream interrupted"), so it is
   unreliable for long design answers even though its finished answers were good (H1 256/256, H4 5/5).
6. The free tiers ran dry again within hours (Google and Mistral keys paused for about 10 hours). A MAIN chain must
   fall back across providers.

## Recommendation (not applied yet)

| Role | assign | fallback |
|---|---|---|
| MAIN | `freellmapi/gemini-3.6-flash` | `nemotron-3-ultra-550b` → `gpt-oss-120b` → `glm-5.3-flash` → `freellmapi/auto` |
| ADVISOR | `freellmapi/gpt-oss-120b` (Zen free tier unavailable) | `nemotron-3-ultra-550b` |
| CHECKER | `local/local-deep` (unchanged) | none |

## Magnitude (github.com/magnitudedev/magnitude): tried, does not help here

- CUDA needs Ampere (RTX 30) or newer. The GTX 1050 (Pascal) runs on its Vulkan backend, and the iGPU was left unused.
- It finds the existing GGUFs in `/var/mnt/storage/models` in place and supports local-deep's architecture
  (`qwen35moe`) and IQ3_XXS.
- With the GPU (2 GB) under the 15 GiB LLM cap (8 GB reserve), it refused local-deep at every context
  ("needs ~0.7 GB more") and even Qwen3.5-4B ("needs 1.7 GB more").
- CPU-only (Vulkan hidden), it wants local-deep fully in RAM: 14.6 GB even at 16K context, so it could not load
  beside the reserve. Its own speed estimate was about 3 tok/s, versus llama.cpp's measured 7.5 tok/s for the
  same file at 64K context.
- Its advantages (per-chip kernels, expert streaming, DFlash drafters) target Ampere+ GPUs and Apple unified memory.
  On fx504 llama.cpp stays. The CLI is left installed but stopped in `~/.magnitude`; llama-swap was restored.
