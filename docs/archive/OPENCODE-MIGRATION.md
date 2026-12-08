# OpenCode migration — 2026-12

Goal: OpenCode becomes the agent that manages fx504, replacing the previous agent tooling and Hermes.

## Provider tiers
OpenCode has **no automatic failover** between providers. Tiers are switched by hand (`/models`) or
by picking an agent (`@local`, `@fallback`). Config: `~/.config/opencode/opencode.jsonc`.

| Tier | Provider | Model ref | Status |
|------|----------|-----------|--------|
| 1a | Local llama-swap, `stacks/llamaswap`, 127.0.0.1:8090, slot `local`: **Qwen3.5-4B Q4_K_M**, `-ngl 15`, 16k ctx, resident ([MODEL-LAB.md](../MODEL-LAB.md)) | `local/local` | Live since 2026-12-08 (llama-swap; before that `stacks/llamacpp`, kept for rollback). **Probation FAILED** twice: 7/13 with 2 false claims (2026-12-07), 11/13 with 1 false claim and an edit of an original file (2026-12-08). Not the default; ask-permission use only. |
| 1b | same endpoint, slot `local-fast`: **MiniCPM5-2B Q4_K_M**, `-ngl 99`, ~3x faster generation | `local/local-fast` | **Probation FAILED** 2026-12-08 (10/13, 1 false claim). Read-only lookups, summaries, short answers only. Swap from `local` ~2 s. |
| 1c | same endpoint, slot `local-deep`: **Qwen3.6-35B-A3B UD-IQ3_XXS**, `-ngl 32 --cpu-moe`, ~12.5 GB RAM, ~6-7 tok/s | `local/local-deep` | **Probation PASSED** 2026-12-08 (13/13, 0 false claims, 0 unrequested edits). The local choice for unattended tool use; loads on demand (11 s warm, 28 s cold), unloads after 10 min idle, then `local` comes back. |
| 2 | OpenCode Zen free models | `opencode/deepseek-v4.1-flash-free` (default) | Working, tool call verified 2026-12-06. Later: a paid provider key (e.g. Anthropic, OpenAI, OpenRouter). |
| 3 | FreeLLMAPI, 127.0.0.1:8082 | `freellmapi/auto` | Working, tool call verified 2026-12-06. Last resort only. |

The default stays on tier 2: the resident slot `local` did not graduate, and `local-deep` is too slow (and too
RAM-hungry) to be the default for every session. Pick `local/local-deep` by hand for local work. With `opencode run`
on `local/local`, pass `--title`: OpenCode's title request otherwise runs on the same slot and Qwen3.5-4B can think
on it for minutes (seen 2026-12-08). Results: [TOOLCALL-TEST.md](../TOOLCALL-TEST.md).

## Hardware reality for tier 1
GTX 1050, 2 GB VRAM (Immich ML runs on CPU), up to 16 GB RAM for LLMs. One model on the GTX at a time (llama-swap
swaps the three slots). Use `-t 4`: one thread per physical core is faster than 8.
- 1.7B at Q5: fits fully on the GPU. Fast, but too small to trust with multi-step tool use.
- 4B-class at Q4_K_M: partial GPU offload plus RAM. Realistic sweet spot, expect slow but usable speeds.
- 7B and up dense: mostly CPU, too slow for an interactive agent. MoE models with few active parameters
  (Qwen3.6-35B-A3B) work with the experts on the CPU (`--cpu-moe`): ~6-7 tok/s.
Sunshine and KRdp encode on the Intel iGPU through VAAPI, not the GTX. The iGPU is reserved for them: no LLM uses it.

## What was set up
- `opencode` v2.4.5 via Homebrew (`/home/linuxbrew/.linuxbrew/bin`, on PATH via ~/.bashrc).
- `~/.config/opencode/AGENTS.md`: homelab hard rules (Immich untouchable, loopback ports, no sudo/layering, backups before deletes).
- `~/.config/opencode/commands/sidequest.md`: `/sidequest <task>` runs a task in a background subagent while the main session continues.
- Skills ported to `~/.config/opencode/skills/`: `bazzite-doctor`, `fx504-expose-service` (rewritten for on-box use).
- `OPENCODE_DISABLE_CLAUDE_CODE=1` so OpenCode only loads its own skills and rules from `~/.config/opencode/` (the variable name is OpenCode's).
- Desktop control: a dedicated `desktop` agent (kwin-mcp, KDE Plasma 6 Wayland) can see and drive the desktop; all other agents are denied — see [DESKTOP-CONTROL.md](../DESKTOP-CONTROL.md).
- `opencode serve` provides a web UI. It could replace Hermes WebUI behind Caddy later (not done).

## Next steps, in order, each reversible
1. `mkdir -p /var/mnt/storage/models` and copy in the cached Qwen3-1.7B GGUF; `docker compose up -d` in a live `stacks/llamacpp`. Undo: `docker compose down`.
2. Smoke-test `curl 127.0.0.1:8090/v1/models` and one `opencode run -m local/local`.
3. Download a 4B-class instruct GGUF (Q4_K_M), set `MODEL_FILE` and `GPU_LAYERS` in `.env`, and tune -ngl until VRAM is about 1.8 GB.
4. Run TOOLCALL-TEST.md. If it passes, make `local/local` the default model. (Done 2026-12-07/08: `local` failed,
   `local-deep` passed; the default stays on tier 2.)
5. Decide whether FreeLLMAPI stays (tier 3) or retires, based on how often tier 2 runs out.
