# gpt-oss-120b streamed from the SATA SSD (2026-12-08)

Question: with 780 GB free on the SATA SSD, can a model much larger than RAM run by paging its MoE experts from the SSD
(llama.cpp mmap, no `--mlock`)? Test model: `ggml-org/gpt-oss-120b-GGUF`, `gpt-oss-120b-MXFP4.gguf`, 63,387,346,208
bytes (117B total / 5.1B active parameters, 36 layers, 128 experts with 4 used per token), in
`/var/mnt/storage/models/gpt-oss-120b/` (SATA SSD `sda`, ~550 MB/s; not copied to the NVMe OS drive).

**Verdict: not usable.** Generation runs at **0.12 tok/s** (one token every ~8.5 s; a 300-word answer with gpt-oss's
reasoning takes 40-60 min) and prompt processing at **5-6 tok/s** at best (a 10k-token prompt: 33 min), because every token reads ~2-4 GB of
experts from the SSD and a 15 GB page-cache budget holds less than a quarter of the 61 GB of experts, so a "warm"
cache does not help (warm = cold). The box stayed responsive throughout. Do not add it as a llama-swap alias; delete
the file unless RAM grows (see the end).

Raw data: `/var/mnt/storage/docker/stacks/llamacpp/lab/huge120b/` (`huge.py`, `results.jsonl`, `q*.log`,
`start*.log`).

## Setup
- Container `llamalab` on 127.0.0.1:8091, the same llama-server build as production (`llama-swap:unified-cuda` image,
  entrypoint `llama-server`), nvidia runtime with `compute,utility`, no `/dev/dri`, uid 1000, caps dropped, model
  mounted read-only. Production 8090 paused meanwhile (one model on the GTX).
- `--memory 15g --memory-swap 15g` on the container: the page cache of the mapped model is charged to the container's
  cgroup, so the model can take at most 15 GiB of RAM (anon + file cache) and cannot push Immich and the other
  services out. The cgroup sat at 15.0 GiB (14.3-14.5 GiB file cache, 0.3-0.45 GiB anon) the whole time; host
  `MemAvailable` never fell below 17.7 GiB.
- Flags: `-c 8192 -np 1 -fa on -ctk q8_0 -ctv q8_0 --jinja -t 4 --fit off --cache-ram 0 --no-cache-prompt --cpu-moe`.
- Header check: GGUF v3, 687 tensors, 36 blocks, 128 experts / 4 used, 131072 trained context; the model loads.

## Fitting the GTX 1050
| flags | result |
|---|---|
| `-ngl 99 -ub 512` | OOM: with op offload on, llama.cpp copies a whole layer's CPU experts to the GPU for prompt batches (614 MiB compute buffer) |
| `-ngl 36 -ub 512` (output layer on CPU) | same OOM (611 MiB) |
| `-ngl 99 -ub 512 --no-op-offload` | loads: dense weights 1608 MiB + KV 167 MiB + compute 78 MiB = **1918 MiB** (1930 peak) |
| `-ngl 36 -ub 2048 --no-op-offload` | OOM (341 MiB compute buffer) |
| `-ngl 28 -ub 2048 --no-op-offload` | loads at 1970 MiB, then CUDA OOM on the first 2k prompt |
| `-ngl 22 -ub 2048 --no-op-offload`, `-c 12288` | works, 1754 MiB |

`--no-op-offload` is required: without it the prompt path tries to stream expert tensors to the 2 GB card.

## Load
**130-177 s** from a cold page cache. Even with mmap the loader reads the whole 63.4 GB once (~470 MB/s, 61.9 GB read
during the first start), which only evicts itself again under the 15 GiB cap.

## Speed (single runs; isolation: quiet gate, foreign CPU 0.36-0.58 cores, 1.44 during the 2k prompt)
| test | config | prompt | generation | wall | read from SSD |
|---|---|---|---|---|---|
| short question, cold (file evicted, ~5 GB still mapped) | `-ngl 99 -ub 512` | 114 tok @ 0.40 tok/s | 128 tok @ **0.118 tok/s** | 22.6 min | 552 GB (427 MB/s avg) |
| same, warm (right after) | `-ngl 99 -ub 512` | 114 tok @ 0.41 tok/s | 64 tok @ **0.120 tok/s** | 13.4 min | 326 GB (428 MB/s) |
| 2k-token prompt | `-ngl 22 -ub 2048` | 2000 tok @ **5.86 tok/s** (5.7 min) | 16 tok @ 0.104 tok/s | 8.1 min | 130 GB (288 MB/s) |
| 10k-token prompt | `-ngl 22 -ub 2048` | 10000 tok @ **5.04 tok/s** (33 min) | 16 tok @ 0.156 tok/s | 34.7 min | 335 GB (176 MB/s) |

- Generation is bound by the SSD: the disk ran at 427 MB/s (max 490) and the CPU mostly waited (llama-server in `D`
  state). That is ~3.5-4 GB read per generated token, about twice the ~1.9 GB of experts a token needs (4 experts x
  36 layers x ~13 MB): mmap readahead pulls in neighbouring expert data that is evicted before it is used.
- Warm vs cold makes no difference: 15 GiB of cache against 61 GB of experts with near-random expert choice.
- Prompt processing is a full sweep over the experts per micro-batch (every expert is used by some token of a batch),
  so a bigger `-ub` is the only lever (2048 instead of 512 = 4x fewer sweeps); it costs GPU layers.
- RSS of llama-server 5.6-6.3 GiB (5.1-5.9 GiB file-mapped, 0.3-0.45 GiB anon). zram swap use went from 2.8 to
  4.3 GiB during the first full-file load and settled at 3.4-4.1 GiB.

## Rest of the box
Probed every 15 s during each test (`huge.py` sampler): web-orch `/health` 1 ms median / 4 ms max (idle baseline 1 ms),
llama-swap 8090 `/health` 1-2 ms, `docker ps` 85-146 ms median / 495 ms max (baseline 63 ms median, 94 ms max).
Immich server and ML, web-orch and Homarr stayed `healthy`. The SSD is shared with the Immich library and Docker
data, so a long generation keeps it ~80 % busy: Immich thumbnails and uploads would be slower during a run.

## Quality check
Skipped: the brief asked for it only at >= 1 tok/s. The one full answer (cold run, 128 tokens: 60 tokens of
reasoning plus the start of the answer) was coherent.

## Recommendation
- **No `local-huge` alias.** At 0.1 tok/s even a "think hard" question costs about an hour, it blocks the GTX (one
  model at a time) and keeps the shared SSD busy for that hour. The cloud tiers (OpenCode Zen, FreeLLMAPI) answer the
  same questions in seconds; `local-deep` (Qwen3.6-35B at 64k) covers local long sessions.
- What would change the answer: RAM. With 64 GB+ the experts would stay in the page cache and gpt-oss-120b would run
  around 5-8 tok/s (the experts are MXFP4, active parameters similar to gpt-oss-20b's). An NVMe at ~3 GB/s would give
  maybe 0.5-0.8 tok/s, still too slow. Root-only tweaks (lower readahead on `sda`) might halve the bytes per token
  but not change the verdict.
- The 63.4 GB file can be deleted (`/var/mnt/storage/models/gpt-oss-120b/`) unless the user wants to keep it for a
  future RAM upgrade; the lab left it in place.
