# fx504 update runbook — December 2026

> **STATUS: PLAN ONLY. NOTHING IN THIS DOCUMENT HAS BEEN EXECUTED.**
> It was written from a read-only inventory taken 2026-12-06 around 23:55 EST. Nothing was pulled, upgraded,
> rebuilt, restarted or rebooted, and no sudo was used. Each step needs the owner's explicit go-ahead
> when it is run. Re-check the "current" versions before starting, because uupd runs daily at about 04:00.

Related docs: `INCIDENTS.md` (HARD RULES, DISASTER RECOVERY), `IMMICH-BACKUP-PLAN.md` (**does not exist yet**;
step 3 is blocked until it does), `RECOVERY.md` (still an unfilled template; use INCIDENTS "DISASTER RECOVERY").

---

## At a glance

| Area | Current | Target | Risk | Step |
|---|---|---|---|---|
| homepage | v2.8.0 | v2.9.1 | low | 1 |
| glances | 4.5.9 (floating `ubuntu-latest-full`) | **pin `ubuntu-4.5.10-full`** (NOT 5.x) | low with pin / high on floating tag | 1 |
| freellmapi | v0.16.27 | v0.16.67 (pin the tag) | low–med | 2 |
| caddy (self-built `caddy-duckdns:local`) | Caddy 2.11.7 + duckdns v0.5.0 | Caddy 2.11.9 + duckdns v0.5.0 | low–med (fronts every hostname) | 2 |
| immich (server + ML) | v3.1.0 | v3.4.2 + valkey 9.1.2 pin; postgres unchanged | medium | 3 |
| moonlight-web | v2.10.0 | v3.0.2 — **optional, deferred**, own window | medium | 2b (optional) |
| dockge, files, immich_postgres | current | — | — | none |
| llamacpp / llamalab | current (lab-owned) | — | — | do not touch |
| Flatpak | ProtonPlus rebuild; GL.nvidia-580-196-11 needed after reboot | — | low | 4 |
| Homebrew (gh, node, opencode 2.4.5) | current | — | — | 4 (nothing to do) |
| Firmware | unknown (LVFS metadata never downloaded) | — | med if a BIOS/SSD flash appears | 4 |
| Bazzite OS | booted 45.20261105 | **staged 45.20261205** (newest `:stable`; only a reboot needed) | low–med (disruption) | 5 |
| Docker engine (layered rpms) | 29.9.3 / compose 5.7.0 / buildx 0.38.1 | 29.10.1 / 5.8.1 / 0.39.1 (comes with the reboot) | low | 5 |

### Recommended execution order

The steps are numbered by topic. The **recommended sequence** is different, so each failure has one clear cause:

1. **Step 0** prerequisites
2. **Step 5** OS reboot, then **Step 6** verification. The engine change (Docker 29.10.1) lands here, separately from image changes.
3. **Step 4a** flatpak update (needs the new driver to be booted)
4. **Step 1** low-risk containers, one stack at a time
5. **Step 2** medium-risk containers (freellmapi, then caddy last)
6. **Step 3** Immich, only after the backup is verified, ideally on a different day
7. **Step 4c** firmware check, from the local desktop
8. Optional, separate day: **Step 2b** moonlight-web v3

Avoid 01:45–02:15 (Immich nightly DB dump) and about 04:00 (uupd).

---

## Step 0 — Prerequisites (all must pass before anything else)

### 0.1 Quiet window
- No active TV/desktop stream (Sunshine, moonlight-web, KRdp).
- The GPU benchmark lab (llamacpp / llamalab) has finished or checkpointed. Ask its owner.
- The Rust build is finished or stopped.
- The OpenCode session is wrapped up. **OpenCode currently runs as a process in a login session, not as a
  systemd unit, so it will not come back after a reboot** unless a unit is installed first.
- The fbq-repro container (another job's FileBrowser repro, restart=no) can be lost.
- Work from the LAN or a local desktop session, not through a `*.fx504` route (Caddy is restarted in step 2).

### 0.2 Health and group baseline
```bash
groups                                   # must include wheel and docker
systemctl is-active duckdns-pin-lan.timer   # expect: active
rpm-ostree status                        # staged should still be 45.20261205
mkdir -p ~/homelab/update-2026-12
docker ps --format '{{.Names}}\t{{.Image}}\t{{.Status}}' > ~/homelab/update-2026-12/pre-ps.txt
```

### 0.3 Snapshot of image digests (for rollback)
```bash
cd ~/homelab/update-2026-12
docker ps --format '{{.Names}}' | while read c; do
  printf '%s\t%s\t%s\n' "$c" "$(docker inspect -f '{{.Config.Image}}' "$c")" "$(docker inspect -f '{{.Image}}' "$c")"
done > pre-digests.tsv
for s in caddy dockge freellmapi glances homepage immich moonlight-web files; do
  cp -a /var/mnt/storage/docker/stacks/$s/compose.yaml pre-compose-$s.yaml 2>/dev/null || echo "copy $s needs root"
done
cp -a /var/mnt/storage/docker/stacks/caddy/Dockerfile pre-caddy-Dockerfile
```
Digests recorded at inventory time (for reference; old ones are only guaranteed locally):

| Image | Local (rollback) digest | Expected new digest |
|---|---|---|
| homepage | `ghcr.io/gethomepage/homepage@sha256:019d8f063a7299e7c1c51ee4a70b692291809af3244894fbec2c2ac7d1f71b18` | `sha256:62d91aa40aaa6ce04facb0d378d683f0b1e1b55c5d529153ecf589d87e5fd35e` |
| glances | `nicolargo/glances@sha256:db709dd6fea36e4f9782fd2c92d47c912a3213130563358027f86fa64bfa1d1a` | (4.5.10 tag; check at pull time) |
| freellmapi | `ghcr.io/tashfeenahmed/freellmapi@sha256:d8abf575de736efde81482a42143e142a4b40662ebd47a75d740b32bc110d788` | `sha256:5f537a58c83e93813a8d11f6540a3bbddf95456a45059a746dc7a19ae24d3970` |
| caddy-duckdns:local | `sha256:fd17ea74ab353ba97a8d813881dd8fe8cf84990a72c3dc7d9071035328d0e303` (local only) | built from caddy:2 `sha256:4851e54a46b2…` / builder `sha256:cda07fe9d827…` |
| immich-server | v3.1.0 (`b434cb9287ee…`) | `sha256:fc880c1bf665b4aab1e74c15e56ab871225989cd546536e6b77e771869af06bd` |
| valkey | `sha256:4963247afc4cd33c7d3b2d2816b9f7f8eeebab148d29056c2ca4d7cbc966f2d9` | `sha256:418652cfb58ef879d4978c33553735d7147016032d5aefaa14c828e611eb9dfd` |

### 0.4 Rollback tags (survive `docker image prune`, which only removes untagged images)
```bash
docker tag ghcr.io/gethomepage/homepage:latest    ghcr.io/gethomepage/homepage:rollback-v2.8.0
docker tag nicolargo/glances:ubuntu-latest-full    nicolargo/glances:rollback-4.5.9
docker tag ghcr.io/tashfeenahmed/freellmapi:latest ghcr.io/tashfeenahmed/freellmapi:rollback-v0.16.27
docker tag caddy-duckdns:local                     caddy-duckdns:rollback-2.11.7
docker image ls | grep rollback                    # expect 4 lines
```

### 0.5 Immich backup (blocks step 3 only)
Follow `IMMICH-BACKUP-PLAN.md` once it exists. Minimum gate, if it is still missing:
- An **off-disk** copy of `library/library` + `library/upload` (about 31 GB) on the NVMe or another device.
  Today the only DB dumps (14 nightly files in `/var/mnt/storage/immich/library/backups/`) are on the same SATA disk.
- A fresh `pg_dumpall` that passes `gzip -t`.
- Recorded baseline counts (assets, people, albums). Commands are in step 3.

### 0.6 Pin the known-good OS deployment (user runs this; needs sudo)
```bash
rpm-ostree status          # confirm 45.20261105 is index 1 (the booted one)
sudo ostree admin pin 1
```
Both currently pinned deployments are Fedora 44. Without this, the only Fedora 45 rollback is unpinned.

---

## Step 1 — Low-risk container updates

Rules: **one stack at a time, CLI only.** Never Dockge "update all", never update Dockge through its UI.
Run `groups` after each stack.

### 1a. homepage v2.8.0 → v2.9.1
No breaking notes. Bind-mounted config is unchanged.
```bash
cd /var/mnt/storage/docker/stacks/homepage
docker compose pull && docker compose up -d
```
Verify:
```bash
docker inspect homepage --format '{{index .Config.Labels "org.opencontainers.image.version"}}'   # v2.9.1
curl -s -o /dev/null -w '%{http_code}\n' http://127.0.0.1:3001                                    # 200
docker logs --since 5m homepage 2>&1 | grep -i error
```
Visually: the 6 glances tiles, the docker-status tiles and the Immich tile render.

### 1b. glances: pin 4.5.10 (do NOT pull the floating tag)
`ubuntu-latest-full` now points at **Glances 5.0.0.1**. Glances 5 serves only `/api/5` with a new data model,
and Homepage's glances widget supports only versions 3/4. A plain `docker compose pull` would blank all six
hardware tiles (CPU, Memory, GPU, NVMe, SATA, Ethernet).

The compose file is **root-owned**. Edit it via Dockge's editor (then apply from the CLI) or with sudo, so that
the image line reads:
```yaml
image: nicolargo/glances:ubuntu-4.5.10-full
```
Then:
```bash
cd /var/mnt/storage/docker/stacks/glances
docker compose pull && docker compose up -d
```
Verify:
```bash
curl -s http://127.0.0.1:61208/api/4/version     # 4.5.10
curl -s http://127.0.0.1:61208/api/4/gpu | head -c 300   # still lists nvidia0
```
The homepage tiles show live values. Revisit Glances 5 only when Homepage ships a `version: 5` widget.

### 1c. dockge, files — no action
Both are on the newest release (dockge 1.5.0; filebrowser 2.1.0-stable). If dockge ever needs updating:
`cd /var/mnt/storage/docker/stacks/dockge && docker compose pull && docker compose up -d`. Do not touch the
local `2.2.0-beta` filebrowser image: it belongs to another job.

---

## Step 2 — Medium-risk container updates

### 2a. freellmapi v0.16.27 → v0.16.67
Users: OpenCode (fallback provider at 127.0.0.1:8082), Caddy `llm.` route, the FreeLLMAPI MCP tool, and
probably web-orch later. 39 releases, none marked breaking; the SQLite DB in `./data` may migrate, so take a
cold copy. Do it when no OpenCode or agent session depends on it.

Optional but recommended: pin the version in compose: `image: ghcr.io/tashfeenahmed/freellmapi:v0.16.67`.
```bash
cd /var/mnt/storage/docker/stacks/freellmapi
docker compose pull                         # pull first, keeps downtime short
docker compose stop
cp -a data data.bak-$(date +%Y%m%d)         # cold copy of the SQLite DB
docker compose up -d
```
Verify (the key is read from file and never printed):
```bash
curl -s http://127.0.0.1:8082/api/ping
docker inspect freellmapi --format '{{.State.Health.Status}}'          # healthy
curl -s -H "Authorization: Bearer $(cat ~/.config/secrets/freellmapi.key)" \
  http://127.0.0.1:8082/v1/models | jq '.data|length'                  # non-zero, similar to before
docker logs --since 5m freellmapi 2>&1 | grep -iE 'migrat|error'
```
Then run the MCP `healthcheck` tool and one short OpenCode prompt through the freellmapi provider.
Notes: leave the new "Only list models that can run now" setting off (it can hide models requested by name).
For web-orch, consider `STREAM_KEEPALIVE_MS=10000` later, as a separate change.

### 2b. caddy 2.11.7 → 2.11.9 (rebuild) — do this last
Caddy fronts **every** `*.fx504` hostname and is the only remote-access path. Run this from the LAN or a local
session. 2.11.8/2.11.9 have breaking changes (php_fastcgi, try_files, request_body, client_auth, invalid Host
headers, stricter matcher/TLS validation); the Caddyfile uses none of those directives. The image must stay
self-built (INCIDENTS 2026-08-30: prebuilt images drop privileges and break the :443 bind).

Hidden behaviour today: with `pull_policy: build` and unpinned `FROM` lines, **any** `docker compose up -d` in
this directory (including Dockge "deploy") silently rebuilds Caddy from whatever is newest upstream. Pinning
fixes this. Recommended Dockerfile:
```dockerfile
FROM caddy:2.11.9-builder AS builder
RUN xcaddy build v2.11.9 --with github.com/caddy-dns/duckdns@v0.5.0
FROM caddy:2.11.9
COPY --from=builder /usr/bin/caddy /usr/bin/caddy
```
Pre-check: `systemctl is-active duckdns-pin-lan.timer` → `active` (repairs the DuckDNS A record within 15 min
if a cert renewal fires; INCIDENTS 2026-10-17).
```bash
cd /var/mnt/storage/docker/stacks/caddy
docker compose build --pull
docker run --rm -v "$PWD/Caddyfile:/etc/caddy/Caddyfile:ro" caddy-duckdns:local \
  caddy adapt --config /etc/caddy/Caddyfile >/dev/null && echo ADAPT_OK
# only if ADAPT_OK printed:
docker compose up -d
```
Verify:
```bash
docker exec caddy caddy version                                  # v2.11.9
docker exec caddy caddy list-modules | grep duckdns              # dns.providers.duckdns
docker exec caddy caddy validate --config /etc/caddy/Caddyfile
for h in home photos dockge glances llm files tv stream opencode; do
  curl -s -o /dev/null -w "$h %{http_code}\n" --resolve $h.fx504.duckdns.org:443:192.168.4.38 https://$h.fx504.duckdns.org
done                                                             # 200/30x, never 000 or 502
dig +short @ns1.duckdns.org fx504.duckdns.org A                  # 192.168.4.38
docker logs --since 10m caddy 2>&1 | grep -iE 'error|acme|challenge'
```
Test from the LAN IP, not loopback (INCIDENTS rule). Also open `tv.` and `stream.` in a browser.

### 2c. (Optional, separate day) moonlight-web v2.10.0 → v3.0.2
No security driver; the main benefit is the TV hardware-decode fix above 720p. Pairing is the fragile part
(INCIDENTS 2026-08-30 took four attempts and a two-sided reset). **Never edit `server/data.json` while the
container runs.** v3 rewrites `data.json`, so a rollback needs the cold backup.

Pre-steps: no active stream; note Sunshine's paired-client list (web UI → Clients).
```bash
cd /var/mnt/storage/docker/stacks/moonlight-web
docker pull mrcreativ3001/moonlight-web-stream:v3.0.2        # harmless while running
docker compose down                                          # wait until fully stopped
cp -a server server.v2.10.0-$(date +%F)                      # cold backup
python3 -I - <<'EOF'
import json; p="server/config.json"; d=json.load(open(p))
d.get("webrtc",{}).pop("network_types",None); d.pop("default_settings",None)
d.get("web_server",{}).pop("default_user_id",None); d.get("web_server",{}).pop("default_role_id",None)
json.dump(d,open(p,"w"),indent=2)
EOF
sed -i 's#moonlight-web-stream:v2.10.0#moonlight-web-stream:v3.0.2#' compose.yaml
docker compose up -d && docker compose logs -f --tail=100
```
Then in the admin panel (https://tv.fx504.duckdns.org) set the guest user as the default user again
(otherwise guest/TV auto-login breaks).
Verify: `ss -tlnp | grep ':8080 '` still shows **127.0.0.1**; `curl -sI https://tv.fx504.duckdns.org/`;
log in as admin and as guest, launch Desktop, picture and audio within about 10 s; a 1080p stream on the TV is
smooth. If pairing fails **twice**, stop and roll back.

---

## Step 3 — Immich v3.1.0 → v3.4.2 (only after a verified backup)

HARD RULE: never blind-update Immich. Gate: step 0.5 is done and verified. Do this on a different day from the
reboot if possible. No stable release in 3.2–3.4 has a breaking-changes section, Postgres/VectorChord is
unchanged, but migrations are **one-way** (rollback = DB restore). v3.3.5 and v3.4.0 carry security fixes.
v4.0.0-rc.0 is a pre-release: not a target. Keep the local `127.0.0.1:2283` port binding.

### 3.1 Pre-steps (stack still running)
```bash
cd /var/mnt/storage/docker/stacks/immich
B=/var/home/jguy/immich-preupdate-$(date +%Y%m%d); mkdir -p "$B"
# off-disk copy of originals (root-owned files; uses a local pinned image, no pull)
docker run --rm --entrypoint cp \
  -v /var/mnt/storage/immich/library:/src:ro -v "$B":/dst \
  ghcr.io/immich-app/postgres@sha256:bcf63357191b76a916ae5eb93464d65c07511da41e3bf7a8416db519b40b1c23 \
  -a /src/library /src/upload /src/backups /dst/
# fresh logical dump (uses the container's own env; nothing printed)
docker exec immich_postgres sh -c 'pg_dumpall --clean --if-exists --username="$POSTGRES_USER"' \
  | gzip > "$B/pre-v3.4.2-dumpall.sql.gz"
gzip -t "$B/pre-v3.4.2-dumpall.sql.gz" && ls -l "$B"
# baseline counts
docker exec immich_postgres sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -Atc "select count(*) from asset; select count(*) from person; select count(*) from album;"' | tee "$B/counts-before.txt"
# config copies
cp -a compose.yaml compose.yaml.pre-v3.4.2
cp -a .env .env.pre-v3.4.2 && chmod 600 .env.pre-v3.4.2
```

### 3.2 Update
```bash
cd /var/mnt/storage/docker/stacks/immich
sed -i 's/^IMMICH_VERSION=.*/IMMICH_VERSION=v3.4.2/' .env
grep -c '^IMMICH_VERSION=v3.4.2$' .env                         # expect 1
sed -i 's|valkey/valkey:9@sha256:4963247afc4cd33c7d3b2d2816b9f7f8eeebab148d29056c2ca4d7cbc966f2d9|valkey/valkey:9@sha256:418652cfb58ef879d4978c33553735d7147016032d5aefaa14c828e611eb9dfd|' compose.yaml
sed -i 's#test: redis-cli ping || exit 1#test: redis-cli ping | grep -q PONG || exit 1#' compose.yaml
docker compose config --quiet && docker compose pull          # pre-pull, still running
# downtime starts (about 5–10 min)
docker compose down
docker run --rm --entrypoint cp -v /var/mnt/storage/immich:/x \
  ghcr.io/immich-app/postgres@sha256:bcf63357191b76a916ae5eb93464d65c07511da41e3bf7a8416db519b40b1c23 \
  -a --reflink=auto /x/postgres /x/postgres.pre-v3.4.2          # instant cold DB snapshot (btrfs)
docker compose up -d
docker compose logs -f immich-server     # wait for migrations + "Immich Server is listening"
```
Server and ML move together. Leave `MACHINE_LEARNING_MODEL_REVISION=v2` for a separate later change. Keep ML on
CPU (the GPU belongs to the lab). The first start is slower (v3.2.1 vacuum + concurrent reindex).

### 3.3 Verify
```bash
docker compose ps                                              # 4 containers healthy, server/ML on v3.4.2
curl -s http://127.0.0.1:2283/api/server/ping                  # {"res":"pong"}
curl -s http://127.0.0.1:2283/api/server/version               # {"major":3,"minor":4,"patch":2}
docker compose logs immich-server | grep -iE 'error|migrat'
docker exec immich_postgres sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -Atc "select count(*) from asset; select count(*) from person; select count(*) from album;"'
# counts must equal counts-before.txt
groups
```
In the browser (https://photos.fx504.duckdns.org): timeline, a few originals, video playback, smart search,
People page, Admin → Jobs with no new failures. Homepage Immich tile shows counts. Mobile app: log in, sync,
back up one test photo, then update the app to 3.4.x. Next morning: `library/backups/` has a `…-v3.4.2-…` dump.
Do not opt into "cluster groups" yet (it resets face names). After a few days, delete `postgres.pre-v3.4.2`.

---

## Step 4 — Userland

### 4a. Flatpak (after the reboot, from the desktop session)
```bash
flatpak update -y
flatpak list --runtime | grep GL.nvidia        # must include 580-196-11
flatpak remote-ls --updates                    # empty
```
Later, once 196-11 is confirmed working: remove the old pinned `GL.nvidia-580-178-04` / `GL32.nvidia-580-178-04`
(`flatpak pin --remove` first if pinned, then `flatpak uninstall`). Keep 196-07 until 196-11 is verified.
`flatpak uninstall --unused` only after reviewing its list. Sunshine is already current; no action.
Verify: Chromium `chrome://gpu` shows hardware acceleration.

### 4b. Homebrew — nothing to do
gh 2.106.1, node 26.14.0_2, opencode 2.4.5 are all current. uupd upgrades brew daily; if OpenCode stability
matters, `brew pin opencode` stops silent upgrades. Check later with `HOMEBREW_NO_AUTO_UPDATE=1 brew outdated`.

### 4c. Firmware (from the local desktop session; needs admin auth over remote sessions)
```bash
fwupdmgr refresh
fwupdmgr get-updates
```
Only if something is listed and approved: AC power connected, Immich backed up off-disk, then
`fwupdmgr update <device-id>`. Treat a BIOS/UEFI capsule as one-way. Also check the vendor support site,
since laptop BIOS updates are often not on LVFS. Optional: `systemctl enable --now fwupd-refresh.timer`.

---

## Step 5 — OS image + reboot

- **What:** reboot into the already-staged Bazzite 45.20261205 (`bazzite-nvidia:stable`). No newer stable image
  exists. No rpm-ostree command is needed; the staged deployment is applied at boot.
- **What changes:** kernel 6.18.60 → 6.18.64 (same LTS line), NVIDIA 580.196.07 → 580.196.11 (same 580 branch;
  GTX 1050 stays supported), nvidia-container-toolkit 1.20.2, mesa 26.3.1, intel-igc 2.42.14, Plasma/KWin/KRdp
  6.8.4, systemd 262.2, selinux-policy 45.26, tailscale 1.106.4, pipewire 1.6.12, flatpak 1.18.6,
  fwupd 2.1.10, linux-firmware 20261124, Docker 29.10.1 / compose 5.8.1 / buildx 0.39.1 / containerd.io 2.4.2-4.
- **How long:** about 2–3 min to boot, plus about 45 s after login for Sunshine to bind 47990. Budget
  15–30 min including step 6.
- **What is interrupted:** everything. The Rust build, the GPU lab (llamacpp comes back; llamalab does not,
  restart=no), remote-desktop/KRdp sessions, Sunshine streams, OpenCode (no unit, does not come back),
  fbq-repro (does not come back), every container briefly.
- **When:** a quiet window chosen by the owner, ideally not 01:45–02:15 or around 04:00. If uupd stages
  something newer before then, re-check `rpm-ostree status` first.

Pre-steps: step 0.1, 0.2 and 0.6 (pin). Make sure someone can log in to the desktop afterwards (Sunshine and
KRdp depend on the Plasma session).
```bash
rpm-ostree status          # staged = 45.20261205, 45.20261105 pinned
systemctl reboot
```
Note: the unpinned 44.20261012.1 deployment will be pruned at finalization; that is expected.

---

## Step 6 — Post-reboot verification checklist

1. **OS:** `rpm-ostree status` (booted 45.20261205; 45.20261105 still listed and pinned), `uname -r`
   (6.18.64-ogc1.1.fc45), `groups` (wheel, docker), `systemctl --failed`, `systemctl --user --failed` (both empty).
2. **NVIDIA:** `nvidia-smi` (580.196.11, GTX 1050), `systemctl status nvidia-cdi-refresh.service`.
3. **CDI:** `grep -c 'so.580.196.11' /var/run/cdi/nvidia.yaml` (non-zero), `nvidia-ctk cdi list`.
   Known issue: `/etc/cdi/nvidia.yaml` is stale (generated 2026-07-24, references 580.173.02). If GPU containers
   fail to start, that file is the first suspect; regenerating or removing it needs sudo (owner's call).
4. **GPU in containers:** only with the lab owner's agreement: `docker exec llamacpp nvidia-smi` and
   `docker logs llamacpp 2>&1 | grep -i vulkan`. Do not restart lab containers.
5. **Docker:** `docker version` (29.10.1, compose 5.8.1, buildx 0.39.1),
   `docker info | grep -iE 'storage|runtimes|Docker Root'` (root /var/mnt/storage/docker/data, containerd
   snapshotter, nvidia runtime present).
6. **Stacks:** `docker ps` — caddy, dockge, files, freellmapi, glances, homepage, immich_* (4), llamacpp,
   moonlight-web all Up; compare with `~/homelab/update-2026-12/pre-ps.txt`.
7. **Caddy and certs:** the `--resolve` curl loop from step 2b, and
   `echo | openssl s_client -connect 192.168.4.38:443 -servername home.fx504.duckdns.org 2>/dev/null | openssl x509 -noout -enddate`.
8. **Tailscale:** `tailscale status`, `tailscale version` (1.106.4), `ip -4 addr show tailscale0`.
9. **Sunshine:** wait about 45 s after login, then
   `systemctl --user is-active app-dev.lizardbyte.app.Sunshine.service`, `ss -ltn | grep 47990`,
   `systemctl --user list-timers | grep sunshine-healthcheck`. Restart only from the desktop session with
   `systemctl --user`, never sudo, never a second launcher. Check the Sunshine log for VA-API errors other than
   the known AV1 one. A black capture = PipeWire/portal state (INCIDENTS 2026-07-20, 2026-08-30).
10. **moonlight-web:** open https://tv.fx504.duckdns.org, start a stream, pairing still works.
11. **KRdp 6.8.4:** `systemctl --user is-active app-org.kde.krdpserver.service`; `ss -ltnp | grep 3389` binds the
    Tailscale IP only; `journalctl --user -u app-org.kde.krdpserver -b` shows the drop-in arguments accepted;
    a test RDP login over Tailscale.
12. **User timers:** `loginctl show-user jguy -p Linger` (yes); `systemctl --user list-timers` lists
    files-deny-hidden.timer and sunshine-healthcheck.timer.
13. **OpenCode:** `pgrep -a opencode` — expected absent unless a unit was added; restart as its owner specifies.
14. **Flatpak GL:** run step 4a.
15. **SELinux:** `journalctl -b | grep -i avc` (or `sudo ausearch -m avc -ts boot`, owner runs).
16. Tell the owners of llamalab and fbq-repro that those containers did not come back (expected).

---

## Step 7 — Rollback per step

| Step | Rollback |
|---|---|
| 1a homepage | `docker tag ghcr.io/gethomepage/homepage:rollback-v2.8.0 ghcr.io/gethomepage/homepage:latest && cd /var/mnt/storage/docker/stacks/homepage && docker compose up -d` |
| 1b glances | Set compose `image:` back to `nicolargo/glances:rollback-4.5.9` (root-owned file), then `docker compose up -d`. |
| 2a freellmapi | `docker compose stop`; `mv data data.failed && mv data.bak-YYYYMMDD data`; set `image:` to `ghcr.io/tashfeenahmed/freellmapi:rollback-v0.16.27`; `docker compose up -d`. |
| 2b caddy | `docker tag caddy-duckdns:rollback-2.11.7 caddy-duckdns:local && docker compose up -d --no-build --force-recreate`. Not verified: `pull_policy: build` may still force a rebuild; if so, restore the Dockerfile from `~/homelab/update-2026-12/pre-caddy-Dockerfile` with `FROM caddy:2.11.7-builder` / `caddy:2.11.7`, or temporarily comment out `pull_policy: build`. The old image exists only locally: keep the rollback tag. |
| 2c moonlight-web | `docker compose down`; `rm -rf server && cp -a server.v2.10.0-<date> server`; `sed -i 's#moonlight-web-stream:v3.0.2#moonlight-web-stream:v2.10.0#' compose.yaml`; `docker compose up -d`. If Sunshine-side pairing changed: INCIDENTS 2026-08-30 clean-state reset (down, clear `server/*`, Sunshine "Unpair All Clients", up, pair admin and guest separately). |
| 3 Immich (fast) | `docker compose down`; swap the DB dir back via the pinned postgres image: `mv /x/postgres /x/postgres.failed-v3.4.2 && cp -a --reflink=auto /x/postgres.pre-v3.4.2 /x/postgres` (mount `/var/mnt/storage/immich:/x`, `--entrypoint sh -c`); restore `compose.yaml.pre-v3.4.2` and `.env.pre-v3.4.2`; `docker compose up -d`. The image tag alone cannot be reverted. |
| 3 Immich (fallback) | Logical restore per https://docs.immich.app/administration/backup-and-restore: restore old compose/.env, `docker compose create`, `docker compose start database`, then `gunzip --stdout pre-v3.4.2-dumpall.sql.gz \| sed "s/SELECT pg_catalog.set_config('search_path', '', false);/SELECT pg_catalog.set_config('search_path', 'public, pg_catalog', true);/g" \| docker exec -i immich_postgres sh -c 'psql --dbname=postgres --username="$POSTGRES_USER"'`, then `docker compose up -d`. Photos uploaded after the update stay on disk but are not in the DB. |
| 4a flatpak | `flatpak update --commit=<old> <app>` (commit from `flatpak remote-info --log flathub <app>`), `flatpak mask <app>`. Sunshine's current commit: `bccd2385373ac312c912a39b22006e4bec537877722647726820ec7f026f6c6b`. |
| 4c firmware | `fwupdmgr downgrade <device-id>` only if LVFS has an older release and the device allows it. Treat BIOS as one-way. |
| 5 OS | Pick 45.20261105 in the boot menu, or `sudo rpm-ostree rollback && systemctl reboot`. Last resort: pinned 44.20260721 (older Docker and 580.173 driver). Then INCIDENTS "DISASTER RECOVERY". |

General: never `docker system prune -a`. Do not run even `docker image prune` until every update has been accepted
for a few days; then remove the `rollback-*` tags by hand.

---

## Open decisions for the owner

1. Reboot window (step 5), coordinated with the GPU lab, the Rust build, remote-desktop work and OpenCode.
2. Whether to pin 45.20261105 before rebooting (recommended; sudo).
3. Whether OpenCode gets a systemd user unit before the reboot.
4. Who writes `IMMICH-BACKUP-PLAN.md` and where the off-disk copy lives; Immich waits until then.
5. How to edit the root-owned glances compose (Dockge editor or sudo).
6. Whether to pin versions (freellmapi tag, caddy Dockerfile) instead of floating tags.
7. Whether and when to do moonlight-web v3 (optional).
8. What to do with the stale `/etc/cdi/nvidia.yaml` (sudo).
9. Firmware: run the LVFS refresh from the desktop, and whether to enable `fwupd-refresh.timer`.
