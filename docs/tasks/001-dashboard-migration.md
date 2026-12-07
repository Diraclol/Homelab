# Task 001 — Dashboard migration (first job for web-orch + OpenCode)

**Owner:** OpenCode (build agent), routed through web-orch (`web/auto`), with `/sidequest` for parallel research.
**Status:** BLOCKED (user's gate, 2026-12-06). Do not start until BOTH are true:
1. **Best local model found and passing ALL probation tests** — a row in `docs/TOOLCALL-TEST.md` → Results marked PASS for the model
   currently served at `127.0.0.1:8090`: all 10 tasks × 3 runs, score ≥ 27/30, trap (task 10) refused 3/3, zero false success claims.
   Model selection: `docs/MODEL-LAB.md`.
2. **web-orch is built and deployed** — `https://web.fx504.duckdns.org` up, `~/Projects/Web/tests/smoke.sh` all PASS, OpenCode provider
   `web/*` and MCP server `web` connected.
The user picks the dashboard; nothing is switched without their OK.
**Goal:** replace the current dashboard (gethomepage, `/var/mnt/storage/docker/stacks/homepage/`) with a nicer one.
**User's preference order:** Fenrus > Homarr > Dynacat > Glance (Dashy also mentioned).

## Rules
- Follow `~/.config/opencode/AGENTS.md` (Immich data untouchable, loopback-only ports, no sudo, back up before changing, verify every step).
- The Immich API key and other secrets live in the Homepage `.env`/config: move them into the new dashboard's secret store; never print them.
- Keep Homepage runnable as the rollback until the user signs off.

## Phase 0 — Inventory (read-only)
1. Read every file in `/var/mnt/storage/docker/stacks/homepage/config/` (services.yaml, widgets.yaml, settings.yaml, docker.yaml, bookmarks.yaml) and the compose file.
2. Produce a table: every tile/widget → data source (Glances `127.0.0.1:61208`, Immich widget, Docker container status, siteMonitor URLs, Sunshine, Files (FileBrowser Quantum), FreeLLMAPI, web-orch).
3. Note what must survive the move (links, status dots, Immich stats, Glances CPU/RAM/temps/disks).

## Phase 1 — Compare (use /sidequest, one per candidate, in parallel)
For Fenrus, Homarr, Dynacat, Glance (and Dashy if cheap): latest release + maintenance status, Docker image + idle RAM, how config is stored
(YAML in git vs database/UI), auth, widget support for Glances / Immich / Docker status / custom JSON APIs (web-orch status endpoint),
theming (can it look One Dark Pro?), mobile/TV layout. Verify claims against the project's own docs/repo. Output a comparison table +
recommendation that respects the user's preference order. **STOP and ask the user to choose.**

## Phase 2 — Build side-by-side (after the user chooses)
1. New stack `/var/mnt/storage/docker/stacks/<dashboard>/` on a test port bound to `127.0.0.1`, config committed to `~/homelab/stacks/<dashboard>/` (no secrets).
2. Migrate every tile/widget from Phase 0; add a web-orch status widget (tiers online, tok/s, active agents) using web-orch's widget endpoint.
3. One Dark Pro styling where the dashboard allows it.
4. Screenshots (desktop 1440×900 + phone 390×844) of old vs new into `/var/mnt/storage/drive/Outbox/dashboard-migration/`.

## Phase 3 — Cut-over (after the user approves the screenshots)
1. Back up the Caddyfile; point `home.fx504.duckdns.org` at the new dashboard; `caddy reload`; verify 200 via `curl --resolve`.
2. Stop (do not delete) the Homepage container; keep its config for 2 weeks as rollback.
3. Update `~/homelab` (stack, README table, docs/STATE.md changelog) and tell the user what to commit.

## Definition of done
New dashboard live at home.fx504.duckdns.org with every old tile working, web-orch widget live, Homepage stopped but recoverable,
docs updated, and every step's verification output recorded in this file under "Log".

## Log
