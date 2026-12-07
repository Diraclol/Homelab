# OpenCode migration — 2026-12

Goal: OpenCode becomes the agent that manages fx504, replacing the previous agent tooling and Hermes.

## Provider tiers
OpenCode has **no automatic failover** between providers. Tiers are switched by hand (`/models`) or
by picking an agent (`@local`, `@fallback`). Config: `~/.config/opencode/opencode.jsonc`.

| Tier | Provider | Model ref | Status |
|------|----------|-----------|--------|
| 1 | Local llama.cpp, `stacks/llamacpp`, 127.0.0.1:8090: **Qwen3.5-4B Q4_K_M**, CUDA image, `-ngl 15`, 16k ctx ([MODEL-LAB.md](MODEL-LAB.md)) | `local/local` | Deployed 2026-12-07 (temporarily CPU-only while the iGPU experiments run; see `.env`). **OpenCode probation FAILED 2026-12-07**: 7/13 correct, 2 false claims, one edit of the wrong (original) file ([TOOLCALL-TEST.md](TOOLCALL-TEST.md)). Stays on probation, not the default. Next candidate: gpt-oss-20b. |
| 2 | OpenCode Zen free models | `opencode/deepseek-v4.1-flash-free` (default) | Working, tool call verified 2026-12-06. Later: a paid provider key (e.g. Anthropic, OpenAI, OpenRouter). |
| 3 | FreeLLMAPI, 127.0.0.1:8082 | `freellmapi/auto` | Working, tool call verified 2026-12-06. Last resort only. |

The default stays on tier 2 until tier 1 graduates; then swap `"model"` to `local/local`.

## Hardware reality for tier 1
GTX 1050, 2 GB VRAM (about 2 GB free when Sunshine isn't streaming; Immich ML runs on CPU), 16 GB RAM free.
- 1.7B at Q5: fits fully on the GPU. Fast, but too small to trust with multi-step tool use.
- 4B-class at Q4_K_M: partial GPU offload plus RAM. Realistic sweet spot, expect slow but usable speeds.
- 7B and up: mostly CPU, too slow for an interactive agent.
Streaming (Sunshine NVENC) and the LLM share the GPU, so expect contention while the TV is in use.

## What was set up
- `opencode` v2.4.5 via Homebrew (`/home/linuxbrew/.linuxbrew/bin`, on PATH via ~/.bashrc).
- `~/.config/opencode/AGENTS.md`: homelab hard rules (Immich untouchable, loopback ports, no sudo/layering, backups before deletes).
- `~/.config/opencode/commands/sidequest.md`: `/sidequest <task>` runs a task in a background subagent while the main session continues.
- Skills ported to `~/.config/opencode/skills/`: `bazzite-doctor`, `fx504-expose-service` (rewritten for on-box use).
- `OPENCODE_DISABLE_CLAUDE_CODE=1` so OpenCode only loads its own skills and rules from `~/.config/opencode/` (the variable name is OpenCode's).
- Desktop control: a dedicated `desktop` agent (kwin-mcp, KDE Plasma 6 Wayland) can see and drive the desktop; all other agents are denied — see [DESKTOP-CONTROL.md](DESKTOP-CONTROL.md).
- `opencode serve` provides a web UI. It could replace Hermes WebUI behind Caddy later (not done).

## Next steps, in order, each reversible
1. `mkdir -p /var/mnt/storage/models` and copy in the cached Qwen3-1.7B GGUF; `docker compose up -d` in a live `stacks/llamacpp`. Undo: `docker compose down`.
2. Smoke-test `curl 127.0.0.1:8090/v1/models` and one `opencode run -m local/local`.
3. Download a 4B-class instruct GGUF (Q4_K_M), set `MODEL_FILE` and `GPU_LAYERS` in `.env`, and tune -ngl until VRAM is about 1.8 GB.
4. Run TOOLCALL-TEST.md. If it passes, make `local/local` the default model.
5. Decide whether FreeLLMAPI stays (tier 3) or retires, based on how often tier 2 runs out.
