# Bazzite on fx504: what it gives us, and what the agents can touch

Checked 2026-12-09. Image `bazzite-nvidia:stable` (Fedora 45, KDE Kinoite base, 45.20261207), kernel 6.18 (ogc).
Bazzite is an image-based (atomic) OS: `/usr` is read-only and comes from a signed container image; updates land as a
new deployment and the old one stays bootable.

## The parts we use
| Piece | What it is here |
|---|---|
| rpm-ostree / bootc | OS image + layering. Layered: `docker-ce`, `docker-ce-cli`, `containerd.io`, buildx and compose plugins. Deployments: 45.20261207 (booted), 45.20261105 (pinned), 44.20260721 (pinned). |
| uupd | automatic OS + flatpak + container updates (~04:00); manual `ujust update`. Procedure: [UPDATES.md](UPDATES.md). |
| ujust | 122 recipes; sorted for agents in the `bazzite-ujust` skill (read-only / ask / never). |
| Homebrew | user-space CLI tools (`/home/linuxbrew`), e.g. `gh`, `asusctl` lives in the image. |
| Flatpak | desktop apps; Sunshine runs as a flatpak user service. |
| distrobox / podman | available, unused: mutable Fedora/Ubuntu boxes if a tool won't install otherwise. |
| tuned | profile `throughput-performance-bazzite`; EPP `performance`. |
| sched_ext | `scx_lavd`, `scx_bpfland` + `scxctl` installed; state **disabled** (stock EEVDF scheduler). |
| asusd / asusctl | battery limit only on this model ([MODEL-LAB.md](MODEL-LAB.md) "Hardware limits"). |
| thermald | active. |
| logind + PowerDevil | lid switch ignored (logind `lid.conf` + KDE), no auto-suspend on AC or battery: server-ready. |

## What an agent on this host can reach

Agents run as the normal user, so they can do what that user can. Points that are easy to miss:

- **docker group = root-equivalent.** `docker run -v /:/host ...` can change the OS without sudo. Review a compose file
  before `up` when it adds privileged mode, host mounts or the Docker socket.
- rpm-ostree polkit lets **active local desktop sessions** of `wheel` users upgrade, install or roll back without a
  password.
- Firmware and BIOS settings are out of reach (they need a boot-time EFI shell).
- The photo library is off limits by rule, not by file permissions.

The per-tool permission rules written for OpenCode are in [archive/OPENCODE-README.md](archive/OPENCODE-README.md).

## Options (user's call; none applied)
- **Rebase to `bazzite-dx-nvidia`** (developer edition, Docker built in): drops the 5 layered docker packages, so
  updates stop depending on layering. `rpm-ostree rebase ostree-image-signed:docker://ghcr.io/ublue-os/bazzite-dx-nvidia:stable`,
  reboot; the current deployment stays as rollback. Check docs.bazzite.gg first (tags change).
- **Snapshots of /var/home** (btrfs): `ujust configure-snapshots enable` (backlog B4).
- **Unpin the July deployment** (44.20260721) once 45.x has been stable for a while: frees space on the OS disk
  (`sudo ostree admin pin --unpin <index>`, then `rpm-ostree cleanup -b`). Keep 45.20261105 pinned.
- **sched_ext test:** `sudo scxctl start --sched bpfland` (or `lavd`) during an LLM job, compare desktop
  responsiveness and tok/s, `sudo scxctl stop`. These schedulers favour interactive tasks; LLM throughput may not
  change, but the desktop/remote session may stay smoother while a model runs.
- **Battery critical action:** PowerDevil `BatteryCriticalAction=0` (do nothing): on a power cut the laptop runs
  flat and dies uncleanly. Setting it to shut down (System Settings -> Power Management -> "When battery is at
  critical level: Shut down") gives a clean stop.
- **Screen off when idle (AC):** currently never; turning the panel off after a few minutes saves a little heat. Test
  Sunshine/KRdp afterwards (remote sessions wake it).
- **thermald test:** see [PERFORMANCE.md](PERFORMANCE.md).

Sources: [Bazzite README](https://github.com/ublue-os/bazzite/blob/main/README.md) (sched-ext, uupd, ujust),
[docs.bazzite.gg](https://deepwiki.com/bazzite-org/docs.bazzite.gg),
[Bazzite DX announcement](https://universal-blue.discourse.group/t/introducing-the-bazzite-developer-experience-alpha/7342?page=3),
[bazzite-dx vs Docker install](https://www.answeroverflow.com/m/1423787610467467334),
[lid switch on a laptop server](https://fullmetalbrackets.com/blog/keeping-a-linux-laptop-on-with-the-lid-closed).
