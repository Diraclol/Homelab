# FileBrowser Quantum ("files"), staged 2026-12-06

**Status:** running and verified on fx504 at `127.0.0.1:8086`, served at `https://files.fx504.duckdns.org`. The legacy FileBrowser was retired on 2026-12-06 (`filebrowser.fx504.duckdns.org` redirects here).
**Why:** upstream FileBrowser was archived on 2026-09-01 and gets no more security fixes. Quantum is the maintained fork, adds indexed search across several sources, and has a clearer layout.

## What's deployed

| | |
|---|---|
| Stack | `/var/mnt/storage/docker/stacks/files/`: `compose.yaml`, `config.yaml`, `deny-hidden.py`, `data/`. Secret-free copies are in `stacks/files/` in this repo. |
| Image | `gtstef/filebrowser:2.1.0-stable` (`sha256:17de8d0ac6a6bcfd5ef9aca43d6c0aa2fd031a07d6ee9b8a3b7c6c646efe35bf`, upstream `v2.1.0-stable`, 2026-11-24). This is the newest stable release; 2.2.0 is still beta. |
| Container | `files`, runs as `1000:1000`, port `127.0.0.1:8086->80`, `restart: unless-stopped`, healthcheck on `/health`, `no-new-privileges`, `cap_drop: ALL`, logs capped at 3 x 10 MB |
| State | `data/` (mode 700): `database.sqlite` holds users, access rules and the JWT signing key; `cache/` holds the search index (`sql/index_all.db`) and thumbnails (capped at 1 GiB). |
| Login | Password auth only. Signup off, WebDAV off. The admin user is `jguy`. The password lives in `~/.config/secrets/files.env` (mode 600, `FILES_USER` / `FILES_PASSWORD`). Compose loads it with `env_file`, and `config.yaml` reads it as `${FILES_PASSWORD}`. It is re-applied on every start, so to rotate it you edit the file and run `docker compose up -d --force-recreate`. |

## Sources

| Source | In container | From host | Access |
|---|---|---|---|
| **Drive** | `/srv/drive` | `/var/mnt/storage/drive` (`Inbox/` uploads, `Outbox/` agent deliverables) | read-write; share links allowed |
| **Home** | `/srv/home` (root-owned tmpfs) | Each non-hidden top-level entry of `/var/home/jguy`: Desktop, Diraclol.github.io, Documents, Downloads, homelab, Music, Pictures, Projects, Public, Templates, Videos, Workspace (read-write), plus `fx504-snapshot.sh` (read-only) | read-write; `private: true` (no share links) |
| **Storage** | `/srv/storage` (root-owned tmpfs) | `Backups/` from `/var/mnt/storage/backups`, `Models/` from `/var/mnt/storage/models` | read-only (`:ro` mounts and `readOnly: true`); private |

- **Never mounted:** `/var/mnt/storage/immich`, `/var/mnt/storage/SteamLibrary`, and every dot-entry in the home directory. That includes `.steam` and `.local/share/Steam`; there are no non-hidden game libraries.
- **No host directories get created:** every source bind uses `create_host_path: false`, so a missing folder makes `up` fail instead of Docker creating a root-owned directory. This already happened once: `~/dev` was deleted while I was staging, and the guard stopped the start. The tmpfs roots hold the mountpoints and can't be written by the app.
- **Kept out of search:** `node_modules`, `venv` and `__pycache__` are still browsable but aren't indexed. That keeps about 57k library files out of search results.
- **New top-level folders in home:** add one bind line to `compose.yaml`, run `docker compose up -d`, then run `./deny-hidden.py --apply`.

## How hidden files are protected (three layers)

1. **Not mounted.** Top-level dot-entries never reach the container: `.ssh`, `.config` (including `secrets/`), `.local`, `.cache`, `.docker`, agent config folders, `.bashrc` and so on. Every endpoint returns 404 for them. The app also can't write to them, even if it were compromised.
2. **Config rules.** Every source has `folderStartsWith: "."` and `fileStartsWith: "."`. Dot-paths don't appear in the index, listings or search, or through the resources, preview and metadata APIs. This holds even when the user turns on the "show hidden files" preference (tested).
3. **Access rules from `deny-hidden.py --apply`.** The script adds a DenyAll rule for every dot-path the container can see: 322 today, all in Home (`.git` folders, `.env` files, agent config folders, `.github`, node_modules dotfiles). A rule on a folder covers everything inside it. This layer is needed because in v2.1.0 the download endpoints (`/api/resources/download`, `/api/raw`, `/api/resources/view`) only check access rules and ignore layer 2. Before the rules existed I confirmed that `homelab/.git/` downloaded as a 960 KB zip and `homelab/stacks/caddy/.env` could be read by exact URL. That was 14 leaks out of 92 probes; after the rules there were 0.

**Remaining gap (verified 2026-12-06, broader than first thought):** until `deny-hidden.py --apply` has run, a NEW dot-file/dot-folder is hidden from listings and search, but an authenticated session can still get it via exact-path download/raw/view, file-watcher, single- or multi-file zip, server-side copy into Drive, and inside ANY ancestor-folder zip/tar.gz (no file name needed). Mitigation: the user timer `files-deny-hidden.timer` (installed 2026-12-06) runs the script **every minute**, so the window is at most ~1 minute. Note: user timers only run while jguy's user manager is running (Linger=no). The upstream bug (download endpoints ignore hidden-file rules) is worth reporting to the Quantum project privately.

I didn't use the documented global rule (`folderPath: "/"` with `ignoreHidden: true`). In v2.1.0 that rule makes every non-root folder count as excluded for API calls, which stops the index from refreshing when you open a folder.

## Verification (2026-12-06, real API calls to 127.0.0.1:8086)

**Authentication**
- With no token, every protected endpoint returned 401: `/api/resources`, `/api/resources/download`, `/api/raw`, `/api/tools/search`, `/api/settings/sources`, `/api/users`, `/api/access`, and `POST /api/resources`.
- A bogus JWT got 401. A wrong password got 401. Signup returned 405, and `jguy` is still the only user. `PROPFIND /dav/` returned 404.
- Logging in as `jguy` with the saved password returned 200.

**Listing each source**
- `Drive /` shows `Inbox/`, `Outbox/`.
- `Home /` shows the 12 folders above plus `fx504-snapshot.sh`, with 0 dot-items.
- `Storage /` shows `Backups/`, `Models/`.
- `Home /homelab/` shows `docs/`, `stacks/`, `systemd/`, `README.md`, `update_notion_ceg3155.py`. `.git` and `.gitignore` are not listed.

**Search**
- `README.md` in Home: 99 hits in 6 ms, which matches the count on the host. Hits include `homelab/README.md`, `homelab/systemd/README.md` and `homelab/stacks/caddy/README.md`.
- Searching `.env`, `.git`, `gitignore`, `config`, `known_hosts`, `HEAD`, `.ssh` and `secrets` returned 0 results with any dot-path segment.
- I wrote `Drive/Outbox/probe.txt` on the host. Once the folder was opened, searching for it returned `Outbox/probe.txt` in 1 ms. The file was then deleted, and its index entry cleared at the next scan.

**Hidden paths (92 probes: info, content, download, raw, preview, metadata, view, stream, list, items, zip download)**
- `.ssh/known_hosts`, `.ssh/`, `.config/secrets/files.env`, `.config/secrets/web.env` and `.bashrc` all returned 404.
- `homelab/.git/config`, `homelab/.git/`, `homelab/stacks/caddy/.env`, `homelab/.gitignore` and an agent config folder under `Workspace/` were refused (403, 404 or 500) on every endpoint. `../` traversal was refused too.
- Result: 0 leaks out of 92 probes, both after adding the rules and after a container restart.
- Archive, copy or move out of hidden paths, and upload, PUT or DELETE inside them, were all refused. The file-watcher on `caddy/.env` returned 403. The target files were byte-identical afterwards.

**Writes**
- Uploading `Drive:/Inbox/fbq-upload-owner-test.txt` returned 200, and the host file is uid 1000, gid 1000, mode 0644. A folder created through the API is uid 1000, mode 0755. Both were deleted through the API.
- Writes to Storage returned 403, as did creating anything at the Home root.
- Share links from Home or Storage returned 403 ("source is private"); Drive allows them.

**Secrets:** neither `/api/settings` nor `/api/settings/config` contains the password, and neither do the container logs.

## Resources
- **Idle:** about 48–64 MiB RAM, 0% CPU, 14 PIDs. `data/` is 2.2 MB, of which the index is 1.5 MB.
- **Indexing:** a cold index of Home (1001 folders, 2672 files) takes about 0.4 s. All sources are indexed about 1.8 s after the container starts.
- **How new files show up in search:** there's no inotify. Changes made through FileBrowser are searchable immediately. Files written directly on the host appear once their folder is opened in the UI, or at the next adaptive scan (5 minutes, backing off to 12 hours for idle folders). Deletions made on the host stay in search results until that scan.

## Operations
- **Start or restart from the host CLI:** `cd /var/mnt/storage/docker/stacks/files && docker compose up -d`. Dockge's container can't read the `env_file` path.
- **Hidden-path rules:** `./deny-hidden.py` shows what's missing; `./deny-hidden.py --apply` adds the rules. It runs automatically every minute via the installed user timer `files-deny-hidden.timer` (unit files in `systemd/`).
- **Password manager:** copy the password from `files.env` into the password manager, as the house rule says.

## Cut-over plan
1. **Caddy** (main session): add the route below. Quantum trusts `X-Forwarded-*` from `172.16.0.0/12`, which is how host-network Caddy arrives through docker-proxy. That gives Secure cookies and real client IPs for login rate limiting.
   ```
   @files host files.fx504.duckdns.org
   handle @files {
   	reverse_proxy 127.0.0.1:8086
   }
   ```
2. **Test in a browser:** log in, browse, search, upload to Drive/Inbox.
3. **Dashboard:** add a Homepage tile (the `fx504-expose-service` skill does this).
4. **Retire the old FileBrowser** once the user approves:
   - Run `docker compose down` in `stacks/filebrowser`.
   - Point `filebrowser.fx504.duckdns.org` at `127.0.0.1:8086`, or redirect it to `files.`.
   - Remove the old tile and archive `stacks/filebrowser/data/`.
   - Update `STATE.md`.
5. **Rollback:** the legacy stack is archived at `/var/mnt/storage/backups/cleanup-2026-12-06/filebrowser-stack-retired.tgz`; restoring it means extracting that to `/var/mnt/storage/docker/stacks/filebrowser`, pulling `filebrowser/filebrowser:v2.63.23` again, `docker compose up -d`, and pointing the Caddy `@filebrowser` route back at `127.0.0.1:8085`. Cut-over steps 1–4 above are done (2026-12-06).

**Change 2026-12-06 (after verification):** `Storage/Backups` is no longer mounted — the backups tree holds secret-bearing archives (old `.env` files inside `.tgz`), which the dot-path rules cannot catch. Storage now shows only `Models/` (read-only). Backups are not mounted on purpose.
