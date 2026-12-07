# systemd units

Copy the unit files from `/etc/systemd/system/` on the host:

- `battery-threshold.service` — caps charging at 80% on `BAT1`, glob-based, reboot-persistent
- the Sunshine health-check `.service` + `.timer` — checks the listening socket, not process state
- `files-deny-hidden.service` + `.timer` (user units) — every 5 min re-applies FileBrowser Quantum's DenyAll rules for new dot-paths
  (its download endpoints ignore hidden-file rules). Install:
  `cp ~/homelab/systemd/files-deny-hidden.* ~/.config/systemd/user/ && systemctl --user daemon-reload && systemctl --user enable --now files-deny-hidden.timer`

`build_repo.sh` copies these from the host and scrubs them; check REVIEW.md afterwards.
