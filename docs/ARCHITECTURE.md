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
| `omniroute.` | OmniRoute API + dashboard | `127.0.0.1:20128` (`20132` live view) |
| `dockge.` | Dockge | `127.0.0.1:5001` |
| `glances.` | Glances | `127.0.0.1:61208` |
| `tv.` | Moonlight Web | `127.0.0.1:8080` |
| `sparky.` | Sparky (personal lifting/bodyweight coach, own login) | `127.0.0.1:8097` |
| `stream.` | Sunshine web UI | `127.0.0.1:47990` |
| `status.` | Gatus uptime page | `127.0.0.1:8087` |
| `ntfy.` | ntfy push alerts (LAN/tailnet clients only) | `127.0.0.1:8088` |

The upstreams above listen on loopback. Caddy handles private HTTPS.
[Immich](IMMICH-REMOTE-ACCESS.md) also accepts public requests through a separate Funnel
that forwards directly to `127.0.0.1:2283`.

## Remote access

Tailscale with a `/32` subnet route that advertises **only this host**, not the home network. Clients using the
tailnet's DNS resolve the same names to the same private address and get the same certificate, so URLs are identical
at home and away. RDP (KRdp) listens on the home LAN and Tailscale (not forwarded to the internet). Details: [REMOTE-DESKTOP.md](REMOTE-DESKTOP.md).

## Local LLMs

`llamaswap` runs three llama.cpp slots on `127.0.0.1:8090`, one model on the GTX 1050 at a time
([stacks/llamaswap](../stacks/llamaswap/README.md), [MODEL-LAB.md](MODEL-LAB.md)). OmniRoute (`omniroute.`, :20128)
reaches llama-swap over the shared `llamaswap_default` Docker network; its dashboard live view is on :20132.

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
| `homelab-config-backup.timer` (user) | nightly config and database backup to the NVMe ([RECOVERY.md](RECOVERY.md#config-backup)) |

Copies and install notes: [systemd/](../systemd/README.md).

## Deliberately not here

- No router port forwarding. Each public route requires [owner approval](DECISIONS.md#network).
- No VLANs: the router isn't mine. Loopback binding and the firewall are the interim controls.
- No photo backup (accepted risk, owner's decision).

## Retired services (2026-12-16)

Web-Orch (`web.`, :8095), FreeLLMAPI (`llm.`, :8082) and OpenCode (`opencode.`, :4096). OmniRoute now does the LLM
routing; Claude Code and T3 do the agent work. The old stack directories stay on the host with a `RETIRED.md` marker,
and full archives are in `/var/mnt/storage/archive/2026-12-16-phase11/`. No volumes or images were deleted.
