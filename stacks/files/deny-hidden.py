#!/usr/bin/env python3
"""deny-hidden.py - keep a DenyAll access rule on every dot-path FileBrowser Quantum can see.

Why: in Quantum v2.1.0 the config.yaml `rules` (folderStartsWith/fileStartsWith ".") keep dot-files
out of the index, listings, search and the resources/preview API, but the download endpoints
(/api/resources/download, /api/raw, /api/resources/view) only enforce *access rules*. Verified on
2026-12-06: without these rules homelab/.git/ could be fetched as a zip by direct URL.

This script lists dot-entries from INSIDE the running container (exactly what the app can reach),
and adds a DenyAll access rule for each one that lacks it. A rule on a dot-folder covers everything
below it; rules also block uploads/copies/archives into those paths. Idempotent. Dry-run by default.

Re-run with --apply after creating new dot-files/folders under Drive/Home/Storage
(e.g. a new repo's .git or a new stack's .env).

Usage:
  ./deny-hidden.py            # dry run: show what is missing
  ./deny-hidden.py --apply    # add the missing DenyAll rules

Credentials come from the env file (FILES_USER / FILES_PASSWORD) and are never printed.
"""
import argparse
import json
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request

# container path of each source -> source name (must match config.yaml)
SOURCES = {"/srv/drive": "Drive", "/srv/home": "Home", "/srv/storage": "Storage"}


def read_env(path):
    vals = {}
    with open(path) as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                vals[k] = v
    return vals


def call(base, method, path, params=None, token=None, body=None, headers=None):
    url = base + path + ("?" + urllib.parse.urlencode(params) if params else "")
    hdrs = dict(headers or {})
    data = None
    if body is not None:
        data = json.dumps(body).encode()
        hdrs["Content-Type"] = "application/json"
    if token:
        hdrs["Authorization"] = "Bearer " + token
    req = urllib.request.Request(url, data=data, method=method, headers=hdrs)
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()


def hidden_entries(container):
    """Return {source_name: set(index_path)} for dot-entries, pruned at the first dot component."""
    running = subprocess.run(["docker", "inspect", "-f", "{{.State.Running}}", container],
                             capture_output=True, text=True, check=False).stdout.strip()
    if running != "true":
        sys.exit(f"container {container!r} is not running")
    # find exits 1 when it meets unreadable dirs (e.g. root-owned caddy data); the app can't read those either
    out = subprocess.run(
        ["docker", "exec", container, "find", "/srv", "-mindepth", "2", "-name", ".*", "-prune", "-print0"],
        capture_output=True, check=False,
    )
    found = {name: set() for name in SOURCES.values()}
    for raw in out.stdout.split(b"\0"):
        if not raw:
            continue
        p = raw.decode("utf-8", errors="surrogateescape")
        for root, name in SOURCES.items():
            if p.startswith(root + "/"):
                found[name].add(p[len(root):])
                break
    return found


def norm(p):
    return "/" + p.strip("/").lower() + "/"


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--apply", action="store_true", help="create missing DenyAll rules")
    ap.add_argument("--container", default="files")
    ap.add_argument("--url", default="http://127.0.0.1:8086")
    ap.add_argument("--env", default="/var/home/jguy/.config/secrets/files.env")
    ap.add_argument("-v", "--verbose", action="store_true", help="list every path")
    a = ap.parse_args()

    env = read_env(a.env)
    st, raw = call(a.url, "POST", "/api/auth/login", {"username": env["FILES_USER"]},
                   headers={"X-Password": urllib.parse.quote(env["FILES_PASSWORD"], safe="")})
    if st != 200:
        sys.exit(f"login failed: HTTP {st}")
    token = raw.decode().strip()

    found = hidden_entries(a.container)
    total_added = total_missing = 0
    for name in SOURCES.values():
        st, raw = call(a.url, "GET", "/api/access", {"source": name}, token=token)
        if st != 200:
            sys.exit(f"cannot list access rules for {name}: HTTP {st}")
        rules = json.loads(raw) or {}
        denied = {norm(p) for p, r in rules.items() if (r or {}).get("denyAll")}
        stale = sorted(p for p, r in rules.items() if (r or {}).get("denyAll") and not (r or {}).get("pathExists", True))
        missing = sorted(p for p in found[name] if norm(p) not in denied)
        total_missing += len(missing)
        print(f"[{name}] dot-entries: {len(found[name])}  already denied: {len(found[name]) - len(missing)}"
              f"  missing: {len(missing)}  stale rules (path gone): {len(stale)}")
        for p in missing if (a.verbose or not a.apply) else []:
            print(f"  missing: {p}")
        if a.apply:
            for p in missing:
                st, raw = call(a.url, "POST", "/api/access", {"source": name, "path": p}, token=token,
                               body={"allow": False, "ruleCategory": "all", "value": ""})
                if st in (200, 409):
                    total_added += 1 if st == 200 else 0
                    if a.verbose:
                        print(f"  denied: {p}")
                else:
                    print(f"  FAILED ({st}): {p}: {raw[:200]!r}")
    if a.apply:
        print(f"added {total_added} DenyAll rule(s)")
    elif total_missing:
        print("dry run - re-run with --apply to add the missing rules")
    call(a.url, "POST", "/api/auth/logout", token=token)


if __name__ == "__main__":
    main()
