# Performance notes (fx504, local LLMs)

What limits local LLM speed on this laptop, what's already tuned, and what's left to try. Measurements and lab
results live in [MODEL-LAB.md](MODEL-LAB.md); fixed hardware facts are in its "Hardware limits" section.

## Where the time goes (2026-12-08/09)
- `local-deep` (Qwen3.6-35B-A3B, experts on the CPU) generates at ~6.5-7.5 tok/s with 4 threads at ~400 % CPU; the
  GPU (2 GB, full) idles at 15-30 % during generation. Generation is bound by CPU cores, RAM bandwidth and heat.
- Prompt caching works: each agent turn only processes the new 80-900 tokens (llama-server "LCP similarity" reuse).
  With two conversations taking turns on one slot (planner + doer), each turn throws the other's cache away.
- CPU heat: ~88 °C under load, >1.4 M thermal-throttle events, clocks 2.1-3.2 GHz instead of up to 4.0.
  `fan_boost_mode=1` made no measurable difference (6.40-6.65 -> 6.29-6.62 tok/s).

## Already in place
- tuned profile `throughput-performance-bazzite`, EPP `performance`, AC power, battery limit 80 % (`asusctl battery
  limit 80`), zram swap (zstd), swappiness 10, THP `madvise`.
- llama-server: flash attention, q8_0 KV cache, `--cache-ram 2048`, 4 threads (= physical cores), MoE experts on CPU.
- RAM rule: 8 GB always free for the desktop; LLMs get the rest (~15 GB).

## Worth trying (in the 2026-12-09 tuning lab unless noted)
- `-ngl 99 --n-cpu-moe N` sweep and `--fit on` instead of a fixed `-ngl 22 --cpu-moe`; speed is not monotonic in N.
  [HF guide](https://huggingface.co/blog/Doctor-Shotgun/llamacpp-moe-offload-guide),
  [Qwen3.6-35B on a 3060](https://jeanfbrito.github.io/posts/running-qwen3.6-35b-moe-rtx3060-ncmoe/)
- Prompt batch size `-ub 512/1024/2048`: CPU+GPU MoE setups are very sensitive to it (gpt-oss-120b lab: big gain at 2048).
- A K-quant instead of IQ3_XXS (IQ formats dequantize slowly on CPU), `--mlock`, `-np 2` for planner+doer.
- Newer llama.cpp builds (MoE kernels keep improving).
- **thermald test (needs sudo, morning):** `sudo systemctl stop thermald`, run a 10-minute generation, compare clocks,
  temperature and tok/s, then `sudo systemctl start thermald`. On some 8th-gen laptops thermald throttles before the
  hardware limit; others need it. Keep whichever is faster and stays under ~95 °C.
  [throttled](https://github.com/erpalma/throttled) notes thermald can conflict with throttle fixes.

## Not worth it (researched)
- Speculative decoding with a draft model: for MoE targets it's usually slower (Qwen3-30B-A3B + 0.6B draft: plain
  decoding fastest on 33 of 37 prompts; a laptop RTX 4060 test was slower in every config).
  [MoE speculative paper](https://arxiv.org/pdf/2610.34440),
  [4060 test](https://dev.to/plasmon_imp/i-tried-speculative-decoding-on-rtx-4060-8gb-every-config-was-slower-than-baseline-1133)
- Transparent huge pages `always`: no measured gain for mainline llama.cpp (only the ik_llama.cpp fork has `-thp`).
- BD PROCHOT scripts: for CPUs stuck near 800 MHz; ours runs 2.1-3.2 GHz.
- Undervolting: BIOS-locked; staged as backlog B3 ([BACKLOG.md](BACKLOG.md)).
- New hardware (2x16 GB RAM, eGPU): the user isn't buying any.
