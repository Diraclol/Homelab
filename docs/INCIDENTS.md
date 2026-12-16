# Incident log

Every problem worth remembering: `SYMPTOM` / `CAUSE` / `FIX` / `RULE` (plus `CHECK` where there is a quick test).
The `RULE` lines are the durable takeaways. **Append-only**: new incidents go at the bottom with a date.
Diagnosis commands, known non-problems and disaster recovery are in [RECOVERY.md](RECOVERY.md).

## Hard rules

```
RULE: NEVER run `docker system prune -a`. Use `docker image prune` (no -a) only.
RULE: NEVER blind-update Immich. Migrations are one-way and there is no photo backup.
RULE: NEVER update Dockge through its own web UI. CLI only.
RULE: NEVER bulk "update all" containers in Dockge. One at a time.
RULE: NEVER use --yolo / --allow-all / --allow-all-tools with any agent against this host.
RULE: NEVER add a second launcher for Sunshine. The systemd user service is the only one.
RULE: Sunshine is ALWAYS `systemctl --user`, never sudo.
RULE: NEVER edit moonlight-web's server/data.json while the container runs. It holds the Sunshine
      pairing certs; the container overwrites it and both pairings are lost.
```

## Incidents

### [2026-12-08] OpenCode printed the Notion token during Task 002 — FIXED
SYMPTOM: the local model ran `cat ~/.config/secrets/notion.env`; the token landed in the OpenCode session (3 times).
CAUSE:   secrets were only protected for the read tool; shell `cat` wasn't path-checked.
IMPACT:  stayed on fx504: web-orch shows all requests served by local/local-deep, no failover, no checker calls.
FIX:     opencode.jsonc rule 12: shell cat/head/tail/less/grep/sed/awk/strings/base64/... on ~/.config/secrets/*,
         opencode/service.json and ~/.freellmapi_key -> deny (`source` still allowed). Checked with
         `POST /api/session/{id}/permission`: deny. Live without a server restart.
RULE:    don't add an overlapping "ask" rule for the same commands: when ask and deny both matched, ask won.
LATER:   the same evening the user chose full access (secrets readable); the deny rules were replaced by the
         AGENTS.md rule "use secrets, never print them". See docs/archive/OPENCODE-README.md, Permissions.

### [2026-12-08] Moonlight Web: audio but no video, then Sunshine crashed — SOLVED (workaround)
SYMPTOM: Moonlight Web connects, no picture, "Terminating connection due to lack of video traffic" after 10 s; Sunshine
         logs "Fatal: Hang detected! Session failed to terminate" (exit 133), later restarts don't bind their ports.
CAUSE:   a KRdp session was open (17:50-18:05). With it, Sunshine's XDG-portal screencast request never completes
         (log stops after "[portalgrab] Loaded portal restore token from disk"); Sunshine restarted during the KRdp
         session stayed broken until 18:41.
FIX:     the health check's restart at 18:45, with no KRdp session, came up clean; Moonlight Web streamed again.
RULE:    one remote-desktop tool at a time; restart Sunshine after using KRdp if Moonlight shows no video.

### [2026-07-20, refined 07-28] Sunshine dead after every reboot — SOLVED

```
SYMPTOM: Sunshine "active (running)" after boot but port 47990 never binds.
CAUSE:   Portal/PipeWire capture context not ready at service start, so Restart=on-failure never fired.
         (2026-12-06 analysis: it hangs waiting for a portal reply, an upstream race. Tasks: 0 is normal
         for a flatpak. See the 2026-12-06 entry.)
FIX:     1. sunshine.conf: encoder=vaapi (NVENC probe hangs on Pascal+580+Wayland), av1_mode=0,
            csrf_allowed_origins set.
         2. User drop-in: After= portal/pipewire/wireplumber + a start-up delay.
         3. The real fix: a health-check timer that tests the PORT, not the process.
RULE:    Check outcomes (is the port bound), not process state. A clean exit defeats Restart=on-failure.
RULE:    Any Sunshine restart takes ~40 s to bind. NEVER judge it DOWN before 45 s.
RULE:    Restarts must run in the logged-in session (portal capture needs it). If an SSH restart won't
         bind, restart from a desktop terminal on the machine.
```

### [2026-07] Dockge self-update killed itself — SOLVED

```
SYMPTOM: Dockge "exited" after updating it from its own web UI.
CAUSE:   Dockge tears itself down mid-update when it is the thing being updated.
FIX:     cd /var/mnt/storage/docker/stacks/dockge && docker compose pull && docker compose up -d
RULE:    Update Dockge from the CLI only.
```

### [2026-07] Bulk update wiped user groups — RECOVERED

```
SYMPTOM: After "update all" in Dockge the user lost the wheel and docker groups: no sudo, no Docker.
CAUSE:   Bulk container update on Bazzite; group membership is fragile here.
FIX:     Reboot → previous ostree deployment → groups restored → pin it.
RULE:    Never bulk-update all containers.
RULE:    Always keep a pinned known-good ostree deployment.
CHECK:   `groups` showing only the user means this happened. Boot the previous deployment.
```

### [2026-07 → 2026-08-29] Ollama ran on the CPU for six weeks — SOLVED (stack later removed)

```
SYMPTOM: Local models painfully slow; blamed on the 2 GB GPU.
CAUSE:   The compose service had no `runtime: nvidia`, so the container never saw the GPU.
FIX:     runtime: nvidia, NVIDIA_VISIBLE_DEVICES=all, NVIDIA_DRIVER_CAPABILITIES=compute,utility.
         Prompt eval 77 tok/s → 730-870 tok/s (~10x).
RULE:    A container gets NO GPU unless its compose service asks for it. The daemon having the runtime
         registered is necessary but NOT sufficient.
RULE:    Before blaming hardware, prove the container can see it: docker exec <container> nvidia-smi
```

### [2026-08-29] Silent file-edit failures in stack dirs — SOLVED

```
SYMPTOM: Two edits looked successful but changed nothing; `docker compose up -d` ran the old config.
CAUSE:   Plain `cp` hit Permission denied on a root-owned dir; `sudo nano` exited without saving.
FIX:     Write with the `sudo tee` heredoc pattern.
RULE:    Verify every edit with `ls -la` and `wc -c`. Never trust that an edit took.
RULE:    Run `sudo -v` before pasting multi-line sudo commands over SSH (pasting eats lines).
RULE:    `docker compose up -d` reports success on unchanged/bad configs. It does not confirm an edit.
```

### [2026-08-29] Agent script reported success for rows it never created — CAUSE OF THE HERMES TEARDOWN

```
SYMPTOM: notion-create.sh printed "Successfully created row" for rows that did not exist.
CAUSE:   Its success check was `if [ $? -eq 0 ]` on a curl that had already failed: it tested
         whether curl ran, not whether the API accepted anything.
RULE:    A tool that lies about success is worse than no tool. Scripts that write to an API must
         check the response body, not the exit code.
RULE:    Verify independently when something reports success.
```

### [2026-08-29] Agent helper scripts had no API key when run directly — SOLVED (agent later removed)

```
SYMPTOM: `docker exec hermes sh -c "sh /opt/data/x.sh"` returned 401; looked like a revoked token.
CAUSE:   The agent injects .env only into its own tool calls; a bare docker exec has an empty key.
RULE:    Test a containerised agent's helper scripts THROUGH the agent, never with a bare docker exec.
         Env injection is not global.
```

### [2026-08-30] Caddy could not bind port 443 — SOLVED

```
SYMPTOM: "listen tcp :443: bind: permission denied"; 8443 worked.
CAUSE:   The prebuilt third-party image drops to `nobody`; cap_add NET_BIND_SERVICE does not survive.
FIX:     Own image: caddy:builder + xcaddy --with github.com/caddy-dns/duckdns, binary copied into caddy:2.
RULE:    Build the Caddy image yourself. Prebuilt third-party ones drop privileges.
RULE:    Do NOT work around it with net.ipv4.ip_unprivileged_port_start (host hack, may not survive
         OS updates).
```

### [2026-08-30] HTTPS timed out on 443 while 8443 worked — SOLVED

```
SYMPTOM: Browser timeout (not connection refused) on :443.
CAUSE:   The desktop firewall zone doesn't open ports below 1024.
FIX:     sudo firewall-cmd --permanent --add-service=http --add-service=https && sudo firewall-cmd --reload
RULE:    Timeout = firewall dropping packets. Connection refused = nothing listening. Read which one you got.
```

### [2026-08-30] Local curl to Caddy returned 000 — SOLVED

```
SYMPTOM: curl from the host to 127.0.0.1 returned 000; Caddy looked broken.
CAUSE:   An inherited `block_world` snippet aborts non-private remote IPs, and Caddy does not treat
         127.0.0.1 as private.
FIX:     Removed block_world. Nothing is exposed; the firewall guards the perimeter.
RULE:    Do not use block_world on a LAN-only box. It produces false failure signals.
RULE:    Test Caddy from the LAN IP, not loopback, if block_world is present.
```

### [2026-08-30] Notion queries returned nothing despite rows existing — SOLVED

```
SYMPTOM: Row visible in the Notion UI; the API query returned zero results.
CAUSE:   Notion API 2025-09-03 split databases into DATA SOURCES; /v1/databases/{id}/query no longer
         returns rows.
FIX:     Query /v1/data_sources/{data_source_id}/query (id from retrieve-a-database).
RULE:    Queries need the DATA SOURCE id. Page CREATION still accepts database_id. Different IDs.
```

### [2026-08-30] Notion Status field read as empty — SOLVED

```
SYMPTOM: Every script read Status as "-"; the board looked normal.
CAUSE:   A schema edit through MCP silently changed the property type from `status` to `select`.
FIX:     Read both: pr["Status"].get("status") or pr["Status"].get("select")
RULE:    If a Notion field reads empty, check the property TYPE first. MCP schema edits can change the
         type without changing how it looks.
```

### [2026-08-30] Cockpit "Connection failed" after a successful login — SOLVED

```
SYMPTOM: Login page loads through the proxy, credentials accepted, then "Connection failed".
CAUSE:   Cockpit rejects the WebSocket upgrade when the Host header is the proxy hostname.
FIX:     /etc/cockpit/cockpit.conf [WebService]: Origins = https://cockpit.<domain> https://<LAN IP>:9090,
         ProtocolHeader = X-Forwarded-Proto. Then: sudo systemctl restart cockpit-container.service
RULE:    Cockpit on Bazzite is a podman quadlet: the unit is cockpit-container.service, NOT cockpit.socket.
RULE:    It mounts / at /host, so it reads the host's /etc/cockpit/cockpit.conf; it just needs a restart.
RULE:    Failure AFTER login = origin/WebSocket. Failure BEFORE = proxy or TLS.
```

### [2026-08-30] An MCP server with all tools enabled ate 29% of the context — SOLVED

```
SYMPTOM: An empty CLI agent session already used 54k of 128k tokens; MCP tools alone were 37.5k.
CAUSE:   Adding the Notion MCP server defaulted to all 41 tools in every request.
FIX:     Scope tools explicitly (search, fetch, create-pages, update-page, query-data-source).
RULE:    Any MCP server added with all tools enabled is a permanent tax on every request. Always scope.
```

### [2026-08-30] moonlight-web could not pair with Sunshine — SOLVED after 4 attempts

```
SYMPTOM: Pairing failed with three different errors across two image versions ("stage 2: PairError",
         hyper IncompleteMessage, ConnectionReset). Sunshine logged no pairing attempts at all.
CAUSE:   Stale pairing state on BOTH sides (half-written data.json plus partial entries in Sunshine's
         client list). Sunshine's mTLS port 47984 only explains the error shapes, not the failure.
FIX:     Clean state on both sides, in order: docker compose down; clear server/*; Sunshine web UI →
         Troubleshooting → Unpair All Clients; docker compose up -d; add host `localhost`, pair, enter
         the PIN promptly.
RULE:    When pairing fails more than twice, STOP retrying and reset BOTH sides together.
RULE:    Sunshine's client cert lives INSIDE server/data.json (it grows ~3.4 KB → ~5.2 KB on a
         successful pair). Don't conclude "no cert" from an ls.
RULE:    Version mismatch is the WRONG first hypothesis. Check protocol-level evidence (curl the
         endpoint) before swapping images.
NOTE:    Each moonlight-web user is a separate Moonlight client; admin and guest are paired separately.
```

### [2026-08-30] moonlight-web browser auto-login did nothing — SOLVED

```
SYMPTOM: Guest auto-login configured, container restarted, still a login box.
CAUSE:   (a) The guest account's stored state didn't match what auto-login requires, and the UI cannot
         express it. (b) Behind HTTPS the session cookie had to be marked Secure.
FIX:     With the container STOPPED, correct the account state and cookie flag in the server config.
         Test in a private window (an old cookie masks the result).
RULE:    Changing the access path (HTTP → HTTPS) changes the cookie-security flag. Re-check it
         whenever the proxy changes.
RULE:    When a UI can't express a config state, the app's schema still can. Read the schema, then
         edit with the container STOPPED (it rewrites the file on exit).
```

### [2026-08-30] Editing container-written JSON failed with Permission denied — SOLVED

```
SYMPTOM: A python edit of server/config.json raised PermissionError; the following restart
         "succeeded" and hid the failure.
CAUSE:   The container's non-root UID owns the bind-mounted files.
FIX:     Gave the host user write access to the two config files.
RULE:    ALWAYS grep the file after editing it. A restart after a failed edit looks identical to a
         restart after a successful one.
```

### [2026-08-30] Sunshine web UI refused saves from the proxied name — SOLVED

```
SYMPTOM: "CSRF Protection Error" on stream.<domain>; saves and PIN entry silently did nothing.
CAUSE:   csrf_allowed_origins listed only the LAN IP; Sunshine 2026.516 requires every non-localhost
         origin to be declared.
FIX:     csrf_allowed_origins = https://<LAN IP>:47990,https://stream.<domain> (comma-separated, full
         URL with scheme). Restart Sunshine, allow 45 s.
RULE:    A CSRF rejection is INVISIBLE (no UI error, nothing in sunshine.log). If a save does nothing,
         suspect this first and look for a 400 in dev tools.
RULE:    Every new hostname pointed at Sunshine's web UI needs adding here. A Caddy route is only half the job.
```

### [2026-08-30] Stream went black mid-session — EXPECTED, not a fault

```
SYMPTOM: Browser tab alive, stream area black.
CAUSE:   Sunshine restarted underneath the session (PipeWire error, then a fresh "Starting main loop").
FIX:     Relaunch the stream. A reboot clears PipeWire/portal state.
RULE:    A black stream with a live tab means the SERVER restarted, not that the network failed.
         Check sunshine.log for a fresh startup banner before touching anything network-related.
```

### [2026-08-31] Battery charge cap believed set, battery at 100% — SOLVED

```
SYMPTOM: Notes said "cap 80%"; the pack sat at 100% for months on AC. The first fix "printed 80" but
         the file read back No such file.
CAUSE:   (a) The cap never persisted: sysfs resets on reboot. (b) The fix wrote to BAT0; this battery
         is BAT1. `tee` echoed "80" from its stdin even though the write failed.
FIX:     /etc/systemd/system/battery-threshold.service (oneshot, enabled) writes 80 through a glob:
         for f in /sys/class/power_supply/BAT*/charge_control_end_threshold; do echo 80 > "$f"; done
RULE:    tee prints its stdin even when the write FAILS. The error line is the verdict, not the echo.
RULE:    Never read with a glob and write with a literal. Same path form for both.
RULE:    A sysfs setting without a persistence unit is temporary by definition.
NOTE:    The battery may READ 100% for days: the cap stops charging, it does not drain.
```

### [2026-09-04] Secret hardcoded in a compose file — FOUND BY PRE-PUBLISH SCAN, ROTATED

```
SYMPTOM: The pre-publish scan flagged a literal 64-hex WEBUI_SECRET_KEY in a compose.yaml.
CAUSE:   The value was pasted into compose instead of referenced as ${WEBUI_SECRET_KEY} from .env.
FIX:     Rotated the key, moved it to .env, referenced it from compose, recreated and verified.
RULE:    Secrets are ${VAR} references in compose; values live in .env only. Scan before every push.
```

### [2026-09-04] Appended to .env, variable "not set" — SOLVED

```
SYMPTOM: echo "KEY=..." >> .env, then compose said the variable was not set.
CAUSE:   The file had no trailing newline, so the append joined the last comment line.
FIX:     Overwrote the file (it held nothing real).
RULE:    Before appending to a file you didn't write: sed -i -e '$a\' file, then verify with cat -A.
RULE:    Stack dirs may be root-owned. A failed non-sudo write is silent in a pipeline; check the exit,
         then check the file.
```

### [2026-09-04] LAN hardening at the compose layer — DONE

```
CHANGE:  Every published port binds 127.0.0.1 instead of 0.0.0.0. Only Caddy (host network) reaches
         services; nothing bypasses the proxy.
GOTCHA:  The dashboard container reached widgets via <LAN IP>:<port>; loopback-bound host ports are
         not reachable from a bridge container. Widgets now use the HTTPS names or a shared network.
RULE:    Measure before building: grep the dashboard config for host ports BEFORE closing them.
RULE:    Bind to loopback in compose, not in the firewall. Per service, and a zone reset cannot undo it.
```

### [2026-10-17] All *.fx504.duckdns.org names dead — DuckDNS A record repointed to the public IP — SOLVED

```
SYMPTOM: Every hostname timed out from every device. On the host some names still "worked" because of
         old /etc/hosts entries; names not in that file resolved to the PUBLIC IP 38.131.94.137.
CAUSE:   Caddy's DNS-01 challenge calls DuckDNS /update to write the TXT record, and /update also
         resets the A record to the caller's public IP. A certificate for the bare domain was obtained
         during a series of Caddy restarts and clobbered the record.
FIX:     1. curl "https://www.duckdns.org/update?domains=fx504&token=$TOKEN&ip=192.168.4.38"
         2. duckdns-pin-lan.timer (system unit, OnBootSec=2min, OnUnitActiveSec=15min) re-pins the LAN
            IP; the script sources the token from the caddy .env and detects the IP with `ip route get`.
         Dead Caddy routes removed at the same time.
RULE:    DuckDNS /update resets the A record to the caller's PUBLIC IP on EVERY DNS-01 challenge (obtain
         OR renewal). The pin timer is MANDATORY, or the next renewal silently breaks every hostname.
RULE:    The A record MUST be the LAN IP (192.168.4.38). DNS-01 uses a TXT record, so a private A
         record does NOT block issuance.
RULE:    Diagnose DuckDNS from an authoritative query, never the host's resolver:
         dig +short @ns1.duckdns.org <name> A. /etc/hosts entries on the host mask a wrong record.
NOTE:    Red herrings, do not re-investigate: the "SNI mismatch" only happens when typing the bare IP;
         propagation_delay 120000000000 is 2 minutes in nanoseconds and is correct.
NOTE:    Do NOT add hosts-file entries on client devices; with the A record right, DNS works everywhere.
CHECK:   A record correct?   dig +short @ns1.duckdns.org fx504.duckdns.org A  -> 192.168.4.38
CHECK:   Pin timer alive?    systemctl list-timers duckdns-pin-lan.timer
```

### [2026-12-06] Sunshine intermittently "no video" and slow to recover — MITIGATED

```
SYMPTOM: About 1 connection in 8 got no video, then Sunshine aborted (SIGTRAP, "Hang detected");
         some starts never opened the ports; a few streams fell back to software or Vulkan encoding.
CAUSE:   (1) Upstream race: Sunshine subscribes to the portal reply after making the request and can
         wait forever (fixed in Sunshine pre-releases). (2) Nightly flatpak updates replaced the GL/VA-API
         extensions under a running Sunshine ("Couldn't create GBM device"). (3) The old health check
         restarted Sunshine during its own start-up delay and had been disabled for a month.
FIX:     Drop-in: 20 s delay only in the first 5 min of uptime, Restart=always, RestartSec=3 (an abort
         now costs ~8 s). New health check: ports + /serverinfo, and when idle, restarts after fatal
         encoder errors or replaced runtime/driver commits. Rate-limited, logged.
RULE:    Every SIGTRAP coredump is a failed connection attempt, not an idle crash.
RULE:    A long-running flatpak can break after a nightly update replaces its driver extensions.
         Restart it when idle.
RULE:    Timers with Persistent=true and only OnBootSec/OnUnitActiveSec may never fire after a
         re-enable. Add OnActiveSec=.
CHECK:   systemctl --user list-timers sunshine-healthcheck.timer   (NEXT must not be empty)
```

### [2026-12-07] /tmp filled to its 9.5 GB quota — a test model copied / into /tmp — SOLVED

```
SYMPTOM: Every command from the agent tooling failed with EDQUOT. /tmp is a RAM-backed tmpfs (12 GB)
         with a 9.5 GB per-user quota.
CAUSE:   While pstack skills were tested in OpenCode (allow-all permissions, free cloud model), the model
         "proved" an empty-variable bug by running it: src="" && cp -a "$src/." . copied the root
         filesystem into a mktemp dir under /tmp. Twice caught at ~38 MB; the third run reached 9.5 GB.
         Nothing was deleted or changed.
FIX:     Killed the cp and deleted the copy. The pstack agents now ASK before rm -rf-style and cp -a
         commands (Immich denies repeated after them so an ask can't loosen them); every pstack skill
         carries a safe-experiments rule; LLM test scratch moved to /var/mnt/storage/tmp-lab.
RULE:    Never let a model "prove" a destructive bug by running it outside a sandbox. Tests that give a
         model shell access run in a throwaway copy with a per-session permission ruleset.
CHECK:   df -h /tmp   (normal: < 1 GB used)
```
