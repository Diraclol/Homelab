# Homelab

Self-hosted services on one repurposed laptop (Asus TUF FX504: i5-8300H, 24 GB RAM, GTX 1050) running Bazzite, an
immutable Fedora-based OS. 19 containers in 14 Docker Compose stacks, every service on its own HTTPS hostname with a
wildcard Let's Encrypt certificate, reachable from anywhere over Tailscale and from nowhere else.

![Homarr Dashboard](docs/img/homelab-dashboard.jpg)
![Glances Monitoring](docs/img/homelab-glances.jpg)
![Immich Photos](docs/img/homelab-immich.jpg)
![Moonlight Streaming](docs/img/homelab-moonlight.jpg)
![Files](docs/img/homelab-files.jpg)
![web-orch](docs/img/homelab-weborch.jpg)

## What runs

| Stack | Service | Purpose |
|---|---|---|
| `caddy` | Caddy (custom build) | Reverse proxy, wildcard TLS via DNS-01 |
| `homarr` | Homarr | Dashboard with live status |
| `immich` | Immich + Postgres + Valkey + ML | Photo library |
| `files` | FileBrowser Quantum | File manager with indexed search |
| `llamaswap` | llama-swap + llama.cpp (CUDA) | Three local LLMs, one loaded on the GPU at a time |
| `freellmapi` | FreeLLMAPI | Gateway to free-tier cloud LLMs |
| `web-orch` | web-orch (Rust) | LLM orchestrator: routes across local and cloud models with failover |
| `moonlight-web` | Moonlight Web + Sunshine | Game and desktop streaming to a browser or the TV |
| `dockge` | Dockge | Compose stack UI |
| `glances` | Glances | Host monitoring |
| `gatus` | Gatus | Uptime checks for every route (`status.`), alerts to ntfy |
| `ntfy` | ntfy | Alert hub (`ntfy.`): down/recovered alerts and backup failures, shown in the Homarr Alerts widget (dashboard only) |
| `wud` | What's Up Docker | Shows which containers have newer images (watch only) |
| `socket-proxy` | socket-proxy (wollomatic) | Read-only Docker API for Homarr and WUD; no host port |

Also on the host: a nightly config + database backup to the NVMe ([RECOVERY](docs/RECOVERY.md#config-backup)), OpenCode (AI coding agent, user service, phone approvals; default model the local Qwen3.6-35B) and
KRdp (Windows Remote Desktop over Tailscale).

## Design

DNS for the whole domain points at a **private** LAN address, so the hostnames only resolve to something reachable
on the LAN or over the tailnet. Caddy gets one wildcard certificate through the DNS-01 challenge, so no inbound port
is ever opened. Tailscale advertises a `/32` route for just this host, so the same names and certificate work at home
and away. Every container port binds to loopback; only Caddy reaches them. No port forwarding, no public exposure.

## Docs

| Doc | What it covers |
|---|---|
| [ARCHITECTURE](docs/ARCHITECTURE.md) | Host, names and TLS, remote access, hostnames and ports |
| [STATE](docs/STATE.md) | What runs right now, plus a one-line changelog |
| [DECISIONS](docs/DECISIONS.md) | Why things are the way they are |
| [INCIDENTS](docs/INCIDENTS.md) | Every problem: symptom → cause → fix → rule |
| [RECOVERY](docs/RECOVERY.md) | Quick checks, known non-problems, disaster recovery |
| [UPDATES](docs/UPDATES.md) | How to update safely and roll back |
| [BACKLOG](docs/BACKLOG.md) | Parked work |
| [REMOTE-DESKTOP](docs/REMOTE-DESKTOP.md), [FILES-QUANTUM](docs/FILES-QUANTUM.md), [OPENCODE](docs/OPENCODE.md), [DESKTOP-CONTROL](docs/DESKTOP-CONTROL.md), [MODEL-LAB](docs/MODEL-LAB.md) | Service guides |
| [archive/](docs/archive/README.md) | Dated audits, runbooks and evaluations |

## Highlights from the incident log

- **Local LLMs ran on the CPU for six weeks.** The container never saw the GPU; one compose line fixed it, ~10x faster.
- **Every hostname died at once.** Each DNS-01 challenge also reset the DuckDNS record to the public IP; a timer now
  re-pins the LAN IP.
- **Streaming worked, but not after a reboot.** Sunshine ran without ever binding its port; a health check now tests
  the socket, not the process.
- **A test model copied `/` into `/tmp`.** It "proved" an empty-variable bug by running it; agents now ask before
  destructive commands and experiment in throwaway directories.

## Secrets

No secret is committed. Each `.env` has a `.env.example` with the variable names only. The password manager is the
source of truth; `.env` files on the host are runtime copies.

## Layout

```
stacks/<name>/   compose.yaml, .env.example and config per stack
systemd/         host and user units (battery cap, DNS pin, health checks, OpenCode server)
docs/            the docs above; docs/img/ for screenshots
```
