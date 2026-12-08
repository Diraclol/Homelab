# Recovery and troubleshooting

## Quick checks

```
Containers up?       docker ps --format '{{.Names}}\t{{.Status}}'
Every route?         for h in home photos files llm web dockge glances tv stream opencode; do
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
Cockpit "couldn't connect: No such file"→ routine session cleanup
Glances Intel-GPU metric wrong         → unreliable in a container
moonlight-web ICE "missing transport"  → logged during teardown
moonlight-web connect() failed: 111    → IPv6 ::1 tried first
Sunshine "Failed to gain CAP_SYS_ADMIN"→ the flatpak can't do KMS capture; the portal is used
av1_vaapi "No usable encoding profile" → the Gen9 iGPU has no AV1 (av1_mode=0)
Sunshine "not authorized" log lines    → dashboard polling the web UI without credentials
```

A Sunshine SIGTRAP coredump is **not** noise: each one is a failed connection attempt (INCIDENTS 2026-12-06).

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
10. User units: `files-deny-hidden.timer`, `opencode-serve.service`, the KRdp drop-in. Enable lingering
    (`loginctl enable-linger`) so user timers run without a login.
11. Run the quick checks above.

### B. The 1 TB disk died

Photos are unrecoverable (accepted risk, no backup). Everything else is rebuildable from this repo plus the
password manager. Coursework lives in Notion, off this machine.

### C. One container misbehaving

Logs first (`docker logs --since 15m <name>` or Dockge), then `docker compose up -d --force-recreate` in its stack
directory. Immich: check `DB_PASSWORD` in `.env` and the nightly dumps in `library/backups/`.
