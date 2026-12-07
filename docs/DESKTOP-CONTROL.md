# Desktop control for OpenCode (kwin-mcp): 2026-12-06

OpenCode can **see the screen** of fx504's live KDE Plasma 6 Wayland session and, when nothing else works, **click, type and scroll** in it. It does this through the `kwin-mcp` MCP server, which OpenCode knows as server `desktop`.
Only the **`desktop` agent** may use it. Every other agent is denied the tools.

## Contents
- [Quick use](#quick-use)
- [Options evaluated (and why kwin-mcp)](#options-evaluated-and-why-kwin-mcp)
- [What was installed](#what-was-installed)
- [OpenCode wiring](#opencode-wiring)
- [Permission model](#permission-model)
- [How it works](#how-it-works)
- [Test evidence (2026-12-06)](#test-evidence-2026-12-06)
- [Limitations](#limitations)
- [One-time consent](#one-time-consent)
- [How to disable / remove](#how-to-disable--remove)
- [Optional hardening (not applied)](#optional-hardening-not-applied)
- [Maintenance](#maintenance)

## Quick use

```bash
export PATH=/home/linuxbrew/.linuxbrew/bin:$PATH
opencode run --agent desktop "Take a screenshot and describe what is on screen"
```

- In the TUI, pick the `desktop` agent, or let another agent delegate to the `desktop` subagent. OpenCode asks you to approve that hand-off.
- The agent follows the `desktop-control` skill. It uses the GUI only when no CLI/API path exists, takes a screenshot before and after every action, and never types secrets.

## Options evaluated (and why kwin-mcp)

| Option | On Plasma 6.8 Wayland without root? | Consent dialog | Verdict |
|---|---|---|---|
| **kwin-mcp 0.12.0** (PyPI, MIT, [github.com/isac322/kwin-mcp](https://github.com/isac322/kwin-mcp)) | **Yes.** Screenshots go through KWin `org.kde.KWin.ScreenShot2`, with the Spectacle CLI as fallback. Input goes through KWin's private `org.kde.KWin.EIS.RemoteDesktop` (libei), with ydotool as fallback. Windows are handled through KWin scripting, plus AT-SPI. | **None** | **Chosen.** Built for KDE Plasma 6 Wayland, with a live-desktop mode and MCP image results. Window tools work in KWin coordinates. `window_close` is blocked on the live desktop. |
| computer-use-linux (agent-sh, Rust, MIT) | Partly. Its KDE support is listed as "temporary KWin DBus scripting" with no manual validation. Screenshots use the xdg Screenshot portal; pointer input uses uinput or the RemoteDesktop portal. | Screenshot and RemoteDesktop portal dialogs (the first one appears even with a restore token) | Not chosen. The KDE path is unvalidated, it needs portal dialogs, and it is a binary or cargo build. |
| ydotool-based servers (e.g. codex-computer-use-linux) + Spectacle | Input works: `/dev/uinput` has the `uaccess` tag, so logind gives jguy an rw ACL. `ydotoold` is not running, though, and there is no window awareness. | None | Not chosen: input is blind and needs a daemon. It stays as kwin-mcp's automatic fallback. |
| xdg-desktop-portal RemoteDesktop/ScreenCast + libei directly | Yes | Yes, per session (restore tokens can persist it) | Not chosen. It adds more moving parts (PipeWire frames, portal handshake). kwin-mcp reaches the same libei/EIS through KWin directly. |
| Spectacle CLI (`spectacle -b -n -f -o file.png`) | Yes (screenshots only) | None | Covered: it is kwin-mcp's fallback capture backend. |
| kdotool | Window management only (KWin scripting), no input, not installed | – | Not needed: kwin-mcp has window tools. |
| KDE Connect (kdeconnectd running) | Remote input from a *paired phone*, not an agent API. No screenshots. | Pairing | Not suitable. |
| xdotool (installed) | Works on XWayland windows only | – | Not suitable for native Wayland apps. |
| hypr-cua-mcp, hypruse / deskwright, screen-mcp | Hyprland only / GNOME only | – | Not applicable. |

## What was installed

Everything is user-space. No sudo, no rpm-ostree, nothing under `/etc`, and no changes to `/dev/uinput`, groups or KWin settings.

```bash
# venv on Fedora's system Python 3.15. Reuses its PyGObject 3.58.1, pycairo, dbus-python,
# Pillow and pydantic, so no compiler or -devel headers are needed (they are not on Bazzite).
/usr/bin/python3 -m venv --copies --system-site-packages ~/.local/share/kwin-mcp/venv
~/.local/share/kwin-mcp/venv/bin/python -m pip install --only-binary :all: "kwin-mcp==0.12.0"
# Pulled in, pure-Python wheels only: mcp 2.3.0, mcp-types, httpx2, httpcore2, starlette,
# sse-starlette, uvicorn, pyjwt, python-multipart, opentelemetry-api, truststore.
```

| Path | What |
|---|---|
| `~/.local/share/kwin-mcp/venv/` | kwin-mcp 0.12.0 and its dependencies |
| `~/.local/share/kwin-mcp/run-desktop-mcp.sh` | Launcher that OpenCode runs (see below) |
| `~/.config/opencode/opencode.jsonc` | `mcp.servers.desktop` and 4 permission rules (diff below) |
| `~/.config/opencode/agents/desktop.md` | The only agent allowed to use `desktop_*` tools. Model pinned to `opencode/deepseek-v4.1-flash-free`. |
| `~/.config/opencode/skills/desktop-control/SKILL.md` | When and how to use it, plus the safety rules |
| `~/.config/opencode/AGENTS.md` | One new hard rule: only the `desktop` agent drives the desktop, and no shell workarounds |

Already present and reused: `spectacle`, `libei` 1.6, `at-spi2-core`, `wl-clipboard`, `wayland-utils`, `ydotool`, and the KCalc Flatpak (`org.kde.kcalc`, system install).

### The launcher

The OpenCode background service (`opencode serve --service`) was started from SSH/tty, so it has **no `WAYLAND_DISPLAY`**. `run-desktop-mcp.sh` therefore:

1. Finds the Plasma session's socket. It tries `$WAYLAND_DISPLAY` first, then `systemctl --user show-environment` (Plasma exports it there), then the first `wayland-N` socket in `/run/user/1000`.
2. Sets `DBUS_SESSION_BUS_ADDRESS`, `XDG_RUNTIME_DIR`, `XDG_SESSION_TYPE=wayland` and `XDG_CURRENT_DESKTOP=KDE`, plus `DISPLAY`/`XAUTHORITY` for XWayland apps started with `launch_app`.
3. Runs `exec kwin-mcp --default-live-session --screenshot-images --screenshot-max-edge 1920`. Live desktop is the default; screenshots are attached to tool results as images; overviews are capped at 1920 px.

## OpenCode wiring

Config change (secrets elsewhere in the file are untouched and not shown):

```diff
--- opencode.jsonc.orig
+++ opencode.jsonc
@@ -26,6 +26,25 @@
   // You asked for no permission prompts. Destructive guard-rails live in AGENTS.md.
   "permissions": [
-    { "action": "*", "resource": "*", "effect": "allow" }
-  ]
+    { "action": "*", "resource": "*", "effect": "allow" },
+    // Desktop control (MCP server "desktop" below) is denied for every agent here; agents/desktop.md
+    // re-allows it for the "desktop" agent only, and delegating to that agent needs approval.
+    // Details: ~/homelab/docs/DESKTOP-CONTROL.md
+    { "action": "desktop_*", "resource": "*", "effect": "deny" },
+    { "action": "opencode_list_mcp_resources", "resource": "desktop", "effect": "deny" },
+    { "action": "opencode_read_mcp_resource", "resource": "desktop:*", "effect": "deny" },
+    { "action": "subagent", "resource": "desktop", "effect": "ask" }
+  ],
+
+  "mcp": {
+    "servers": {
+      // kwin-mcp on the live KDE Plasma Wayland session (screenshots + KWin EIS input, no root).
+      // The wrapper finds the session itself; codemode=false so screenshots reach the model as images.
+      "desktop": {
+        "type": "local",
+        "command": ["/var/home/jguy/.local/share/kwin-mcp/run-desktop-mcp.sh"],
+        "codemode": false
+      }
+    }
+  }
 }
```

`codemode: false` matters. In Code Mode (the default) the tools would sit behind `execute` as `tools.desktop.*`, and screenshots might never reach the model as images. With direct tools, OpenCode passes the screenshot to the model as a `file` part (`image/jpeg`, about 107 KB, re-encoded from the PNG).

`desktop.md` frontmatter (the prompt body is in the file):

```yaml
mode: all                                  # selectable as primary and as a subagent
model: opencode/deepseek-v4.1-flash-free   # must accept images; verified
permissions:
  - { action: desktop_*, resource: "*", effect: allow }
  - { action: opencode_list_mcp_resources, resource: desktop, effect: allow }
  - { action: opencode_read_mcp_resource, resource: "desktop:*", effect: allow }
  - { action: desktop_dbus_call, resource: "*", effect: ask }      # can bypass live-session guards
  - { action: desktop_clipboard_get, resource: "*", effect: ask }  # clipboard may hold secrets
```

## Permission model

- **Action names.** MCP tools map to `<server>_<tool>` with resource `*`, e.g. `desktop_screenshot` or `desktop_mouse_click`. kwin-mcp exposes screenshots as `kwin://screenshots/...` MCP resources too, so resource listing and reading are gated as well.
- **Order.** Base defaults come first, then built-in agent rules, then the global `permissions`, then a custom agent's own rules. **The last match wins.** `opencode api agent.list` shows the resolved lists.
- **Every agent except `desktop`** (build, plan, general, explore, local, fallback, compaction, title, summary) ends with `desktop_* → deny`. OpenCode then removes the tools from the agent's tool list entirely. Verified: the build agent got `Unknown tool 'desktop_screenshot'` and an empty catalog search.
- **Delegation.** `subagent → desktop` is `ask`:
  - In the TUI you get an approval prompt.
  - `opencode run` (non-interactive) auto-rejects it. Verified: `permission requested: subagent (desktop); auto-rejecting`.
  - `opencode run --auto` would approve it, because `--auto` approves anything not explicitly denied.
- **The `desktop` agent** gets every desktop tool. `dbus_call` (arbitrary session D-Bus, which can bypass kwin-mcp's live guards) and `clipboard_get` (the clipboard may hold a password) still ask first.
- **Screenshots are not broadly allowed** even though they are read-only:
  - Each screenshot sends the real screen's pixels to the agent's model provider (a free third-party tier by default).
  - On-screen text is a prompt-injection channel.
  - `session_connect`, which screenshots need, also opens the EIS input channel.
  - Keeping the whole server behind one agent is the cleaner boundary. To relax this, see [Optional hardening](#optional-hardening-not-applied).

### What the gate is *not*

This is a guardrail for OpenCode agents, **not an OS sandbox**:

- On this KWin build (6.8.2), neither `ScreenShot2` nor `EIS.RemoteDesktop` checks who is calling. The screenshot plugin has no `NoAuthorized` error at all, and the old `X-KDE-DBUS-Restricted-Interfaces` whitelist is not enforced.
- logind gives jguy an ACL on `/dev/uinput`.

So **any unsandboxed process running as jguy can capture the screen and inject input**: `spectacle -b -n`, the KWin D-Bus interfaces, or `ydotool` once `ydotoold` runs. That includes any OpenCode agent with shell access. Flatpak apps cannot, unless they were granted `org.kde.KWin`.

Shell deny rules for `ydotool`/`xdotool` were deliberately **not** added. In OpenCode v2, a `shell` deny rule makes commands the scanner cannot analyze (e.g. anything using `eval`) fail with a scanner error, which could break other agents' normal shell use. The AGENTS.md/skill rule "don't drive the desktop through the shell" covers this instead.

## How it works

1. **Server processes.** For each location (project directory) it has loaded, the OpenCode service starts `run-desktop-mcp.sh`. That gives one idle Python process (about 90 MB RSS) per location. `"pool": true` did not merge them in 2.4.5, so it was left off.
2. **`desktop_session_connect`.** The server attaches to `/run/user/1000/bus` and `wayland-1`, then calls `org.kde.KWin.EIS.RemoteDesktop.connectToEIS`. That returns a libei fd, giving a virtual pointer and keyboard. **No dialog appears.** Accessibility (`org.a11y.Status.IsEnabled`) stays off unless `enable_accessibility=true`, and `session_stop` restores it (verified).
3. **`desktop_screenshot`.** The server calls KWin `ScreenShot2.CaptureWorkspace`, falling back to `spectacle`. The image is in global logical coordinates, with origin, size and backend given in a `Coordinate space` line.
   - The PNG is written to `/tmp/kwin-mcp-screenshots-XXXX/` (mode 0700, deleted at `session_stop` unless `keep_screenshots=true`).
   - It is attached to the tool result and goes to the model.
4. **Input.** EIS absolute pointer and keyboard events (evdev keycodes, US QWERTY map). Window list, focus and geometry go through KWin scripting.
5. **`desktop_session_stop`.** Disconnects only. KWin and every app keep running.

Current screen layout: eDP-1 (1920x1080 at scale 1.15, so **1670x940 logical**) at 0,0, with HDMI-A-1 mirroring it. The workspace is a single 1670x939 logical area. The active keyboard layout is `us`.

## Test evidence (2026-12-06)

All tests ran against the live session (seat0/tty1, active, `LockedHint=no`). For tests 1 and 2 a small MCP stdio client spoke to `run-desktop-mcp.sh` directly. Before any keystroke, the client checked that `active_window` was the expected window and aborted otherwise.

**1. Screenshot through the MCP tool**

```
session_connect -> Connected to live KWin session. D-Bus: unix:path=/run/user/1000/bus, Wayland: wayland-1
                   Input backend: KWin EIS
screenshot      -> Coordinate space: logical; origin (0, 0); size 1670x939; backend screenshot2; coverage full
```

The image was saved as a scratch file under `/tmp` and inspected. It showed the real desktop: the "indie cloud native" isometric-room wallpaper, the panel with Firefox, Steam, Konsole and Dolphin launchers, and the tray clock at 10:32 PM 12/6/26.

**2. Input (harmless, KCalc only)**

- **KCalc via typing.** `launch_app("flatpak run org.kde.kcalc")`, then `focus_window`, then `active_window` showed `org.kde.kcalc "KCalc" [active]`. `keyboard_type("2+2=")` left KCalc showing `2+` and "Malformed expression". **KCalc 26.08 drops the key right after a synthetic Shift-ed key**; typing one character per call gave the same result.
- **Control check.** The same path into a throwaway `kdialog --inputbox` received `2+2=4 Ab*c` exactly, Shift included, so the injection itself is correct. Escape cancelled the dialog.
- **KCalc via clicking.** Clicking KCalc's buttons `2`, `+`, `2`, `=` with `mouse_click` produced **`4`** on the display, confirmed in a screenshot.
- **Cleanup.** After re-checking that KCalc was active, `keyboard_key("ctrl+q")` closed it. `window_geometry(app_name="kcalc")` then returned "No windows found" and no kcalc process was left.
- **Side effect.** For a few seconds after KCalc exited, Plasma's tray showed a stale "background app" KCalc icon (plasmashell `BackgroundAppItem.qml` null errors, a Plasma glitch). It was gone at the next check.

**3. Through OpenCode for real**

```
$ opencode run --agent desktop "Take a screenshot and describe what is on screen"
> desktop · deepseek-v4.1-flash-free
⚙ desktop_session_connect {}
⚙ desktop_screenshot {}        -> ... size 1670x939; backend screenshot2; coverage full
                                  (tool result carries file part image/jpeg, data URI ~143k chars)
⚙ desktop_list_windows {}      -> plasma-keyboard, plasmashell ("Desktop @ QRect(0,0 1670x939)")
⚙ desktop_session_stop {}      -> Disconnected from live session.
"The desktop is empty — no application windows are open. ... Wallpaper: a 3D isometric
 illustration of a small dark room ... A neon sign on the back wall reads "indie cloud native" ...
 Bottom panel ... the clock: 10:46 PM, 12/6/26 ... No dialogs, notifications, popups, or lock
 screen are present ... Nothing was clicked or changed."
```

The clock it read was correct.

- **Negative test.** `opencode run --agent build "...try to call desktop_screenshot..."` gave: no `desktop_*` tools in the tool list, an empty catalog search, and `Unknown tool 'desktop_screenshot'`.
- **Delegation test.** `opencode run --agent build "Delegate to the desktop subagent..."` gave `! permission requested: subagent (desktop); auto-rejecting`.
- **Model choice.** `opencode/nemotron-3.5-super-vl-free` also sees images, but it read 10:45 as "10:55", put the clock "top-right", skipped `session_stop` and kept its screenshot in `/tmp` (since deleted). DeepSeek v4.1 Flash (free) was accurate and followed the protocol, so it is pinned.
- **Saved sessions.** These runs are in OpenCode's session list: "desktop-control e2e test", "… (nemotron-vl)", "… negative test", "… delegation test", "… (final config)".

## Limitations

- **Needs a logged-in Plasma Wayland session** on seat0.
  - Logged out: `session_connect` fails with "Cannot reach Wayland display".
  - Locked: screenshots show the lock screen, and the agent is told never to unlock.
  - Plasma restarted on a new socket name: run `opencode reload`, since the launcher only looks for the socket when the server starts.
- **Typing.**
  - `keyboard_type` is US QWERTY and ASCII only (the active layout is `us`).
  - `keyboard_type_unicode` pastes through the clipboard (restored best-effort). `wtype` is not installed, and KWin does not support its protocol anyway.
  - Some apps (KCalc 26.08) drop a key after a synthetic Shift. Click the button instead, and always verify with a screenshot.
- **`window_close` is disabled on the live desktop** by kwin-mcp, to protect unsaved work. Close apps you opened with their own shortcut.
- **Accessibility tree** (`accessibility_tree`, `find_ui_elements`) is off by default. Enabling it flips `org.a11y.Status` desktop-wide until `session_stop`.
- **Coordinates** follow the current display setup (1670x940 logical). Changing displays or scale changes them, so always take a screenshot first. Screen-edge triggers ignore EIS pointer events, and KWin consumes 3- and 4-finger touch gestures.
- **Privacy.** Screenshots go to the model provider. Don't use the desktop agent while sensitive content is on screen.
- **Sunshine/Moonlight** viewers see whatever the agent does. Sunshine's own input path is separate and unaffected.
- **Fallbacks.**
  - If KWin ever restricts EIS, kwin-mcp falls back to `ydotool`, which needs `ydotoold` running. The system `ydotool.service` is disabled; it could also run as the user, because `/dev/uinput` is accessible.
  - If ScreenShot2 is ever restricted, the Spectacle fallback is used automatically.
- **Python upgrade.** After a Bazzite rebase to a new Python minor (3.16), recreate the venv (see [Maintenance](#maintenance)).

## One-time consent

**None was needed.** KWin's EIS and ScreenShot2 interfaces show no portal dialog on this system, and nothing was approved interactively.
If a future update changes that, two things could happen:
- KWin starts refusing ScreenShot2: kwin-mcp silently switches to Spectacle, which needs no grant.
- A portal-based route becomes necessary: the first use would show a KDE "Remote control requested" dialog on the physical screen.

## How to disable / remove

| Goal | How |
|---|---|
| Pause | Add `"disabled": true` to `mcp.servers.desktop` in `opencode.jsonc`, then run `opencode reload`. |
| Hide the agent | Add `disabled: true` to the frontmatter of `agents/desktop.md` (or delete the file), then run `opencode reload`. |
| Stop a running action now | Ctrl+C the `opencode run` or stop the session in the TUI. As a last resort, `pkill -f bin/kwin-mcp`: the EIS devices vanish with the process, and OpenCode respawns the servers on the next `opencode reload`. |
| Remove completely | Delete the `mcp` block and the 4 `desktop`/`subagent` rules from `opencode.jsonc`, then `rm ~/.config/opencode/agents/desktop.md`, `rm -r ~/.config/opencode/skills/desktop-control ~/.local/share/kwin-mcp`, and `opencode reload`. |

## Optional hardening (not applied)

- **Make delegation silent or impossible.** Change the global `subagent`/`desktop` rule to `allow` (no prompt) or `deny` (only by explicitly picking the desktop agent).
- **Read-only screenshots for every agent.** Append `desktop_session_connect`, `desktop_screenshot` and `desktop_session_stop` → `allow` after the global deny. Do this only if you are fine with any agent sending screen pixels to its provider.
- **Block raw input-injection CLIs for agents.** Add rules such as `{ "action": "shell", "resource": "ydotool *", "effect": "deny" }`, plus `*/ydotool *`, `xdotool *`, `wtype *` and `dotool *`. Mind the scanner-error caveat above.

## Maintenance

```bash
# upgrade (read https://github.com/isac322/kwin-mcp/blob/main/CHANGELOG.md first, then redo the tests above)
~/.local/share/kwin-mcp/venv/bin/python -m pip install --only-binary :all: -U "kwin-mcp<0.13"
# rebuild after a Python minor upgrade (venv is tied to /usr/bin/python3.15)
rm -rf ~/.local/share/kwin-mcp/venv
/usr/bin/python3 -m venv --copies --system-site-packages ~/.local/share/kwin-mcp/venv
~/.local/share/kwin-mcp/venv/bin/python -m pip install --only-binary :all: "kwin-mcp==0.12.0"
opencode reload && opencode mcp list        # expect: ✓ desktop  connected
```
