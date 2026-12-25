# caddy

The only way in: every hostname goes through this Caddy, and every other stack binds to loopback behind it.

| | |
|---|---|
| Image | `caddy-duckdns:local`, built with `xcaddy` from the [Dockerfile](Dockerfile), which pins Caddy and the DuckDNS module |
| Certificate | one wildcard for `*.fx504.duckdns.org`, through DNS-01, so no inbound port 80 |
| Network | host |
| Secrets | `.env` with the DuckDNS token (names in `.env.example`) |

## Change a route

Edit the Caddyfile **in place**. It is a single-file bind mount, so replacing the file leaves the container on the old one.

```bash
docker exec caddy caddy validate --config /etc/caddy/Caddyfile
docker exec caddy caddy reload --config /etc/caddy/Caddyfile
```

Then add the hostname to the table in [ARCHITECTURE](../../docs/ARCHITECTURE.md), to Gatus, and to the route checks in
RECOVERY, UPDATES and `tools/post-reboot-check.sh`. Updating the image: [UPDATES](../../docs/UPDATES.md).
