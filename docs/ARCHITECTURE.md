# Architecture

## Host

| | |
|---|---|
| Hardware | Asus TUF FX504GD laptop · i5-8300H (4c/8t) · 24 GB RAM · GTX 1050 2 GB + Intel UHD 630 |
| OS | Bazzite (immutable Fedora, rpm-ostree), NVIDIA image; Docker layered on top |
| Storage | 236 GB NVMe for the OS · 1 TB SATA at `/var/mnt/storage` for all data |
| Stacks | `/var/mnt/storage/docker/stacks/<name>/compose.yaml`, mirrored (without secrets) in `stacks/` |

The base system is a read-only image: a bad update is one `rpm-ostree rollback` away, and a known-good deployment
stays pinned. All state lives on the data disk.

## Names and TLS

- `fx504.duckdns.org` and `*.fx504.duckdns.org` resolve to the host's **private** LAN address. Off the LAN and off
  the tailnet the names point somewhere unreachable, which is the point.
- Caddy (custom build with the DuckDNS DNS plugin) holds one wildcard Let's Encrypt certificate obtained through the
  **DNS-01** challenge. No inbound port 80/443 from the internet is ever needed.
- Each DNS-01 challenge also resets the DuckDNS A record to the public IP, so `duckdns-pin-lan.timer` re-pins the LAN
  IP every 15 minutes (INCIDENTS 2026-10-17).
- Every service gets its own hostname; the bare domain redirects to the dashboard.

| Hostname | Service | Upstream |
|---|---|---|
| `home.` | Homarr dashboard | `127.0.0.1:7575` |
| `photos.` | Immich | `127.0.0.1:2283` |
| `files.` | FileBrowser Quantum | `127.0.0.1:8086` |
| `llm.` | FreeLLMAPI | `127.0.0.1:8082` |
| `web.` | web-orch | `127.0.0.1:8095` |
| `opencode.` | OpenCode server (LAN/tailnet clients only) | `127.0.0.1:4096` |
| `dockge.` | Dockge | `127.0.0.1:5001` |
| `glances.` | Glances | `127.0.0.1:61208` |
| `tv.` | Moonlight Web | `127.0.0.1:8080` |
| `sparky.` | Sparky (personal lifting/bodyweight coach, own login) | `127.0.0.1:8097` |
| `stream.` | Sunshine web UI | `127.0.0.1:47990` |
| `status.` | Gatus uptime page | `127.0.0.1:8087` |
| `ntfy.` | ntfy push alerts (LAN/tailnet clients only) | `127.0.0.1:8088` |

Every published container port binds `127.0.0.1`, so only Caddy (host network) reaches the services and nothing
bypasses the proxy.

## Remote access

Tailscale with a `/32` subnet route that advertises **only this host**, not the home network. Clients using the
tailnet's DNS resolve the same names to the same private address and get the same certificate, so URLs are identical
at home and away. RDP (KRdp) listens on the home LAN and Tailscale (not forwarded to the internet). Details: [REMOTE-DESKTOP.md](REMOTE-DESKTOP.md).

## Local LLMs

`llamaswap` runs three llama.cpp slots on `127.0.0.1:8090`, one model on the GTX 1050 at a time
([stacks/llamaswap](../stacks/llamaswap/README.md), [MODEL-LAB.md](MODEL-LAB.md)). FreeLLMAPI routes free cloud
tiers. web-orch (Rust, separate repo `Diraclol/Web`) routes requests across local models, OpenCode Zen and
FreeLLMAPI with failover. OpenCode runs as a user service: [OPENCODE.md](OPENCODE.md).

The Intel iGPU is reserved for video encoding (Sunshine, KRdp); Immich machine learning runs on the CPU.

## Streaming

Sunshine captures the laptop panel, which the TV mirrors. Moonlight Web serves a browser client, so a guest can
drive the TV with no app install. It runs with `network_mode: host` because WebRTC ICE needs the real interface.
Guests use a restricted account with browser auto-login; it is reachable only on the LAN and the tailnet.

## Host units

| Unit | Purpose |
|---|---|
| `battery-threshold.service` | caps charging at 80 % (`BAT1`), re-applied at boot |
| `duckdns-pin-lan.timer` | keeps the DuckDNS A record on the LAN IP |
| `sunshine-healthcheck.timer` (user) | restarts Sunshine when its ports or API are dead, or after driver updates when idle |
| `files-deny-hidden.timer` (user) | re-applies Files' deny rules for new dot-paths every minute |
| `opencode-serve.service` (user) | OpenCode server on `127.0.0.1:4096` |

Copies and install notes: [systemd/](../systemd/README.md).

## Deliberately not here

- No public exposure and no port forwarding. Anything that ever goes public gets its own auth design first
  ([DOMAIN-MIGRATION.md](DOMAIN-MIGRATION.md)).
- No VLANs: the router isn't mine. Loopback binding and the firewall are the interim controls.
- No photo backup (accepted risk, owner's decision).

## Retired services (2026-12-16)

Web-Orch (`web.`, :8095), FreeLLMAPI (`llm.`, :8082) and OpenCode (`opencode.`, :4096) were retired. LLM routing
is now handled by OmniRoute (`omniroute.`, :20128) plus Claude Code and T3. Stack dirs left in place with a
`RETIRED.md` marker; full archives (stack dirs, opencode config + data) in
`/var/mnt/storage/archive/2026-12-16-phase11/`. No `rm`, no `down -v`, no image or volume removal.
