# Immich remote access without a VPN (backlog B7, brief written 2026-12-16)

**Update 2027-01-01.** The owner approved the [Immich-only Funnel exception](DECISIONS.md#network).
Funnel was started with `sudo tailscale funnel --bg --https=443 http://127.0.0.1:2283`.
Use the HTTPS root printed by `tailscale funnel status` in the mobile app. Keep
`https://photos.fx504.duckdns.org` as the home Wi-Fi URL. Never proxy to the shared Caddy site.

The owner confirmed the phone is using Funnel. With Tailscale off on a separate client,
HTTPS, mobile discovery, server ping and the anonymous account check all passed.

To repeat the checks, turn off Tailscale on the client. Check `/.well-known/immich` for the API path,
`/api/server/ping` for pong and `/api/users/me` for HTTP 401 without credentials.
From the phone, test a synthetic photo and a video over 100 MB over cellular and confirm
background backup completes. Check the hostname on newly created share links before sending.

The December research brief below is historical. Other public endpoints remain unapproved.

## Goal

Immich should behave like a normal cloud photo service while staying self-hosted on fx504. Without connecting
Tailscale first, the owner wants to:
- back up photos and videos automatically;
- browse the library and download originals;
- share photos and albums with other people;
- use it from the ThinkPad and the phone, including on mobile data while travelling.

The solution should be free or cheap, secure, reliable and low-maintenance.

Preferred outcome, in order of importance:
1. No VPN for ordinary use.
2. Reliable native mobile backups, including large videos.
3. Secure sharing.
4. Minimal extra infrastructure.
5. No recurring costs without approval.
6. No inbound router ports if reasonably achievable.

If these conflict, explain the trade-offs and the owner chooses which to relax.

## Already known (verify again when the task runs)

**From earlier homelab research (2026-12-14)**
- [PUBLIC-ACCESS.md](PUBLIC-ACCESS.md): ways in, Immich specifics, keep Caddy, Tailscale Funnel design (on hold).
- [OPENTUNNEL.md](OPENTUNNEL.md): a "blind" TLS tunnel. TLS terminates at home and the relay forwards ciphertext by
  SNI. This bears directly on the TLS-termination question below.
- [DOMAIN-MIGRATION.md](DOMAIN-MIGRATION.md) / backlog B1: own domain instead of DuckDNS.

**Observed 2026-12-16 (read-only)**
- Immich server and ML **v3.4.2**.
- Caddy listens on 80/443 with the DuckDNS DNS-01 wildcard.
- Tailscale advertises `192.168.4.38/32`.
- The public egress address is not in the CGNAT range. The router's WAN address still has to be compared to rule
  out carrier NAT.

**Owner's preliminary findings (to verify)**
- **Cloudflare Tunnel:**
  - Public HTTPS with no inbound ports, and the origin IP stays hidden.
  - The documented **100 MB request limit** on the free plan affects Immich uploads. A proxy behind Cloudflare does
    not lift it.
  - Extra auth layers can break the native apps.
  - TLS terminates at Cloudflare.
- **Pangolin:**
  - Outbound tunnels and public HTTPS with no client VPN.
  - Cloud Basic is advertised as free for 5 users / 5 sites, and its proxy traffic is throttled.
  - It can also be self-hosted on a VPS, where bandwidth is set by the VPS provider.
  - Native Immich auth, upload limits, background backups and media performance all need validation.
- **Immich Public Proxy:**
  - A separate public interface for sharing, which reduces exposure of the main app.
  - v4.2.0 added chunked uploads for its *visitor upload* feature. That says nothing about native mobile backups.
  - Compatibility with Immich v4.0.1 must be checked.
- **Direct reverse proxy:**
  - Immich officially supports Caddy, Nginx, Traefik and others.
  - It avoids Cloudflare's size limit.
  - It needs a reachable public endpoint, DNS, trusted certificates and hardening.
- **Automatic URL switching:**
  - The Immich app can switch between local and external URLs, so local backups could go direct while remote
    browsing uses a tunnel.
  - Reliability and authentication issues have been reported, so test rather than assume.

## Phase 1: discovery (read-only)

Determine the following:
- Immich version and compose config.
- Reverse proxies, domains and DNS, plus any existing Cloudflare config.
- Tailscale config.
- Immich auth methods (password, OAuth, registration settings).
- Public IPv4, CGNAT status, IPv6, router port-forward capability, upload bandwidth.
- Existing backup and monitoring.

**Do not open** photos, media, database contents or credentials. Use compose files, Caddyfile, `docker ps`, the
Immich version endpoint, router UI screenshots supplied by the owner, and speed tests.

## Phase 2: candidates

Evaluate in this order. Re-rank if the evidence supports it.

| | Candidate | Key questions |
|---|---|---|
| A | **Pangolin Cloud** (free tier) | Free-tier limits, domain needs, max request/upload size, throttling, media policy, native Android/iOS app login with Immich's own auth (no browser-only SSO step), background backup, >1 GB videos, sharing, privacy (where TLS terminates), reliability |
| B | **Cloudflare Tunnel + local direct access** | Remote browse/download/share; uploads >100 MB fail remotely; split-horizon DNS + Immich URL switching so backups go direct at home; trusted certs locally and externally; cache bypass for private media; Cloudflare terms on serving media |
| C | **Direct HTTPS with Caddy** (port-forward 443) | Public IP / CGNAT, dynamic DNS (DuckDNS today), domain, Let's Encrypt, router + firewalld changes, performance, exposure, origin IP visible, maintenance. **Never** forward Immich's own port (2283) |
| D | **Self-hosted Pangolin or VPS reverse proxy** over an outbound tunnel | Free/cheap VPS options, domain cost, egress limits, upload speed, privacy, app compatibility, upkeep, hardening |
| E | **OpenTunnel** (see OPENTUNNEL.md) | Blind TLS (TLS terminates at home), limits, upload size, reliability, trust in the relay operator's DNS |
| F | **Tailscale Funnel** (design on hold in PUBLIC-ACCESS.md) | Upload size and bandwidth limits, where TLS terminates, hostname format, mobile app behaviour |
| + | **Immich Public Proxy** (complement, not a backup path) | Isolates sharing from the main app; password-protected, expiring links; downloads; visitor uploads; respects Immich permissions; less exposure |

## Phase 3: security requirements

- Trusted HTTPS only.
- No unrelated Docker services, databases or admin interfaces exposed.
- Immich auth and authorization preserved; public registration off.
- Login rate limiting.
- No caching of private media by any intermediary.
- Sharing isolated where practical.
- Tokens and credentials protected.
- An update and patch plan, with monitoring (Gatus/Healthchecks) and rollback.
- Tailscale stays as an independent private fallback.

**State, for every candidate:**
- where TLS terminates;
- which third parties could see decrypted traffic.

An encrypted tunnel is not automatically confidential from its operator.

Never weaken authentication just to make the native app work.

## Phase 4: validation (synthetic media, isolated test setup where practical)

1. App login.
2. Browser login.
3. Photo upload.
4. Video >100 MB.
5. Video >500 MB.
6. Video >1 GB.
7. Background backup on Wi-Fi.
8. Background backup on cellular.
9. Interrupted-upload recovery.
10. Original-quality download.
11. Video playback.
12. Public album share.
13. Password-protected and expiring links.
14. Unauthorized access rejected.
15. Local↔external URL switching.
16. Recovery after a homelab reboot.
17. Tailscale fallback.
18. No unintended public exposure (external port scan of the WAN IP and DNS names).

Separate network failures from the phone OS's background-scheduling limits. Record actual results, not
expectations.

## Phase 5: recommendation

Produce a matrix covering:
- initial and recurring cost;
- domain needs and extra infrastructure;
- native app compatibility and max upload size;
- upload/download performance and backup reliability;
- sharing, security and privacy;
- maintenance;
- CGNAT compatibility;
- recovery and fallback.

Recommend the simplest option that meets the goal. If none meets all of it, present the trade-offs for the owner's
decision.

Also present:
- the implementation steps;
- costs;
- security implications;
- the validation plan;
- the rollback plan.

Record the decision in DECISIONS.md, because it changes the "never Immich" rule.

## Agent rules for this task

- The homelab agent has **no access** to the photo library, media, database or metadata. Its sources are:
  - configs it is allowed to read (the Homelab repo);
  - sanitized diagnostics;
  - official documentation;
  - synthetic test files.
- No personal media or sensitive data goes to external AI providers.
- Not allowed without explicit approval:
  - modify Immich;
  - install services;
  - buy a domain;
  - provision a VPS;
  - open router ports;
  - create public endpoints;
  - change firewall rules;
  - change authentication settings.

## References

- Immich remote access: https://docs.immich.app/guides/remote-access/
- Immich reverse proxy: https://docs.immich.app/administration/reverse-proxy/
- Immich FAQ: https://docs.immich.app/FAQ/
- Pangolin docs: https://docs.pangolin.net/ · homelab: https://pangolin.net/homelab · FAQ: https://pangolin.net/faq
- Immich Public Proxy: https://github.com/alangrainger/immich-public-proxy
