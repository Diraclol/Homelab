# Homelab

Self-hosted services on one repurposed laptop (Asus TUF FX504: i5-8300H, 24 GB RAM, GTX 1050) running Bazzite, an
immutable Fedora-based OS. The services run on the LAN and over Tailscale. Immich also has a public
HTTPS endpoint through [Funnel](docs/IMMICH-REMOTE-ACCESS.md).

[Service versions](docs/STATE.md) · [Network and ports](docs/ARCHITECTURE.md) · [Recovery](docs/RECOVERY.md) · [All docs](docs/README.md)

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

## Highlights from the [incident log](docs/INCIDENTS.md)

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
