# Recovery and troubleshooting

## Quick checks

```
Containers up?       docker ps --format '{{.Names}}\t{{.Status}}'
Every route?         for h in home photos files omniroute sparky dockge glances tv stream status ntfy; do
                       curl -s -o /dev/null -w "$h %{http_code}\n" --resolve $h.fx504.duckdns.org:443:192.168.4.38 \
                         https://$h.fx504.duckdns.org; done          (200/30x; stream 401 = login)
DNS record right?    dig +short @ns1.duckdns.org fx504.duckdns.org A   → 192.168.4.38
Caddy config ok?     docker exec caddy caddy validate --config /etc/caddy/Caddyfile
Caddy ports?         ss -tln | grep -E ':(80|443) '
GPU in a container?  docker exec llamaswap nvidia-smi
Local LLM slots?     curl -s 127.0.0.1:8090/running
Sunshine up?         ss -tln | grep 47990   (wait 45 s after any restart; ground truth, not the dashboard)
Sunshine serving?    curl -s "http://127.0.0.1:47989/serverinfo?uniqueid=0123456789ABCDEF"   (XML)
Sunshine mTLS?       curl -k -sv https://127.0.0.1:47984/serverinfo 2>&1 | head -25
                     ("Request CERT" then the connection dies = normal, it wants a client cert)
Timers alive?        systemctl --user list-timers; systemctl list-timers duckdns-pin-lan.timer
Last config backup?  ls -lt ~/backups/homelab-configs | head -4; journalctl --user -u homelab-config-backup -n 3
Alerts reach ntfy?   Gatus status page shows the checks; the Homarr "Alerts (ntfy)" widget lists recent alerts
Battery cap?         grep . /sys/class/power_supply/BAT*/charge_control_end_threshold   → 80
Groups intact?       groups        (only the user = the Dockge bulk-update incident)
Disk?                df -h /var/mnt/storage /tmp
Reclaim space?       docker image prune        (NEVER system prune -a)
```

Streaming and RDP: [REMOTE-DESKTOP.md](REMOTE-DESKTOP.md). Past problems and their rules: [INCIDENTS.md](INCIDENTS.md).

## Known non-problems (do not investigate)

```
composefs / at 100% in df              → the read-only immutable root, full by design. Check /var and /var/mnt/storage.
Moonlight low FPS on an idle desktop   → damage-based capture. Judge in a game.
`caddy fmt` "input is not formatted"   → spurious; the config is fine
KDE "limited connectivity"             → cries wolf; verify with ping
SELinux/setroubleshootd transient fails→ cosmetic Fedora noise
hid-playstation DualSense probe errors → harmless on clone controllers
Glances Intel-GPU metric wrong         → unreliable in a container
moonlight-web ICE "missing transport"  → logged during teardown
moonlight-web connect() failed: 111    → IPv6 ::1 tried first
Sunshine "Failed to gain CAP_SYS_ADMIN"→ the flatpak can't do KMS capture; the portal is used
av1_vaapi "No usable encoding profile" → the Gen9 iGPU has no AV1 (av1_mode=0)
Sunshine "not authorized" log lines    → dashboard polling the web UI without credentials
```

A Sunshine SIGTRAP coredump is **not** noise: each one is a failed connection attempt (INCIDENTS 2026-12-06).

## Config backup

`homelab-config-backup.timer` (user unit, 03:30 nightly, `Persistent=true`, nice/idle I/O) runs
`~/.local/bin/homelab-config-backup` (repo copy: [systemd/](../systemd/README.md)). Output on the NVMe:
`~/backups/homelab-configs/homelab-configs-<date>_<time>.tar.zst` + `.sha256` + `.manifest.txt`, mode 600 in a 700
directory, newest 7 kept. About 22 MB and 5-7 s per run. A failure posts to ntfy (`fx504-alerts`).

- **In it:** `/var/mnt/storage/docker/stacks/*` (compose, `.env`, config, app data incl. Caddy certs), `~/.config/opencode`,
  `~/.config/secrets`, `~/.config/systemd/user`, small scripts in `~/.local/bin`, Sunshine config (no logs),
  `/var/mnt/storage/sparky-data` (no photos). From the
  model lab only `stacks/llamacpp/lab/**/*.md|json`.
- **Never in it:** photos (`/var/mnt/storage/immich` is not read; only the immich stack's `compose.yaml`/`.env`), Docker
  images, models, `tmp-lab`, caches, logs.
- **Databases** (homarr, gatus, files, omniroute, sparky, wud, dockge, ntfy, and what is left of retired stacks): every SQLite file is copied with the SQLite
  online backup API from a read-only connection, then `PRAGMA integrity_check`; `-wal`/`-shm` are left out. The
  manifest lists each DB and its check. Root-only paths (`stacks/caddy/data`, `stacks/caddy/config`) are read by a
  throwaway `alpine` container (read-only mount, no network); the archive is always written by `jguy`.
- It lives on the same machine as the data (other disk only). Copy an archive off the host now and then.

Restore (stop the app first; tar keeps paths relative to the archive root):

```
cd ~/backups/homelab-configs && sha256sum -c homelab-configs-<stamp>.tar.zst.sha256
tar --zstd -tvf homelab-configs-<stamp>.tar.zst | less                 # or read the .manifest.txt
mkdir -p /var/mnt/storage/tmp-lab/restore && tar --zstd -xf homelab-configs-<stamp>.tar.zst \
  -C /var/mnt/storage/tmp-lab/restore stacks/homarr            # one stack (or home/.config/secrets, ...)
docker compose -f /var/mnt/storage/docker/stacks/homarr/compose.yaml stop
cp -a /var/mnt/storage/tmp-lab/restore/stacks/homarr/. /var/mnt/storage/docker/stacks/homarr/
find /var/mnt/storage/docker/stacks/homarr -name "*.sqlite-wal" -o -name "*.sqlite-shm"   # delete any stale ones listed
docker compose -f /var/mnt/storage/docker/stacks/homarr/compose.yaml up -d && rm -r /var/mnt/storage/tmp-lab/restore
```

Root-owned paths (`stacks/caddy/data`, `dockge/data`) need the copy done by a throwaway container or by the user with
sudo. Never restore a Caddyfile by replacing the file (single-file bind mount): write its content in place.

## Disaster recovery

### A. OS broken, data disk fine (most likely)

1. Boot menu → the pinned deployment, or `sudo rpm-ostree rollback`. A fresh install is `bazzite-nvidia`,
   Secure Boot off.
2. Layer Docker again (`docker-ce`, `docker-compose-plugin`, `docker-buildx-plugin`, `containerd.io`), add the user to
   the `docker` group, recreate `daemon.json` (data root on `/var/mnt/storage/docker/data`),
   `nvidia-ctk runtime configure`, restart Docker.
3. Re-add the fstab line for the 1 TB disk (by UUID), `systemctl daemon-reload && mount -a`.
4. Open http/https in firewalld (`--add-service=http --add-service=https`).
5. Caddy first: restore its `.env` (DuckDNS token from the password manager), `docker compose build && docker compose up -d`.
   Reinstall `duckdns-pin-lan.{service,timer}` and `battery-threshold.service` from [systemd/](../systemd/README.md).
6. Bring up the other stacks with `docker compose up -d` in each directory (data is on the 1 TB disk, so it returns).
   Files must start from the CLI (Dockge can't read its `env_file`).
7. Tailscale: `tailscale up --advertise-routes=192.168.4.38/32` and approve the route in the admin console.
8. Sunshine: install the flatpak, enable the user service, re-apply `sunshine.conf` (VA-API, CSRF origins), the
   boot-delay drop-in and the health-check timer. Re-pair Moonlight.
9. moonlight-web: deploy, re-apply the guest-account and cookie settings from the private notes, then pair admin AND
   guest separately from a clean Sunshine client list.
10. User units: `files-deny-hidden.timer`, `homelab-config-backup.timer`, the KRdp drop-in. Enable lingering
    (`loginctl enable-linger`) so user timers run without a login.
11. Run the quick checks above.

### B. The 1 TB disk died

Photos are unrecoverable (accepted risk, no backup). Everything else is rebuildable from this repo plus the
password manager, and the nightly config archive on the NVMe restores the app databases and `.env` files. Coursework lives in Notion, off this machine.

### C. One container misbehaving

Logs first (`docker logs --since 15m <name>` or Dockge), then `docker compose up -d --force-recreate` in its stack
directory. Immich: check `DB_PASSWORD` in `.env` and the nightly dumps in `library/backups/`.
