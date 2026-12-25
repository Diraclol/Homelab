# Docs index

Each fact has one home. If two docs disagree, the one listed for that fact wins.

## Living docs

| Doc | Home of |
|---|---|
| [STATE](STATE.md) | what runs now: versions, services, known limits, changelog |
| [ARCHITECTURE](ARCHITECTURE.md) | how it fits together: DNS, TLS, hostnames, ports, host units |
| [DECISIONS](DECISIONS.md) | why, including decisions that were later superseded |
| [INCIDENTS](INCIDENTS.md) | problems and the rules they produced |
| [BACKLOG](BACKLOG.md) | parked work |

## Runbooks

| Doc | Use it when |
|---|---|
| [RECOVERY](RECOVERY.md) | something is down, or a config needs restoring |
| [UPDATES](UPDATES.md) | updating the OS or a container |
| [REMOTE-DESKTOP](REMOTE-DESKTOP.md) | working on Sunshine, Moonlight Web or KRdp |
| [FILES-QUANTUM](FILES-QUANTUM.md) | working on the file manager |
| [BAZZITE](BAZZITE.md) | changing anything at the OS level |

Stack-specific notes sit next to the stack: [caddy](../stacks/caddy/README.md), [homarr](../stacks/homarr/README.md),
[llamaswap](../stacks/llamaswap/README.md), [omniroute](../stacks/omniroute/README.md).

## Local model measurements

| Doc | What it is |
|---|---|
| [MODEL-LAB](MODEL-LAB.md) | which local model runs, and the measurements behind it |
| [MODEL-LAB-2](MODEL-LAB-2.md) | harder digital-design tasks, graded by simulation |
| [PERFORMANCE](PERFORMANCE.md) | what limits speed on this laptop |
| [TOOLCALL-TEST](TOOLCALL-TEST.md) | the test a model had to pass before it got tools |
| [model-lab/](model-lab/) | raw results |

## Research, nothing decided

| Doc | Question |
|---|---|
| [IMMICH-REMOTE-ACCESS](IMMICH-REMOTE-ACCESS.md) | how to reach Immich without a VPN (backlog B7) |
| [PUBLIC-ACCESS](PUBLIC-ACCESS.md) | ways to publish one service |
| [OPENTUNNEL](OPENTUNNEL.md) | is OpenTunnel a fit |
| [DOMAIN-MIGRATION](DOMAIN-MIGRATION.md) | moving off DuckDNS (backlog B1) |

## History

- [archive/](archive/README.md): audits, finished plans and docs for retired services. Not maintained.
- [tasks/](tasks/): old agent task briefs.

Web-Orch, FreeLLMAPI and OpenCode were retired on 2026-12-16. Older entries in INCIDENTS, DECISIONS, the changelog and
the model lab still name them because they describe what was true then.
