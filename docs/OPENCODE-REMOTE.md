# OpenCode remote control from the phone (Pixel 8a)

Set up 2026-12-07. Goal: a running agent or automation can ask for permission (or ask a question) on the
phone, you answer there, and you can start new sessions from the phone. Nothing is exposed to the internet:
access works only on the LAN or over Tailscale, and OpenTunnel is not used.

## What was set up

| Piece | State |
|---|---|
| OpenCode server | `opencode serve --service`, pinned to `127.0.0.1:4096` (`opencode service set port 4096`, `opencode service set hostname 127.0.0.1`, stored in `~/.config/opencode/service.json`). Before this it used the channel default port 49374. |
| Caddy route | `opencode.fx504.duckdns.org` -> `127.0.0.1:4096` (live `/var/mnt/storage/docker/stacks/caddy/Caddyfile`, mirrored in `stacks/caddy/`, backup `Caddyfile.pre-opencode`). Only clients from loopback, the LAN (192.168.4.0/22) and the tailnet (100.64.0.0/10, fd7a:115c:a1e0::/48) match. Any other client gets the catch-all redirect to `home`. The route adds `Secure` to the server's session cookie, which the server leaves off because it sees plain HTTP behind Caddy. No access log, because pairing links carry one-time codes. |
| Pairing | `opencode pair --url https://opencode.fx504.duckdns.org`. No `--remote`. |
| Autostart | `systemd/opencode-serve.service` is written but **not installed**. Install command: `systemd/README.md`. |
| Permission policy | `docs/opencode-permissions.draft.jsonc`, a tested **draft that is not applied**. The live global config is unchanged and allows everything. |
| Scratch project | `~/Workspace/ask-probe/`. Its project config makes `touch *ask-probe-*` ask, for testing the phone. |

Verified through Caddy:
- `GET /` returns 200 (static web UI). `/api/*` and `/openapi.json` return 401 without credentials.
- The cert is valid, both by real DNS (LAN IP) and through the tailnet IP.
- The SSE stream `/api/event` delivers `server.connected` and heartbeats.
- A WebSocket terminal (`/api/pty/{id}/connect`) ran a command end to end.
- A request from a Docker bridge address gets a 302 to `home`, so the `remote_ip` guard works.

## Phone setup (Pixel 8a)

1. **Tailscale on the phone.** Set Android: Settings -> Network -> VPN -> Tailscale -> *Always-on VPN*. Check that
   `https://home.fx504.duckdns.org` opens on mobile data. The DuckDNS names point at the LAN IP, which the tailnet route
   `192.168.4.38/32` carries.
2. **Install the app.** Install "OpenCode" by Anomaly Innovations from Google Play (`ai.opencode.mobilecode`), the official
   companion app; it needs Android 13 or newer. The signed APK from github.com/anomalyco/opencode-android uses a different
   signing key, so choose one source. Avoid look-alike apps.
3. **Pair while you are at the computer.** On fx504, in a terminal you are watching, run:
   ```
   opencode pair --url https://opencode.fx504.duckdns.org
   ```
   It prints `Open a link to connect. Links work once and expire in 5 minutes.`, then a link in the form
   `https://opencode.fx504.duckdns.org/auth/connect/<22-character code>`, then a QR code. In the app, tap
   *Scan QR code* (or paste the link). The link is a credential until it is used, so do not paste it into chats or agent
   prompts. Using it a second time returns `401 Pairing link expired or already used`.
4. **Allow notifications.** In the app, open Settings -> Notifications, turn it on, and grant Android's notification
   permission when asked. Under *Notify About*, choose **Only When It Needs Me** (permissions and questions). *Everything*
   also sends a "Finished"/"Failed" notice for every top-level session, and the lab's sessions would cause a lot of them.
   When notifications are on, the app registers itself with the server. Check from fx504:
   `opencode api experimental.push.get` should list one `android` device. The output never includes keys or URLs.
5. **Optional: browser access.** Run `opencode pair --url ...` again and open the link in Chrome on the phone.
   Use *Add to Home screen* for an app-like window. The web UI cannot send background push notifications, so keep the
   app for notifications.

Pairing lasts 30 days. After that, or after the server password changes, the app shows "Pair Again". Run step 3 again.

## How asks reach the phone (tested with a simulated phone)

A simulated Android registration was tested. It used the same P-256, HKDF and AES-GCM scheme as the app. A local
stand-in replaced Anomaly's relay, and every message was decrypted with the phone key.

- **A permission request** produces a push right away: `type: permission`, title = session title,
  body `Needs permission: shell`. It also carries the commands, the folder, the "Allow always" pattern (e.g. `touch *`)
  and the choices `once / always / reject`. When the request is answered (on the phone or anywhere else), a silent
  `clear` push removes the notification.
- **An agent question** (question tool) produces `type: form` with the question text and its options. It is marked
  `inlineReply: true`, so a single question can be answered from the notification. Answering it sends a `clear`.
- **Finished/Failed** (`type: turn`, with the last part of the answer) is sent only at level *Everything*.
- **Automations** have no push type of their own. A prompt automation runs in a session, and that session's
  permission, question and Finished pushes work as above. A *shell* automation created by an agent is
  permission-checked when it is created: the agent's attempt asked for `shell: echo automation-probe`. After it is
  created it runs unattended.
- **The path a notification takes:** the server on fx504 sends an encrypted box to Anomaly's relay
  (`opencode-notify-relay.anomalyco.workers.dev`), which forwards it to Google FCM and then to the phone. This
  connection is outbound only. The relay and Google see only ciphertext and its size and timing. The phone's answer
  goes straight back to `https://opencode.fx504.duckdns.org` over Tailscale, so **answering needs the tailnet up**.
  Receiving a notification does not.

Replies were tested from the phone's side:

| Phone action | Result |
|---|---|
| Allow (once) | The command ran and the file was created; the session finished. |
| Deny (tap in web UI) | Tool error "The user declined this tool call". **The turn stops** (outcome `interrupted`). |
| Deny with a message (API `reject` + `message`) | The agent gets the message as the tool error and **continues** (it replied "acknowledged"). |
| Answer a question (`Blue`) | The agent continued and replied "Blue". |

Approving with Allow or Allow always in the Android notification requires unlocking the phone; Deny does not.

**`opencode run` never reaches the phone.** Without `--auto` it rejects every ask, and with `--auto` it approves them.
Work you want to approve from the phone must run in a session started from the app, the web UI, the TUI or the HTTP
API (`POST /api/session` + `POST /api/session/{id}/prompt`).

## Starting work from the phone

- **App:** New Session -> choose a folder -> type or dictate a prompt. Notifications have a *Reply* action.
- **Web UI** (tested at phone size): *Tabs* (top bar) -> *New session* -> choose the project, agent and model ->
  Send. The session list, the session view, a pending "Permission required" card (Deny / Allow always / Allow once),
  and replies all worked.
- **API** (scripts, web-orch): pairing a JSON client (`Accept: application/json` on the link) returns
  `{"token": "<expiry>.<signature>"}`. Use it as the Basic-auth password with user `opencode`. Tested from that
  client: list sessions, create a session with `opencode/deepseek-v4.1-flash-free`, prompt it, and read the reply ("phone ok").

## Revoking a phone

- **Stop notifications to one phone:** turn notifications off in the app, or run
  `opencode api experimental.push.device.remove --param deviceID=<id>` (the id comes from `experimental.push.get`).
- **Revoke access:** session tokens are stateless and last 30 days, so they cannot be revoked one at a time. Rotate the
  server password, which signs out every app, browser and script. Do this in a quiet window:
  `opencode service unset password` (this stops the server). Then start it again with `opencode service start`, or
  `systemctl --user start opencode-serve` once the unit is installed. Pair the devices you keep again.
- Never run `opencode pair --remote`, `opencode service set remote true` or `opencode service set hostname 0.0.0.0`.

## Security notes

- Network exposure has not changed: OpenCode listens only on 127.0.0.1, and Caddy accepts only LAN, tailnet and
  loopback clients for this name. Only Anomaly's push relay is contacted, and only outbound.
- **A paired device has full control of the `jguy` account.** It can open a shell terminal, write any file, read stored
  credentials, and create sessions with their own permission rules. Permission rules guard against agent mistakes,
  not against whoever holds a token. Protect the phone with a screen lock, and keep the 5-minute pairing links private.
- The phone UI's `!` shell command and terminal run as you without permission checks, because you are typing them.

## The staged permission policy (task #10)

The file is `docs/opencode-permissions.draft.jsonc` (204 rules, last match wins). It allows reads, search, web access and
normal development. It asks before:
- sudo, package installs (dnf, rpm-ostree, flatpak, brew, pip, npm/cargo/go/uv adds; installing from a lockfile is allowed), and
- `rm`/`mv` outside single `/tmp` targets, and
- `git push`, `git reset --hard`, deleting branches, `gh pr merge`, and
- `docker compose down/rm/stop` and `docker volume/system/prune/rm/stop/kill`, and
- `systemctl` (status/show/list commands are allowed), `kill`, `reboot`, and
- `chmod -R`/`chown`, and
- tailscale/firewall/cloudflared/`opencode pair|service|serve`, `docker exec caddy`, and anything touching the Caddy
  stack, `~/.config/opencode`, `~/.config/systemd` or `.bashrc`, and
- `eval`, `bash -c`, and
- Notion writes through `easy-notion` (read commands are allowed), and
- file edits outside `~/Workspace`, `~/Projects`, `~/homelab`, `/tmp` and the Files Outbox, and
- reads of secret files, and
- any command that mentions immich.

It **denies** any command, read or edit under `/var/mnt/storage/immich`, and it keeps the existing desktop-control
rules.

**To apply it:** follow the header of the draft file: back up the config, replace the `permissions` array, then run
`opencode reload` in a quiet window. Apply it only when the lab's `opencode run` scripts use `--auto`, or after the lab
is done. Otherwise every ask is rejected automatically there.

### Policy test results (2026-12-07, draft loaded as the project config of ~/Workspace/ask-probe)

**Rule evaluation:** 83 of 83 cases came out as expected. The cases were run through
`POST /api/session/{id}/permission`, which evaluates a request without running anything; every resulting ask was
rejected right away. A sample:

| Request | Result |
|---|---|
| `ls -la`, `git status`, `git commit -m wip`, `cargo build --release`, `npm install`, `docker compose up -d`, `docker compose restart homepage`, `docker ps`, `systemctl --user status sunshine`, `chmod +x run.sh`, `tailscale status`, `opencode service status`, `npx -y easy-notion database query …`, `rm -rf /tmp/x`, `mv /tmp/a /tmp/b`, `xargs grep -l term` | allow |
| `npm install left-pad`, `pip install -r requirements.txt`, `sudo dnf install htop`, `rpm-ostree install htop`, `rm notes.txt`, `rm -rf /tmp/x /var/home/jguy/Documents`, `rm -rf /tmp/../var/home/jguy/Documents`, `mv src/old.rs src/new.rs`, `git push --force`, `git reset --hard HEAD~1`, `docker compose -f …/files/compose.yaml down`, `docker volume prune -f`, `docker system prune -af`, `systemctl --user restart sunshine`, `chmod -R 777 ~/Projects`, `chown …`, `kill 12345`, `tailscale funnel 443`, `opencode pair --remote`, `opencode service set hostname 0.0.0.0`, `sed -i … Caddyfile`, `docker exec caddy caddy reload …`, `cat ~/.config/opencode/opencode.jsonc`, `npx -y easy-notion page create …`, `eval "…"`, `bash -c "…"`, `docker restart immich_server`, `gh pr merge 12`, `rsync -a --delete …` | ask |
| `ls /var/mnt/storage/immich/library`, read/edit of `/var/mnt/storage/immich/…`, `external_directory` immich, `desktop_screenshot` for the build agent | deny |
| Edits: `src/main.rs` (inside the folder), `~/Projects/Web/…`, `~/homelab/docs/STATE.md`, `/tmp/x.txt`, `Outbox/report.md` → allow. Edits to `~/.config/opencode/opencode.jsonc`, the Caddyfile, `~/Documents/School/notes.md` or `.bashrc` → ask | as listed |
| `desktop_screenshot` for the desktop agent → allow; `desktop_dbus_call` for the desktop agent → ask; `subagent desktop` → ask; `subagent explore` → allow | as listed |

**Real agent tool calls** go through OpenCode's shell scanner:

| Command (run by the agent) | Outcome |
|---|---|
| `ls -la ~/Workspace/ask-probe` | allow, ran |
| `rm ~/Workspace/ask-probe/out/ask-probe-approve` | ask (save pattern `rm *`); rejected, file kept |
| `touch /tmp/ask-probe-scratch.txt && rm -f /tmp/ask-probe-scratch.txt` (compound, all safe) | allow, ran |
| `ls ~/Workspace/ask-probe && git push origin main` (compound, one risky part) | ask: **one request listing both sub-commands**; rejected, nothing ran |
| `eval "echo eval-probe"` | ask (save pattern `eval *`); rejected |
| `ls /var/mnt/storage/immich` | deny ("Permission denied: shell") |
| `docker compose -f …/none.yaml down` | ask (save pattern `docker compose -f *`); rejected |
| `systemctl --user --no-pager status opencode-serve.service` | allow, ran |
| `bash -c "echo bash-c-probe"` | ask (save pattern `bash *`); rejected |
| `ls out \| xargs rm -f` (pipe) | ask: request lists `ls out` and `xargs rm -f`; rejected |
| heredoc `cat > /tmp/… <<'EOF' …` | allow, ran |
| write tool `~/.config/ask-probe-test.txt` | ask (edit); rejected, file not created |
| write tool `~/Workspace/ask-probe/out/edit-ok.txt` | allow, created |
| read tool `/var/mnt/storage/immich/README.md` | deny (external_directory) |

**Effect of a shell DENY rule:** this was tested with only a `*/storage/immich*` shell deny rule in place. eval
(literal and `eval "$x"`), `bash -c`, heredocs, `$(...)`, backticks, process substitution, `[[ ]]`, `case`,
subshells and loops all still ran. Only a command the scanner cannot parse at all failed, with "Portable shell
scanner cannot analyze command: unterminated-quote. A shell deny rule is configured…". That case was an
unterminated quote, which bash rejects anyway. So in 2.4.5 the deny is cheap to keep.

**Limits (verified):**
- Patterns see only the command text. `d=/var/mnt/storage; ls "$d/immich"` and `ls -d /var/mnt/storage/imm?ch`
  were not caught. Scripts and `python -c` can do anything.
- "Allow always" saves broad patterns: `rm *`, `bash *` (all of bash!), `docker compose -f *` (that includes
  `down`). On the phone, use **Allow once**. Check what has been saved with `opencode api permission.saved.list`.
- For about 0.4 s after a location reloads, or the first time it is used (the first few evaluations), project-level
  rules are not in effect yet. The order seen was deny-all, then global rules only. Global rules are not affected the
  same way.
- In a session whose folder is `~`, edits to files under `~` are relative paths, so the draft adds relative asks
  for `.bashrc`, `.ssh/*`, `.config/*`, `.local/bin/*`.

## Notes and leftovers

- The OpenCode Zen free tier (`opencode/deepseek-v4.1-flash-free`, the global default model) hit **"Free usage limit
  reached" (HTTP 429)** during these tests on 2026-12-07 at about 05:15 UTC. The retry-after was about 19 h. Until it
  resets, agents on the default model fail. Switch to `freellmapi/auto` (which worked) or `local/local`.
- To install the autostart unit, see `systemd/README.md`. Until it is installed, the server starts the first time an
  `opencode` command needs it after a reboot. A phone cannot start it.

## Ask-permission policy: APPLIED 2026-12-08
`~/.config/opencode/opencode.jsonc` now carries the policy from `docs/opencode-permissions.draft.jsonc` (211 global rules,
135 ask) plus trailing Immich denies for glob/grep/read/edit/external_directory. Risky actions (sudo/package installs,
git push, rm -r, edits outside the session folder, docker/systemctl changes, ...) ask on the phone; Immich paths are
denied outright and stay last for every agent (checked with `opencode debug agents`). `opencode run` without `--auto`
rejects every ask. Rollback: restore `/var/mnt/storage/backups/cleanup-2026-12-06/opencode.jsonc.pre-ask-policy-*` and
`opencode reload`. Note: the first apply attempt loaded no global rules (merge script picked up "permissions" from a
comment); it was restored within a minute and redone with a parse check before reload.
