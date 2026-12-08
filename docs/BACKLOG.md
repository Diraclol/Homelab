# Homelab backlog (future work, not scheduled)

Items here are parked on purpose. Nothing starts without the owner saying so. Detailed plans live in the linked docs.

## B1 — Homelab domain: `*.fx504.duckdns.org` → `runs-on.dev` (maybe through OpenTunnel)
**Status:** backlog, owner decides when. **Plan:** [DOMAIN-MIGRATION.md](DOMAIN-MIGRATION.md) (homelab sections).

Outline:
1. Buy `runs-on.dev` (or move it) to a DNS host with a scoped API token (Cloudflare DNS is the default choice).
2. Rebuild Caddy with the matching DNS module (today: pinned 2.11.9 + `caddy-dns/duckdns`); wildcard cert via DNS-01.
3. DNS stays **private**: `*.runs-on.dev` (or `*.home.runs-on.dev`) → LAN IP, DNS-only. Remote access stays Tailscale-only.
4. Run both domains side by side; update clients (Immich app, OpenCode phone pairing, web-orch federation URL,
   Moonlight/bookmarks, Homarr tiles, Files); then retire DuckDNS (site block, pin timer, token).
5. Regenerate the reference inventory first (command in DOMAIN-MIGRATION.md) — new services add more references.

**Maybe: OpenTunnel** (https://opentunnel.xyz/) for deliberately publishing **one** app later (not the homelab as a
whole). Separate decision with its own checklist (auth in front, rate limiting, logging, never OpenCode/Immich admin/
Files/Dockge/Cockpit). No agent enables a tunnel or `opencode pair --remote` on its own.

## Moved to their own repos
- **Personal website → Cloudflare:** tracked in the website repo, `Diraclol/Diraclol.github.io` → `BACKLOG.md`.
- **web-orch public, universal release:** tracked in the web-orch repo, `Diraclol/Web` → `docs/PUBLIC-RELEASE.md`
  (was `docs/tasks/003-web-orch-public-release.md` here).

## Other parked homelab items
- **moonlight-web v2.10.0 → v3.0.2** (optional; pairing is fragile): [UPDATE-RUNBOOK-2026-12.md](UPDATE-RUNBOOK-2026-12.md) step 2c.
- **glances pin to `ubuntu-4.5.10-full`** (root-owned compose; owner runs one `sudo sed`): runbook step 1b.
- **Immich stats on the dashboard:** needs a new Immich API key with `user.read`, created by the owner in Immich.
