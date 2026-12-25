# Task 001 — Dashboard migration (first job for web-orch + OpenCode)

> Done 2026-12-08: Homarr v2 is the dashboard ([stacks/homarr](../../stacks/homarr/README.md)). The brief below is the original.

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

### 2026-12-08 Widgets round (web-orch custom widget, Releases, OpenCode tile)
- Board backed up first: /var/mnt/storage/backups/update-2026-12/homarr-board-before-widgets.json (600; contains the old iframe URL).
- **web-orch custom widget** (Homarr v2 Custom JSX widget, definition `yhxhtiasiwgwi1qurtgmih3k`, "web-orch status"):
  source `https://web.fx504.duckdns.org`, auth `bearer`, one load request `GET /api/widget` (cache 10 s, board refresh 30 s).
  Created with `customWidget.create`; the status key was read from the old iframe URL into a shell variable and passed as
  the source's `apiKey` secret, so it now lives encrypted in Homarr's DB and the server makes the request. Checked: the
  anonymous `widget.customApi.getData` response and the public board JSON contain no key; the container resolves
  web.fx504 to 192.168.4.38 and gets 200. Shows overall status, tiers online, Local/Zen/Free badges (tok/s, models up,
  quota), agents busy, jobs, local tok/s, CPU temp, requests/success/failovers 1h, alerts, preset/main/checker/advisor;
  null fields show "—". Iframe item removed after the widget rendered live data. The CSP `frame-ancestors` entry for
  the embed is no longer needed by the board (left as is).
- **Releases widget** (compact, count summary): Homarr, Immich, Caddy, FreeLLMAPI, Glances, llama.cpp, llama-swap,
  Sunshine. Filters: `v` + 3 parts and no prereleases for most (hides Immich/Caddy RCs); llama.cpp uses `b` + 1 part and
  allows prereleases (GitHub flags every build as prerelease); llama-swap `v` + 1 part. Sunshine's repo moved:
  LizardByte/Sunshine → SunshineStream/Sunshine (tracked under the new name). Glances is tracked only (5.x shows as
  the latest release; we stay on 4.5.10). No GitHub token, so it uses unauthenticated API calls cached 6 h.
  Deployed versions: Homarr 2.16 can show the running version only through *arr integrations (serviceVersion
  category), so none of these show it. Deployed now: Homarr v2.16.0, Immich v3.4.2, Caddy 2.11.9, FreeLLMAPI v0.16.67, Glances 4.5.10.
- **OpenCode app tile**: app `szlt2ffkfa52s57o194xsukr`, https://opencode.fx504.duckdns.org (ping same, 200 from the
  container), dashboard-icons `opencode.svg`; 10th tile in the Homelab row.
- Layout: Homelab base height 3 (row 0 = 10 tiles; web-orch 4×2 and Releases 6×2 below); mobile height 10
  (tiles rows 0–3, web-orch 3×2, Releases 3×4). System section untouched.
- Deferred: "Local models / llama-swap slot" tile until web-orch exposes `GET /api/local/slots`. Homarr's llama.cpp
  widget was not added and nothing points at llama-swap `/props`, `/slots`, `/metrics` or `/upstream` (these load models).
- Screenshots: Outbox/dashboard-migration/homarr-desktop-1440x900-widgets.png, homarr-mobile-390x844-widgets.png,
  homarr-mobile-full-widgets.png. The headless phone shots overflow on the right; the same happens with the new items
  removed, so it predates this round (headless window width or the board's background CSS), not the new widgets.

### 2026-12-08 Assistant + "what else to add" round
- Board backed up first: /var/mnt/storage/backups/update-2026-12/homarr-board-before-assistant.json (600).
- **Assistant** (Settings → Assistant; `assistant.updateConnection` + `updateConfiguration`): provider `custom`
  (OpenAI-compatible), base URL `https://llm.fx504.duckdns.org/v1` (FreeLLMAPI via Caddy; the container reaches it,
  `/readyz` 200), FreeLLMAPI key stored encrypted in Homarr, model `auto`, web search off, model discovery off, so the
  chat offers only `auto` and threads cannot be switched to another model. Nothing can reach llama-swap or the GPU
  while the model lab runs.
  - Why not web-orch yet: web-orch `/v1` can pin `freellmapi/auto` (passthrough = exactly that target, no fallback
    unless `web.fallback: true`), but the only existing `/v1` key is the OpenCode key (`v1, mcp, agents, roles`),
    which is too broad for Homarr, and creating a new key was left for the credentials task. The status key gets 403 on `/v1`.
  - Switch to web-orch later: `POST /api/keys {"name":"homarr-assistant","scopes":["v1"],"rate_limit_per_min":30}`
    (admin key), then in Settings → Assistant set base URL `https://web.fx504.duckdns.org/v1`, paste the key, keep
    discovery off, and set the model to `freellmapi/auto` during labs or `web/auto` / `web/local-first` afterwards.
    If discovery is turned on there, the picker lists `local/*` models too.
  - What it can access: it runs as the signed-in Homarr user (guests only see an "unavailable" card) and gets Homarr's
    MCP tools for that user's permissions: apps, boards, widgets, the Glances integration (no auth, read-only).
    Every mutation goes through Homarr's approval prompt, and there is no setting to turn tools off. With an
    **admin** session that includes custom-widget authoring, board and app edits, `integration_request`, and the
    Docker router's start/stop/restart (marked destructive). The Docker socket is bind-mounted `:ro`, which does
    **not** block API writes. Least-privilege options: a non-admin Homarr user for daily use, and/or a read-only
    docker-socket-proxy instead of the raw socket.
  - Test: "Which apps are on my home board? … read-only" → 19 s, three read-only tool calls (`homarr_enableToolGroups`
    board+app, `board_getBoardByName`, `app_all`), no approvals asked. The answer listed 8 of the 10 tiles and
    mislabelled the section, so `auto` is fine for lookups but not exact. Test thread deleted.
- **Added** (new section "Assistant & tools", base y6 10×4, mobile y16 3×11):
  - Assistant widget: 5×4 desktop, 3×4 phone.
  - **Local models** custom widget (definition `wrels3ez6gw72vxs1qvkqnf7`): web-orch `GET /api/local/slots` with
    the existing **status**-scope key (same secret pattern as the web-orch widget; checked that neither key appears in
    the anonymous board JSON). It shows the dispatcher state (e.g. "nothing loaded"), the swap-pause reason (e.g.
    "GPU busy (external)"), local / local-fast / local-deep loaded/unloaded, and swaps today/last hour plus the mode.
    Read-only; it never calls llama-swap. 3×2 desktop, 3×2 phone.
  - **Repos & links** bookmarks (2×2; 3×2 phone): new apps GitHub (Diraclol), Homelab repo, Web repo, MacTrack
    repo, Website (junguyen.me), plus the existing Homarr Docs app. Ping off.
  - **Notes** notebook (5×2; 3×3 phone, toolbar off): a checklist of the pending credential items below.
- **Needs credentials** (for the credentials task):
  - Immich Server Stats: needs an API key with `user.read` and `server.statistics` (an admin user's key). It shows
    photo and video counts, users, and library size. The docs list 11 permissions including `album.create` and
    `user.update`, which are not needed for stats. **Do not** add Immich Album Carousel: it shows photos on a public board.
  - web-orch v1-only key for the Assistant (above).
  - A non-admin Homarr user.
  - iCal Calendar: needs a private iCal URL (Google Calendar secret address).
  - Optional: a GitHub token for the Releases widget (higher rate limit).
- **Could install** (new services): Gatus (no secrets; health checks → Stats widget) or Uptime Kuma (status page
  widget, Notifications); ntfy (Notifications widget, also handy for desk-phone); What's Up Docker (image updates,
  fills the "deployed version" gap in Releases); docker-socket-proxy (GET-only) before any Docker widget or
  Docker controls; Speedtest Tracker (needs an API token after install). Beszel, Netdata and Prometheus duplicate Glances. Tailscale has no Homarr integration.
- **Available now, not added**: Docker containers widget (admin-only, so it is empty for guests; hide the `actions`
  column; better after the socket proxy); Metric graph or Stats from Glances (e.g. GPU temp over time); RSS
  (Releases already covers updates); Dash. (redundant with Glances).
- **Avoid**: Homarr's llama.cpp widget/integration (polls `/metrics?model=` and `/slots`, which load models on
  llama-swap); Caddy integration (the Stats widget reads the admin API `/reverse_proxy/upstreams` on :2019, which is
  unauthenticated and can rewrite the whole config, so don't expose it to the Homarr container); Immich album carousel.
- Screenshots (signed in): Outbox/dashboard-migration/homarr-desktop-1440x900-assistant.png,
  homarr-phone-390x844-assistant.png, homarr-phone-390x844-assistant-scrolled.png.

### 2026-12-08 — Homarr layout tidy (use the space, less scrolling)

- **Real viewport:** the user's screenshot is Firefox at 150% scaling, so the page is 1280 CSS px wide, about
  600 px tall below the browser bars. Homarr zooms the grid to the width but keeps text the same size, so cards
  need more grid rows on this screen than on a 1920-px-wide CSS viewport. The layout is sized for 1280 px at 1.5x.
- **Base layout 10 → 12 columns** (rows are about 104 CSS px at 1280 wide). Mobile is still 3 columns.
- **Desktop:** main area 9 columns plus a 3-column **Status** sidebar (new container).
  - *Homelab* (9×3): Clock 3×1, Weather 3×1 (city line off so it fits), Resources 6×2 (CPU, MEM, GPU, network),
    9 app tiles in one row.
  - *Status* sidebar (3×8): Health 3×4 (CPU-load and CPU-temp rings plus both disks: nvme0n1p3, sda1), Releases 3×4
    (all 8 repos listed).
  - *Models & repos* (9×3): web-orch 4×3, Local models 5×2, Repos & links 5×1 (one horizontal row; Website and
    Homarr Docs need a sideways scroll).
  - *Assistant & notes* (9×3): Assistant 4×3 (smallest size that keeps the chat inline; smaller sizes show only
    an "open" launcher), Notes 5×3.
  - Page height 2,041 → about 1,570 physical px (1,045 CSS px). Above the fold at 1280×620 CSS: Clock, Weather,
    Resources, all 9 tiles, Health (rings and both disks), Local models, web-orch (up to the Preset line; the
    Checker line is the only part below the fold), and the top of Releases. At 1920×1080 and 1440×900 CSS, all of
    the top six rows fit.
- **Phone (390 px):** Clock, Weather, 9 tiles as a 3×3 grid (no odd tile left over), Resources 3×2, then Status
  (Health 3×3 with disks, Releases 3×3), Models (web-orch 3×2, Local models 3×2, Repos 3×1 row), then Assistant
  3×4 and Notes 3×3.
- **Cockpit removed:** the tile and the app record were deleted (no other board used it). The deleted record is
  saved in backups/update-2026-12/homarr-cockpit-app-record.json. The web-orch app icon (user-media logo) is unchanged.
- **Not changed:** widget data sources, secrets, and the Assistant configuration. Display options changed: Weather
  `showCity` off and Bookmarks layout `row`. Resources and Health show the same data as before.
- **Considered, not used:** moving the disks into Resources (`visibleCharts` + `disk`). At this height the disk
  and network lines overlap their labels, so the Health bars look cleaner. Also considered: an extra 18-column
  "Wide" layout for 1920-CSS screens, which would remove the empty space there, but it would be a third layout to
  edit by hand.
- **Backup / restore:** `/var/mnt/storage/backups/update-2026-12/homarr-board-before-layout.json`. Restore with
  `python3 /var/mnt/storage/backups/update-2026-12/restore-homarr-layout.py`, which uses an admin cookie jar
  (default /tmp/opencode/homarr.cookies). It sets Base back to 10 columns and saves the old sections and items. The
  Cockpit tile stays removed.
- Screenshots (signed in, Firefox): Outbox/dashboard-migration/homarr-layout-user-view-1280x620@1.5x.png,
  homarr-layout-user-full-1280@1.5x.png, homarr-layout-1920x1080.png, homarr-layout-1920-full.png,
  homarr-layout-1440x900.png, homarr-layout-phone-390x844.png, homarr-layout-phone-390-full.png.

### 2026-12-08 — Integrations round (socket proxy, Gatus, What's Up Docker)

- **Read-only Docker socket proxy** (`stacks/socket-proxy`, `wollomatic/socket-proxy:1.14.0`, two instances, 32 MB
  cap each, non-root + docker group, read-only rootfs, no capabilities). Each client has its own proxy on its own
  `internal: true` network (`sockproxy-homarr`, `sockproxy-wud`; no host port, no egress) and `-allowfrom=<container>`.
  Allowed: `HEAD /_ping`, `GET /_ping|version|info|events`, `GET /containers/json`, `GET /images/json`, plus
  `/containers/<id>/stats` (Homarr) or `/images/<name>/json` (WUD). Everything else is refused: all POST/PUT/DELETE
  → 405 (start, stop, restart, create, exec, pull), and GET container inspect, logs, archive, export, image save → 403.
  - Homarr: raw socket mount and `group_add` removed; `DOCKER_ENDPOINTS` points at `socket-proxy-homarr:2375` with
    `capabilities: ["inventory"]`, so Homarr itself also refuses lifecycle/logs (`docker.stopAll` → "Endpoint does
    not permit lifecycle actions"). This closes the gap where an admin session or the Assistant could start/stop
    containers. Verified: 19 containers listed with CPU/memory; a probe container on the proxy network that is not
    `homarr` gets 403; nothing listens on host :2375. Compose backup: backups/update-2026-12/homarr-compose-before-socket-proxy.yaml.
  - Startup order: the socket-proxy stack must be up before `docker compose up` in homarr/wud (external networks).
- **Containers widget** (section "Containers & uptime"): name/state/CPU/memory, sorted by memory, actions and host
  columns hidden, no lifecycle capability anyway. Homarr's Docker API is admin-only, so guests see an error card there.
- **Gatus** (`stacks/gatus`, `twinproduction/gatus:v5.38.0`, 96 MB cap, ~17 MB used, uid 1000, read-only rootfs, no
  caps). Config-as-code in `config/config.yaml`: 11 routes through Caddy every 60 s without following redirects
  (`[STATUS] == 200`, response < 5 s, home also checks the wildcard cert has > 10 days), plus llama-swap `/health`
  (body `OK`) and web-orch `/healthz`. Host networking so the checks come from the LAN IP (the `opencode.` route
  only admits LAN/tailnet/loopback) and reach loopback-only health ports; the UI binds `127.0.0.1:8087`.
  Caddy route `status.fx504.duckdns.org` added in place (backup: backups/update-2026-12/Caddyfile-before-status-route).
  Homarr integration "Gatus" (`https://status.fx504.duckdns.org`, no secret) → **Uptime** stats widget (Up / Down /
  Checks) and a **Status** app tile (dashboard-icons `gatus.svg`). Stream (Sunshine) shows down: it was already 502
  (Sunshine restart loop, ports 47989/47990 not bound), not caused by this change.
- **What's Up Docker** (`stacks/wud`, `getwud/wud:9.10.1`, 256 MB cap, ~86 MB used, uid 1000, read-only rootfs).
  Watch only: no triggers, `WUD_SERVER_FEATURE_DELETE=false`, Prometheus off, cron every 6 h. Docker via
  `socket-proxy-wud` (container inspect stays blocked: it would hand WUD every container's env; WUD logs a blocked
  inspect per container at start-up and still finds updates). WUD 9 requires auth: generated admin in `stacks/wud/.env`
  (600, not in git); a separate `ro` user `homarr` with a read-scope API token is stored encrypted in Homarr
  (token cannot POST: 403). Not published; Homarr reaches `http://wud:3000` on `homarr_default`. Excluded:
  immich_postgres/immich_redis (Immich pins them), llamalab, llamaswap-keeper. First run: updates for freellmapi
  (v0.16.70), glances (5.0, we stay on 4.x), llamaswap (`unified-cuda` digest), moonlight-web (v3.0.2).
  **Image updates** widget in the Status sidebar (ring + list).
- **CPU trend** metric graph (Glances integration, CPU temp + CPU %, last 1 h, icon labels). Glances exposes only CPU,
  memory, network, CPU temp and uptime as stats metrics, so there is no GPU-temperature graph. Homarr records samples
  only while a board with the widget is open (no background collector), so the line has gaps when nobody is looking.
- Layout: Status sidebar 3×13 (Health 4, Releases 4, Image updates 5); new main section "Containers & uptime" 9×4
  (Containers 5×4, Uptime 3×2, Status tile 1×2, CPU trend 4×2). Phone: Image updates after Releases; the new
  section last (Uptime + tile, CPU trend, Containers). Board backup: backups/update-2026-12/homarr-board-before-integrations.json.
- Not done / options: ntfy (Notifications widget + Gatus alerts; easy, no credentials, left for later). Glances
  listens on `0.0.0.0:61208` and the Homarr Glances integration uses the LAN IP (pre-existing, outside this task).
- Needs credentials (unchanged): Immich read-only key (Server Stats), iCal URL (Calendar), GitHub token (Releases
  rate limit), web-orch v1-only key (Assistant), a non-admin Homarr user.
