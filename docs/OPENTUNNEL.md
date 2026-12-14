# OpenTunnel evaluation (2026-12-14)

Read-only review of https://opentunnel.xyz and https://github.com/anomalyco/opentunnel (by Anomaly, the OpenCode
company). Install script not run.

## What it is
- "Blind" TLS tunnel: TLS is terminated on our machine; the relay routes by SNI and forwards ciphertext.
- Wildcard cert per tunnel (`<route>.<id>.opentunnel.xyz`). The tunnel hostname appears in Certificate
  Transparency logs; route names don't, but they are "private, not secret".
- Anomaly controls DNS for `opentunnel.xyz`, so it could in principle obtain another cert for our hostname. That
  would show in CT logs: "the relay can't read your traffic" is auditable, not cryptographically enforced.
- Client, SDK and server are MIT. The server is self-hostable (own domain, DNS-01 API, MySQL).
- Free, no account. Limits: 30 tunnels/hour per IP, 128 routes per tunnel, 256 connections per bridge. No terms,
  privacy page, SLA or bandwidth cap published. HTTP/1.1 only, TCP 443 only.
- No custom domains on the hosted relay (issue #67 open), so `runs-on.dev` needs a self-hosted server.
- User-level install (`~/.local/bin`) and a systemd `--user` unit: no root, fits Bazzite.
- No built-in auth. Tunneled requests arrive from loopback with visitor-controlled Host and X-Forwarded-* headers,
  so "localhost is trusted" checks are bypassed.
- Very new: v0.1.0 on 2026-10-07, v0.7.0 on 2026-11-24. A 9-hour EU outage on 2026-12-09; some open
  reliability bugs.

## Decision guidance
- Default stays **Tailscale**; the rules "no tunnels for homelab services" and "never expose Immich" stand.
- Reasonable uses: `opencode pair --remote` from the phone without Tailscale (built in, end-to-end encrypted, gated
  by the OpenCode server password), and short-lived demos of small side apps that have their own auth.
- Cloudflare Tunnel is the better fit if a custom domain (`runs-on.dev`), HTTP/2 or SSO without writing auth
  (Cloudflare Access) is needed; Cloudflare then sees plaintext.
- Mandatory safeguards if used: route to the app's own port, never to Caddy; every routed service enforces its own
  auth; never tunnel Immich, Homarr, Caddy, LLM APIs (FreeLLMAPI, web-orch, llama-swap) or databases; one profile with
  an explicit route list; `opentunnel down` when not in use; don't rely on it for anything critical.
