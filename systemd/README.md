# systemd units

Copies of the host's units. System units live in `/etc/systemd/system/`, user units in `~/.config/systemd/user/`.

| File | Kind | What it does |
|---|---|---|
| `battery-threshold.service` | system | caps charging at 80 % on `BAT1` (glob-based, re-applied at boot) |
| `duckdns-pin-lan.service` + `.timer` + `.sh` | system | every 15 min, pins the DuckDNS A record to the LAN IP (INCIDENTS 2026-10-17) |
| `sunshine.service` | user | Sunshine base unit, installed as `app-dev.lizardbyte.app.Sunshine.service` |
| `sunshine-boot-delay.conf` | user drop-in | `...Sunshine.service.d/boot-delay.conf`: 20 s wait only in the first 5 min of uptime, `Restart=always` |
| `sunshine-healthcheck.sh` + `.service` + `.timer` | user | every minute: (re)starts Sunshine when its ports or API are dead, and when idle after fatal encoder errors or flatpak driver updates. See `docs/REMOTE-DESKTOP.md` |
| `krdp-10-homelab.conf` | user drop-in | `app-org.kde.krdpserver.service.d/10-homelab.conf`: KRdp on the Tailscale IP only |
| `files-deny-hidden.service` + `.timer` | user | every minute: re-applies FileBrowser Quantum's deny rules for new dot-paths |
| `opencode-serve.service` | user | Retired 2026-12-16 (phase 11) — file kept in systemd/, server no longer runs |
| `ntfy-to-opencode` | user | Retired 2026-12-14 — phone-channel forwarding disabled; file kept |
| `homelab-config-backup.py` + `.service` + `.timer` | user | nightly 03:30: configs + consistent SQLite snapshots to `~/backups/homelab-configs/` (keep 7); failures go to ntfy. See `docs/RECOVERY.md` |

## Install

```bash
# Sunshine health check and drop-in
install -m755 ~/homelab/systemd/sunshine-healthcheck.sh ~/.local/bin/sunshine-healthcheck
cp ~/homelab/systemd/sunshine-healthcheck.{service,timer} ~/.config/systemd/user/
mkdir -p ~/.config/systemd/user/app-dev.lizardbyte.app.Sunshine.service.d
cp ~/homelab/systemd/sunshine-boot-delay.conf ~/.config/systemd/user/app-dev.lizardbyte.app.Sunshine.service.d/boot-delay.conf
systemctl --user daemon-reload && systemctl --user enable --now sunshine-healthcheck.timer

# Files deny-rule timer
cp ~/homelab/systemd/files-deny-hidden.* ~/.config/systemd/user/
systemctl --user daemon-reload && systemctl --user enable --now files-deny-hidden.timer

# OpenCode server (in a quiet window: stopping the old server ends open sessions for a few seconds)
cp ~/homelab/systemd/opencode-serve.service ~/.config/systemd/user/
systemctl --user daemon-reload && opencode service stop; systemctl --user enable --now opencode-serve.service

# Nightly config backup (script lives in ~/.local/bin without the .py)
install -m755 ~/homelab/systemd/homelab-config-backup.py ~/.local/bin/homelab-config-backup
cp ~/homelab/systemd/homelab-config-backup.{service,timer} ~/.config/systemd/user/
systemctl --user daemon-reload && systemctl --user enable --now homelab-config-backup.timer
```

User timers need lingering (`loginctl enable-linger`) to run without a login.

## ntfy-to-opencode (disabled 2026-12-14)

Disabled: the phone channel was retired and alerts are dashboard-only (Gatus, Homarr). The unit and script are kept;
re-enable with `systemctl --user enable --now ntfy-to-opencode`.


`ntfy-to-opencode` + `ntfy-to-opencode.service` (user unit, `~/.local/bin/` and `~/.config/systemd/user/`): streams the
`fx504-alerts` ntfy topic with the read-only Homarr token and posts every alert as a note in the OpenCode
"Desk → phone" session (via `~/.local/share/desk-phone/phone.py`), so alerts arrive where the other updates do.
Reconnects with `?since=<last id>`; retries while OpenCode restarts. Log: `journalctl --user -u ntfy-to-opencode`.
