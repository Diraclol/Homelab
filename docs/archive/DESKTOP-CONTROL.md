# Desktop control for OpenCode (kwin-mcp)

> Retired with OpenCode on 2026-12-16. Kept as history.

OpenCode can see the live KDE Plasma 6 Wayland desktop and, when no CLI or API path exists, click, type and scroll in
it. It does this through [kwin-mcp](https://github.com/isac322/kwin-mcp) 0.12.0 (MIT), registered in OpenCode as MCP
server `desktop`. Only the `desktop` agent may use it.

```bash
opencode run --agent desktop "Take a screenshot and describe what is on screen"
```

## How it is set up

Everything is user space: no sudo, no layered packages, no changes to `/dev/uinput`, groups or KWin.

| Path | What |
|---|---|
| `~/.local/share/kwin-mcp/venv/` | kwin-mcp in a venv on the system Python (`--system-site-packages`, binary wheels only) |
| `~/.local/share/kwin-mcp/run-desktop-mcp.sh` | launcher: finds the Plasma Wayland socket and session bus (the OpenCode server has no `WAYLAND_DISPLAY`), then runs `kwin-mcp --default-live-session --screenshot-images --screenshot-max-edge 1920` |
| `~/.config/opencode/opencode.jsonc` | `mcp.servers.desktop` with `codemode: false` (so screenshots reach the model as images) and the deny rules below |
| `~/.config/opencode/agents/desktop.md` | the one agent allowed to use `desktop_*`; model `opencode/deepseek-v4.1-flash-free` (must accept images) |
| `~/.config/opencode/skills/desktop-control/SKILL.md` | when and how to use it; screenshot before and after every action, never type secrets |

Screenshots go through KWin `ScreenShot2` (Spectacle as fallback); input through KWin's EIS remote-desktop interface
(libei; ydotool as fallback). No consent dialog appears. Screenshots are written to a 0700 temp dir and deleted at
`session_stop`.

## Permissions

- Global rules deny `desktop_*` and the `desktop` MCP resources for every agent; OpenCode then hides the tools.
- `agents/desktop.md` allows them again for that agent, except `desktop_dbus_call` and `desktop_clipboard_get`, which ask.
- Handing work to the `desktop` subagent asks. `opencode run` auto-rejects that; `--auto` approves it.
- This is a guardrail for agents, not a sandbox: KWin 6.8 does not check callers, so any unsandboxed process running
  as the user can capture the screen and inject input. Screenshots are sent to the agent's model provider; don't use
  it with sensitive content on screen.

## Limits

- Needs the logged-in Plasma session. Logged out: "Cannot reach Wayland display". After Plasma restarts on a new
  socket: `opencode reload`.
- `keyboard_type` is US QWERTY ASCII only; some apps (KCalc) drop a key after a synthetic Shift, so click buttons
  and verify with a screenshot.
- `window_close` is disabled on the live desktop. Coordinates are logical (1670x940 at scale 1.15) and change with
  the display setup: screenshot first.
- Anyone watching Sunshine or the TV sees what the agent does.

## Disable, remove, maintain

| Goal | How |
|---|---|
| Pause | `"disabled": true` on `mcp.servers.desktop`, then `opencode reload` |
| Stop an action now | Ctrl+C or stop the session; last resort `pkill -f bin/kwin-mcp` |
| Remove | delete the `mcp` block and the four desktop rules from `opencode.jsonc`, `rm ~/.config/opencode/agents/desktop.md`, `rm -r ~/.config/opencode/skills/desktop-control ~/.local/share/kwin-mcp`, `opencode reload` |
| Upgrade | `~/.local/share/kwin-mcp/venv/bin/python -m pip install --only-binary :all: -U "kwin-mcp<0.13"`, read the changelog, re-test |
| After a Python minor upgrade | recreate the venv the same way, then `opencode reload && opencode mcp list` (expect `desktop connected`) |
