# State

What runs on fx504 right now. Design: [ARCHITECTURE.md](ARCHITECTURE.md). Open items: [BACKLOG.md](BACKLOG.md).
After changing a live stack, mirror it into `stacks/` and add one line to the changelog below.

## Host

| | |
|---|---|
| OS | Bazzite 45.20261207 (kernel 6.18.64, NVIDIA 580.196.11), 45.20261105 pinned for rollback |
| Docker | 29.10.1, layered; data root on `/var/mnt/storage/docker/data` |
| Stacks | `/var/mnt/storage/docker/stacks/` |
| Network | LAN `192.168.4.38`; Tailscale `/32` route for this host only; nothing exposed to the internet |
| Other devices | ThinkPad T14 (Windows), Pixel 8a |

## Services

20 containers in 14 Compose stacks.

| Stack | Image | URL |
|---|---|---|
| caddy | `caddy-duckdns:local` (Caddy 2.11.9 + duckdns v0.5.0) | all `*.fx504.duckdns.org` |
| homarr | `homarr:v2.17.1` | `home.` |
| immich | server + ML `v4.0.1`, Postgres 14 (VectorChord), Valkey 9 | `photos.` |
| files | `gtstef/filebrowser:2.1.1-stable` | `files.` |
| llamaswap | `llama-swap:unified-cuda` + keeper | `127.0.0.1:8090` (no route) |
| omniroute | `cheaperinference/omniroute:3.8.56@sha256:8ec9...` + `redis:8.12.2-alpine` | `omniroute.` (`127.0.0.1:20128/20132`) |
| sparky | `sparky:local` (built from `Diraclol/Sparky`) | `sparky.` (`127.0.0.1:8097`) |
| dockge | `louislam/dockge:1` | `dockge.` |
| glances | `glances:ubuntu-4.5.11-full` | `glances.` |
| moonlight-web | `moonlight-web-stream:v3.1.1` | `tv.` |
| gatus | `twinproduction/gatus:v5.38.0` (host net, 96 MB cap), alerts to ntfy | `status.` (`127.0.0.1:8087`) |
| ntfy | `binwiederhier/ntfy:v2.39.0` (deny-all auth, 64 MB cap) | `ntfy.` (`127.0.0.1:8088`, LAN/tailnet only) |
| wud | `getwud/wud:9.11.0` (watch only, 256 MB cap) | no route (Homarr reaches `wud:3000`) |
| socket-proxy | `wollomatic/socket-proxy:1.14.0` ×2 (GET-only, 32 MB cap each) | internal networks only |

Outside Docker: Sunshine (flatpak, `stream.`), KRdp (LAN and Tailscale). `stacks/llamacpp` is stopped and kept as the rollback for llamaswap.

Local LLM slots on llamaswap: `local` (Qwen3.5-4B, resident), `local-fast` (MiniCPM5-2B), `local-deep`
(Qwen3.6-35B-A3B, on demand). See [MODEL-LAB.md](MODEL-LAB.md).

## Known limits

- One stream at a time on Sunshine; no clipboard sync for browser guests.
- Sunshine misses some connections until the upstream portal fix reaches Flathub stable ([REMOTE-DESKTOP.md](REMOTE-DESKTOP.md)).
- The battery reads 100 % for days at a time; the 80 % cap stops charging, it doesn't drain.
- No photo backup (accepted risk). Configs and app databases: nightly archive on the NVMe only (same machine).
- Alerts are dashboard-only (Gatus `status.`, Homarr Alerts widget); nothing pushes to the phone (2026-12-14).

## Changelog

One line per change, oldest first. Details live in the linked docs or the git history.

| Date | Change |
|---|---|
| 2026-07 | Sunshine streaming made reboot-reliable (VA-API, port health check); Immich, Dockge, Glances, first dashboard |
| 2026-08-29 | GPU passthrough fixed for local LLMs (~10x faster) |
| 2026-08-30 | Caddy rebuilt from source with DNS-01 wildcard cert; Tailscale `/32` route; Cockpit and Sunshine behind the proxy; moonlight-web guest streaming |
| 2026-08-30 | First always-on agent removed after 24 h of measurement |
| 2026-08-31 | Battery capped at 80 % by a boot unit |
| 2026-09-04 | Every published port bound to loopback; repo prepared for publication (secret scan) |
| 2026-10-17 | DuckDNS LAN-IP pin timer added after a DNS-01 challenge repointed the record |
| 2026-12-06 | Old agent web UI and unused images removed (~10 GB) |
| 2026-12-06 | FileBrowser Quantum is the file app (`files.`), with the dot-path deny timer |
| 2026-12-06 | OpenCode desktop control through kwin-mcp (`desktop` agent only) |
| 2026-12-06 | KRdp as the Tailscale-only remote-desktop fallback; Sunshine health check rewritten |
| 2026-12-07 | OpenCode server behind Caddy (`opencode.`) and paired with the phone; pstack skills added |
| 2026-12-08 | OS update to Bazzite 45.20261207; Caddy 2.11.9 pinned; FreeLLMAPI v0.16.67; Immich v3.4.2; Glances 4.5.10 pinned |
| 2026-12-08 | OpenCode ask-permission policy applied; `opencode-serve.service` enabled |
| 2026-12-08 | llama-swap with three local slots replaces the single llama.cpp server |
| 2026-12-08 | Homarr v2.16.0 is the dashboard at `home.` |
| 2026-12-08 | web-orch: draggable agent graph, then the local dispatcher in suggest mode ([LLAMA-SWAP-WEB-ORCH.md](archive/LLAMA-SWAP-WEB-ORCH.md)); earlier images kept as `web-orch:pre-*` for rollback |
| 2026-12-08 | Docs shortened; dated write-ups moved to `docs/archive/` |
| 2026-12-08 | Homarr reads Docker through a GET-only socket proxy (raw socket removed); Gatus uptime checks (`status.`), What's Up Docker (watch only), Containers, Uptime, CPU trend and Image updates widgets |
| 2026-12-08 | Cockpit removed (unit disabled, route gone); `local-deep` at 64k context is OpenCode's default model; gpt-oss-120b SSD test done and the model deleted; KRdp works from Windows with saved credentials |
| 2026-12-08 | Nightly config + SQLite backup to the NVMe (`homelab-config-backup.timer`, 03:30, keep 7); ntfy (`ntfy.`) with Gatus down/recovered alerts and a Homarr Alerts widget; FreeLLMAPI v0.16.70; Homarr Website tile uses the site favicon |
| 2026-12-08 | OpenCode: full access by the user's choice; only kernel/system commands and deletes ask; photos stay denied; AGENTS.md: plan, then act |
| 2026-12-09 | Tuning lab for `local-deep` (threads, quants, batch size, mlock, -np 2, newer builds, NVMe): production unchanged, llamaswap capped at 15 GiB (`mem_limit`); UD-IQ3_S failed the exam 25/30 ([MODEL-LAB.md](MODEL-LAB.md#tuning-lab-2026-12-09)) |
| 2026-12-14 | Sparky: Energy calculator, bring-your-own-key coach model (Gemini 4 Hydrogen set), ChatGPT Project export, coach fallbacks; web-orch rescoped to the homelab connector (desktop app dropped, Web PR #8); the ThinkPad's ChatGPT/Codex drives OpenCode over SSH |
| 2026-12-14 | web-orch delegate API live (hand a task to OpenCode over HTTP/MCP, Web PRs #10/#11); thermald test done (keep on); laptop SSH key + web-orch key for the ThinkPad |
| 2026-12-14 | KRdp listens on the LAN too (`192.168.4.38:3389`, plus Tailscale); web-orch failover fix deployed (Web PR #9) |
| 2026-12-14 | Morning decisions: local-deep loads from the NVMe copy (cold load ~26 s -> ~9 s; llama-swap compose + config); `-ub 2048` not applied (slower generation); deleted unused Qwen3.6 UD-IQ3_S and UD-Q3_K_S (29 GB); removed lab/old images and build cache (Docker 56.9 -> 35.4 GB); thermald test left for the user (sudo) |
| 2026-12-14 | Phone channel retired: `ntfy-to-opencode` disabled, alerts dashboard-only; OpenCode is used per session (or via SSH from the laptop) |
| 2026-12-14 | Sparky deployed (`sparky.`, stack `sparky`, private repo Diraclol/Sparky): lift and bodyweight analytics, plan with specialization blocks, coach via web-orch (own `sparky` key, chat scope only) with a knowledge base of 5,230 verified claims; data in `/var/mnt/storage/sparky-data` (in the nightly backup, photos excluded). Reverse proxy stays Caddy; public access options on hold ([PUBLIC-ACCESS.md](PUBLIC-ACCESS.md)) |
| 2026-12-16 | Phase 11: retired Web-Orch (`web.`), FreeLLMAPI (`llm.`) and OpenCode (`opencode.`); replaced by OmniRoute (`omniroute.`), Claude Code and T3. Caddy routes + Gatus endpoints removed; archives in `/var/mnt/storage/archive/2026-12-16-phase11/` |
| 2026-12-16 | Dashboard: removed web-orch/FreeLLMAPI/OpenCode widgets, added OmniRoute tile; repo/docs/pictures updated to match (this cleanup) |
| 2026-12-25 | Repo cleanup: docs index, retired docs and units moved out of the way, runbooks probe only live routes; `stacks/sparky` and the backup script re-synced from the host |
| 2026-12-25 | Gatus checks Sparky (`sparky.` `/healthz`); dashboard screenshot retaken as admin |
| 2026-12-25 | Container updates: ntfy v2.39.0, WUD 9.11.0, Files 2.1.1, OmniRoute 3.8.56 + Redis 8.12.2, Homarr v2.17.1, Moonlight Web v3.1.1, llama-swap v286, Glances 4.5.11 (stay on 4.x, never 5). Data backups in `/var/mnt/storage/backups/2026-12-25/container-updates/`, old images tagged `rollback-*`. Immich followed separately |
| 2026-12-25 | Immich v3.4.3 (fixes a critical exiftool upload vulnerability); the version is pinned by `IMMICH_VERSION` in the stack's `.env`, so Dockge's Update alone does not change it. Database dump from before the update in `/var/mnt/storage/backups/immich-3.4.2/` |
| 2026-12-25 | Immich v4.0.1, Postgres still 14; asset, album, person and face counts unchanged. Pre-upgrade dump, `.env` and compose in `/var/mnt/storage/backups/immich-3.4.3-pre-v4/`, copy in `~/immich-backup/pre-v4/`. Every `rollback-*` image tag removed, including the older Caddy, FreeLLMAPI and Glances ones |
| 2026-12-27 | Sparky: 3D lift demos deployed (commit `33ee306f`, bundle-imported, no GitHub push). `sparky:local` rebuilt and stack recreated; 33 mapped exercises with 3D badges, movement assets served auth-only from `/movements/`, custom lifts without a demo render plain. Old image tagged `sparky:rollback-20261227`; compose unchanged (mirror identical) |
