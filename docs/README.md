# Homelab guide

## Operations

| I need to… | Start here |
|---|---|
| Check versions, service URLs or known limits | [Current state](STATE.md) |
| Trace a request or find a port, DNS record or timer | [Architecture](ARCHITECTURE.md) |
| Restore a service, config or database | [Recovery](RECOVERY.md) · [Incident history](INCIDENTS.md) |
| Update a container or the host | [Updates](UPDATES.md) · [Bazzite](BAZZITE.md) |
| Check or disable the public photo endpoint | [Immich and Funnel](IMMICH-REMOTE-ACCESS.md) |
| Fix streaming, RDP or guest access | [Remote desktop](REMOTE-DESKTOP.md) |
| Maintain the file manager | [FileBrowser Quantum](FILES-QUANTUM.md) |

Stack configuration lives alongside [Caddy](../stacks/caddy/README.md), [Homarr](../stacks/homarr/README.md),
[llama-swap](../stacks/llamaswap/README.md) and [OmniRoute](../stacks/omniroute/README.md).

## Local models

Start with [model selection and benchmarks](MODEL-LAB.md). For specific questions, see
[performance limits](PERFORMANCE.md), [tool-call tests](TOOLCALL-TEST.md),
[digital design simulations](MODEL-LAB-2.md) and [raw results](model-lab/).

## Planning and history

- [Decisions](DECISIONS.md) explains design choices. [Backlog](BACKLOG.md) tracks deferred work.
- [Recent changes](STATE.md#changelog) and [2026 changes](archive/CHANGELOG-2026.md) record deployments.
- [Archive](archive/README.md) and [old task briefs](tasks/) preserve past investigations and retired services.
