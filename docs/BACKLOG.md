# Backlog

Parked on purpose. Nothing starts without the owner saying so.

## B1: homelab domain `*.fx504.duckdns.org` → `runs-on.dev`

Plan and rules: [DOMAIN-MIGRATION.md](DOMAIN-MIGRATION.md). Short version: DNS host with a scoped API token, Caddy
rebuilt with the matching DNS module, DNS stays private (LAN IP, DNS-only), both domains side by side while clients
move, then DuckDNS is retired. Publishing a single app through a tunnel (maybe OpenTunnel) is a separate decision
with its own checklist; no agent enables a tunnel on its own.

## B2: phone messages and approvals without Tailscale

Status, Gatus alerts and OpenCode approval requests (Allow once / Deny buttons) through a chat bot, so the phone
needs no Tailscale when away. Outbound-only (the bot polls the chat service), so nothing is exposed to the internet.
Candidates: a Discord bot (DMs + buttons) or a Telegram bot (simplest setup); both only listen to the owner's
account, approvals expire after a few minutes, token stored with the other secrets. Ruled out: WhatsApp (official
API needs an inbound webhook; unofficial libraries break the ToS) and SMS (paid, inbound webhook). ntfy.sh is alerts
only. Bridge: OpenCode `/api/event` + `/api/session/*/permission/*/reply`, plus the existing phone forms.

## Other parked items

- **moonlight-web v2.10.0 → v3.x**: optional (TV hardware decode above 720p); pairing is the fragile part, so it gets
  its own window and a backup of `server/` first.
- **Immich stats on the dashboard**: needs an Immich API key with `user.read`, created by the owner.
- **Sunshine**: nothing to do; the portal fix arrives with the next stable Flathub release and the health check
  restarts Sunshine onto it when idle. Optionally report the moonlight-web pairing findings upstream.
- **Energy-metering smart plug**: real wattage numbers and a remote power-cycle as a last resort.
- **VLANs**: when there is a router I control. The LAN IP is hard-coded in DuckDNS, Sunshine CSRF origins,
  moonlight-web's NAT host, the Tailscale route and bookmarks, so migrate those first.
- **Security test of the homelab** (e.g. an AI pentest tool pointed only at systems I own): a free weekend.

## Tracked in other repos

- Personal website → Cloudflare: `Diraclol/Diraclol.github.io` → `BACKLOG.md`.
- web-orch public release: `Diraclol/Web` → `docs/PUBLIC-RELEASE.md`.
