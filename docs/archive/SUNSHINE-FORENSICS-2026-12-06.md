# Sunshine reliability — forensics, fixes, runbook (2026-12-06)

Scope: Sunshine flatpak `dev.lizardbyte.app.Sunshine` 2026.914.233613 (latest on Flathub stable)
on fx504 (KDE Plasma 6.8.2 Wayland, portal capture, `encoder = vaapi` on the Intel UHD 630),
plus moonlight-web (`tv.`). User complaint: "Sunshine sometimes has a hard time connecting or
just doesn't work". KRdp is the separate fallback for desktop access; this file is about
Sunshine only.

Evidence used: Sunshine's stdout in the user journal (`journalctl --user -t flatpak`, complete
since 2026-07-13: 119 Sunshine starts, 150 stream sessions), `sunshine.log*`, unit and health
check journals, `coredumpctl`, `flatpak history`, `docker logs moonlight-web` (since 2026-10-21),
and the Sunshine source at the installed commit (63d35f7) and at master (4126fbef).
Copies of the logs: `/var/mnt/storage/backups/cleanup-2026-12-06/sunshine/logs-evidence/`.

## TL;DR

| # | Root cause | How often (2026-07-13 → 12-06) | What the user saw | Fixed? |
|---|---|---|---|---|
| 1 | **Sunshine bug: lost xdg-portal `Response` signal** (race; Sunshine subscribes after the call returns). Upstream PR #6044. | 20 of 150 connection attempts (13 %) + 35 of 119 Sunshine starts (29 %) | "No video received", then Sunshine aborts itself (`Hang detected`, SIGTRAP) and is gone ~32 s; or after a (re)start Sunshine never opens its ports | Fixed upstream, **only in pre-releases** v2026.1205/1206. Locally: much faster recovery (below) |
| 2 | **Nightly flatpak update swaps GL/VA-API driver extensions under a running Sunshine** → `Couldn't create GBM device: [No such file or directory]` | 3 incidents, 15 sessions (Aug 29–30, Sep 17–20, Oct 17); latent again from Nov 17 until today | VAAPI "fails", Sunshine falls back to software x264 or to Vulkan on the GTX 1050 (broken frames, then a SIGSEGV), or the session just dies | **Yes** — health check restarts Sunshine (when idle) after such updates; restarted today |
| 3 | **Health check itself**: restarted Sunshine during its own start-up sleep; disabled for a month; timer never scheduled after re-enable | 23 bad restarts; off 29 days (Nov 7 → Dec 6); 2 h unscheduled on Dec 6 | slower recovery; no recovery at all while disabled | **Yes** — rewritten |
| 4 | **Slow restart after a crash** (`Restart=on-failure`, `RestartSec=10`, unconditional 20 s sleep) | every one of the 20 aborts | "host offline" for ~32 s when retrying right away | **Yes** — ~8 s now |

Not causes (checked): screen lock, display off/DPMS, suspend, lid, display/output changes, NVENC
(not used), UDP/MTU, pairing (unchanged since Aug 30). Details below.

## Timeline (local time)

```
07-13..07-20  setup period (NVENC, then VAAPI from 07-19). 11 no-video aborts, 26 start-up hangs.
              Before 07-20 a start-up hang lasted until someone restarted Sunshine (up to ~1 h on 07-19).
07-20         port health check added (INCIDENTS 2026-07-20). From here start-up hangs end after ~1.5-2.5 min.
08-02, 08-30  5 no-video aborts; 10 start-up hangs in August.
08-24 04:09   nightly flatpak update: GL.default + VAAPI.Intel replaced under the running Sunshine.
08-29 21:56   VAAPI probe: "Couldn't create GBM device: [No such file or directory]" -> "Couldn't find any
  ..08-30     working encoder matching [vaapi]" -> fallback to software libx264 for 5 sessions,
              until the 08-30 reboot.
09-04..09-10  3 no-video aborts; 4 start-up hangs in September.
09-16 04:08   nightly update: GL.default, VAAPI.Intel, codecs-extra, freedesktop runtime replaced.
09-17 15:25   VAAPI probe fails the same way -> fallback to h264_vulkan on the GTX 1050 ->
  ..09-20     "Could not convert image" (43/19/23/12/... per session) in 9 sessions ->
              09-20 20:04 Sunshine SIGSEGV (exit 139) while on that Vulkan fallback.
09-21 00:13   Sunshine restarted from its web UI while a session was live (session cut).
10-14 04:14   nightly update: GL.default + VAAPI.Intel replaced again.
10-17 01:39   session: "Couldn't create GBM device: [No such file or directory]" -> no video; the
              session was never cleaned up (no CLIENT DISCONNECTED) until the 10-21 reboot.
10-22 17:42   moonlight-web from the ThinkPad over Tailscale: video + ICE up, repeated IDR requests,
              closed by the user after 20 s. Cause not determinable from logs.
11-07 00:00   an earlier agent session ran `flatpak run ... sunshine --version` (no such flag): a second
              Sunshine started and rotated the log files (the 8-line sunshine.log stub).
11-07 00:31   that session disabled sunshine-healthcheck.timer after the user reported fan noise
              and "restarting" sounds. The check had not restarted anything; it stayed off 29 days.
11-09 21:31   moonlight-web attempt: no video ("Terminating connection due to lack of video traffic"),
              HDMI sink missing (TV off -> no audio), Sunshine aborted (SIGTRAP), systemd restarted it.
11-15 16:40   moonlight-web from a LAN browser: ICE disconnected after 25 s, retry at 16:41 worked 65 s.
11-17/18      nightly update: GL.default, VAAPI.Intel, org.kde.Platform replaced -> the running
              Sunshine (since 11-09) had 103 deleted library mappings (libgbm, Mesa, iHD): the next
              stream would most likely have failed like 10-17.
12-06 21:17   timer re-enabled, but nothing scheduled until the service was run by hand at 23:14.
12-06 23:38   new health check restarted Sunshine (stale runtime). That start hung on the portal
              (root cause 1, while KRdp was also using the portal); the check restarted it again at
              23:41:43 and it was serving at 23:41:47.
```

Monthly session outcomes (from the journal): Jul 82 sessions / 11 no-video; Aug 39 / 5 (+5
software-encoder fallback); Sep 24 / 3 (+9 broken Vulkan fallback, 1 cut by restart); Oct 2 / 1
GBM failure; Nov 3 / 1.

## Root causes and evidence

### 1. Lost portal `Response` signal (Sunshine bug, fixed upstream, not yet on Flathub)

`src/platform/linux/portalgrab.cpp` at the installed commit calls a portal method
(`CreateSession`, `SelectDevices`, `SelectSources`, `Start`) and only **then** subscribes to the
`org.freedesktop.portal.Request::Response` signal, and waits for it with `g_main_loop_run()` and
**no timeout**. On KDE with pre-authorisation/restore token the portal answers instantly, so the
signal can arrive before the subscription exists and Sunshine waits forever. More likely under
CPU load. Upstream fixed it in PR #6044 (merged 2026-11-06, "subscribe to portal responses before
making requests"; its description reproduces exactly this on KDE + v2026.914), plus #5822,
#6102, #6112. Those are in **v2026.1205.172947 and v2026.1206.211850, both pre-releases**;
Flathub stable is still 2026.914.233613.

Signature in `sunshine.log`: the last capture line is `[portalgrab] Loaded portal restore token
from disk` and nothing follows.
- During a connection (20 times): no `Sunshine frame pacing` line, the client gives up after
  ~10 s (`CLIENT DISCONNECTED`; moonlight-web: "No video traffic was ever received"), the session
  cannot be torn down, and 10 s later Sunshine kills itself: `Fatal: Hang detected! Session failed
  to terminate in 10 seconds.` -> SIGTRAP -> exit status 133. All 20 SIGTRAP coredumps in
  `coredumpctl` match one of these sessions one-to-one. They are **not** idle crashes.
- At start-up (35 + 1 times): the probe hangs, `Starting main loop` never appears, ports
  47984/47989/47990/48010 never open. The process is alive (`Tasks: 0` in `systemctl status` is
  normal for flatpak: the process lives in an `app-flatpak-...scope`).

Each probe opens 8 portal sessions (4 portal round trips each) and runs at start-up and again
before every launch/resume, so every connection attempt takes the risk ~36 times.

### 2. Driver extensions replaced under a long-running Sunshine

Bazzite updates flatpaks nightly (~04:10). Flatpak keeps the old app and runtime directory for
a running instance (`/var/lib/flatpak/.removed/`) but **not the old GL/VA-API extensions**. Mesa
loads its GBM backend (`lib/gbm/dri_gbm.so`) with `dlopen()` when an encoder is created, so the
first stream after such an update fails with `Couldn't create GBM device: [No such file or
directory]`. On a launch probe that makes Sunshine abandon VAAPI and pick something worse:
software x264 (Aug 29–30) or Vulkan on the GTX 1050, which cannot import the Intel frames
(`Could not convert image`, Sep 17–20, followed by a SIGSEGV on 09-20). Dates line up with
`flatpak history`: Aug 24 -> Aug 29, Sep 16 -> Sep 17, Oct 14 -> Oct 17, Nov 17/18 -> (prevented).
Before today's restart: `grep -c '(deleted)' /proc/<sunshine pid>/maps` = 103.

### 3. The health check

- 23 times it restarted Sunshine while Sunshine was still in its `ExecStartPre` sleep (port not
  open yet by design), e.g. 2026-10-21 18:18:09, 2026-09-09 21:45:53 — each costs another 20 s.
- Disabled 2026-11-07 00:31 after a misdiagnosis (fan noise), re-enabled 2026-12-06 21:17.
- After re-enable nothing was scheduled: with `Persistent=true` the stamp file marks the timer as
  having triggered before, so the past `OnBootSec=45` is skipped, and `OnUnitActiveSec=90` has no
  reference while the service has not run in this boot. Fixed with `OnActiveSec=`.

It also did its job 35 times: 27 restarts of a Sunshine whose ports never opened (22 of them the
start-up portal hang) and 8 starts of a stopped unit.

### 4. Recovery delay after an abort

`Restart=on-failure` + `RestartSec=10` + an unconditional `sleep 20` meant ~32 s of "host offline"
after each self-abort, exactly when the user retries.

### Smaller findings

- `audio_sink = alsa_output.pci-0000_00_1f.3.hdmi-stereo`: when the TV/HDMI is off the sink does
  not exist and the stream has no audio (`Couldn't set default-sink ... No such entity`, 11-09).
  Kept on purpose so audio plays on the TV for guests.
- Homepage (172.20.0.2) polls the Sunshine web UI without credentials: 1,955 "not authorized"
  lines. Noise only; pointing its check at `http://<host>:47989/serverinfo` would stop it.
- moonlight-web: `connect() failed: 111` = IPv6 `::1` tried first, harmless; "Packet size capped at
  1024 bytes for remote IPv4 streaming" = moonlight-common-c does not count 127.0.0.1 as LAN,
  harmless. After a browser drops, moonlight-web keeps the Moonlight session ~10-20 s (by design),
  which is why Sunshine showed `active sessions: 2` on 11-15.
- Any `sunshine` start, even a wrong CLI flag, rotates `sunshine.log` (only 5 kept). The journal
  keeps everything: `journalctl --user -t flatpak | grep ': Info: \|: Error: \|: Fatal: '`.

### Checked and ruled out

- Lock screen: `kscreenlockerrc` Autolock=false, Timeout=0, LockOnResume=false.
- Display off / dim / suspend: `powerdevilrc` AC, Battery, LowBattery: TurnOffDisplayWhenIdle=false,
  DimDisplayWhenIdle=false, AutoSuspendAction=0, LidAction=0; logind HandleLidSwitch*=ignore and
  PowerDevil holds the lid inhibitor. On AC. Nothing changed — the laptop panel stays on, as before.
- Display/output changes: no "stream stopped by closed portal session", no resolution changes.
- NVENC: not used since 07-19 (`encoder = vaapi`); no encoder-init errors outside cause 2.
- UDP/MTU: no packet-loss/frame-loss errors in Sunshine; moonlight-web uses 1024-byte packets.
- Pairing: credentials and `sunshine_state.json` unchanged since setup; 3 paired clients.

## Fixes applied (2026-12-06)

Backups of every touched file: `/var/mnt/storage/backups/cleanup-2026-12-06/sunshine/` (0700,
with SHA256SUMS). Repo copies in `~/homelab/systemd/` (not committed).

1. **Restarted Sunshine** (no stream active; only the "Desktop" app was registered) to drop the
   stale runtime. Result: encoders found (`h264_vaapi`, `hevc_vaapi`), ports 47984/47989/47990/
   48010 bound, `/serverinfo` 200, 0 deleted mappings. Pairing files byte-identical; only
   `portal_token` changed (normal: the portal issued a new restore token).
2. **Unit drop-in** `~/.config/systemd/user/app-dev.lizardbyte.app.Sunshine.service.d/boot-delay.conf`
   (repo: `systemd/sunshine-boot-delay.conf`): 20 s wait only in the first 5 min of uptime
   (unchanged boot behaviour), otherwise 2 s; `Restart=always`, `RestartSec=3`. An abort now
   costs ~8 s instead of ~32 s.
3. **New health check** `~/.local/bin/sunshine-healthcheck` (repo: `systemd/sunshine-healthcheck.sh`),
   run every 60 s by `sunshine-healthcheck.timer` (`OnBootSec=60`, `OnActiveSec=45`,
   `OnUnitActiveSec=60`, `AccuracySec=10s`, `Persistent` dropped):
   - unit starting/stopping -> leave it alone (no more killing the start-up sleep);
   - unit inactive/failed -> `reset-failed` + start (only once the graphical session is up);
   - 45 s after start, ports 47989/47990 not bound (re-checked after 10 s) -> restart
     (start-up portal hang; verified live today: recovered in one cycle);
   - HTTP API `/serverinfo` not answering twice in a row -> restart;
   - when idle (no stream sockets, no client for 10 min, no app other than "Desktop" registered,
     because a restart runs the app's undo command, e.g. closes Steam Big Picture):
     fatal start-up/encoder errors in the current log, or flatpak app/runtime/GL/VA-API extension
     commits that are no longer deployed -> restart. This also activates a new Sunshine release
     automatically after the nightly update;
   - a session whose encoder failed > 5 min ago (the 10-17 zombie) -> restart even with sockets open;
   - never more than one restart per 90 s and 8 per hour; every decision is logged
     (`journalctl --user -u sunshine-healthcheck`). `DRY_RUN=1 sunshine-healthcheck` shows the decision.
4. Not changed: `sunshine.conf`, `apps.json`, KDE power/lock settings, moonlight-web.

Verified after the changes: Sunshine active, web UI `https://127.0.0.1:47990` -> 401 (login),
`https://stream.fx504.duckdns.org` -> 401, `https://tv.fx504.duckdns.org` -> 200, timer NEXT set,
health check runs clean (`Result=success`, silent when healthy).

## What remains

- **The real fix is the Sunshine release.** Flathub stable still ships 2026.914.233613; the fix is
  only in pre-releases (v2026.1205.172947, v2026.1206.211850, which also rewrite the web UI and
  change pairing). Once a stable release reaches Flathub, the nightly update installs it and the
  health check restarts Sunshine when idle — nothing to do. Installing the pre-release bundle
  (`sunshine_x86_64.flatpak` from the GitHub release) is possible but is a deliberate decision
  (pre-release, pairing code changes); not done.
- Until then about 1 attempt in 8 fails with "no video"; **retry after ~15 s** (Sunshine is back in
  ~8 s now). Start-up hangs are fixed by the health check within ~1-2 min.
- The race is likelier under full CPU load. The llama.cpp benchmark containers run in
  `system.slice`; if streaming matters while they run, give them `cpu_shares`/`cpus` limits.
- KRdp and Sunshine both open portal sessions; today's start-up hang coincided with KRdp tests.
  Avoid restarting both at the same moment.
- `capture = kwin` exists in this build and would bypass the portal, but inside the flatpak it
  needs a KWin permission desktop file the sandbox cannot create where KWin looks. Untested; not
  worth it with the upstream fix released.
- Suggested corrections for `INCIDENTS.md` (left to the main session):
  - KNOWN NON-PROBLEMS "Sunshine SIGTRAP coredumps when idle -> known flatpak build bug" is wrong:
    every SIGTRAP is a failed connection attempt (root cause 1).
  - 2026-07-20 entry: Sunshine did not exit cleanly; it hung right after loading the restore token
    (same root cause). `Tasks: 0` is normal for flatpak.
  - add root cause 2 (driver extensions replaced under the running process).
- `files-deny-hidden.timer` uses the same `OnBootSec` + `Persistent=true` pattern and has the same
  late-start gotcha; add `OnActiveSec=` there too.
- Upstream: candidate patch (not submitted) for the encoder probe opening capture sessions for
  tests that cannot run (8 portal sessions per probe here, 2 needed):
  `/var/home/jguy/Projects/upstream-sunshine/_local-notes/`.

## Runbook: "Sunshine won't connect" (in this order)

1. **Is Sunshine serving?**
   ```
   systemctl --user status app-dev.lizardbyte.app.Sunshine --no-pager | head -5
   ss -tln | grep -E ':(47984|47989|47990|48010) '          # 4 lines expected
   curl -s "http://127.0.0.1:47989/serverinfo?uniqueid=0123456789ABCDEF" | grep -o 'status_code="[0-9]*"'
   ```
   "activating" = it is in its start-up wait; give it 30 s (boot: 60 s).
2. **What did the health check do?**
   `journalctl --user -u sunshine-healthcheck --since -30min | grep healthcheck:` and
   `systemctl --user list-timers sunshine-healthcheck.timer` (NEXT must not be empty).
3. **Read the end of the log**: `tail -n 40 ~/.var/app/dev.lizardbyte.app.Sunshine/config/sunshine/sunshine.log`
   - ends with `[portalgrab] Loaded portal restore token from disk`, no `Starting main loop` ->
     start-up portal hang. `systemctl --user restart app-dev.lizardbyte.app.Sunshine` (or wait for
     the check). Allow ~10 s.
   - `Fatal: Hang detected!` -> that attempt got no video (root cause 1). Sunshine restarts itself
     in ~8 s. Retry.
   - `Couldn't create GBM device`, `Couldn't find any working encoder matching [vaapi]`,
     `Vulkan encode using GPU: NVIDIA`, `Could not convert image` -> stale flatpak runtime. Restart.
   - `Couldn't set default-sink [...hdmi-stereo]: No such entity` -> TV/HDMI off; video works, no audio.
   - `Fatal: Unable to find display or encoder` -> display off/disconnected; check
     `cat /sys/class/drm/card1-eDP-1/status /sys/class/drm/card1-HDMI-A-1/status`.
4. **Client path.** Native Moonlight: host `fx504` (Tailscale) or the LAN name; "no video received"
   = step 3. Browser (`tv.`): `docker logs --since 15m moonlight-web 2>&1 | grep -E 'No video|timeout|ICE connection state|Stopping'`.
   Never edit moonlight-web's `server/data.json` while the container runs.
5. **Network.** `tailscale status | grep -E 'jun-t14|pixel-8a'`, `tailscale ping <peer>`. Browser
   names resolve to the LAN IP; away from home they need the Tailscale subnet route.
6. **Pairing errors** ("not paired", cert errors): stop after two attempts and follow INCIDENTS
   2026-08-30 (reset both sides together).
7. **Still broken** -> use KRdp for the desktop; a reboot clears all portal/PipeWire state.

Maintenance: to stop Sunshine on purpose, stop the timer too, or the check starts it again:
`systemctl --user stop sunshine-healthcheck.timer app-dev.lizardbyte.app.Sunshine` (undo:
`systemctl --user start app-dev.lizardbyte.app.Sunshine sunshine-healthcheck.timer`).
Rollback of today's changes: copy the files back from the backup directory, then
`systemctl --user daemon-reload && systemctl --user restart sunshine-healthcheck.timer`.
