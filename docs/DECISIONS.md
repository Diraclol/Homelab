# Decisions

Short "why" entries for choices that could reasonably have gone another way.

## Network

**Immich-only Funnel exception (2027-01-01).** The owner approved public HTTPS on fx504's
Tailscale hostname for Immich alone. Use Funnel on 443 directly to `http://127.0.0.1:2283`.
The shared Caddy listener must remain private. Keep the LAN URL and T3 tunnel unchanged.
Serve requires a connected client and Cloudflare Free can reject uploads over 100 MB.
Anyone can reach the login page and API. Immich handles authentication. Keep passwords
unique and install security updates promptly. Check live state with `tailscale funnel status`.
To remove this route run `sudo tailscale funnel --https=443 off` and verify status again.
This exception supersedes the blanket restriction in the December access notes only for this route.

**Tailscale, not Headscale or NetBird.** Both replace the control server, not the client: same clients, plus a new
service to maintain and a publicly reachable server I don't have.

**Subnet route is `/32`, not `/22`.** Only this host is reachable over the tailnet, not the whole home network.

**DNS-01 wildcard, not per-service HTTP-01.** One certificate, no inbound port 80, and no service is ever exposed to
get a cert. The A record stays on the private IP; DNS-01 proves control through a TXT record.

**Caddy, not nginx or Nginx Proxy Manager (reviewed 2026-12-14).** The wildcard certificate is the same either way.
Caddy keeps its config in git and has IP-based gating, `forward_auth` and HTTP/3. NPM keeps its settings in a database.

**Loopback binding in compose, not firewall rules.** Per service, and a firewall zone reset cannot undo it.

**Private by default.** Each public route requires a separate decision and authentication plan.

## Host

**Immutable OS.** Recovery is `rpm-ostree rollback`, not a reinstall. Worth the friction of layering packages.

**Custom Caddy build.** The prebuilt image with the DNS plugin dropped to a non-root user and could not bind 443.
Building with `xcaddy` fixed it and pins both the Caddy and plugin versions.

**VA-API on the Intel iGPU for streaming, not NVENC.** The NVENC probe hangs on Pascal + driver 580 + Wayland, and
it keeps the GTX free for LLMs.

**Sunshine + Moonlight Web, not RustDesk or Apollo.** RustDesk's self-hosted web client needs Server Pro; Apollo's
virtual display is Windows-only. KRdp is the fallback for desktop access.

**FileBrowser Quantum for files.** The original FileBrowser was archived upstream; Quantum is maintained and adds
indexed search across several sources.

**Homarr for the dashboard.** Live container status and widgets configured in its UI.

## Agents and LLMs

**OmniRoute for routing, Claude Code and T3 for agents (2026-12-16).** They replaced Web-Orch, FreeLLMAPI and OpenCode.
OmniRoute puts local models (through llama-swap) and hosted ones behind one OpenAI-compatible endpoint, so there is no
home-grown router to maintain.

**No always-on agent.** An earlier one (Hermes) needed constant hand-holding and once reported success for work it
never did, so it was removed after a day of measurement. Measure before building.

**Local models go through a probation before they get tools.** A model is trusted with unattended tool use only after
it passes the task test with no false claims ([TOOLCALL-TEST.md](TOOLCALL-TEST.md)).

### Superseded on 2026-12-16

- **OpenCode with an ask policy.** It worked on demand and asked before risky actions.
- **web-orch as the connector, not a chat app (2026-12-14).** One endpoint and MCP server in front of local models, Zen
  and FreeLLMAPI, with per-app keys, failover and receipts.
- **Failover in web-orch, not OpenCode.** Tiers were explicit in OpenCode; web-orch did the routing.
- **OpenCode on the host, driven from the laptop** by a paid assistant over SSH.

## Data

**No photo backup.** Accepted risk, owner's decision. Agents never touch the Immich library.

**Credentials live in the password manager.** `.env` files on the host are runtime copies; nothing is committed.

**Notion and NotebookLM for coursework, not self-hosted tools.** Schoolwork shouldn't live only on this box.
