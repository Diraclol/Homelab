# State

What runs on fx504 right now. Design: [ARCHITECTURE.md](ARCHITECTURE.md). Open items: [BACKLOG.md](BACKLOG.md).
After changing a live stack, mirror it into `stacks/` and add one line to the changelog below.

## Host

| | |
|---|---|
| OS | Bazzite 45.20261207 (kernel 6.18.64, NVIDIA 580.196.11), 45.20261105 pinned for rollback |
| Docker | 29.10.1, layered; data root on `/var/mnt/storage/docker/data` |
| Stacks | `/var/mnt/storage/docker/stacks/` |
| Network | LAN `192.168.4.38`, Tailscale `/32` route for this host only; [Immich via Funnel](IMMICH-REMOTE-ACCESS.md) |
| Other devices | ThinkPad T14 (Windows), Pixel 8a |

## Services

20 containers in 14 Compose stacks.

| Stack | Image | URL |
|---|---|---|
| caddy | `caddy-duckdns:local` (Caddy 2.11.9 + duckdns v0.5.0) | all `*.fx504.duckdns.org` |
| homarr | `homarr:v2.17.1` | `home.` |
| immich | server + ML `v4.0.1`, Postgres 14 (VectorChord), Valkey 9 | `photos.` |
| files | `gtstef/filebrowser:2.1.1-stable` | `files.` |
| llamaswap | `llama-swap:unified-cuda` + keeper | `127.0.0.1:8090` (no route) |
| omniroute | `cheaperinference/omniroute:3.8.56@sha256:8ec9...` + `redis:8.12.2-alpine` | `omniroute.` (`127.0.0.1:20128/20132`) |
| sparky | `sparky:local` (built from `Diraclol/Sparky`) | `sparky.` (`127.0.0.1:8097`) |
| dockge | `louislam/dockge:1` | `dockge.` |
| glances | `glances:ubuntu-4.5.11-full` | `glances.` |
| moonlight-web | `moonlight-web-stream:v3.1.1` | `tv.` |
| gatus | `twinproduction/gatus:v5.38.0` (host net, 96 MB cap), alerts to ntfy | `status.` (`127.0.0.1:8087`) |
| ntfy | `binwiederhier/ntfy:v2.39.0` (deny-all auth, 64 MB cap) | `ntfy.` (`127.0.0.1:8088`, LAN/tailnet only) |
| wud | `getwud/wud:9.11.0` (watch only, 256 MB cap) | no route (Homarr reaches `wud:3000`) |
| socket-proxy | `wollomatic/socket-proxy:1.14.0` ×2 (GET-only, 32 MB cap each) | internal networks only |

Outside Docker: Sunshine (flatpak, `stream.`), KRdp (LAN and Tailscale). `stacks/llamacpp` is stopped and kept as the rollback for llamaswap.

Local LLM slots on llamaswap: `local` (Qwen3.5-4B, resident), `local-fast` (MiniCPM5-2B), `local-deep`
(Qwen3.6-35B-A3B, on demand). See [MODEL-LAB.md](MODEL-LAB.md).

## Known limits

- One stream at a time on Sunshine; no clipboard sync for browser guests.
- Sunshine misses some connections until the upstream portal fix reaches Flathub stable ([REMOTE-DESKTOP.md](REMOTE-DESKTOP.md)).
- The battery reads 100 % for days at a time; the 80 % cap stops charging, it doesn't drain.
- No photo backup (accepted risk). Configs and app databases: nightly archive on the NVMe only (same machine).
- Alerts are dashboard-only (Gatus `status.`, Homarr Alerts widget); nothing pushes to the phone (2026-12-14).

## Changelog

[2026 changes and rollback references](archive/CHANGELOG-2026.md)

| Date | Change |
|---|---|
| 2027-01-01 | [Immich Funnel](IMMICH-REMOTE-ACCESS.md) enabled. Phone access confirmed. |
