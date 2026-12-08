# Homarr — test dashboard (side by side with Homepage)

Task: [`docs/tasks/001-dashboard-migration.md`](../../docs/tasks/001-dashboard-migration.md) — Phase 2.
Homepage stays untouched as the rollback until the user signs off on the screenshots (Phase 3).

## Stack

| | |
|---|---|
| Image | `ghcr.io/homarr-labs/homarr:v2.16.0` (pinned) |
| Container | `homarr` |
| Port | `127.0.0.1:7575` → `7575` (loopback only; Caddy route is Phase 3) |
| Data | `./appdata` (SQLite/libSQL DB, icons, generated secrets — never committed) |
| Secrets | `.env` with `SECRET_ENCRYPTION_KEY` (64 hex chars), mode 600, never committed |
| Memory limit | 1 GB |
| Docker access | `/var/run/docker.sock` bind-mounted **read-only** + `group_add` with the host docker GID (`958`) so the Docker integration can list containers |

Admin credentials for the test instance: `ADMIN-CREDENTIALS.txt` next to this stack (mode 600, not committed).

## Run

```sh
cd /var/mnt/storage/docker/stacks/homarr
docker compose up -d
curl -s -o /dev/null -w '%{http_code}\n' http://127.0.0.1:7575/boards/home   # 200
```

The board is public (`isPublic: true`) so it can be screenshotted and later served by Caddy without a login.
Anything that changes the board needs the admin session.

## What was migrated

Every Homepage tile and widget, grouped like the old `System` / `Homelab` sections:

| Homepage | Homarr | Data source |
|---|---|---|
| CPU / Memory / GPU bars, NVMe + SATA storage bars, Ethernet throughput | `systemResources` widget (CPU, MEM, GPU, disk, network) | Glances integration, `http://192.168.4.38:61208` (API v4) |
| CPU temp / load / memory / GPU ring gauges | `healthMonitoring` widget | same Glances integration |
| Storage NVMe (`/nvme`) + SATA (`/var/mnt/storage`) | disk rows inside `systemResources` | Glances |
| Glances / Cockpit / Dockge tiles | `app` tiles | direct links |
| Immich tile | `app` tile | `https://photos.fx504.duckdns.org` |
| Immich stats widget (users/photos/videos/storage) | **not migrated** — see below | — |
| web-orch tile | `app` tile | `https://web.fx504.duckdns.org` |
| web-orch status (tiers, tok/s, agents) | `iframe` widget, `https://web.fx504.duckdns.org/embed/status?layout=card#key=…` | web-orch `/embed/status` |
| FreeLLMAPI / Sunshine / Files / Moonlight Web tiles | `app` tiles | direct links |
| logo / datetime / openmeteo Ottawa | Homarr branding + `clock` + `weather` widgets (Ottawa 45.4215,-75.6972, °C) | built in |
| Docker container status dots | `app.pingUrl` status dots (Homarr's `dockerContainers` widget needs an admin session, so it cannot be shown on a public board) | Docker ping via Homarr |
| bookmarks / proxmox / kubernetes | were empty in Homepage — nothing to migrate | — |

## Known gaps

- **Immich server stats widget**: Homarr's `immich` integration calls `/api/users/me` and `/api/users`, but the
  Immich API key used by Homepage is scoped to `server.statistics` only (`user.read` → 403). The integration test
  therefore fails at creation. The Immich tile works; to get the stats widget, create an Immich API key with
  `user.read` and add the integration in the Homarr UI (Settings → Integrations).
- **Docker container table**: `docker.getContainers` requires the `admin` permission, so the widget would show a
  permission error to anonymous visitors. Per-app ping dots give the same up/down signal as Homepage's status dots.
- web-orch `/embed/status` must allow the dashboard origin in `frame_ancestors` (set in
  `/var/mnt/storage/docker/stacks/web-orch/config/config.toml`; the 2026-12-08 pre-change copy is in
  `/var/mnt/storage/backups/2026-12-08/web-orch-config.toml`). For the test port the value is
  `http://127.0.0.1:7575`; `https://home.fx504.duckdns.org` is already listed for Phase 3.

## Theme

One Dark Pro via the board settings: primary `#61afef`, body `#282c34`, cards `#21252b`, text `#abb2bf`,
secondary `#c678dd`. Custom CSS lives on the board (not in this repo).

## Screenshots

Old vs new, desktop 1440×900 and phone 390×844:
`/var/mnt/storage/drive/Outbox/dashboard-migration/`
