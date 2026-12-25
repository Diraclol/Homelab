# OpenCode

> Retired 2026-12-16. Kept as history; nothing here runs any more.

OpenCode (v2.4.5, Homebrew) is the agent that works on this box. Global config lives in `~/.config/opencode/`:
`opencode.jsonc` (providers, permissions, MCP), `AGENTS.md` (house rules), `agents/`, `commands/`, `skills/`.
`OPENCODE_DISABLE_CLAUDE_CODE=1` keeps it to its own config directory.

## Models

OpenCode has no automatic failover; switch with `/models` or by picking an agent (`@local`, `@fallback`).

| Tier | Provider | Model | Use |
|---|---|---|---|
| 1 | llama-swap on `127.0.0.1:8090` ([stacks/llamaswap](../../stacks/llamaswap/README.md)) | `local/local` (Qwen3.5-4B, resident) | quick work with ask-permissions; failed the tool-use probation |
| | | `local/local-fast` (MiniCPM5-2B) | read-only lookups and summaries |
| | | `local/local-deep` (Qwen3.6-35B-A3B, 64k context, on demand, ~6 tok/s) | **the default**; passed the probation (13/13 at 16k and at 64k) |
| 2 | OpenCode Zen free | `opencode/deepseek-v4.1-flash-free` | fallback after `local/local-deep` |
| 3 | FreeLLMAPI on `127.0.0.1:8082` | `freellmapi/auto` | last resort; used as the default only while a model lab has the GPU |

Default since 2026-12-08: `local/local-deep` (a cold swap-in takes ~28 s, warm ~4 s).

Probation results: [TOOLCALL-TEST.md](../TOOLCALL-TEST.md). Model measurements: [MODEL-LAB.md](../MODEL-LAB.md).
With `opencode run -m local/local`, pass `--title`, or the title request blocks the single slot for minutes.

## Server and phone

- `opencode-serve.service` (user unit, enabled) runs the server on `127.0.0.1:4096`
  (pinned in `~/.config/opencode/service.json`). web-orch, the CLI and the phone app use it.
- Caddy serves it at `https://opencode.fx504.duckdns.org`, matched only for loopback, LAN and tailnet clients
  (everything else gets the redirect to `home`). The route adds `Secure` to the session cookie and keeps no access
  log, because pairing links carry one-time codes.
- **Pair a phone** (OpenCode app by Anomaly Innovations, Google Play), at the computer:
  `opencode pair --url https://opencode.fx504.duckdns.org`, then scan the QR code. Links work once and expire in
  5 minutes; pairing lasts 30 days. Never use `--remote`, `service set remote true` or `hostname 0.0.0.0`.
- **Notifications**: enable them in the app, level *Only When It Needs Me*. Permission requests and agent questions
  arrive as pushes through Anomaly's relay (outbound, end-to-end encrypted). Receiving works anywhere; answering needs
  Tailscale up. Check registered devices with `opencode api experimental.push.get`.
- `opencode run` never reaches the phone: without `--auto` it rejects every ask, with `--auto` it approves them.
  Work you want to approve from the phone must start in the app, web UI, TUI or HTTP API.
- **Revoke**: remove one device's pushes with `opencode api experimental.push.device.remove --param deviceID=<id>`.
  Tokens cannot be revoked one by one: rotate the server password (`opencode service unset password`, then
  `systemctl --user restart opencode-serve`) and pair again.
- A paired device has full control of the user account (terminal, files). Keep the phone locked and pairing links private.

## Permissions

Full access by the user's choice (2026-12-08): `opencode.jsonc` allows everything (any command, any file, secrets,
`git push`, docker, installs, Notion writes) and asks on the phone for only two kinds of command:
- **Kernel and system level:** sudo/pkexec/run0/su, rpm-ostree/ostree/bootc/dnf, kernel modules and `sysctl -w`,
  grub/dracut, disks (mkfs, fdisk, parted, wipefs, cryptsetup, dd, mount), firewall (nft, iptables, firewall-cmd),
  system `systemctl` (user units are allowed), reboot/shutdown/poweroff.
- **Deleting:** `rm`, `rmdir`, `unlink`, `shred`, `truncate`, `git clean`, `find -delete`, `xargs rm`, `rsync --delete`,
  Python `os.remove`/`shutil.rmtree`, `docker rm/rmi`, prunes and `docker compose down -v`. Matched at the start of a
  command and after `;`, a space or a quote, so `sudo rm` and `bash -c 'rm ...'` ask too.

Also denied: printing secret files (`cat`/`head`/`grep`/... on `~/.config/secrets/*`, `service.json`,
`ADMIN-CREDENTIALS*`, the FreeLLMAPI key) and the Notion token as a CLI argument; the read tool on `~/.config/secrets/*`, `service.json` and
`ADMIN-CREDENTIALS*` is denied too (a doer subagent read notion.env with it and the token went to a cloud model
via web/auto, 2026-12-09). Using them (`source`, inside a script) is allowed. Added after the local model printed notion.env three times (2026-12-08/09).

Host-level container access asks too (docker group = root-equivalent): `--privileged`, `-v /:`, system-path
mounts, the docker socket, `--pid=host`, `--cap-add`, `--device`, `nsenter` (docker and podman). Full reach map:
[BAZZITE.md](../BAZZITE.md).

Still denied: everything under `/var/mnt/storage/immich` (last rules, every agent); `find` at `/` or `/var`, and
recursive `grep`/`du` over the data disk ask, because they walk the photo library. The desktop is driven only by the
`desktop` agent. AGENTS.md adds: plan first (todo list), then act step by step; use secrets but never print them.

Limits: patterns only see command text (`d=/x; rm "$d"` is still caught by `rm *`, but a script file that deletes is
not); `> /sys/...` redirects aren't seen (writing there needs sudo anyway). When an "ask" and a "deny" rule both
match, "ask" won in tests, so don't overlap them. Check a rule without running anything:
`POST /api/session/{id}/permission` with `{"action":"shell","resources":["<command>"]}`. Previous stricter policy:
`/var/mnt/storage/backups/2026-12-08/opencode.jsonc.pre-full-access`.

## Agents, commands, skills

- `desktop`: the only agent allowed to see and drive the KDE desktop. See [DESKTOP-CONTROL.md](DESKTOP-CONTROL.md).
- `local`, `fallback`: shortcuts to the local and FreeLLMAPI tiers. `tutor`: coursework. `web-chat`: web-orch.
- pstack (MIT, adapted from `backnotprop/pstack`): agents `poteto`, `poteto-agent`, `comment-sicko`, 51 manual-only
  skills and `/poteto`, `/ps-*` commands. The three agents ask before `rm -rf`-style commands.
  Remove by deleting the skill folders that contain `LICENSE-pstack`, those agents and commands, then `opencode reload`.
  Details: [archive/OPENCODE-PSTACK.md](OPENCODE-PSTACK.md).
- Own skills: `homelab-ops`, `homarr`, `fx504-expose-service`, `web-orchestrator`, `desktop-control`, `bazzite-doctor`.
  Commands include `/sidequest`, `/web-compare`, `/tiers`, `/roles`; `/dashboard-migration` now only reports (Task 001 is done).

## What OpenCode knows about the homelab (refreshed 2026-12-08)

`AGENTS.md` is short and rule-first (photos, no sudo, backups, Caddy in-place edits, secrets, llama-swap probes, no
exposure) and points at skills for details:

- **homelab-ops**: inventory of every stack (dir, container, port, route, health check, rollback), safe-edit rules,
  the Caddy in-place procedure, llama-swap and web-orch operations, the docs map and the phone helper.
  `homelab-inventory` (`~/.local/bin`, read-only) prints live containers, health, stack dirs, Caddy routes and, with
  `--routes`, curls every hostname via 192.168.4.38.
- **homarr**: board and apps through tRPC with an admin session, using `homarr-api` (`~/.local/bin`): `login`
  (reads `stacks/homarr/ADMIN-CREDENTIALS.txt` itself, prints nothing secret), `board`, `backup-board`, `get`, `post`. Backup first; `saveBoard` deletes omitted items; widget keys only via `customWidget.secretSet`; headless
  Chromium screenshot of the public board.
- **bazzite-ujust**: Bazzite `ujust` recipes sorted into read-only (allowed), deleting/system-level (ask:
  `clean-system`, `update`, `bios`, grub/kernel fixes, ssh/wol/tailscale, snapshots, `benchmark`, ...) and never
  (`device-info`, `get-logs`: they upload system info and journals to a public pastebin; denied).
- **fx504-expose-service** (same file in `~/.claude/skills`): Caddy route by in-place edit + Homarr tile.

Container permissions: everything is allowed except deletes (`docker rm`, prunes, `compose down -v`) and anything
mentioning Immich (asks); the photo library is denied.

Tests (2026-12-08, `opencode run`, `freellmapi/auto`, read-only, no `--auto`, 9 runs): container list with health
(correct, from `docker ps`), Homarr port/URL/how to add a tile (correct once AGENTS.md named the skill file; earlier
runs answered from generic Homarr knowledge), llama-swap rollback (`rollback.sh`/`cutover.sh`, correct), Caddy rule and
why (correct). With the skill named in the prompt, the model followed `homarr` (backup, full-board saveBoard) and
`homelab-ops` (`homelab-inventory --routes`) correctly. The free models rarely call the `skill` tool on their own and
sometimes *say* they used a skill they never loaded, so AGENTS.md keeps the critical facts inline and gives the
skill file paths.

## Gotchas

- Free models skip steps and sometimes "prove" a bug by running it: an empty `$src` in `cp -a "$src/."` copied `/`
  into `/tmp` (INCIDENTS 2026-12-07). Experiments run in a fresh `mktemp -d`, LLM test scratch goes to
  `/var/mnt/storage/tmp-lab`.
- The Zen free tier can hit "Free usage limit reached" (HTTP 429, ~19 h retry). Switch tiers by hand.
- Manual-only skills are not in the model's skill list; commands read the skill file by path instead.
- `opencode reload` fails with `Directory not found` when the directory of a session the server has seen was deleted
  (e.g. a scratch `/tmp/x` used for `opencode run`). Recreate the directory (empty is enough) or restart the server.
  Run scripted tests from a folder that stays, e.g. `~/Workspace/...`.
