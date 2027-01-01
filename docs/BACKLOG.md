# Backlog

Parked on purpose. Nothing starts without the owner saying so.

## B1: homelab domain `*.fx504.duckdns.org` → `runs-on.dev`

Keep DuckDNS while renewals work. A custom domain would give portable names at an estimated
$12–15/year plus migration and renewal work. Keep Caddy and private LAN DNS. The separate
[Immich Funnel](IMMICH-REMOTE-ACCESS.md) needs no domain migration.

<details>
<summary>Migration checklist if approved</summary>

Keep the DNS-01 token in Caddy's `.env`, scoped to DNS edits for this zone only.
Keep domain names in configuration. Run both domains during the transition.

1. Buy or move the domain; add the zone; create the scoped token.
2. Rebuild Caddy with `caddy-dns/cloudflare` (today: Caddy 2.11.9 + `caddy-dns/duckdns`).
3. `A *.<domain>` (or `*.home.<domain>`) → `192.168.4.38`, DNS-only. Replace the DuckDNS pin timer with a static
   DHCP lease or a Cloudflare updater.
4. Add a second Caddyfile site block with the same routes; validate; reload; test every route with `curl --resolve`.
5. Update clients: Immich app, OmniRoute clients (base URL), Sparky, Gatus endpoints, Moonlight and browser
   bookmarks, Homarr tiles, Files.
6. After a quiet week: remove the DuckDNS site block, pin timer and token.

Regenerate the list of references first:
```bash
grep -rIl 'fx504\.duckdns\.org' ~/.claude /var/mnt/storage/docker/stacks --exclude-dir=data --exclude-dir='_archive_*'
git -C ~/homelab grep -l 'fx504.duckdns.org'
```

</details>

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

[Keep Caddy](DECISIONS.md#network). Revisit only if a GUI becomes important.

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

## B7 — Immich backup verification

Phone access works. [Remaining checks](IMMICH-REMOTE-ACCESS.md#verification-record) include
large video backups over cellular and interrupted transfers.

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
