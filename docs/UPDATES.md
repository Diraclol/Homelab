# Updating the box

One change at a time, CLI only, each with a rollback ready. The worked example with every command and digest from
the December 2026 round is [archive/UPDATE-RUNBOOK-2026-12.md](archive/UPDATE-RUNBOOK-2026-12.md).

## Rules

- Never `docker system prune -a`. Never "update all" in Dockge. Never update Dockge from its own UI.
- Never blind-update Immich: migrations are one-way, so take a database dump and an off-disk copy first.
- Prefer pinned version tags over floating ones, so a plain `docker compose up -d` cannot pull something new.
- Run `groups` after each step (must include `wheel` and `docker`).
- Work from the LAN or a local session when touching Caddy: it is the only path to every hostname.

## Order

1. **Prepare**: a quiet window (no stream, no lab run, no active agent session). Record
   `docker ps --format '{{.Names}}\t{{.Image}}'` and tag the running images for rollback, e.g.
   `docker tag caddy-duckdns:local caddy-duckdns:rollback-<old>` (tags survive `docker image prune`).
2. **OS**: pin the known-good deployment (`sudo ostree admin pin <index>`), reboot into the staged image, verify.
3. **Flatpaks** (from the desktop session): `flatpak update -y`; check the GL.nvidia extension matches the driver.
4. **Low-risk containers**, one stack at a time: edit the tag, `docker compose pull && docker compose up -d`, check health.
5. **Caddy last**: the Dockerfile pins both `caddy:<ver>-builder`/`caddy:<ver>` and the duckdns module version.
   ```bash
   cd /var/mnt/storage/docker/stacks/caddy
   docker compose build --pull
   docker run --rm -v "$PWD/Caddyfile:/etc/caddy/Caddyfile:ro" caddy-duckdns:local caddy adapt --config /etc/caddy/Caddyfile >/dev/null && echo ADAPT_OK
   docker compose up -d        # only after ADAPT_OK
   ```
6. **Immich**, ideally on another day: `pg_dumpall` that passes `gzip -t`, record asset/person/album counts, copy
   `compose.yaml` and `.env`, update `IMMICH_VERSION`, `docker compose up -d`, watch migrations, compare counts.

## Verify after any change

```bash
rpm-ostree status; uname -r; systemctl --failed; systemctl --user --failed
nvidia-smi                                   # driver loaded
docker ps                                    # every container Up / healthy
for h in home photos files omniroute sparky dockge glances tv stream status ntfy; do
  curl -s -o /dev/null -w "$h %{http_code}\n" --resolve $h.fx504.duckdns.org:443:192.168.4.38 https://$h.fx504.duckdns.org
done                                         # 200/30x (stream: 401 login), never 000 or 502
dig +short @ns1.duckdns.org fx504.duckdns.org A      # 192.168.4.38
systemctl --user list-timers                 # sunshine-healthcheck, files-deny-hidden, homelab-config-backup
tailscale status
```
`tools/post-reboot-check.sh` runs most of this in one go. Then open `tv.` and start a stream, and check the Immich timeline.

## Rollback

- Container: point `image:` back at the `rollback-*` tag, `docker compose up -d`.
- Caddy: `docker tag caddy-duckdns:rollback-<old> caddy-duckdns:local && docker compose up -d --no-build --force-recreate`.
- Immich: restore the database from the dump (see the Immich backup-and-restore docs); the image tag alone cannot go back.
- OS: pick the pinned deployment in the boot menu, or `sudo rpm-ostree rollback && systemctl reboot`.
- Flatpak: `flatpak update --commit=<old> <app>`, then `flatpak mask <app>`.

Remove `rollback-*` tags by hand once the update has run cleanly for a few days.
