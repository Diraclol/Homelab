# systemd units

Copy the unit files from `/etc/systemd/system/` on the host:

- `battery-threshold.service` — caps charging at 80% on `BAT1`, glob-based, reboot-persistent
- Sunshine (user units, see `docs/SUNSHINE-RELIABILITY.md`):
  - `sunshine.service` — the base unit, installed as `~/.config/systemd/user/app-dev.lizardbyte.app.Sunshine.service`
  - `sunshine-boot-delay.conf` — its drop-in (`...Sunshine.service.d/boot-delay.conf`): 20 s wait only in the
    first 5 min of uptime, `Restart=always`, `RestartSec=3`
  - `sunshine-healthcheck.sh` + `.service` + `.timer` — every minute: starts/restarts Sunshine when its ports or
    HTTP API are dead, when the log shows a fatal start-up/encoder error, or (only when idle) when flatpak updated
    the app/runtime/GPU extensions under it. Never while a stream is active. Install:
    `install -m755 ~/homelab/systemd/sunshine-healthcheck.sh ~/.local/bin/sunshine-healthcheck && cp ~/homelab/systemd/sunshine-healthcheck.{service,timer} ~/.config/systemd/user/ && cp ~/homelab/systemd/sunshine-boot-delay.conf ~/.config/systemd/user/app-dev.lizardbyte.app.Sunshine.service.d/boot-delay.conf && systemctl --user daemon-reload && systemctl --user enable --now sunshine-healthcheck.timer`
- `files-deny-hidden.service` + `.timer` (user units) — every 5 min re-applies FileBrowser Quantum's DenyAll rules for new dot-paths
  (its download endpoints ignore hidden-file rules). Install:
  `cp ~/homelab/systemd/files-deny-hidden.* ~/.config/systemd/user/ && systemctl --user daemon-reload && systemctl --user enable --now files-deny-hidden.timer`
- `opencode-serve.service` (user unit, NOT installed yet) — starts the OpenCode background server at boot
  (port 4096 pinned in `~/.config/opencode/service.json`; see `docs/OPENCODE-REMOTE.md`). Without it the server only
  starts when an `opencode` command needs it. Install in a quiet window (no `opencode run`, no active session),
  because the stop ends the current server for a few seconds:
  `cp ~/homelab/systemd/opencode-serve.service ~/.config/systemd/user/ && systemctl --user daemon-reload && opencode service stop; systemctl --user enable --now opencode-serve.service`

`build_repo.sh` copies these from the host and scrubs them; check REVIEW.md afterwards.
