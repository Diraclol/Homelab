# Homarr — the homelab dashboard

Served at `https://home.fx504.duckdns.org` through Caddy. Setup history: [`docs/tasks/001-dashboard-migration.md`](../../docs/tasks/001-dashboard-migration.md).

## Stack

| | |
|---|---|
| Image | `ghcr.io/homarr-labs/homarr:v2.16.0` (pinned) |
| Container | `homarr`, port `127.0.0.1:7575` (loopback only; Caddy serves it as `home.`) |
| Data | `./appdata` (SQLite DB, uploaded icons and wallpaper, generated secrets — never committed) |
| Secrets | `.env` with `SECRET_ENCRYPTION_KEY` (mode 600, never committed). Widget/integration keys live encrypted in the DB. |
| Docker | Read-only, through `stacks/socket-proxy` (`socket-proxy-homarr`, GET-only); no raw socket. Start socket-proxy first. |
| Memory limit | 1 GB |

```sh
cd /var/mnt/storage/docker/stacks/homarr && docker compose up -d
curl -s -o /dev/null -w '%{http_code}\n' http://127.0.0.1:7575/boards/home   # 200
```

## Board "home"

12-column desktop layout with a Status sidebar; phone layout 3 columns.

| Section | Widgets |
|---|---|
| Homelab | Clock, Weather (Ottawa), System resources (Glances), app tiles: Dockge, Immich, web-orch, FreeLLMAPI, Sunshine, Files, Moonlight Web, Glances, OpenCode |
| Status (sidebar) | Health (CPU load + temp, NVMe and SATA disks), Photos (Immich server stats), Releases (8 tracked projects), Image updates (What's Up Docker), Alerts (ntfy, Gatus down/up) |
| Models & repos | web-orch status (custom widget → `/api/widget`), Local models (custom widget → web-orch `/api/local/slots`), Repos & links |
| Containers | Containers (admin only, actions hidden), CPU trend (Glances graph) |
| Notes | Notes (full width) |

Look: One Dark Pro colours, dragon wallpaper (`/var/mnt/storage/docker/stacks/homarr/dragon.jpg`, uploaded as media).

## Editing

- UI: log in as the admin, then Edit mode. The Assistant (FreeLLMAPI `auto`) opens anywhere with Shift + A; it has no board widget. API: the OpenCode `homarr` skill / `~/.local/bin/homarr-api` (backs up the
  board first; `board.saveBoard` deletes anything you omit).
- Immich integration: URL `https://photos.fx504.duckdns.org` (Immich listens on loopback only, so the container goes
  through Caddy), key `homarr` with only `user.read` + `server.statistics`: it can't read or download photos.
- Never add Homarr's llama.cpp widget (it polls endpoints that make llama-swap load models), the Caddy integration
  (unauthenticated admin API) or the Immich album carousel (would show photos on the board).

## Needs credentials (not set up)

A web-orch v1-only key so the Assistant
can route through web-orch; a non-admin Homarr user for daily use; optional iCal URL (Calendar) and GitHub token
(higher Releases rate limit).
