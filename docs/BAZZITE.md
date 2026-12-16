# Bazzite on fx504: what it gives us, and what the agents can touch

Checked 2026-12-09. Image `bazzite-nvidia:stable` (Fedora 45, KDE Kinoite base, 45.20261207), kernel 6.18 (ogc).
Bazzite is an image-based (atomic) OS: `/usr` is read-only and comes from a signed container image; updates land as a
new deployment and the old one stays bootable.

## The parts we use
| Piece | What it is here |
|---|---|
| rpm-ostree / bootc | OS image + layering. Layered: `docker-ce`, `docker-ce-cli`, `containerd.io`, buildx and compose plugins. Deployments: 45.20261207 (booted), 45.20261105 (pinned), 44.20260721 (pinned). |
| uupd | automatic OS + flatpak + container updates (~04:00); manual `ujust update`. Procedure: [UPDATES.md](UPDATES.md). |
| ujust | 122 recipes; sorted for agents in the OpenCode skill `bazzite-ujust` (read-only / ask / never). |
| Homebrew | user-space CLI tools (`/home/linuxbrew`), e.g. `gh`, `asusctl` lives in the image. |
| Flatpak | desktop apps; Sunshine runs as a flatpak user service. |
| distrobox / podman | available, unused: mutable Fedora/Ubuntu boxes if a tool won't install otherwise. |
| tuned | profile `throughput-performance-bazzite`; EPP `performance`. |
| sched_ext | `scx_lavd`, `scx_bpfland` + `scxctl` installed; state **disabled** (stock EEVDF scheduler). |
| asusd / asusctl | battery limit only on this model ([MODEL-LAB.md](MODEL-LAB.md) "Hardware limits"). |
| thermald | active. |
| logind + PowerDevil | lid switch ignored (logind `lid.conf` + KDE), no auto-suspend on AC or battery: server-ready. |

## What OpenCode and web-orch can reach
- **OpenCode** (user service, runs as `jguy`, groups `wheel` + `docker`): anything the user can do, filtered by the
  permission rules in `opencode.jsonc` ([OPENCODE.md](archive/OPENCODE-README.md)): full file access in /var/home and the data
  disk, docker, user units, flatpak/brew installs, git push, Notion. Asks for: kernel/system-level commands (sudo,
  rpm-ostree, kernel modules, disks, firewall, system units, power), deletes, host-level container access, and the
  system-changing `ujust` recipes. Denied: the photo library, printing or reading secret files, `ujust`
  pastebin uploads.
  - **docker group = root-equivalent**: `docker run -v /:/host ...` could change the OS without sudo. Since
    2026-12-09 `--privileged`, `-v /:`, `/etc /usr /boot /sys /dev /proc` mounts, the docker socket, `--pid=host`,
    `--cap-add`, `--device`, `nsenter` ask (docker and podman). Limits: compose files and scripts aren't parsed by
    the rules; review a compose file before `up` when it adds privileged/host mounts.
  - `sudo` can't be answered by an agent (no password), so sudo steps always come back to the user.
  - rpm-ostree polkit lets **active local desktop sessions** of `wheel` users upgrade/install/rollback without a
    password; the OpenCode service is not such a session, and `rpm-ostree *` asks anyway.
- **web-orch** (container, uid 1000, host network, 256 MB, no docker socket, config read-only, OpenCode config and
  state read-only): its own data only. Its real reach is through OpenCode: it can start up to 3 OpenCode sessions
  (provider `opencode`, directory ~/Workspace), and those run under OpenCode's rules above. Chat through web-orch
  uses the `web-chat` agent (deny-all session rules).
- Neither can: change firmware/BIOS settings (needs a boot-time EFI shell), answer sudo, or see the photo library.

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
