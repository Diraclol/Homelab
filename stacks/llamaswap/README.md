# llamaswap: three local LLM slots on 127.0.0.1:8090

llama-swap (`ghcr.io/mostlygeek/llama-swap:unified-cuda`, llama-swap v279 + its bundled llama-server) in front of
three llama-server configs. One model at a time on the GTX 1050 (2 GB); asking for another slot swaps.
Replaces `stacks/llamacpp` (single llama-server), which is kept unchanged for rollback.

| model id | model | placement | use | idle unload |
|---|---|---|---|---|
| `local` | Qwen3.5-4B Q4_K_M | `-ngl 15` (15/33 layers on GPU) | all-rounder, default, preloaded at start | never |
| `local-fast` | MiniCPM5-2B Q4_K_M | `-ngl 99` | quick read-only lookups, summaries | 5 min |
| `local-deep` | Qwen3.6-35B-A3B UD-IQ3_XXS | `-c 65536 -ngl 22 --cpu-moe` (64k context since 2026-12-08) | longer sessions, on demand | 10 min |

All: `-c 16384 -np 1 -fa on -ctk q8_0 -ctv q8_0 --jinja -t 4 --fit off --cache-ram 2048` (`local-deep`: `-c 65536`).
After `local-fast` / `local-deep` unload on their idle ttl, the `keeper` service loads `local` again (two empty
`/running` polls, 15 s apart, then `GET /upstream/local/health`).

Files: `compose.yaml`, `config.yaml` (models, ttl, preload), `keeper.sh`, `cutover.sh`, `rollback.sh`.
Measurements and the verification of llama-swap behaviour: `~/homelab/docs/MODEL-LAB.md` (section "Three slots:
llama-swap on 8090"), raw data in `stacks/llamacpp/lab/stage2-swap/`; web-orch questions V1-V6 in
`~/homelab/docs/archive/LLAMA-SWAP-WEB-ORCH.md` (web-orch retired 2026-12-16).

## Clients
- OpenAI-compatible: `http://127.0.0.1:8090/v1`, model `local` (unchanged for OpenCode `local/local`, web-orch,
  anything else). `local-fast` and `local-deep` work the same way when named explicitly.
- `/v1/models` lists only `local`. The other two are `unlisted: true` on purpose: web-orch's current llama.cpp
  adapter reads `/props?model=<id>` for every listed model, and llama-swap LOADS a model to answer that, so listing
  them would make every web-orch discovery cycle swap models. Set `unlisted: false` once web-orch's dispatcher
  (Web repo `docs/DISPATCHER.md`) is in place, or if a client needs to discover them.
- Root endpoints that never load or keep a model awake: `/health` (always `OK` from llama-swap), `/running`,
  `/v1/models`, `/metrics` (llama-swap's own), `/api/events` (SSE with model state changes).
  `/props` without `?model=` returns 404; `/slots` and `/models/sse` return 404.
- Swapping waits for in-flight requests on the old model to finish; requests for the new model queue during the
  load (no 503).
- A request for `local` while `local-deep` is loaded swaps the deep model out (4 s to load it again warm, 28 s cold).
- Wired in 2026-12-08: OpenCode provider `local` lists `local/local`, `local/local-fast`, `local/local-deep`
  (default model stays on the cloud: only `local-deep` passed the OpenCode probation). web-orch reaches `local`
  through its `llamacpp` provider and the other two through a provider `swap` (kind `openai`, hidden models, used
  only when a request names `swap/local-fast` or `swap/local-deep`).
- `opencode run -m local/local` without `--title`: OpenCode's title request runs first on the same single slot, and
  Qwen3.5-4B can think on it for minutes. Pass `--title`.

## Operate
```bash
cd /var/mnt/storage/docker/stacks/llamaswap
curl -s 127.0.0.1:8090/running                      # which model is loaded, state
curl -s -X POST 127.0.0.1:8090/api/models/unload/local-deep   # unload now (keeper reloads local ~30 s later)
curl -s -X POST 127.0.0.1:8090/api/models/pause     # free the GPU and refuse requests (games, lab runs)
curl -s -X POST 127.0.0.1:8090/api/models/resume    # then a request or the keeper loads local again
docker logs -f llamaswap                            # proxy + llama-server logs
docker logs llamaswap-keeper
```
`config.yaml` is watched: edits apply without a restart (a changed model is restarted on its next use).
Check first: `docker run --rm -v $PWD:/config:ro ghcr.io/mostlygeek/llama-swap:unified-cuda -config /config/config.yaml -validate`.
Web UI (models, logs, activity): http://127.0.0.1:8090/ui/ (localhost only).

Test instance on a spare port (needs the GTX free, e.g. production paused):
`LLAMASWAP_PORT=8092 LLAMASWAP_NAME=llamaswap-test docker compose -p llamaswap-test up -d`
(`LLAMASWAP_CONFIG=<file in this dir>` picks another config).

## Cut over / roll back
- `./cutover.sh`: validate config, `docker compose down` the old `llamacpp` stack, start this one, wait for
  `local` ready.
- `./rollback.sh`: `docker compose down` this stack, `docker compose up -d` the old `stacks/llamacpp` (its
  compose.yaml and `.env` are untouched; it warns if `.env` is still in lab/CPU mode). Tested 2026-12-08 04:31:
  17 s in all (stopping llama-swap takes most of it; the old server is healthy ~4 s after its start), then a chat
  with model `local` answered. `./cutover.sh` back took 5.8 s (`local` ready ~3 s after llama-swap started).

## Notes
- GPU: runtime `nvidia` with `compute,utility`. The NVIDIA toolkit puts the NVIDIA GPU's own DRM nodes
  (`/dev/dri/card0`, `renderD129`, PCI 01:00.0) into the container, exactly as it did for the old llamacpp
  container. The Intel iGPU (`card1`, `renderD128`, PCI 00:02.0) is NOT in the container, and nothing here uses
  Vulkan. The iGPU stays reserved for Sunshine/KRdp.
- The bundled llama-server is CUDA 12.9 with native sm_61 kernels, so there is no PTX JIT on start and no
  cuda-cache volume (the old image needed ~90 s of JIT on its first start).
- Runs as uid 1000, all capabilities dropped, models mounted read-only, `/tmp` a 64 MB tmpfs.
- RAM: `local` ~2.3 GB, `local-fast` ~0.6 GB, `local-deep` ~13 GiB at 64k (+ up to 2 GB prompt cache each). Only one
  is loaded at a time. Since 2026-12-09 the llamaswap container has `mem_limit: 15g` / `memswap_limit: 15g` (the user's
  rule: 8 GB always free for the desktop). `local-deep` reaches the cap with its page cache and prompt cache; the
  kernel then reclaims page cache inside the cap, with no measurable slowdown (tuning lab, `~/homelab/docs/MODEL-LAB.md`).
- Image: `unified-cuda` is still the 2026-12-06 build (`sha256:96a6207a`). The newer v280 build (`unified-cuda-2026-12-08`)
  measured ~3 % slower for `local-deep`: don't `docker compose pull` without re-measuring.
