# Domain plan (backlog, not scheduled)

- **Homelab**: `*.fx504.duckdns.org` may move to `runs-on.dev`. Owner decides when.
- **Website** (GitHub Pages, `junguyen.me`): moving to Cloudflare, tracked in `Diraclol/Diraclol.github.io` → `BACKLOG.md`.

## Rules (keep the current security model)

- DNS points at the **private** LAN IP. With Cloudflare, records are DNS-only (grey cloud), never proxied.
- Wildcard certificate via DNS-01, with an API token scoped to *Zone → DNS → Edit* for that one zone, kept in the
  Caddy stack's `.env`.
- No public exposure, no port forwarding; remote access stays Tailscale-only.
- Run old and new domains side by side, then remove the old one.
- Never hard-code the domain in application code; keep it in config (Caddyfile, `.env`, app settings).

## Steps

1. Buy or move the domain; add the zone; create the scoped token.
2. Rebuild Caddy with `caddy-dns/cloudflare` (today: Caddy 2.11.9 + `caddy-dns/duckdns`).
3. `A *.<domain>` (or `*.home.<domain>`) → `192.168.4.38`, DNS-only. Replace the DuckDNS pin timer with a static
   DHCP lease or a Cloudflare updater.
4. Add a second Caddyfile site block with the same routes; validate; reload; test every route with `curl --resolve`.
5. Update clients: Immich app, OpenCode phone pairing (`opencode pair --url https://opencode.<domain>`), web-orch
   route and the desktop app's federation URL, Moonlight and browser bookmarks, Homarr tiles, Files.
6. After a quiet week: remove the DuckDNS site block, pin timer and token.

Regenerate the list of references first:
```bash
grep -rIl 'fx504\.duckdns\.org' ~/.config/opencode /var/mnt/storage/docker/stacks --exclude-dir=data --exclude-dir='_archive_*'
git -C ~/homelab grep -l 'fx504.duckdns.org'
```

## Maybe later: one public app through a tunnel

OpenTunnel (https://opentunnel.xyz/) or Cloudflare Tunnel + Access, for **one** specific app, never the homelab as a
whole. Never OpenCode, Immich admin, Files or Dockge. Strong auth in front, rate limiting, logging, and a
note in STATE.md of what is public. No agent enables a tunnel or `opencode pair --remote` on its own.

OpenTunnel was evaluated on 2026-12-14: see [OPENTUNNEL.md](OPENTUNNEL.md) (no custom domains on the hosted relay; Tailscale stays the default).
