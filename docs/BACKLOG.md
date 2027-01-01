# Backlog

Parked on purpose. Nothing starts without the owner saying so.

## B1: homelab domain `*.fx504.duckdns.org` → `runs-on.dev`

Plan and rules: [DOMAIN-MIGRATION.md](DOMAIN-MIGRATION.md). Short version: DNS host with a scoped API token, Caddy
rebuilt with the matching DNS module, DNS stays private (LAN IP, DNS-only), both domains side by side while clients
move, then DuckDNS is retired. Publishing a single app through a tunnel (maybe OpenTunnel) is a separate decision
with its own checklist; no agent enables a tunnel on its own.
Trade-off (reviewed 2026-12-14): not necessary today. For: own, portable names; no dependency on the free DuckDNS API
for certificate renewals; cleaner base if one app is ever published. Against: ~$12-15/year and must be renewed (a
lapse breaks everything at once); an afternoon of migration (Caddy DNS module, Immich app, bookmarks, Homarr, Gatus,
Sparky/OmniRoute URLs, RDP/SSH names); no new features. Do it if DuckDNS renewals fail, an app goes public, or the owner
wants the nicer names. If it happens: keep Caddy, swap only the DNS provider (Caddy + Cloudflare DNS).

## B2: phone messages and approvals without Tailscale

Status, Gatus alerts and agent approval requests (Allow once / Deny buttons) through a chat bot, so the phone
needs no Tailscale when away. Outbound-only (the bot polls the chat service), so nothing is exposed to the internet.
Candidates: a Discord bot (DMs + buttons) or a Telegram bot (simplest setup); both only listen to the owner's
account, approvals expire after a few minutes, token stored with the other secrets. Ruled out: WhatsApp (official
API needs an inbound webhook; unofficial libraries break the ToS) and SMS (paid, inbound webhook). ntfy.sh is alerts
only. The bridge was designed for OpenCode, retired 2026-12-16, so the approvals half needs a new design.

## B3: CPU undervolt via the BIOS "Overclocking Lock" (staged 2026-12-09)

Why: under LLM load the i5-8300H sits at ~88 °C and throttles (see MODEL-LAB.md, Hardware limits); an undervolt could
cut 5-10 °C. Blocked today: MSR 0x194 bit 20 (Overclocking Lock) is set and `tools/uv.py set -50` reads back 0.
Found in BIOS FX504GD.322 (IFR via UEFIExtract + ifrextractor, offline): "Overclocking Lock" = variable `Setup`
(GUID EC87D643-EBA4-4BB5-A1E5-3F3E36B20DA9, 0x11D3 bytes), offset **0x65C**, 1 byte, default 1 (Enabled). The variable
is boot-time only (not visible in Linux), so it needs an EFI shell. Steps (the user runs them):
1. USB, FAT32, `EFI/BOOT/BOOTX64.EFI` = modGRUBShell (datasone/grub-mod-setup_var; check its README for command names).
2. Esc at the Asus logo, boot the USB. Read first: `setup_var_cv Setup 0x65C 0x1` must print 0x01; then
   `setup_var_cv Setup 0x65C 0x1 0x0`; `reboot`.
3. Linux: `sudo python3 tools/uv.py read` (lock "not set"), then `set -50` -> -75 -> -100 (max -125) with stress and
   model benchmarks; keep last stable + 10 mV; a root boot service re-applies it (offsets reset every boot).
Risks: a wrong byte can stop the laptop from booting (recovery: open the bottom cover, unplug the battery = CMOS
reset); `AsusSetupBackup` may restore the old value; re-opens Plundervolt (SGX only). BIOS downgrade route rejected
(needs Windows WinFlash, brick risk).

## B4: btrfs snapshots of /var/home (user's call)

/var/home is btrfs and snapper is off (`SNAPPER_CONFIGS=""`). `ujust configure-snapshots enable` sets up Bazzite's
snapper timeline for it: cheap rollback for configs and repos, on top of the nightly config backup
(which lives on the same disk). Needs sudo; check the space it keeps (NVMe ~86 GB free) after a week.

## B5: Nginx Proxy Manager instead of Caddy (considered 2026-12-14, not planned)

NPM is nginx with a web GUI and per-site access lists. Reviewed against Caddy: it would mean rebuilding every route and
the wildcard certificate, its settings live in a database instead of the git-tracked Caddyfile, and agents can't
edit/review it as safely. The owner chose to stay with Caddy (DECISIONS). Revisit only if a GUI becomes important.

## B6: Bazzite DX with GTX 1050 Pascal support (parked)

DX was tested because it includes Docker in the OS image and removes the need
for five layered Docker packages. The `45.20261207` DX deployment booted and
kept the existing Docker data root, but its NVIDIA open kernel module
(`620.85.02`) rejected the GTX 1050 because Pascal lacks the required GPU
System Processor. Glances and llama-swap failed again on retry.
`llamaswap-keeper` also stayed down because it depends on llama-swap, leaving
17 of 20 containers running. The rollback to `bazzite-nvidia:stable` restored
the GTX 1050 with driver `580.196.11`, all 20 containers, and Glances.

Before reconsidering DX:

- Verify that the exact candidate image and kernel ship a supported Pascal
  driver. Check the [Bazzite GPU guidance](https://docs.bazzite.gg/General/FAQ/)
  and the [DX Pascal issue](https://github.com/ublue-os/bazzite-dx/issues/150).
  If no supported image is available, keep the working deployment.
- With owner approval, keep the known-good rollback deployment available and
  record a fresh baseline. After reboot, check `nvidia-smi` on the host and
  inside llama-swap, confirm the Docker data root, and compare all 20 containers
  and the allowed service routes. Verify Glances, llama-swap, and its keeper
  explicitly. Skip the Immich route probe and leave its files, database, and API
  alone.
- Check Sunshine separately by verifying port `47990` and the Moonlight
  discovery endpoint. After rollback, Sunshine hit its known startup hang,
  which cleared after restarting the user service. If the candidate loses GPU
  support or fails the health checks, return to the known-good deployment.

## B7: Immich remote access without a VPN (Funnel live)

2027-01-01 — [Funnel deployed](IMMICH-REMOTE-ACCESS.md) and phone access confirmed.
Large video background backup over cellular remains unverified. The original brief follows.

Goal: Immich usable like a normal cloud photo service: automatic backups including large videos, browsing,
original downloads, sharing, from the ThinkPad and phone on any network, without connecting Tailscale first.
Free or cheap, secure, low-maintenance, ideally no inbound router ports. Candidates to compare:
- Pangolin Cloud
- Cloudflare Tunnel plus local direct access (100 MB upload limit)
- Direct Caddy HTTPS
- Self-hosted Pangolin or a VPS proxy
- OpenTunnel
- Tailscale Funnel
- Immich Public Proxy as a sharing add-on

Full brief (discovery, candidates, security rules, 18 validation tests, decision matrix):
[IMMICH-REMOTE-ACCESS.md](IMMICH-REMOTE-ACCESS.md). Starts after T3 Code + T3 Connect run on the homelab; the
homelab agent does the research with no access to photos, media or the database. Until the owner decides, the
"never expose Immich" rule in PUBLIC-ACCESS.md stays.

## Other parked items

- **Immich Postgres 14 → 19**: optional in v4; support for versions below 18 is deprecated in v5. Fresh dump first, then use
  the `19-vectorchord1.5.0-upgrade` image: switching straight to the plain 19 image skips the data upgrade. Do not paste the
  upstream compose file: it publishes 2283 on every interface. Guide: https://immich.app/blog/v4-migration
- **Immich stats on the dashboard**: needs an Immich API key with `user.read`, created by the owner.
- **Sunshine**: nothing to do; the portal fix arrives with the next stable Flathub release and the health check
  restarts Sunshine onto it when idle. Optionally report the moonlight-web pairing findings upstream.
- **Energy-metering smart plug**: real wattage numbers and a remote power-cycle as a last resort.
- **VLANs**: when there is a router I control. The LAN IP is hard-coded in DuckDNS, Sunshine CSRF origins,
  moonlight-web's NAT host, the Tailscale route and bookmarks, so migrate those first.
- **Security test of the homelab** (e.g. an AI pentest tool pointed only at systems I own): a free weekend.

## Tracked in other repos

- Personal website → Cloudflare: `Diraclol/Diraclol.github.io` → `BACKLOG.md`.
