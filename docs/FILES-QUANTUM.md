# Files (FileBrowser Quantum)

File manager with indexed search at `https://files.fx504.duckdns.org` (the old `filebrowser.` name redirects here).

| | |
|---|---|
| Stack | `/var/mnt/storage/docker/stacks/files/` (`compose.yaml`, `config.yaml`, `deny-hidden.py`, `data/`); secret-free copies in `stacks/files/` |
| Image | `gtstef/filebrowser:2.1.0-stable` (pinned) |
| Container | `files`, uid `1000:1000`, `127.0.0.1:8086`, `no-new-privileges`, `cap_drop: ALL`, healthcheck on `/health` |
| State | `data/` (mode 700): `database.sqlite` (users, access rules, JWT key) and `cache/` (search index, thumbnails) |
| Login | password only; signup and WebDAV off. Credentials in `~/.config/secrets/files.env` (mode 600), re-applied on every start |

## Sources

| Source | Host path | Access |
|---|---|---|
| Drive | `/var/mnt/storage/drive` (`Inbox/` for uploads, `Outbox/` for agent deliverables) | read-write, share links allowed |
| Home | every non-hidden top-level entry of the home directory, bound one by one | read-write, private (no share links) |
| Storage | `/var/mnt/storage/models` as `Models/` | read-only, private |

Never mounted: `/var/mnt/storage/immich`, `/var/mnt/storage/backups` (holds secret-bearing archives),
`SteamLibrary`, and every dot-entry of the home directory. Binds use `create_host_path: false`, so a missing folder
makes `up` fail instead of creating a root-owned directory. `node_modules`, `venv` and `__pycache__` are browsable but
not indexed.

## Hidden files: three layers

1. **Not mounted**: top-level dot-entries (`.ssh`, `.config`, `.local`, ...) never reach the container.
2. **Config rules**: every source hides `.`-prefixed files and folders from listings, search and preview, even with
   "show hidden files" on.
3. **Access rules**: `deny-hidden.py --apply` adds a DenyAll rule for every dot-path the container can see (`.git`,
   `.env`, ...). Needed because in 2.1.0 the download, raw and view endpoints ignore layer 2. The user timer
   `files-deny-hidden.timer` re-runs it every minute, so a new dot-file is exposed by exact-path download for at most
   about a minute.

## Operate

- Start or restart from the CLI (Dockge can't read the `env_file` path):
  `cd /var/mnt/storage/docker/stacks/files && docker compose up -d`
- New top-level folder in home: add a bind line to `compose.yaml`, `docker compose up -d`, then `./deny-hidden.py --apply`.
- Rotate the password: edit `files.env`, then `docker compose up -d --force-recreate`.
- Search: changes made through the app are indexed immediately; files written on the host appear when their folder
  is opened or at the next adaptive scan (5 minutes, backing off to 12 hours).
- Idle cost: about 50-65 MiB RAM, 0% CPU.
