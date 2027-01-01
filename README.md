# Homelab

Self-hosted services on one repurposed laptop (Asus TUF FX504: i5-8300H, 24 GB RAM, GTX 1050) running Bazzite, an
immutable Fedora-based OS. 20 containers in 14 Docker Compose stacks, every web service on its own HTTPS hostname with a
wildcard Let's Encrypt certificate, reachable from anywhere over Tailscale and from nowhere else.

![Homarr dashboard](docs/img/homelab-dashboard.jpg)

<details>
<summary>More screenshots: Glances, Immich, Moonlight, Files, OmniRoute</summary>

![Glances host monitoring](docs/img/homelab-glances.jpg)
![Immich photo library](docs/img/homelab-immich.jpg)
![Moonlight Web streaming the desktop](docs/img/homelab-moonlight.jpg)
![FileBrowser Quantum](docs/img/homelab-files.jpg)
![OmniRoute provider topology](docs/img/homelab-omniroute.jpg)

</details>

## What runs

Hostnames are `<name>.fx504.duckdns.org`.

| Group | Stack | Service | Purpose | Hostname |
|---|---|---|---|---|
| Edge | `caddy` | Caddy (custom build) | Reverse proxy, wildcard TLS via DNS-01 | all |
| Apps | `homarr` | Homarr | Dashboard with live status | `home` |
| | `immich` | Immich + Postgres + Valkey + ML | Photo library | `photos` |
| | `files` | FileBrowser Quantum | File manager with indexed search | `files` |
| | `sparky` | Sparky | Personal lifting and bodyweight coach | `sparky` |
| | `moonlight-web` | Moonlight Web (Sunshine on the host) | Game and desktop streaming to a browser or the TV | `tv` |
| LLMs | `llamaswap` | llama-swap + llama.cpp (CUDA) | Three local models, one on the GPU at a time | none |
| | `omniroute` | OmniRoute + Redis | One `/v1` API in front of local and hosted models | `omniroute` |
| Operations | `dockge` | Dockge | Compose stack UI | `dockge` |
| | `glances` | Glances | Host monitoring | `glances` |
| | `gatus` | Gatus | Uptime checks, alerts to ntfy | `status` |
| | `ntfy` | ntfy | Alert hub, shown on the dashboard | `ntfy` |
| | `wud` | What's Up Docker | Lists newer images (watch only) | none |
| | `socket-proxy` | socket-proxy (wollomatic) ×2 | Read-only Docker API for Homarr and WUD | none |

`stacks/llamacpp` is a 15th directory: the stopped predecessor of `llamaswap`, kept for rollback.

Also on the host: a nightly config + database backup to the NVMe ([RECOVERY](docs/RECOVERY.md#config-backup)) and KRdp (Windows Remote Desktop, LAN and Tailscale).

## Design

DNS for the whole domain points at a **private** LAN address, so the hostnames only resolve to something reachable
on the LAN or over the tailnet. Caddy gets one wildcard certificate through the DNS-01 challenge, so no inbound port
is ever opened. Tailscale advertises a `/32` route for just this host, so the same names and certificate work at home
and away. Container ports bind to loopback. [Immich](docs/IMMICH-REMOTE-ACCESS.md) also has a
public HTTPS route through Tailscale Funnel directly to its loopback port. Caddy stays private.
Neither route requires router port forwarding.

## Docs

Start with [ARCHITECTURE](docs/ARCHITECTURE.md) for the design and [INCIDENTS](docs/INCIDENTS.md) for the
problems. The full index, grouped by purpose, is [docs/README.md](docs/README.md).

| Doc | What it covers |
|---|---|
| [ARCHITECTURE](docs/ARCHITECTURE.md) | Host, names and TLS, remote access, hostnames and ports |
| [STATE](docs/STATE.md) | What runs right now, with versions, plus a changelog |
| [DECISIONS](docs/DECISIONS.md) | Why things are the way they are |
| [INCIDENTS](docs/INCIDENTS.md) | Every problem: symptom → cause → fix → rule |
| [RECOVERY](docs/RECOVERY.md) | Quick checks, known non-problems, disaster recovery |
| [UPDATES](docs/UPDATES.md) | How to update safely and roll back |
| [BACKLOG](docs/BACKLOG.md) | Parked work |

## Highlights from the incident log

- **Local LLMs ran on the CPU for six weeks.** The container never saw the GPU; one compose line fixed it, ~10x faster.
- **Every hostname died at once.** Each DNS-01 challenge also reset the DuckDNS record to the public IP; a timer now
  re-pins the LAN IP.
- **Streaming worked, but not after a reboot.** Sunshine ran without ever binding its port; a health check now tests
  the socket, not the process.
- **A test model copied `/` into `/tmp`.** It "proved" an empty-variable bug by running it; experiments now
  run in throwaway directories.

## Secrets

No secret is committed. Each `.env` has a `.env.example` with the variable names only. The password manager is the
source of truth; `.env` files on the host are runtime copies.

## Layout

```
stacks/<name>/   compose.yaml, .env.example and config per stack
systemd/         host and user units (battery cap, DNS pin, health checks, backup); retired/ for old ones
tools/           post-reboot health check, undervolt helper
docs/            living docs; model-lab/ for raw results, archive/ for history, img/ for screenshots
```
