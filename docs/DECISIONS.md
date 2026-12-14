# Decisions

Short "why" entries for choices that could reasonably have gone another way.

## Network

**Tailscale, not Headscale or NetBird.** Both replace the control server, not the client: same clients, plus a new
service to maintain and a publicly reachable server I don't have.

**Subnet route is `/32`, not `/22`.** Only this host is reachable over the tailnet, not the whole home network.

**DNS-01 wildcard, not per-service HTTP-01.** One certificate, no inbound port 80, and no service is ever exposed to
get a cert. The A record stays on the private IP; DNS-01 proves control through a TXT record.

**Loopback binding in compose, not firewall rules.** Per service, and a firewall zone reset cannot undo it.

**No public exposure.** A tunnel is a separate decision per app, with its own auth design first.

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

**OpenCode, with an ask policy.** An earlier always-on agent (Hermes) needed constant hand-holding and once reported
success for work it never did, so it was removed. OpenCode works on demand, asks on the phone before risky actions,
and is denied the photo library outright. Measure before building.

**Local models go through a probation before they get tools.** A model is trusted with unattended tool use only after
it passes the OpenCode task test with no false claims ([TOOLCALL-TEST.md](TOOLCALL-TEST.md)).

**web-orch is the connector, not a chat app (2026-12-14).** It gives homelab apps and agents one OpenAI-compatible
endpoint and MCP server in front of local models, Zen and FreeLLMAPI, with per-app keys, failover, roles and receipts,
and hands tasks to OpenCode. Its desktop app and chat-first UI are dropped: advice happens in a paid assistant on the
laptop.

**No automatic provider failover in OpenCode; web-orch does it.** Tiers are explicit in OpenCode; web-orch routes and
fails over between local, Zen and FreeLLMAPI.

**OpenCode stays on the host; a paid assistant drives it from the laptop.** When a paid ChatGPT/Codex plan is used,
it runs on the laptop (ChatGPT desktop app) and reaches the host over SSH on the tailnet, delegating work with
`opencode run` (which attaches to the running OpenCode server) or calling web-orch with its own key. The host keeps
one agent stack, the paid model orchestrates, and free/local models do the volume work. Nothing new is exposed.

## Data

**No photo backup.** Accepted risk, owner's decision. Agents never touch the Immich library.

**Credentials live in the password manager.** `.env` files on the host are runtime copies; nothing is committed.

**Notion and NotebookLM for coursework, not self-hosted tools.** Schoolwork shouldn't live only on this box.

- 2026-12-14: **Reverse proxy stays Caddy** (not nginx / Nginx Proxy Manager). The wildcard cert is Let's Encrypt via DuckDNS DNS-01 either way; Caddy keeps config in git (agent-managed via the fx504-expose-service skill), IP-based gating, forward_auth and HTTP/3. Public-access options are in [PUBLIC-ACCESS.md](PUBLIC-ACCESS.md) (on hold).
