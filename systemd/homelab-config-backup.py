#!/usr/bin/python3
"""Nightly backup of the homelab configs and app databases (not photos, not models).

Writes /var/home/jguy/backups/homelab-configs/homelab-configs-<stamp>.tar.zst plus
<archive>.sha256 and <archive>.manifest.txt, keeps the newest KEEP archives.

- SQLite files are never copied live: each one is snapshotted with the SQLite online
  backup API from a read-only connection (mode=ro), checked with PRAGMA integrity_check,
  and the snapshot goes into the archive at the original path (-wal/-shm left out).
- Root-only paths (stacks/caddy/data, stacks/caddy/config) are read by a throwaway
  alpine container that mounts them read-only, has no network, and streams a tar to
  stdout; the archive itself is always written by this user.
- Photos (/var/mnt/storage/immich) are never read: only the immich stack's top-level
  compose/.env text files are included.
On failure it posts to ntfy if ~/.config/secrets/ntfy-backup.env exists.
Restore: docs/RECOVERY.md in ~/homelab.
"""
import datetime, hashlib, io, os, shutil, socket, sqlite3, stat, subprocess, sys, tarfile, time, traceback

HOME = "/var/home/jguy"
DEST = f"{HOME}/backups/homelab-configs"
STACKS = "/var/mnt/storage/docker/stacks"
KEEP = 7
MIN_FREE = 2 * 1024**3            # refuse to run with less than 2 GiB free on the NVMe
MAX_FILE = 64 * 1024**2           # ordinary files above this are skipped (DB snapshots exempt)
ROOT_ONLY = {"caddy/data", "caddy/config"}   # unreadable as jguy -> container
CONTAINER_IMAGE = "alpine:latest"            # already local; --pull never

SKIP_DIRS = {"cache", ".cache", "node_modules", "__pycache__", "logs", "log", "cuda-cache"}

def skip_file_generic(name):
    if name.endswith(("-wal", "-shm", "-journal", ".log", ".pid", ".sock")):
        return True
    if ".log." in name:                       # rotated logs: sunshine.log.3, x.log.1
        return True
    return False

def stacks_filter(rel, is_dir, size):
    """rel is relative to STACKS. Return True to include (dirs: descend)."""
    parts = rel.split("/")
    top = parts[0]
    if top == "immich":                       # photos are off-limits: stack text files only
        if is_dir:
            return len(parts) == 1
        return len(parts) == 2 and (parts[1].startswith("compose") or parts[1].startswith(".env")
                                    or parts[1].endswith((".yaml", ".yml", ".example")))
    if rel in ROOT_ONLY:
        return False
    if rel == "files/data/cache" or rel.startswith("files/data/cache/"):
        return False
    if rel.startswith("llamacpp/lab"):        # big lab logs/results: only .md/.json
        if is_dir:
            return True
        return parts[-1].endswith((".md", ".json")) and size <= 8 * 1024**2
    return True

def localbin_filter(rel, is_dir, size):
    return is_dir or size <= 256 * 1024       # scripts; skip big binaries (uv, llmfit, ...)

def sparky_filter(rel, is_dir, size):
    """Sparky data: database, seed notes and imports; not the progress photos or their thumbnails."""
    top = rel.split("/")[0]
    return top not in ("photos", "thumbs")

def sunshine_filter(rel, is_dir, size):
    return not os.path.basename(rel).startswith("sunshine.log")

SOURCES = [  # (absolute root, archive prefix, extra filter)
    (STACKS, "stacks", stacks_filter),
    ("/var/mnt/storage/sparky-data", "sparky-data", sparky_filter),
    (f"{HOME}/.config/opencode", "home/.config/opencode", None),
    (f"{HOME}/.config/secrets", "home/.config/secrets", None),
    (f"{HOME}/.config/systemd/user", "home/.config/systemd/user", None),
    (f"{HOME}/.local/bin", "home/.local/bin", localbin_filter),
    (f"{HOME}/.var/app/dev.lizardbyte.app.Sunshine/config/sunshine",
     "home/.var/app/dev.lizardbyte.app.Sunshine/config/sunshine", sunshine_filter),
]

def is_sqlite(path):
    try:
        with open(path, "rb") as f:
            return f.read(16) == b"SQLite format 3\x00"
    except OSError:
        return False

def snapshot_db(src, dst):
    last = None
    for attempt in range(5):
        try:
            s = sqlite3.connect(f"file:{src}?mode=ro", uri=True, timeout=30)
            d = sqlite3.connect(dst)
            s.backup(d)
            res = d.execute("PRAGMA integrity_check").fetchone()[0]
            tables = d.execute("SELECT count(*) FROM sqlite_master WHERE type='table'").fetchone()[0]
            d.close(); s.close()
            if res != "ok":
                raise RuntimeError(f"integrity_check: {res}")
            return tables
        except Exception as e:                # busy / changed under us -> retry
            last = e
            if os.path.exists(dst):
                os.remove(dst)
            time.sleep(3)
    raise RuntimeError(f"snapshot failed for {src}: {last}")

def notify_failure(msg):
    env = f"{HOME}/.config/secrets/ntfy-backup.env"
    if not os.path.exists(env):
        return
    cfg = dict(l.strip().split("=", 1) for l in open(env) if "=" in l and not l.startswith("#"))
    try:
        subprocess.run(["curl", "-s", "-m", "20", "-o", "/dev/null",
                        "-H", f"Authorization: Bearer {cfg['NTFY_TOKEN']}",
                        "-H", "Title: homelab config backup FAILED", "-H", "Priority: high",
                        "-H", "Tags: warning", "-d", msg[:1000], f"{cfg['NTFY_URL']}/{cfg['NTFY_TOPIC']}"],
                       timeout=30)
    except Exception:
        pass

def main():
    t0 = time.time()
    os.makedirs(DEST, mode=0o700, exist_ok=True)
    os.chmod(DEST, 0o700)
    free = shutil.disk_usage(DEST).free
    if free < MIN_FREE:
        raise RuntimeError(f"only {free/1024**3:.1f} GiB free on {DEST}")
    stamp = datetime.datetime.now().strftime("%Y-%m-%d_%H%M")
    name = f"homelab-configs-{stamp}.tar.zst"
    final = os.path.join(DEST, name)
    partial = final + ".partial"
    work = os.path.join(DEST, f".work-{stamp}")
    os.makedirs(work, mode=0o700)
    manifest = []                             # (kind, mode, owner, size, path)
    dbnotes = []
    skipped = []
    try:
        zst = subprocess.Popen(["/usr/bin/zstd", "-q", "-6", "-T2", "-o", partial],
                               stdin=subprocess.PIPE)
        tar = tarfile.open(fileobj=zst.stdin, mode="w|", format=tarfile.PAX_FORMAT)

        def add(path, arc):
            ti = tar.gettarinfo(path, arcname=arc)
            if ti.isreg():
                with open(path, "rb") as f:
                    tar.addfile(ti, f)
            else:
                tar.addfile(ti)
            manifest.append((ti.type.decode() if isinstance(ti.type, bytes) else ti.type,
                             oct(ti.mode), ti.uname or ti.uid, ti.size, arc))

        for root, prefix, flt in SOURCES:
            if not os.path.isdir(root):
                skipped.append(f"missing source {root}")
                continue
            for dirpath, dirnames, filenames in os.walk(root, followlinks=False,
                                                      onerror=lambda e: skipped.append(f"walk: {e}")):
                reldir = os.path.relpath(dirpath, root)
                reldir = "" if reldir == "." else reldir
                keep = []
                for d in sorted(dirnames):
                    rel = f"{reldir}/{d}" if reldir else d
                    full = os.path.join(dirpath, d)
                    if os.path.islink(full):       # symlinked dir: store the link only
                        add(full, f"{prefix}/{rel}")
                        continue
                    if d in SKIP_DIRS or (flt and not flt(rel, True, 0)):
                        continue
                    keep.append(d)
                dirnames[:] = keep
                if reldir:
                    add(dirpath, f"{prefix}/{reldir}")
                for fn in sorted(filenames):
                    rel = f"{reldir}/{fn}" if reldir else fn
                    full = os.path.join(dirpath, fn)
                    try:
                        st = os.lstat(full)
                    except OSError as e:
                        skipped.append(f"{full}: {e}")
                        continue
                    if flt and not flt(rel, False, st.st_size):
                        continue
                    if stat.S_ISLNK(st.st_mode):
                        add(full, f"{prefix}/{rel}")
                        continue
                    if not stat.S_ISREG(st.st_mode) or skip_file_generic(fn):
                        continue
                    if is_sqlite(full):
                        snap = os.path.join(work, "db.snap")
                        tables = snapshot_db(full, snap)
                        ti = tar.gettarinfo(full, arcname=f"{prefix}/{rel}")
                        ti.size = os.path.getsize(snap)
                        with open(snap, "rb") as f:
                            tar.addfile(ti, f)
                        manifest.append(("0", oct(ti.mode), ti.uname or ti.uid, ti.size, ti.name))
                        dbnotes.append(f"{prefix}/{rel}: sqlite online backup (read-only conn), "
                                       f"integrity ok, {tables} tables, {ti.size} bytes")
                        os.remove(snap)
                        continue
                    if st.st_size > MAX_FILE:
                        skipped.append(f"{full}: {st.st_size} bytes > limit")
                        continue
                    try:
                        add(full, f"{prefix}/{rel}")
                    except PermissionError as e:
                        skipped.append(f"{full}: {e}")

        # Root-only paths through a throwaway read-only container (no network, no pull).
        for rel in sorted(ROOT_ONLY):
            cmd = ["docker", "run", "--rm", "--pull", "never", "--network", "none",
                   "--cap-drop", "ALL", "--cap-add", "DAC_READ_SEARCH",
                   "-v", f"{STACKS}/{rel}:/src:ro", CONTAINER_IMAGE,
                   "tar", "-C", "/src", "-cf", "-", "."]
            p = subprocess.Popen(cmd, stdout=subprocess.PIPE)
            with tarfile.open(fileobj=p.stdout, mode="r|") as inner:
                for m in inner:
                    sub = m.name[2:] if m.name.startswith("./") else m.name
                    sub = "" if sub in (".", "") else sub
                    m.name = f"stacks/{rel}/{sub}".rstrip("/")
                    if m.isreg():
                        tar.addfile(m, inner.extractfile(m))
                    elif m.isdir() or m.issym():
                        tar.addfile(m)
                    else:
                        continue
                    manifest.append((m.type.decode() if isinstance(m.type, bytes) else m.type,
                                     oct(m.mode), m.uname or m.uid, m.size, m.name))
            if p.wait() != 0:
                raise RuntimeError(f"container tar of {rel} exited {p.returncode}")
            dbnotes.append(f"stacks/{rel}: read as root by throwaway alpine container (ro mount)")

        elapsed = time.time() - t0
        head = [f"homelab config backup {stamp} on {socket.gethostname()}",
                f"files: {len(manifest)}   elapsed: {elapsed:.1f}s",
                "sources: " + ", ".join(s[0] for s in SOURCES),
                "excluded: /var/mnt/storage/immich (never read), stacks/immich except compose/.env, "
                "docker/data, models, tmp-lab, llamacpp/lab except *.md/*.json, cuda-cache, "
                "files/data/cache, caches, logs, -wal/-shm, ~/.local/bin files > 256 KB",
                "", "== databases / special =="] + dbnotes + ["", "== skipped =="] + (skipped or ["(none)"]) + \
               ["", "== files (type mode owner size path) =="] + \
               [f"{k} {m} {o} {s} {p}" for k, m, o, s, p in manifest]
        text = "\n".join(head) + "\n"
        ti = tarfile.TarInfo("MANIFEST.txt")
        data = text.encode()
        ti.size, ti.mtime, ti.mode = len(data), int(time.time()), 0o600
        tar.addfile(ti, io.BytesIO(data))
        tar.close()
        zst.stdin.close()
        if zst.wait() != 0:
            raise RuntimeError("zstd failed")
        # verify the stream decodes before publishing it
        subprocess.run(["/usr/bin/zstd", "-q", "-t", partial], check=True)
        os.chmod(partial, 0o600)
        os.rename(partial, final)
        h = hashlib.sha256()
        with open(final, "rb") as f:
            for chunk in iter(lambda: f.read(1 << 20), b""):
                h.update(chunk)
        with open(final + ".sha256", "w") as f:
            f.write(f"{h.hexdigest()}  {name}\n")
        with open(final + ".manifest.txt", "w") as f:
            f.write(text)
        for p_ in (final + ".sha256", final + ".manifest.txt"):
            os.chmod(p_, 0o600)
        # retention
        archives = sorted(x for x in os.listdir(DEST)
                          if x.startswith("homelab-configs-") and x.endswith(".tar.zst"))
        for old in archives[:-KEEP]:
            for suffix in ("", ".sha256", ".manifest.txt"):
                try:
                    os.remove(os.path.join(DEST, old + suffix))
                except FileNotFoundError:
                    pass
        size = os.path.getsize(final)
        print(f"OK {final} {size/1024**2:.1f} MiB, {len(manifest)} entries, "
              f"{len(dbnotes)} db/special, {len(skipped)} skipped, {time.time()-t0:.1f}s")
    finally:
        if 'zst' in locals() and zst.poll() is None:
            zst.kill(); zst.wait()
        shutil.rmtree(work, ignore_errors=True)
        if os.path.exists(partial):
            os.remove(partial)

if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        traceback.print_exc()
        notify_failure(f"{type(e).__name__}: {e}")
        sys.exit(1)
