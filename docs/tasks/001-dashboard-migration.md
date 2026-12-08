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

### 2026-12-08 — Phase 0 (inventory, read-only)

- Read every Homepage config file (`services.yaml`, `widgets.yaml`, `settings.yaml`, `docker.yaml`, `bookmarks.yaml`, `proxmox.yaml`, `kubernetes.yaml`, compose, `.env` key names only).
- Tile/widget → source table recorded in `stacks/homarr/README.md`: Glances v4 (`http://192.168.4.38:61208`) for CPU/MEM/GPU/storage/ethernet + temps, Immich stats, Docker status, direct links (Dockge, Immich, web-orch, FreeLLMAPI, Sunshine, Files, Moonlight Web, Glances, Cockpit), openmeteo Ottawa, clock, logo. Bookmarks/Proxmox/Kubernetes were empty.

### 2026-12-08 — Phase 2 (Homarr built side by side; Homepage untouched)

- Stack: `/var/mnt/storage/docker/stacks/homarr/` (`compose.yaml`, `.env` 600, `appdata/`). Image `ghcr.io/homarr-labs/homarr:v2.16.0` (pinned). Port `127.0.0.1:7575` (3001, 8090 and 8095 were taken). Data inside the stack dir; no `/var/mnt/storage` bind. Docker socket mounted `:ro`, `PGID`/`group_add` = host docker GID 958.
- Verified: `docker ps` → `homarr Up (healthy)`; `curl -s -o /dev/null -w '%{http_code}' http://127.0.0.1:7575/boards/home` → `200` (anonymous).
- Onboarding: admin user `jguy`; generated password in `ADMIN-CREDENTIALS.txt` (600, not committed). Board `home` public, 10-column base layout + 3-column mobile layout.
- Board contents (tRPC `board.saveBoard`): clock, weather (Ottawa 45.4215/-75.6972, °C, humidity + wind), `systemResources` + `healthMonitoring` on the Glances integration, 9 app tiles, web-orch `iframe` (`/embed/status?layout=card#key=…`). One Dark Pro: body `#282c34`, cards `#21252b`, text `#abb2bf`, primary `#61afef`, secondary `#c678dd`.
- Glances integration: `faqtyazk…`, test connection and live widgets OK (`wget http://192.168.4.38:61208/api/4/cpu` from inside the container → 200; screenshots show live CPU/MEM/GPU/disk/network and temps).
- Immich integration: **blocked** — create returns `Error: 403` because the Homepage API key lacks `user.read`; `/api/server/statistics` works (photos 1694, videos 137) but `/api/users/me` is 403. Tile migrated, stats widget not; needs a new key with `user.read`.
- Docker container table: `docker.getContainers` is admin-only, so it cannot render on a public board; app ping dots provide the up/down status instead (same signal as Homepage's dots).
- web-orch iframe CSP: `frame-ancestors` allowed only `https://home.fx504.duckdns.org`. Backed up the file to `/var/mnt/storage/backups/2026-12-08/web-orch-config.toml`, added `http://127.0.0.1:7575`, `docker compose restart web-orch`; header now reads `frame-ancestors 'self' https://home.fx504.duckdns.org http://127.0.0.1:7575`. Embed renders `Web ok · 3/3 tiers up · FreeLLMAPI ok · Local ok · Zen ok 12 models · Agents 1 · Preset Probation`.
- Screenshots copied to `/var/mnt/storage/drive/Outbox/dashboard-migration/`:
  `homepage-desktop-1440x900.png`, `homepage-mobile-390x844.png`, `homarr-desktop-1440x900.png`, `homarr-mobile-390x844.png`, `homarr-mobile-scrolled-390x844.png`, `web-orch-embed-card.png`.
- Stack mirrored to `stacks/homarr/` (compose + README, no `.env`, no appdata, no credentials) and committed as `Homarr: side-by-side test dashboard (Phase 2)`.
- **Stopped before Phase 3**: Caddyfile unchanged, Homepage still running on 127.0.0.1:3001. Waiting for the user's OK on the screenshots.

### 2026-12-08 polish round (v2)
- Applied by OpenCode before its models ran out (Zen free quota → FreeLLMAPI upstream errors → local-deep 16k context
  too small for the long session): Homepage wallpaper as board background, translucent One Dark Pro cards, tile
  descriptions set on every app, disk usage bar with GB used/available in the Health card.
- v2 screenshots copied to Drive/Outbox/dashboard-migration/ (homarr-*-v2.png) by the main session.
- Open items seen in v2: the second disk row repeats /dev/nvme0n1p3 instead of /dev/sda1 (SATA); app tiles in this
  layout do not show their descriptions; health rings still unlabelled. Cut-over still waiting for the owner's OK.

### 2026-12-08 Phase 3 cut-over (done on the owner's OK)
- Wallpaper: owner picked #97 `dragon.jpg` from his Inbox zip (scaled to 2560 px for Homarr; original kept as stacks/homarr/dragon.jpg).
- Fixes before cut-over: Glances pinned 4.5.10 + `glances.conf` hiding bind-mounts (disk list = NVMe + SATA); health rings trimmed to CPU load + CPU temp.
- Caddyfile backed up to /var/mnt/storage/backups/update-2026-12/Caddyfile.pre-homarr; `@home` now proxies 127.0.0.1:7575; validated + reloaded.
- Checks: home/photos/web/files/opencode/tv all 200 via `--resolve`; home serves Homarr; Homarr login 200; web-orch embed CSP allows home.fx504.
- Homepage stopped (not removed). Rollback: set `@home` back to 127.0.0.1:3001, `caddy reload`, `docker compose start` in stacks/homepage. Remove after 2 weeks (~2026-12-22).
