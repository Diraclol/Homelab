# Remote desktop on fx504: Moonlight vs RDP (KRdp)

> **Update 2026-12-07:** KRdp now logs in with the **Linux account `jguy` and its normal password** (PAM, `SystemUserEnabled=true`). The old `jguy-rdp` user and `~/.config/secrets/krdp.env` are gone — the password used to be passed with `-p`, which systemd's journal recorded in `_CMDLINE` (519 copies); that password is now retired.


Set up and tested 2026-12-06. Two independent ways into the fx504 desktop:

- **Sunshine + Moonlight** (and moonlight-web at `https://tv.fx504.duckdns.org`): the main path for
  games, video, the TV and anything latency-sensitive.
- **RDP via KRdp** (KDE's built-in RDP server): the **fallback** for "Moonlight won't connect / black
  screen / pairing broke, I just need the desktop". Simple, no pairing, standard clients.

They don't depend on each other, so you can use RDP to fix Sunshine.

## Which one to use

| | Moonlight / Sunshine | RDP / KRdp |
|---|---|---|
| Use it for | gaming, video, TV, controllers | admin work, fixing things, fallback |
| ThinkPad (Windows 11) | Moonlight app | built-in **Remote Desktop Connection** (`mstsc`) |
| Pixel 8a | Moonlight app (or moonlight-web in a browser) | **Windows App** (Microsoft, free); open-source alternative: aFreeRDP |
| Network | LAN + Tailscale (listens on all interfaces) | **Tailscale only**: `100.126.33.49:3389` |
| Login | Moonlight pairing (PIN) | username + password (NLA), from `~/.config/secrets/krdp.env` |
| Audio | yes | no (KRdp has no audio) |
| Video encoder | Intel iGPU VAAPI (see INCIDENTS.md) | H.264 on the Intel UHD 630 (VAAPI); CPU codec for clients without H.264 |
| Moving parts | Sunshine flatpak, portal token, health-check timer, moonlight-web container, Caddy | one systemd user service + the desktop portal |

Rule of thumb: try Moonlight first. If it doesn't connect within a minute or shows a black screen,
use RDP. Sunshine problems and their fixes are in `INCIDENTS.md`.

## What is set up

KRdp 6.8.2 (`/usr/bin/krdpserver`, package `krdp`, also the System Settings page "Remote Desktop").
It shares the **live** Plasma desktop, the same screen you would see sitting at the laptop. It is not a
separate login session.

| Piece | Where / what |
|---|---|
| Service | `app-org.kde.krdpserver.service` (systemd **user** unit from the krdp package), **enabled**: starts with Plasma |
| Local override | `~/.config/systemd/user/app-org.kde.krdpserver.service.d/10-homelab.conf` |
| Listens on | `100.126.33.49:3389` only (Tailscale IPv4), TCP |
| Login | `~/.config/secrets/krdp.env`: `KRDP_USER=jguy-rdp`, `KRDP_PASSWORD=...` (file mode 600, dir 700) |
| No "allow remote control?" dialog | portal pre-authorization: `flatpak permission-set kde-authorized remote-desktop org.kde.krdpserver yes`; the portal restore token is kept in `~/.local/state/krdp-serverstaterc` |
| TLS certificate | `~/.local/share/krdpserver/krdp.crt` + `krdp.key` (see below) |
| KRdp config | `~/.config/krdpserverrc` (certificate paths, `Autostart=true`) |

What the override does, and why:

- `--address 100.126.33.49`: stock KRdp listens on `0.0.0.0`, and the LAN firewall zone
  `FedoraWorkstation` (on `enp3s0`) allows TCP/UDP 1025-65535, so it would be reachable from the whole
  LAN. Bound to the Tailscale address, only tailnet devices can reach it. (For comparison, Sunshine
  listens on `0.0.0.0` on 47984/47989/47990/48010 TCP and 47998-48000 UDP, so it is LAN-reachable.)
  The address can't be set in System Settings or `krdpserverrc`, only on the command line.
- `--username/--password` from `krdp.env` instead of KWallet: KRdp normally keeps passwords in
  KWallet. fx504 logs in automatically (Plasma Login Manager autologin). The wallet was created with
  the login password, and autologin has no password to unlock it with, so after a reboot it stays
  locked until someone types the wallet password **at the machine**. This is inferred from the
  PAM/autologin setup; nobody locked the wallet to test it. A KWallet-based RDP login would
  therefore not work after a reboot, which is exactly when a remote fallback matters most.
- `Restart=on-failure`, `RestartSec=15s`, `StartLimitIntervalSec=0`: if Tailscale isn't up yet when
  Plasma starts, krdpserver exits with "Unable to listen" and systemd retries every 15 s until it
  works. The stock unit uses `Restart=on-abnormal`, which never retries that case.
- `PartOf=graphical-session.target` and `ConditionEnvironment=WAYLAND_DISPLAY`: stop with the Plasma
  session and never start without a desktop. Without a desktop krdpserver crashes and leaves a core
  dump.

### Certificate

Self-signed, RSA 3072, `CN=fx504`, valid until 2036-12-04, names: `fx504`, `fx504.tail3bf6e1.ts.net`,
`100.126.33.49`.

- SHA-1 thumbprint (what Windows shows): `76 77 52 77 c5 75 4f 29 aa f7 fd 4d c3 f3 b3 d5 35 d9 95 90`
- SHA-256: `72:66:CD:0B:EE:BE:E1:74:79:EC:6A:04:DD:20:8B:6D:9D:F8:52:10:E6:D5:72:23:08:4C:A0:EB:9C:2F:8D:5B`

The previous certificate (made 2026-07-12 with `-days 1`, so expired 2026-07-13) is kept in
`~/.local/share/krdpserver/old-2026-07-12/`. Safe to delete.

## Connect from the ThinkPad (Windows 11)

Requirement: Tailscale running and connected on the ThinkPad.

1. Start menu, open **Remote Desktop Connection** (or Win+R, `mstsc`).
2. **Computer:** `fx504` (Tailscale MagicDNS). If the name doesn't resolve, use `100.126.33.49`.
   Click **Show Options**.
3. **User name:** `jguy-rdp`, all lowercase (KRdp user names are case-sensitive). Tick **Allow me to
   save credentials**.
4. **Display** tab: full screen, or 1920x1080. **Local Resources** tab: Remote audio, **Do not play**
   (there is no audio). **Experience** tab: "Detect connection quality automatically" is fine.
5. **General** tab: **Save As...** `fx504-rdp.rdp` on the desktop, so next time it's one double-click.
6. **Connect**. Enter the password from `krdp.env` and tick **Remember me**.
7. First time only: Windows warns "The identity of the remote computer cannot be verified" (self-signed
   certificate). Click **View certificate**, check that the thumbprint is the one above, then tick
   **Don't ask me again for connections to this computer** and click **Yes**.
   - Optional, to remove the warning completely: copy `krdp.crt` to the ThinkPad, double-click it,
     choose **Install Certificate**, **Current User**, **Trusted Root Certification Authorities**.
     Only works when you connect by one of the certificate names (`fx504`,
     `fx504.tail3bf6e1.ts.net` or `100.126.33.49`).

You see the real 1920x1080 fx504 screen. If the window is smaller, right-click the title bar and
choose **Smart sizing**. A domain in front of the user name doesn't matter (`FX504\jguy-rdp`,
`JUN-T14\jguy-rdp`, `.\jguy-rdp` all tested OK), but upper case does (`JGUY-RDP` is rejected).

## Connect from the Pixel 8a

Recommended client: **Windows App** by Microsoft (Google Play, free; this is the old "Remote Desktop"
app, renamed). Upstream KRdp lists it as a known-working client. Adding a PC by name or IP doesn't
need a Microsoft or work account. Open-source alternative: **aFreeRDP** (F-Droid,
`com.freerdp.afreerdp`).

Requirement: the Tailscale app is on and connected.

1. Open Windows App, tap **+**, then **Add PC** (newer builds call it **PC connection**).
2. **PC name:** `100.126.33.49`. The IP is the most reliable choice on Android; `fx504` also works
   while Tailscale's MagicDNS is active.
3. **User account:** **Add user account**: `jguy-rdp` plus the password from `krdp.env`.
4. Under the extra or additional options:
   - Friendly name: `fx504 (RDP fallback)`
   - Gateway: none
   - Sound: **Do not play sounds** (there is no audio)
   - Customize display resolution: **off**. fx504 always sends its own 1920x1080 screen, and the app
     scales it.
   - Swap mouse buttons: off. Admin mode: off.
5. **Save**, then tap the tile. At the certificate prompt, tick **Never ask again for connections to
   this PC** and connect.
6. In the session, switch the touch mode to **Mouse pointer** (in the session toolbar). Your finger
   then moves a cursor like a trackpad, which works better for a desktop. Pinch to zoom, and use
   landscape.

KRdp sends H.264 if the client supports it, and otherwise falls back to the "progressive" codec
(encoded on the CPU). Both were tested.

aFreeRDP equivalent: Host `100.126.33.49`, port `3389`, user and password as above, Security **NLA**,
leave "Graphics pipeline / GFX" on.

## When it doesn't work

Run these from SSH or a terminal on fx504, in order:

```bash
systemctl --user is-active app-org.kde.krdpserver.service      # expect: active
ss -ltn | grep ':3389 '                                        # expect: 100.126.33.49:3389 LISTEN
journalctl --user -u app-org.kde.krdpserver.service -n 40 --no-pager
tailscale status                                               # fx504 and the client must be online
systemctl --user restart app-org.kde.krdpserver.service        # safe, takes ~1 s, also works over SSH
```

**Do not** paste `systemctl --user status app-org.kde.krdpserver.service`, `ps aux`, `htop` or
`coredumpctl info` output into chats, issues or AI prompts. KRdp only accepts the password on its
command line, so those show it. Use `is-active` and `journalctl` as above. They are safe.

| Symptom | Likely cause / fix |
|---|---|
| Connection times out | Tailscale is off on the client, or you used the LAN IP `192.168.4.38` (RDP is Tailscale-only) |
| "The logon attempt failed" / credentials rejected | user name must be lowercase `jguy-rdp`; re-copy the password from `krdp.env` |
| Nothing listens on 3389 | `journalctl` shows "Unable to listen": Tailscale isn't up, and systemd retries every 15 s. If the unit is inactive, the Plasma session isn't running (see Limits) |
| Connects, then closes right away | portal or screen-capture problem: restart the service; check `journalctl --user -u plasma-xdg-desktop-portal-kde -n 30` |
| Picture freezes | the client lost the network; reconnect. Reconnecting is fine at any time |

## Limits and behaviour

- **Needs the logged-in Plasma session.** KRdp belongs to the user session and cannot show the login
  screen. fx504 autologins `jguy` after a reboot (`/etc/plasmalogin.conf`), so RDP comes back by
  itself shortly after boot. If Plasma isn't running, RDP can't help: use SSH.
- **Shared, live desktop.** Everything you do is visible on the fx504 screens and on the TV (HDMI-A-1
  currently mirrors the laptop panel). Someone at the machine can use the mouse and keyboard at the
  same time. While an RDP client is connected, a remote-session icon shows in the tray, and the
  desktop portal posts a "Remote Control Started" notification (hidden while Do Not Disturb is on).
- **Screen lock.** fx504 is set to never auto-lock (`kscreenlockerrc`: `Autolock=false`,
  `LockOnResume=false`) and never to turn the display off on AC (`powerdevilrc`). If someone locks it
  by hand (Meta+L), RDP should show the lock screen and let you type the Linux password. **Not tested.**
  The session was deliberately not locked during testing. If unlocking through RDP doesn't work,
  unlock it through Moonlight or at the machine.
- **Which screen.** RDP shows the whole desktop. Today HDMI-A-1 mirrors the panel, so that's one
  1920x1080 picture. If the TV output is switched to "extend", RDP shows both screens side by side
  (3590x1080). To show only one screen, add `--monitor 0` to the `ExecStart=` line in the override,
  then `systemctl --user daemon-reload && systemctl --user restart app-org.kde.krdpserver.service`.
- **No audio, no drive or printer redirection.** KRdp supports text clipboard sync (not exercised in
  the tests). No dynamic resize: you always get the fx504's native resolution, scaled by the client.
- **One RDP account**, the one in `krdp.env`. The user list in System Settings, Remote Desktop, is
  ignored while the override passes `--username/--password`, so don't add users there. The server
  on/off toggle in System Settings still works, because it uses the same systemd unit.
- **Cost.** Idle desktop with a client connected: ~0% CPU, no GPU work, because frames are only
  encoded when something changes. Encoding runs on the Intel UHD 630 media engine (VAAPI, iHD driver,
  `/dev/dri/renderD128`). The NVIDIA GTX 1050 isn't touched. A synthetic worst case (full-screen 1080p60
  motion, same encoder settings) used about 10% of the iGPU render engine and 15% of its video engine.
  Clients without H.264 use the CPU "progressive" codec, which costs noticeably more CPU on busy screens.
  krdpserver uses about 200-220 MB of RAM.
- **Security.** Reachable from the tailnet only. Only NLA logins (TLS + NTLM) are accepted, and a wrong
  password is rejected before any screen capture starts. The password appears in the local process
  list (see "When it doesn't work"). Anything running as `jguy` can read `krdp.env` anyway, but keep
  that output out of shared logs.

## Change the password (or user name)

```bash
# 1. new random password (prints it once: store it in your password manager)
python3 -c 'import secrets;a="abcdefghjkmnpqrstuvwxyz23456789";print("-".join("".join(secrets.choice(a) for _ in range(5)) for _ in range(5)))'
# 2. put it in ~/.config/secrets/krdp.env as KRDP_PASSWORD=... (no quotes; avoid spaces, $, %, \)
# 3. apply
systemctl --user restart app-org.kde.krdpserver.service
```

Then update the saved credentials on the ThinkPad (Credential Manager, or just retype at the next
connect) and in Windows App on the Pixel.

## Turn it off

```bash
systemctl --user stop app-org.kde.krdpserver.service                # now, until next login
systemctl --user disable --now app-org.kde.krdpserver.service       # permanently
kwriteconfig6 --file krdpserverrc --group General --key Autostart false   # keep System Settings in sync
flatpak permission-remove kde-authorized remote-desktop org.kde.krdpserver   # revoke unattended access
```

The tray icon's **Quit** and the toggle in System Settings, Remote Desktop, also stop it.

To undo the homelab tweaks completely:

```bash
rm -r ~/.config/systemd/user/app-org.kde.krdpserver.service.d && systemctl --user daemon-reload
rm ~/.config/secrets/krdp.env ~/.local/state/krdp-serverstaterc
```

## How it was tested (2026-12-06)

FreeRDP 3.15 (`xfreerdp3`) in a throwaway Debian container on fx504, under Xvfb, connecting to
`100.126.33.49:3389` with the credentials from `krdp.env`. The client's pointer was parked outside
the window so the test didn't move the real mouse.

- Login: OK. H.264 negotiated and encoded via VAAPI on the Intel iHD driver (`renderD128`). The client
  screenshot showed the real desktop (wallpaper, panel, tray, clock), matching a local screenshot.
- Wrong password: refused with `ERRCONNECT_LOGON_FAILURE`. The server logged an NTLM "client
  authentication failure" and no screen capture started.
- Two reconnects back to back: both OK. Same server process, no restarts.
- User name with a Windows-style domain (`FX504`, `JUN-T14`, `.`): OK. Upper-case user name: rejected.
- Client without H.264 (progressive codec only): OK.
- Certificate pinning: the server presented exactly the certificate above (SHA-256 matched).
- Unattended: no consent dialog; the portal session started automatically.
- Bind failure (wrong address on purpose): exit 255, systemd restarted it after 15 s.
- Not tested: real Windows and Android clients (both were offline), the lock screen, a reboot.

## Upstream notes

- Upstream KRdp (master, Dec 2026) now generates and renews the default certificate itself, and lists
  Microsoft's Android client as working. There is still no config key for the listen address, and
  still no way to pass the password except the command line or KWallet.
- Upstream reliability bug: if reading a KWallet password fails at startup, krdpserver keeps running
  with no usable login and never retries. That typically happens at autologin, while the wallet
  unlock dialog is up. A reproduction and a candidate patch (retry with backoff) are in
  `~/Projects/upstream-krdp/` (see `local-repro/README.md`). The patch is compiled and tested in a
  Fedora 45 container, and has not been submitted. Our setup doesn't depend on it, because it
  doesn't use KWallet.
