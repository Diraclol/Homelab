# Immich backup and protection plan (fx504)

> **Status: PLAN ONLY. NOTHING IN THIS DOCUMENT HAS BEEN EXECUTED.**
> No package was installed, no unit created, no B2 account touched, no sudo used, no Immich container
> stopped, and nothing under `/var/mnt/storage/immich` was modified, copied or snapshotted.
> Written 2026-12-07 from a read-only investigation (inventory, three competing designs, three judges).

## 0. TL;DR

- **Today there is exactly one copy of the photos** (SATA SSD, 1,854 originals, ~30.5 GiB), plus
  Immich's own nightly DB dumps *on the same disk*. A dead SATA SSD, a stolen laptop, or a
  docker-capable agent loses everything. `INCIDENTS.md` still lists this as "accepted risk".
- **Recommended design: "Immich-native + rclone"** (won all three judges: 48 / 48 / 49 out of 60;
  restic 42, btrfs-snapshots 34-37).
  - Keep Immich's built-in nightly DB dumps and nightly SHA-1 integrity check.
  - Copy originals + dumps **off the box to Backblaze B2**, encrypted with rclone crypt, using a key
    that **cannot delete** (no `deleteFiles`). Every version is kept forever, so even root on fx504
    can only add or hide versions, never destroy them.
  - Later, add a **root-only NVMe vault with read-only btrfs snapshots** for fast local restores.
- **This week (no sudo, ~45 min + overnight upload, no Immich downtime): Phase 1** (section 3).
- **Cost: about US$0.16/month now**, ~US$0.45/month in a year (B2, first 10 GB free).
- **The one hole no on-box measure closes:** `jguy` is in the `docker` group (root-equivalent, no
  password) and both agent CLIs run without prompts. Only the off-box B2 copy (and an optional
  ThinkPad copy) survives a determined agent. Long-term fix: run agents as a separate user.

## 1. Facts this plan is built on (read-only, 2026-12-06)

| Item | Value |
|---|---|
| Immich | v3.1.0 pinned; containers `immich_server`, `immich_machine_learning`, `immich_postgres`, `immich_redis`, healthy, restart `always` |
| Upload location | `/var/mnt/storage/immich/library` (= `/data`), 40 GiB total |
| Originals to protect | `library/library` 31 GiB, `upload/` 199 MiB, `profile/`, plus **310 motion-photo originals in `encoded-video/*-MP.mp4` (0.77 GB)**. ~32-33 GB in all |
| Regenerable | `thumbs/` 417 MiB, transcodes in `encoded-video/` ~7.6 GB |
| DB | `immich/postgres` (uid 999, 0700, ~282 MB on disk); data checksums on |
| Built-in DB dumps | ON: daily 02:00, keep 14, ~29 MB each, in `library/backups/` (same disk, world-readable) |
| Built-in integrity check | daily 03:00, re-hashes every original (SHA-1 vs `asset.checksum`); currently 0 missing, 0 mismatches, 10 untracked leftovers. **No notification is sent.** |
| Trash | ON, 30 days |
| Locked Folder | several hundred assets; on disk they are ordinary files, so every copy must be encrypted |
| Ownership | `immich/` and `library/` dirs are jguy 755; **everything inside is root:root** (644/755). A plain `rm` as jguy fails; renaming the top dirs works and would make the next start come up blank |
| btrfs | SATA mounted at subvolid=5 (top level, owned by jguy); `immich/` is **not** a subvolume; no `user_subvol_rm_allowed`; scrub never run; data `single` (bit rot detectable, not repairable) |
| Free space | SATA 840 GiB; **NVMe ~124 GB** (not 148) |
| Growth | ~2.2-3.6 GiB/month of originals; ~3-4 GB/month incl. transcodes |
| Tools | rsync yes; rclone/restic/btrbk no; Homebrew yes; snapper and btrfsmaintenance installed but unconfigured; **no crontab, Linger=no** |
| Secrets (values never read) | Immich `.env` holds `DB_PASSWORD`, mode **644**; `stacks/homepage/.env` holds `HOMEPAGE_VAR_IMMICH_KEY`, mode **644**, scope unknown |

## 2. Threat coverage of the recommended design

| Threat | Immich trash/dumps | Phase 1 NVMe copy | Phase 2 vault | **B2 (crypt, no-delete key)** | ThinkPad pull (optional) |
|---|---|---|---|---|---|
| Deleted in UI/API (< 30 d) | yes | yes | yes | yes | yes |
| Force-delete / trash emptied | no | yes | yes | yes | yes |
| Agent `rm`/`mv` as jguy (no docker) | n/a | **no** (jguy-owned) | yes | yes | yes |
| Agent via docker / root | no | no | no | **yes** (only hide/overwrite; old versions stay) | yes |
| Ransomware rewriting originals | no | partly (`changed/` dir) | yes + tripwire stops upload | yes (versions) | yes |
| SATA SSD dies | no | yes | yes | yes | yes |
| Laptop stolen / fire / surge | no | no | no | **yes** | if stored elsewhere |
| Bad Immich upgrade / migration | dumps | yes | yes | yes | yes |

Recovery point: 24 h for everything. Recovery time: minutes from NVMe, ~1 h per 40 GB from B2 at
100 Mbit/s plus DB import.

## 3. THIS WEEK: Phase 1 minimum (no sudo, no downtime, ~US$0.16/month)

### 3.0 Before anything else: rescue the drafts (they live on tmpfs)

All draft scripts and units were written to the session temp folder `/tmp/<session>-1000/immich-plan/`.
**`/tmp` is tmpfs on this box: the drafts disappear at the next reboot**, and a staged OS update is
waiting for one (see HEALTH-2026-12-06.md). Copy them into the repo first. `INSTALL-STEPS.sh`
already expects `D=$HOME/homelab/backup/immich`:

```bash
DRAFTS=$(echo /tmp/*-1000/immich-plan)            # the session temp folder
mkdir -p ~/homelab/backup/immich ~/homelab/backup/alternatives
cp -a "$DRAFTS/immich-native+rclone/." ~/homelab/backup/immich/
cp -a "$DRAFTS/restic" "$DRAFTS/btrfs-snapshots" ~/homelab/backup/alternatives/   # reference only
cp -a "$DRAFTS/inventory.md" "$DRAFTS/health.md" "$DRAFTS/rpm-ostree-db-diff.txt" ~/homelab/backup/
```

None of the drafts contain secrets. Review before committing to git.

### 3.1 Phase 0: Immich settings (10 min, web UI, no root)

1. Administration > Settings > Backup: confirm DB dumps ON, 02:00, keep 14 (observed defaults).
2. Administration > Settings > Trash: optionally raise 30 -> 60 days.
3. Account Settings > API Keys: **recreate the Homepage key with only the server-statistics permission**
   and paste it into `stacks/homepage/.env`. (Its current scope is unknown; if it can delete assets,
   any jguy process can force-delete through the API.)
4. Do not change the storage template, and never set `user: 1000`/PUID on `immich_server`
   (root-owned originals are why a plain `rm` fails today).

### 3.2 Phase 1 steps (needs: a Backblaze B2 account, a password manager entry)

Source: `~/homelab/backup/immich/INSTALL-STEPS.sh`, Phase 1 (copy block by block; the file itself
refuses to run as a whole).

1. `brew install rclone`
2. **Create the B2 account** (needs the user: card, email, 2FA). Turn on **2FA** and
   **Caps & Alerts (~US$2/month cap)**. Then follow `b2/b2-setup.sh`:
   - private bucket, SSE-B2 on;
   - one lifecycle rule only, on `db-daily/` (hide after 30 d, delete 1 d later); every other prefix
     keeps all versions forever;
   - fx504 key: `b2 key create --bucket "$BUCKET" fx504-immich-nodelete listBuckets,listFiles,readFiles,writeFiles`
     (**not** the web-UI "Read and Write" preset, which includes `deleteFiles`);
   - verify with `b2 account get` that `deleteFiles` is absent, and that the script's delete test fails;
   - keep the master key only in the password manager.
3. `rclone config`: a `b2` remote plus crypt remotes as in `phase2-system/rclone.conf.example`.
   **Put the bucket name, key ID/key, crypt password AND salt in the password manager before the first
   upload.** Losing the crypt password or salt makes the B2 copy unreadable. `chmod 600 ~/.config/rclone/rclone.conf`.
4. Install `phase1-user/immich-interim-copy.{sh,service,timer}` and
   `watch-user/immich-backup-watch.{sh,service,timer}` as user units (paths in INSTALL-STEPS).
   `loginctl enable-linger jguy` (Linger is currently `no`; without it user timers stop at logout).
5. First run in the evening: `systemctl --user start --no-block immich-interim-copy.service`.
   - NVMe copy to `~/.local/share/immich-vault/current` (~40 GB, minutes). It never deletes;
     overwritten files go to `changed/<timestamp>/`.
   - B2 upload of originals + dumps from the live, root-owned source (~33 GB: ~45 min at 100 Mbit/s,
     ~7 h at 10 Mbit/s).
6. `systemctl --user enable --now immich-interim-copy.timer immich-backup-watch.timer` (03:30 nightly,
   after the 02:00 dump and 03:00 integrity check; `Persistent=true`).
7. **5-minute proof:** one random photo and the newest dump come back from B2 bit-identical
   (`sha1sum` match, `gzip -t` OK). Commands are in INSTALL-STEPS step 7.

No B2 account yet? Set `Environment=UPLOAD=0` in the service: NVMe copy only, US$0. That only
covers SATA failure and Immich-level deletion; do not stop there.

### 3.3 Phase 1 grafts (add during the same week)

- **Off-box dead-man's switch (most important graft).** The drafted watcher only uses `notify-send`,
  which an agent can silence and which needs a desktop session. Create free healthchecks.io checks
  (`immich-copy`, later `immich-offsite`, `immich-verify`) and append to each job's last line:
  ```bash
  curl -fsS -m 10 --retry 3 "https://hc-ping.com/$HC_UUID${rc:+/$rc}" >/dev/null || true
  ```
  (UUID in a 600 file, not in the unit). Email alert if a ping is late by > 1 day.
- `chmod 600 /var/mnt/storage/docker/stacks/immich/.env /var/mnt/storage/docker/stacks/homepage/.env`
  (both currently world-readable; no sudo needed, jguy owns them).
- Merge the agent rules from section 7 into the OpenCode policy draft.

Phase 1 weak points (accepted for a week or two, fixed by Phase 2): the NVMe copy and the B2 key are
jguy-owned, so an agent can delete the local copy and read the key. The key still cannot delete
anything in B2. Rotate it when moving to Phase 2.

## 4. Full setup: Phase 2 (one sudo session, ~1 h, no Immich downtime, US$0 extra)

Source: `INSTALL-STEPS.sh` Phase 2 and `phase2-system/`.

1. Static rclone verified against `SHA256SUMS` into `/usr/local/bin/rclone` (root never runs the
   jguy-writable Homebrew binary).
2. Vault on the NVMe: `/var/lib/immich-vault` root 0700, `current/` a btrfs subvolume,
   `snapshots/` holding read-only snapshots. Status JSON in `/var/lib/immich-vault-status`.
3. Scripts to `/usr/local/libexec/immich-vault/`, config + `originals.filter` to `/etc/immich-vault/`,
   rclone config to `/etc/immich-vault/rclone.conf` (root 0600). **Rotate the B2 key** (the old one
   sat in a jguy-readable file; btrfs CoW means `shred` does not erase it), delete the old key in B2,
   remove `~/.config/rclone/rclone.conf`.
4. Units: `immich-vault-snapshot.{service,timer}` (03:30) ->`OnSuccess=` `immich-vault-offsite.service`;
   `immich-vault-verify.{service,timer}` (first Sunday, 10:00).
5. `vault-snapshot.sh` (root, `/var/mnt/storage` mounted read-only for the job):
   - refuses to run if any `.immich` marker is missing or paths are symlinks;
   - **tripwire 1:** originals count dropped > 5 % and > 20 files; **tripwire 2:** > 5 % of originals
     modified (Immich never rewrites originals). Either one exits 3, leaves the mirror untouched and
     skips the upload. Override: `ALLOW_LARGE_DELETE=1`;
   - fresh `pg_dump` via `docker exec`, named like Immich's own dumps so the UI can restore it;
   - `rsync -aH --delete` into `current/`, then `btrfs subvolume snapshot -r`;
   - GFS prune 14 daily / 8 weekly / 12 monthly (~30 snapshots, ~2-3 GB overhead).
6. `vault-offsite.sh` uploads from the newest read-only snapshot: originals (filter incl. `*-MP.*`),
   newest dump to `db-daily/`, first dump of the month to `db-monthly/` (kept forever), and a restore
   kit (compose.yaml, `.env` with secrets blanked, scripts).
7. First runs by hand, then enable the timers, then retire Phase 1 (`~/.local/share/immich-vault`
   frees ~40 GB on the NVMe).
8. Proofs, as jguy without sudo: `ls /var/lib/immich-vault/snapshots` and `touch` both give
   "Permission denied"; as root, touching inside a snapshot gives "Read-only file system".

### Phase 2 grafts (from the competing designs, not yet in the drafts)

- healthchecks.io ping from snapshot, offsite and verify jobs (one check each).
- **B2 object-count regression alert:** record `rclone size --json` per run; alert if the count drops.
- **Weekly prune guard:** skip pruning and alert if the newest snapshot has < 90 % of the files of the
  35-day maximum, or any snapshot is dated in the future. Plus a hard cap: refuse a prune that would
  delete more than 40 snapshots.
- Store `compose.yaml`, `.env` (root 0600) and the running image digests in each vault snapshot.
- Restores into the live tree require `CONFIRM_PRODUCTION=yes`.
- Run the backup steps in a container with `--cap-drop ALL --read-only --security-opt no-new-privileges`
  and the photos mounted `:ro` where practical.
- Rotating partial verification: 1/4 of the vault per week, ~1/52 of B2 per week.

## 5. Hardening that does not touch photo data (sudo, user decides)

| Change | Why | Command / place |
|---|---|---|
| Enable monthly btrfs scrub; **scrub once before the first backup** | never run; data is single-copy, so detect rot before copying it | `/etc/sysconfig/btrfsmaintenance`: `BTRFS_SCRUB_MOUNTPOINTS="/var/mnt/storage:/var"`; `sudo systemctl enable --now btrfs-scrub.timer`; `sudo btrfs scrub start -B /var/mnt/storage` |
| fstab `nofail,x-systemd.device-timeout=15s` on the SATA line + docker drop-in `RequiresMountsFor=/var/mnt/storage` | a dead SATA disk currently drops the box into emergency mode; the drop-in keeps Docker from starting on an empty mountpoint | `/etc/fstab`; `/etc/systemd/system/docker.service.d/storage.conf` |
| Compose long-syntax binds with `create_host_path: false` | a renamed `immich/` or `library/` then makes startup fail instead of starting a blank Immich and an empty Postgres | edit `stacks/immich/compose.yaml` (config only) |
| `sudo chown root:root /var/mnt/storage/immich/library` (and optionally `/var/mnt/storage/immich`) | stops jguy processes renaming the folders | ownership of two directory entries only, no file content touched. **Needs explicit approval** (it is inside the Immich tree) |
| Remove jguy from `docker`, or run OpenCode / the other agent CLI as a separate user outside `docker` and `wheel` | the only real fix for agent risk; until then only B2 is agent-proof | `sudo gpasswd -d jguy docker`, then `sudo docker` / Dockge |

## 6. Optional extras

- **ThinkPad (jun-t14) third copy:** `t14-optional/immich-pull.ps1` pulls weekly from B2 with a
  **read-only** key (`immich-readonly`, created in `b2-setup.sh`). fx504 holds no ThinkPad credential.
  Needs BitLocker/Device Encryption on the T14 and ~45-100 GB free (unknown). The T14's tailnet key
  expires 2027-05-07. RPO is unbounded because the laptop is often offline; it is a bonus, not a tier.
- **B2 Object Lock** (governance mode, ~30 days) on the originals prefix: protects even against a leaked
  master key. Must be enabled at bucket creation (or via support later); test an upload afterwards.
- **Phase 3 (needs explicit approval; touches the photo tree):** make `/var/mnt/storage/immich` a
  btrfs subvolume for atomic DB+files snapshots on the SATA disk. ~10 min Immich downtime. Not part
  of this plan by default.
- **Do not** take a whole-disk jguy-owned snapshot of `/var/mnt/storage`: jguy can clear its
  read-only flag, cannot delete it, and it pins Steam/models/Docker churn.

## 7. Agent-safety layer

What protects what:

1. **Filesystem:** originals root-owned (already true); vault root 0700 (Phase 2).
2. **Off-box, undeletable:** B2 with the no-delete key and all versions kept. This is the backstop.
3. **Detection off the box:** healthchecks.io pings (a disabled timer shows up as a missed ping).
4. **Permission rules (speed bump, not a sandbox).**

The OpenCode draft `docs/opencode-permissions.draft.jsonc` now exists and already has a final
Immich section (`*immich*` asks; `*/storage/immich*` and read/edit of `/var/mnt/storage/immich*`,
`/mnt/storage/immich*` denied). Append these from `~/homelab/backup/immich/opencode/permission-additions.jsonc`
(last-match-wins, so they must stay at the very end, after any allow-all):

- deny shell `*immich-vault*`, `*immich-interim*`, `*immich-backup*`, `*/etc/immich-vault*`,
  `*stacks/immich*`, `*immich_*` (all container names);
- deny shell `*rclone*`, `b2 *`, `*btrfs *`, `*chattr*`, `*mkfs*`, `*wipefs*`, `*systemctl*immich*`;
- deny `*docker*system prune*`, `*docker*volume rm*`, `*docker*volume prune*`, `*docker*down*-v*`,
  `*docker*--privileged*`, `*docker*-v /:*`, `*docker*/var/mnt/storage:*`;
- ask for `*:2283*` and `*photos.fx504*` (the Immich API);
- deny read/edit of `~/.config/rclone/*`, `/var/lib/immich-vault*`, `/etc/immich-vault/*`,
  `~/.config/systemd/user/immich-*`, `/var/mnt/storage/docker/stacks/immich/*`, and the homepage `.env`
  (holds the Immich key).
- Also cover alias names the inventory found: `/mnt/storage/...`, relative `immich` from
  `/var/mnt/storage`, container paths `/data`, `/var/lib/postgresql/data`, volume `immich_model-cache`.

Known limits: a variable or script that expands to the path (`d=/var/mnt/storage; ls "$d/immich"`)
is not caught, and any `docker run` with a different mount spelling is not either. **The other coding
agent CLI on this box runs with permission prompts bypassed and has no Immich, docker or API deny
rules at all;** add the equivalent denies there as well, or stop using bypass mode on this host.

## 8. Restore procedures (full commands: `restore/restore-runbook.sh`)

| # | Scenario | Procedure | Downtime | RPO |
|---|---|---|---|---|
| R1 | a few photos deleted in Immich | Trash > Restore; else copy from a vault snapshot and re-upload | 0 | 0 |
| R2 | files deleted/corrupted on disk, DB fine | `sudo rsync -aH --ignore-existing <snapshot>/upload-location/ /var/mnt/storage/immich/library/` | 0 | <= 24 h |
| R3 | DB lost/corrupt | Administration > Maintenance > Restore database backup (takes a restore point, rolls back on failure); or CLI: stop server, move `postgres/` aside, fresh DB, `gunzip \| sed search_path \| psql --single-transaction -v ON_ERROR_STOP=on` | 10-15 min | <= 24 h |
| R4 | SATA SSD dead | new disk; library from vault (or B2); DB per R3; stacks from `~/homelab` + password manager | 1-2 h after disk swap | <= 24 h |
| R5 | box lost | new host; rclone + crypt config from the password manager; pull from B2 (`--b2-version-at <time>` if tampered); recreate `.immich` markers; restore DB; regenerate thumbs/transcodes | ~half a day | <= 24-48 h |

Never `docker compose down -v`. Restores into the live tree require `CONFIRM_PRODUCTION=yes` (graft).

## 9. Restore drills and monitoring

| When | What | How |
|---|---|---|
| Nightly 03:00 | Immich integrity check (every original re-hashed) | built in; watcher polls the result |
| Nightly 03:30 | copy/vault + offsite; tripwires | healthchecks.io ping per job |
| Every 6 h | watcher: stale/failed status, integrity missing/corrupt > 0 | `notify-send` + (graft) healthchecks |
| Monthly, automatic | `vault-verify.sh`: newest dump into a throwaway `--network none` tmpfs Postgres (same image digest); every original the DB lists exists with Immich's recorded SHA-1; `rclone cryptcheck --one-way`; 10 random originals downloaded from B2 and compared; result `verify.json` | `immich-vault-verify.timer` |
| Quarterly, manual | `sudo drill/full-drill.sh`: throwaway Immich at `127.0.0.1:2284` (project `immich-drill`) on a reflink copy of a snapshot; record measured RTO in `RECOVERY.md` section 7 | user |
| Yearly, manual | `sudo drill/full-drill.sh b2`: same, everything from B2 (fire scenario) | user |
| Monthly | btrfs scrub (after enabling) | `btrfs-scrub.timer` |

Phase 1 only has the 5-minute proof (3.2 step 7). Repeat it monthly until Phase 2 exists.

## 10. Space and cost

| Item | Now | In 12 months |
|---|---|---|
| B2 storage (originals + dumps + kit) | ~33.5 GB -> **~US$0.16/month** | ~70-80 GB -> ~US$0.45-0.50/month |
| B2 egress / API | free (3x stored per month covers checks and a full restore) | same |
| healthchecks.io | free tier | free |
| NVMe vault | ~40 GB + 2-3 GB snapshots of 124 GB free | ~85 GB; exclude transcodes (-7.6 GB) or prune Docker images (23.7 GB reclaimable) if tight |
| ThinkPad (optional) | free | free |

Set B2 Caps & Alerts so a runaway upload (or an agent uploading junk with the writeFiles key) cannot
cost more than ~US$2/month. A hit cap also stops real backups, so the healthchecks alert matters.

## 11. Decisions needed from the user

1. **Create a Backblaze B2 account** (card, 2FA, Caps & Alerts) and accept ~US$0.16/month. Without it
   Phase 1 is NVMe-only.
2. Accept that the off-site copy is **encrypted with a password only you hold** (password manager entry
   for crypt password + salt + keys before the first upload).
3. Approve `loginctl enable-linger jguy` for Phase 1 user timers.
4. Schedule the one sudo session for Phase 2 and the hardening in section 5.
5. Approve or decline `chown root:root` on `immich/library` (touches directory ownership in the Immich tree).
6. Decide on the docker group: remove jguy, or run agents as a separate user. Until then, only B2 is agent-proof.
7. Optional: ThinkPad third copy (needs BitLocker), B2 Object Lock, Phase 3 subvolume migration.

## 12. Doc follow-ups once the backup runs

- `INCIDENTS.md`: replace "Photos are unrecoverable (accepted risk, no backup)".
- `RECOVERY.md` section 7: fill with R1-R5 and the measured drill RTO.
- `AUDIT-2026-12.md`: Immich restart policy is `always` (not `unless-stopped`); `immich_postgres` uses a
  bind mount of `immich/postgres`, not a model-cache volume.

## 13. Alternatives considered (drafts kept for reference)

- **restic** (42/60): append-only rest-server on NVMe, weekly B2, ThinkPad pull. Strong, but the most
  moving parts, a public `backup.*` Caddy route, nothing until sudo, and a bucket-wide
  `daysFromHidingToDeleting=30` rule that lets a root attacker hide everything and have B2 purge it.
- **btrfs-snapshots** (34-37/60): hourly root snapshots + NVMe send/receive. $0, but no off-box copy,
  needs root for everything, and requires migrating the live photo tree into a subvolume.
