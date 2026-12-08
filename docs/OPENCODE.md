# OpenCode

OpenCode (v2.4.5, Homebrew) is the agent that works on this box. Global config lives in `~/.config/opencode/`:
`opencode.jsonc` (providers, permissions, MCP), `AGENTS.md` (house rules), `agents/`, `commands/`, `skills/`.
`OPENCODE_DISABLE_CLAUDE_CODE=1` keeps it to its own config directory.

## Models

OpenCode has no automatic failover; switch with `/models` or by picking an agent (`@local`, `@fallback`).

| Tier | Provider | Model | Use |
|---|---|---|---|
| 1 | llama-swap on `127.0.0.1:8090` ([stacks/llamaswap](../stacks/llamaswap/README.md)) | `local/local` (Qwen3.5-4B, resident) | quick work with ask-permissions; failed the tool-use probation |
| | | `local/local-fast` (MiniCPM5-2B) | read-only lookups and summaries |
| | | `local/local-deep` (Qwen3.6-35B-A3B, on demand, ~6 tok/s) | the local model for unattended tool use; passed the probation |
| 2 | OpenCode Zen free | `opencode/deepseek-v4.1-flash-free` | normal default |
| 3 | FreeLLMAPI on `127.0.0.1:8082` | `freellmapi/auto` | last resort; temporarily the default while the model lab uses the GPU |

Probation results: [TOOLCALL-TEST.md](TOOLCALL-TEST.md). Model measurements: [MODEL-LAB.md](MODEL-LAB.md).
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

`opencode.jsonc` holds an ask policy (211 global rules, last match wins). Reads, search and normal development are
allowed. It asks before sudo and package installs, `rm`/`mv` outside `/tmp`, `git push` and history rewrites,
`docker compose down` and other destructive Docker commands, `systemctl` changes, `kill`/reboot, network and tunnel
tools, edits to Caddy, `~/.config/opencode`, systemd or `.bashrc`, `eval`/`bash -c`, Notion writes, edits outside
`~/Workspace`, `~/Projects`, `~/homelab`, `/tmp` and the Files Outbox, and reads of secret files.
Everything under `/var/mnt/storage/immich` is denied, and those deny rules come last for every agent.

Limits: patterns only see command text (`d=/x; ls "$d"` slips through), and "Allow always" saves broad patterns
such as `bash *`, so use **Allow once** on the phone. Saved approvals: `opencode api permission.saved.list`.
Reference copy and test results: [archive/opencode-permissions.draft.jsonc](archive/opencode-permissions.draft.jsonc),
[archive/OPENCODE-REMOTE.md](archive/OPENCODE-REMOTE.md).

## Agents, commands, skills

- `desktop`: the only agent allowed to see and drive the KDE desktop. See [DESKTOP-CONTROL.md](DESKTOP-CONTROL.md).
- `local`, `fallback`: shortcuts to the local and FreeLLMAPI tiers. `tutor`: coursework. `web-chat`: web-orch.
- pstack (MIT, adapted from `backnotprop/pstack`): agents `poteto`, `poteto-agent`, `comment-sicko`, 51 manual-only
  skills and `/poteto`, `/ps-*` commands. The three agents ask before `rm -rf`-style and `cp -a` commands.
  Remove by deleting the skill folders that contain `LICENSE-pstack`, those agents and commands, then `opencode reload`.
  Details: [archive/OPENCODE-PSTACK.md](archive/OPENCODE-PSTACK.md).
- Own skills: `bazzite-doctor`, `fx504-expose-service`, `desktop-control`. Commands include `/sidequest`,
  `/web-compare`, `/tiers`, `/roles`.

## Gotchas

- Free models skip steps and sometimes "prove" a bug by running it: an empty `$src` in `cp -a "$src/."` copied `/`
  into `/tmp` (INCIDENTS 2026-12-07). Experiments run in a fresh `mktemp -d`, LLM test scratch goes to
  `/var/mnt/storage/tmp-lab`.
- The Zen free tier can hit "Free usage limit reached" (HTTP 429, ~19 h retry). Switch tiers by hand.
- Manual-only skills are not in the model's skill list; commands read the skill file by path instead.
