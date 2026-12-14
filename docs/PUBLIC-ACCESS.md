# Public access without Tailscale: options (researched 2026-12-14)

Goal under consideration: reach Immich (and later a personal tracking app API) from outside the home network
without Tailscale. **Not decided.** Current rule stays: no public exposure of homelab services, never Immich.

## Proxy: keep Caddy
- A reverse proxy does TLS, routing, headers and limits. It does not make anything reachable from the internet.
- nginx would add nothing here. Its new native ACME module (`ngx_http_acme_module`) has no DNS-01, so no wildcard
  certs; its config is more verbose; it had about 43 security advisories in 2026. Caddy already has the DuckDNS
  DNS-01 wildcard, `forward_auth`, and rate limiting/CrowdSec as plugins. Keep any proxy updated.
- Forks: freenginx (2024, security-advisory dispute with F5) and Angie (has DNS-01 ACME). Kubernetes ingress-nginx
  retired in March 2026 (irrelevant for Compose).

## Ways in
| Path | Notes |
|---|---|
| Router port-forward 443 → Caddy | Cleanest, no third party, no upload limits. Check CGNAT first: router WAN IP in 100.64.0.0/10 means it won't work. Confirm the ISP allows inbound 443. Every Caddy hostname becomes reachable unless gated. |
| Tailscale Funnel | Works behind CGNAT; `*.ts.net` names only; ports 443/8443/10000; beta; bandwidth limits. |
| Cloudflare Tunnel + Access | Poor fit for Immich: Free plan caps request bodies at 100 MB (video uploads fail), media terms, and the Access login page breaks the mobile app (service tokens are the workaround for apps). |
| OpenTunnel | See [OPENTUNNEL.md](OPENTUNNEL.md): no auth, no custom domain, very new. |

Tunnel pitfall: tunnels deliver traffic from 127.0.0.1, so any "LAN-only" rule that trusts local or private ranges
lets internet traffic through.

## Immich specifics (Immich docs)
- Never forward port 2283 directly ("severe security vulnerabilities cannot be ruled out").
- Needs its own hostname at the root (no sub-path), large uploads (`request_body max_size`) and long timeouts.
- No native 2FA/TOTP. Supports OIDC, and the mobile app handles it. Password login can be disabled.
- Forward-auth login pages (Authelia, Cloudflare Access) break the mobile app; custom proxy headers are
  experimental; mTLS has open bugs.
- An exposed Immich with a flaw leaks everything: every photo, GPS metadata, face data.

## If it is ever done
1. Check CGNAT. No CGNAT: port-forward 443 to Caddy. CGNAT: Tailscale Funnel.
2. Make only the chosen hostname public, on a separate public name. Gate every other `*.fx504` route with a remote-IP
   matcher (include Tailscale's 100.64.0.0/10, which `private_ranges` does not cover).
3. Immich login through OIDC (Pocket ID with passkeys, or Authelia/Authentik as the identity provider); disable
   password login.
4. Caddy plugins: CrowdSec bouncer and rate limiting; alert on auth failures; update Immich and Caddy promptly.
5. Future app API: second public hostname, per-device revocable tokens (stored hashed), rate and size limits, no
   localhost-trust logic.
