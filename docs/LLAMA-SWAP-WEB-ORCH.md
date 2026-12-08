# llama-swap on 8090: what web-orch needs (2026-12-07)

Short requirements note for whoever sets up the three-alias llama-swap stack (`local`, `local-fast`, `local-deep`)
on 127.0.0.1:8090. The full design of the web-orch side is in the Web repo, `docs/DISPATCHER.md`
(branch `feature/local-dispatcher`, design only, nothing built yet).

## Stack config (the lab writes the real file)
- One exclusive swap group with all three aliases: the 2 GB GTX 1050 holds one model at a time.
- Preload `local` (the all-rounder) at start; it is "home". Either no `ttl` on `local`, or accept that an idle
  llama-swap ends up with nothing loaded (web-orch then re-warms `local` when idle).
- `healthCheckTimeout` above the cold load time of `local-deep` (MoE from the SATA SSD; gpt-oss-20b took ~25 s warm).
- Keep `-t 4`, CUDA image, kernel cache bind, and the VRAM headroom notes from MODEL-LAB.md.

## Measure and record in MODEL-LAB.md
- Load time per alias, cold (page cache dropped) and warm, 3 runs each, under the TOOLCALL-TEST isolation rules.
- RAM footprint of `local-deep` while resident, and zram use with the other services running.

## Verify on the installed llama-swap version (web-orch depends on the answers)
1. `/running` lists the loaded alias without side effects.
2. `/upstream/<alias>/...` loads a non-resident alias (web-orch must never probe through it for one), and
   `/upstream/<alias>/health|props|metrics` on the resident alias does not reset its idle timer.
3. Whether there is an event stream or progress report for loads.
4. Whether there is a runtime load / unload endpoint.
5. What happens to in-flight requests on the old model when a swap is requested, and whether requests for the new
   alias queue during the load or get a 503.
6. Whether llama.cpp returns `logprobs` for a grammar-constrained (json_schema) enum token.

## Risk: direct OpenCode traffic causes swaps
OpenCode's `providers.local` points at 8090 with model id `local`. Behind llama-swap, every such call pulls the
all-rounder back in, even in the middle of a `local-deep` session. Options: route OpenCode's local use through
web-orch (`web/local`, once the dispatcher exists), or list the three aliases explicitly in `opencode.jsonc` so each
session picks one on purpose. Timed lab runs still need the GPU to themselves.
