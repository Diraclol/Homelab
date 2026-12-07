# Domain plans: website migration (planned) and homelab options (maybe)

> **Scope clarified by the user (2026-12-06):** the domain move to a new domain such as `runs-on.dev` with **Cloudflare** is for the
> **website** (GitHub Pages portfolio, today `junguyen.me`). The **homelab keeps `*.fx504.duckdns.org`**; for the homelab the user
> *might* later use Cloudflare and/or OpenTunnel — undecided. The homelab sections below are kept as a ready reference for that maybe.

**Status:** website migration planned (when `junguyen.me` expires) → new domain such as `runs-on.dev` on **Cloudflare**. Homelab: no change planned; Cloudflare/OpenTunnel only a maybe.
**Today:** homelab services use `*.fx504.duckdns.org` (DuckDNS → private LAN IP, wildcard cert via DNS-01, no public exposure).
The GitHub Pages site uses the custom domain `junguyen.me` (`Diraclol.github.io/CNAME`).

## Website (planned)
Steps: buy/move the domain to Cloudflare; in `Diraclol.github.io` update `CNAME`; set the Pages custom domain
(`gh api -X PUT repos/Diraclol/Diraclol.github.io/pages -f cname=<new>`); Cloudflare DNS: `CNAME www → diraclol.github.io` and apex A/AAAA
records for GitHub Pages (DNS-only first, so GitHub can issue the cert); re-enable "Enforce HTTPS"; update README links; keep the old
domain redirecting until it lapses.

## Homelab (only if the user decides later) — principles (keep the current security model)
- DNS points at the **private** LAN IP (Cloudflare record **DNS-only / grey cloud** — never proxied, since the IP is private).
- Wildcard certificate via **DNS-01** (Caddy + Cloudflare API token scoped to *Zone → DNS → Edit* for this one zone only).
- Still **no public exposure** and no port forwarding; remote access stays Tailscale-only. (Cloudflare Tunnel would expose services
  publicly — only consider it deliberately, behind Cloudflare Access, as a separate decision.)
- Run old and new domains **side by side** during the switch, then remove the old one.
- `.dev` domains are HSTS-preloaded (HTTPS only) — fine, everything is already HTTPS through Caddy.

## Steps
1. Buy/move the domain; add the zone to Cloudflare; create the scoped API token; store it in the Caddy stack's `.env` (never in git).
2. Rebuild the Caddy image with the `caddy-dns/cloudflare` module (today's image `caddy-duckdns:local` has the DuckDNS module).
3. DNS records: `A *.home.<domain>` (or `*.<domain>`) → `192.168.4.38`, DNS-only. Replace the DuckDNS LAN-IP pin timer
   (`/etc/systemd/system/duckdns-pin-lan.{service,timer}`) with a Cloudflare updater, or better, a static DHCP lease.
4. Caddyfile: add a second site block for the new wildcard with the same routes; validate; reload; test every route with
   `curl --resolve`.
5. Update everything in the inventory below; re-pair phones/apps (see "Clients").
6. After a week without problems: remove the DuckDNS site block, timer and token.

## Clients to update (things outside this repo)
- **Immich phone app** server URL (`photos.…`) — keep the old domain working until every phone is switched.
- **OpenCode phone pairing** — re-run `opencode pair --url https://opencode.<new-domain>` and re-pair the Pixel.
- **web-orch** — the Caddy route, plus the federation URL saved in the ThinkPad desktop app.
- Moonlight / browser bookmarks (`tv.…`, `stream.…`), the Files app, the dashboard tiles, KRdp docs.
- **GitHub Pages** (if `junguyen.me` is the one expiring): update `CNAME` in `Diraclol.github.io`, the Pages custom-domain setting
  (`gh api -X PUT repos/Diraclol/Diraclol.github.io/pages -f cname=<new>`), DNS CNAME → `diraclol.github.io`, re-enable "Enforce HTTPS",
  and the links in its README.

## Inventory of references (regenerate before migrating — new services add more)
```
grep -rIl 'fx504\.duckdns\.org' ~/.config/opencode /var/mnt/storage/docker/stacks --exclude-dir=data --exclude-dir=_archive_* ; \
git -C ~/homelab grep -l 'fx504.duckdns.org' ; grep -rIl 'junguyen\.me' ~/Diraclol.github.io ~/Projects
```
Snapshot on 2026-12-06 (live config only; archives/backups excluded):
- Caddy: `/var/mnt/storage/docker/stacks/caddy/Caddyfile` (+ repo copy `stacks/caddy/Caddyfile`)
- Dashboard: `/var/mnt/storage/docker/stacks/homepage/config/services.yaml` (+ repo copy, which uses `example.duckdns.org`)
- Files app: `/var/mnt/storage/docker/stacks/files/{compose.yaml,config.yaml}` (+ repo copies)
- DuckDNS pin: `/etc/systemd/system/duckdns-pin-lan.{service,timer}` (needs sudo to change)
- OpenCode: `~/.config/opencode/AGENTS.md`, `~/.config/opencode/skills/fx504-expose-service/SKILL.md`
- Docs/tasks: `docs/STATE.md`, `docs/INCIDENTS.md`, `docs/FILES-QUANTUM.md`, `docs/TOOLCALL-TEST.md`, `docs/tasks/001-dashboard-migration.md`
- Pages: `Diraclol.github.io/CNAME`, `Diraclol.github.io/README.md`
- Coming soon (being built today): web-orch route `web.…`, OpenCode phone route `opencode.…`, KRdp/remote-desktop docs.

## Maybe, later: public access through a tunnel (not decided)
The user may later publish an app (e.g. the website or web-orch) through **OpenTunnel** (https://opentunnel.xyz/) — note that OpenCode's
`opencode pair --remote` also mentions "OpenTunnel" (possibly the same service; verify). Alternative: Cloudflare Tunnel + Cloudflare Access.
This would be the first deliberate public exposure, so before doing it:
- Expose **one specific app**, never the whole homelab, and never the OpenCode server, Immich admin, the Files app, Dockge or Cockpit.
- Require strong auth in front of it (the app's own login + the tunnel provider's access controls), rate limiting, and logging.
- Keep everything else private (Tailscale-only); document what is public in STATE.md.
- No agent enables a tunnel or `opencode pair --remote` on its own — only on the user's explicit request.

## Rule for anything new until then
Don't hard-code the domain in application code — keep it in config (Caddyfile, compose `.env`, app settings) so this migration stays a
config change.
