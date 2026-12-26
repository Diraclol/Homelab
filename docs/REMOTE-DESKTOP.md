# Remote desktop and TV streaming

Two independent ways into the fx504 desktop. Use RDP to fix Sunshine when it breaks.

| | Sunshine + Moonlight | KRdp (RDP) |
|---|---|---|
| Use it for | games, video, the TV, controllers | admin work, fallback |
| Clients | Moonlight app; browser at `https://tv.fx504.duckdns.org` | Windows `mstsc`; Android "Windows App" (or aFreeRDP) |
| Network | LAN and Tailscale | LAN `192.168.4.38:3389` and Tailscale `100.126.33.49:3389` |
| Login | Moonlight pairing (PIN) | the Linux account and its password (PAM, NLA) |
| Audio | yes (HDMI sink, so only when the TV is on) | no |
| Encoder | Intel UHD 630 via VA-API (the GTX is left to the LLMs) | H.264 on the Intel iGPU, CPU codec as fallback |

Both share the live Plasma session (autologin after boot) and need it running; without it, use SSH.
The TV (HDMI-A-1) mirrors the laptop panel, so anything done remotely is visible on the TV.

## Sunshine

Flatpak `dev.lizardbyte.app.Sunshine`, systemd **user** unit `app-dev.lizardbyte.app.Sunshine.service`, portal
capture, `encoder = vaapi`. Web UI at `https://stream.fx504.duckdns.org` (login required).

- **Drop-in** `...Sunshine.service.d/boot-delay.conf` (repo: `systemd/sunshine-boot-delay.conf`): waits 20 s only in
  the first 5 minutes of uptime, otherwise 2 s; `Restart=always`, `RestartSec=3`.
- **Health check** `sunshine-healthcheck.timer` runs `~/.local/bin/sunshine-healthcheck` (repo:
  `systemd/sunshine-healthcheck.sh`) every 60 s. It starts a stopped unit, restarts Sunshine when ports
  47989/47990 or `/serverinfo` stay dead, and, only when no stream is active, restarts it after fatal encoder errors
  or when a nightly flatpak update replaced its runtime or GPU driver extensions. At most one restart per 90 s and
  8 per hour. Every decision is logged; `DRY_RUN=1 sunshine-healthcheck` shows what it would do.
- `csrf_allowed_origins` must list every hostname that serves the web UI, comma-separated.

Known upstream bug: Sunshine sometimes misses a portal reply and hangs (about 1 connection in 8 gets "no video",
and some starts never open their ports). Sunshine aborts and is back in ~8 s; retry after ~15 s. The fix is in
Sunshine pre-releases and arrives with the next stable Flathub release. Full analysis:
[archive/SUNSHINE-FORENSICS-2026-12-06.md](archive/SUNSHINE-FORENSICS-2026-12-06.md).

**Don't mix KRdp and Sunshine.** While a KRdp session is open (or if Sunshine restarts during one), Sunshine's portal
capture hangs: Moonlight connects, gets audio but no video, quits after 10 s, and Sunshine aborts on teardown. Use one
at a time. After a KRdp session, if Moonlight shows no picture: `systemctl --user restart app-dev.lizardbyte.app.Sunshine.service`
(the health check also restarts it within a few minutes). Seen 2026-12-08, see INCIDENTS.md.

## Moonlight Web (`tv.`)

`mrcreativ3001/moonlight-web-stream:v3.1.1` (pinned), `network_mode: host` (WebRTC ICE needs the real interface).
Accounts: `admin` and a restricted `guest` role with browser auto-login, so a guest opens one URL and is on the TV.
The guest/cookie settings cannot be set from the UI and are kept in private notes; re-apply them after a rebuild.
Each account is its own Moonlight client and is paired separately.

- One stream at a time: a new guest kicks whoever is streaming.
- No clipboard sync with the guest's machine.
- v3 (since 2026-12-25): the guest auto-login is `default_user_id` in `server/data.json` (it was in `config.json`), and the
  Sunshine host must be `127.0.0.1`, not `localhost`: v3 failed to connect by that name, and Sunshine listens on IPv4 only.
- Never edit `server/data.json` while the container runs; it holds the pairing certificates.
- Pairing fails more than twice: stop and reset both sides together (INCIDENTS 2026-08-30).

## KRdp

KDE's RDP server, user unit `app-org.kde.krdpserver.service` (enabled, starts with Plasma). Override
`~/.config/systemd/user/app-org.kde.krdpserver.service.d/10-homelab.conf` (repo: `systemd/krdp-10-homelab.conf`):

- `--address 0.0.0.0` (since 2026-12-14, user's choice): home LAN and Tailscale; was Tailscale only (stock KRdp listens on all interfaces, and the
  LAN firewall zone allows high ports).
- `Restart=on-failure`, `RestartSec=15s`, no start limit: retries until Tailscale is up after boot.
- `PartOf=graphical-session.target`, `ConditionEnvironment=WAYLAND_DISPLAY`: never runs without a desktop.
- Login via PAM (`SystemUserEnabled=true` in `~/.config/krdpserverrc`); no password on the command line.
- No consent dialog: `flatpak permission-set kde-authorized remote-desktop org.kde.krdpserver yes`.
- Self-signed certificate `~/.local/share/krdpserver/krdp.crt` (`CN=fx504`, valid to 2036), names `fx504`,
  `fx504.tail3bf6e1.ts.net`, `100.126.33.49`. SHA-256
  `72:66:CD:0B:EE:BE:E1:74:79:EC:6A:04:DD:20:8B:6D:9D:F8:52:10:E6:D5:72:23:08:4C:A0:EB:9C:2F:8D:5B`.

**Connect**: Tailscale on, host `fx504` (or `100.126.33.49` on Android), user name in lowercase, accept the
certificate once after checking the fingerprint. In Windows App, use touch mode *Mouse pointer*.

**Turn off**: `systemctl --user disable --now app-org.kde.krdpserver.service` and
`flatpak permission-remove kde-authorized remote-desktop org.kde.krdpserver`.

## When it doesn't work

Sunshine:
```bash
ss -tln | grep -E ':(47984|47989|47990|48010) '                 # 4 lines expected
curl -s "http://127.0.0.1:47989/serverinfo?uniqueid=0123456789ABCDEF" | grep -o 'status_code="[0-9]*"'
journalctl --user -u sunshine-healthcheck --since -30min | grep healthcheck:
tail -n 40 ~/.var/app/dev.lizardbyte.app.Sunshine/config/sunshine/sunshine.log
```
- Unit "activating": still in its start-up wait. Allow 45 s after any restart before calling it down.
- Log ends at `Loaded portal restore token from disk`: portal hang. Restart the unit (or wait for the check).
- `Fatal: Hang detected!`: that attempt got no video. Sunshine restarts itself; retry.
- `Couldn't create GBM device` / `Could not convert image`: stale flatpak runtime. Restart.
- `Couldn't set default-sink ... hdmi-stereo`: TV off. Video works, no audio.
- Restart only with `systemctl --user` from the logged-in session, never sudo, never a second launcher.
- To stop Sunshine on purpose, stop `sunshine-healthcheck.timer` too, or the check starts it again.
- moonlight-web: `docker logs --since 15m moonlight-web 2>&1 | grep -E 'No video|timeout|ICE'`.
- Still broken: use KRdp; a reboot clears all portal and PipeWire state.

**Windows client (mstsc):** KRdp runs in system-user mode (Linux login via PAM), where NLA isn't possible, so
Windows never shows a password box. Save the login once on the client, then connect:
`cmdkey /generic:TERMSRV/fx504 /user:jguy /pass` (type the Linux password), then `mstsc /v:fx504` (Tailscale
MagicDNS name; the saved login is per name, so save it again if you connect by IP). Connect by IP (the user's choice, 2026-12-14): at home `cmdkey /generic:TERMSRV/192.168.4.38 /user:jguy /pass`, then
`mstsc /v:192.168.4.38`; away (Tailscale on) the same with `100.126.33.49`. SSH keeps the aliases `fx504-lan`/`fx504`
(ThinkPad `~/.ssh/config`), and `fx504` (Tailscale) times out while Tailscale is off — use `fx504-lan` at home. Older note: `mstsc /v:192.168.4.38` (the certificate has no LAN
name, so Windows warns about the name once);
accept the self-signed certificate. Symptom without it: connects, then "session has ended" (0x3), and the fx504 log
shows `pam_authenticate failure` then `PostConnect ... failed`. Source: KRdp README, Known Issues. (Verified 2026-12-08.)

KRdp:
```bash
systemctl --user is-active app-org.kde.krdpserver.service      # active
ss -ltn | grep ':3389 '                                        # 0.0.0.0:3389
journalctl --user -u app-org.kde.krdpserver.service -n 40 --no-pager
systemctl --user restart app-org.kde.krdpserver.service        # safe, ~1 s
```
- Timeout: away from home, Tailscale is off on the client; at home, use the LAN IP.
- "Unable to listen" in the journal: Tailscale not up yet; systemd retries every 15 s.
- Connects then closes: portal problem; restart the service and check `plasma-xdg-desktop-portal-kde`.
