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

## Answers (measured 2026-12-08 on llama-swap v279, image `llama-swap:unified-cuda`, llama.cpp fb03848)
Installed: `stacks/llamaswap` on 127.0.0.1:8090 since 2026-12-08 ~02:20 (README there; numbers in MODEL-LAB.md,
"Three slots: llama-swap on 8090"). Tests ran on a second instance on 127.0.0.1:8092 before the cutover.

- **Stack:** one swap group (llama-swap's default: one model at a time), `local` preloaded (`hooks.on_startup.preload`)
  with `ttl: 0`; `local-fast` ttl 300 s, `local-deep` ttl 600 s; `healthCheckTimeout: 300`. A `keeper` sidecar
  reloads `local` when `/running` has been empty for two polls (15 s apart), so an idle llama-swap goes back to
  `local` without web-orch's help. No cuda-cache bind: this image has native sm_61 kernels (no JIT).
- **`local-fast` and `local-deep` are `unlisted: true`** for now: the current adapter's discovery calls
  `/props?model=<id>` for every listed id, and that call LOADS the model (verified: `/props?model=local-fast` swapped
  `local` out in 4.5 s). Flip to `unlisted: false` when the dispatcher ships. `/v1/models` meta has `n_ctx` (16384).
- **Current adapter against llama-swap:** `/health` 200 `OK` (text, always, even while nothing is loaded), plain
  `/props` 404 (no model id), `/slots` 404, `/models/sse` 404, `/metrics` 200 (llama-swap's own Prometheus text, no
  `llamacpp:*` series), `/v1/models` 200 with `local` only. Probe state stays `ok`; label/tools/ctx come from a
  `[[providers.models]] id = "local"` override added to web-orch's config.toml (hot-reloaded). Lost until the
  dispatcher: `/props` details (build, model_path) and the thinking toggle (`reasoning` now shows false; the model
  still thinks by default). Visible effect (2026-12-08): the web-orch smoke check `mcp-ask-local` (MCP `ask`,
  `local/local`, `max_tokens 8`, `think off`) now FAILS with `text_len=0`, because the 8 tokens all go to
  "Thinking Process:" (`reasoning_summary`); with `max_tokens 200` the answer arrives after ~134 tokens / 13.5 s. Every
  other smoke check passes. The fingerprint changed (`sha256:ee0b0d75…` -> `sha256:aff0b36d…`), so Q for `local`
  starts again from the prior.
- **Interim registration of the other slots (2026-12-08, config only):** the stale `lab` :8091 provider was removed.
  `local-fast` and `local-deep` are a second provider `swap`: kind `openai`, `base_url` `http://127.0.0.1:8090/v1`,
  tier `local` (usage "Unlimited"), `data_policy = "local"`, device `nvidia0` (same GTX queue as `local`),
  `first_token_ms = 180000` (cold swap to `local-deep` + prompt), static `[[providers.models]]` with `hidden = true`.
  Static models mean no `/props` call (nothing gets loaded by discovery; the probe is `GET /v1/models`); hidden
  means auto routing never picks them and only a request naming `swap/local-fast` / `swap/local-deep` reaches them.
  `web-orch config-check` lists the provider. Slot choice, swap cost and returning to `local` stay with the
  dispatcher (R35).
- **V1** `/running` exists: `{"running":[{"model","state","ttl",…}]}`, states `starting|ready|stopping`, empty
  list when nothing is loaded. No side effects, does not touch any idle timer.
- **V2** `/upstream/<alias>/…` exists and loads a non-resident alias. Through it, `/health`, `/props`, `/metrics` on
  the resident alias DO reset its idle timer: `local-fast` (test ttl 60 s) stayed loaded for 150 s while those three
  were called every 5 s, and unloaded 60 s after they stopped. Root `/health`, `/props`, `/v1/models`, `/metrics`,
  `/slots`, `/models/sse`, `/running` every 3 s did NOT keep it loaded (unloaded at 61 s). So: never probe through
  `/upstream/` for a TTL'd alias; use `/running` and `/api/events`. `/props?model=<id>&autoload=false` returns 409
  instead of loading when `<id>` is not loaded, and answers normally when it is (safe per-alias props read).
- **V3** `GET /api/events` is an SSE stream; `modelStatus` events carry every model's state
  (`ready` -> `stopping` -> `stopped`, `starting` -> `ready`, with `readySince`), plus `inflight` and `activity`.
- **V4** Unload: `POST /api/models/unload/<id>`, `POST /api/models/unload` (all), `GET /unload`. Pause/resume:
  `POST /api/models/pause|resume` (unloads all and answers 503 until resumed). No explicit load endpoint:
  `GET /upstream/<id>/health` (what the keeper uses) or any request naming the model loads it.
- **V5** A swap waits for in-flight requests on the old model: a 600-token generation on `local-fast` finished
  in full (`finish_reason: length`), then `local` started; the `local` request queued meanwhile (no 503) and
  returned ~3 s after the swap began.
- **V6** `logprobs` + `top_logprobs` work with `response_format: json_schema` (enum), but the values are the
  model's raw distribution, not the grammar-constrained one: for an enum `["chat","code","math"]` the chosen
  token `code` had logprob -0.78 with `coding` (-1.59) and `Code` (-2.46) as alternatives, which the grammar
  forbids. Renormalise over the enum values' first tokens before using it as a confidence.

## Fixed 2026-12-08: think-off behind llama-swap
`mcp-ask-local` failed because plain `/props` is 404 on llama-swap, so web-orch never saw the
`enable_thinking` toggle. Fix: web-orch PR #3 honours `reasoning = "toggle"` on a model override, and the
deployed config sets it on the `local` model. Smoke test all PASS. Rollback tag: `web-orch:pre-think-fix`.

## Local dispatcher deployed (2026-12-08, web-orch R35 phases 1-2, `mode = "suggest"`)
Branch `feature/local-dispatcher` of the Web repo (draft PR https://github.com/Diraclol/Web/pull/4, not merged); design and implementation notes in its
`docs/DISPATCHER.md` (section 18). Deployed as `web-orch:local`; rollback tag `web-orch:pre-dispatcher`, config backup
`/var/mnt/storage/backups/web-orch-dispatcher-2026-12-08/`.
- **Config:** provider `local` now has `swap = "llama-swap"` and `[providers.slots] home/fast/deep = local /
  local-fast / local-deep`; the interim `swap` provider (kind openai, hidden models) is gone, the slots are
  `local/local`, `local/local-fast`, `local/local-deep`. `quality_prior` 0.70 on deep (probation PASS), 0.35 on fast,
  `local` unchanged (0.40). `[dispatcher] mode = "suggest"`, `fast_policy = "bursts"` (Q1 default),
  `fast_allow_tools = false` (local-fast failed tool-use probation). The llama-swap stack was not changed
  (`local-fast`/`local-deep` stay `unlisted`: web-orch now lists the slot aliases itself).
- **What web-orch calls on 8090 now:** `/health`, `/running` (every 3 s while active, 15 s idle), `/v1/models`,
  and `/props?model=<alias>&autoload=false` only for the resident alias, once per residency. Token counting only via
  `/upstream/local/apply-template|tokenize` while `local` is resident. Never `/upstream/local-fast|local-deep/...`.
  Checked live: after restart and several discoveries `/running` still showed only `local`.
- **suggest mode:** auto routing uses only the loaded alias; a long code session is recorded as
  `dispatch.upgrade`, `would: local-deep` (route explain shows it, `GET /api/local/slots` keeps `last_suggestion`,
  SQLite `dispatch_events` keeps every decision). Pins (`local/local-deep`, `web/local-deep`, `X-Web-Slot: deep`) and
  manual loads still swap.
- **Manual override, live (2026-12-08 ~12:10):** `POST /api/local/slots/load {"slot":"fast"}` -> verified, 4.6 s (cold,
  same as the lab's 4.6 s), manual lease on local-fast; `{"slot":"home"}` -> verified, 3.1 s (warm). Manual swaps do
  not spend the hourly swap budget. Smoke test (`--via-caddy --no-opencode-run --no-desktop`) all PASS, MCP now 23
  tools (`local_slot`).
- **Still open for the user:** when to set `mode = "auto"` (design: after ~a week or 200 decisions of shadow data;
  `dispatch_events` has the numbers); Q2 (OpenCode via `web/local` vs direct 8090: direct calls show up as foreign
  swaps, which web-orch follows); recording a Web probation pass for local-deep's fingerprint (tools requests are
  still gated off all local slots by `require_probation_for_tools`).
- **Review fixes (same day, redeployed, smoke PASS):** the executor re-checks before naming an alias, so a decision
  that went stale in the queue can no longer swap (it skips with `gate.swap`); token counts only while `local` is the
  settled resident; breaker bypass only re-admits the loaded alias; leases start when an alias is actually used.
- **Restart note:** slot tracker, leases and learned load times live in memory; after a web-orch restart load times
  start again from the priors (4/2/11 s warm, 8/5/28 s cold).
- **2026-12-08 model lab: `local-deep` now has a 64k context** (`-c 65536 -ngl 22`, llama-swap `capabilities.context`
  65536; OpenCode's `local/local-deep` limit raised to match). web-orch's `config.toml` still declares
  `ctx = 16384` for `local-deep`: raise it to 65536 so the dispatcher and route explain see the real window (not
  changed by the lab). Measured swap times after the change: local -> local-deep 4.0 s warm / 28.1 s cold,
  local-deep -> local 3.8 s. Details: MODEL-LAB.md, model-lab/local-deep-64k.md.
