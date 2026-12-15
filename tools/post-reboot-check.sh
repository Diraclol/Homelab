#!/bin/sh
# Quick health check after a reboot or OS rebase on fx504. Read-only. Usage: sh ~/homelab/tools/post-reboot-check.sh [containers-before.txt]
echo "== OS"; rpm-ostree status --booted 2>/dev/null | grep -E "ostree-image|Version|LayeredPackages|Inactive" | sed 's/^ *//'
echo "== Docker"; docker info --format 'server {{.ServerVersion}}, root {{.DockerRootDir}}' 2>&1 | head -1
running=$(docker ps --format '{{.Names}}' | sort)
echo "$running" | wc -l | sed 's/^/containers running: /'
docker ps -a --filter status=exited --filter status=restarting --format '  NOT RUNNING: {{.Names}} ({{.Status}})'
docker ps --format '{{.Names}} {{.Status}}' | grep -i unhealthy | sed 's/^/  UNHEALTHY: /'
if [ -n "$1" ] && [ -f "$1" ]; then echo "$running" | comm -23 "$1" - | sed 's/^/  MISSING vs before: /'; fi
echo "== GPU in containers"; docker exec llamaswap nvidia-smi --query-gpu=name,memory.used --format=csv,noheader 2>&1 | head -1
echo "== Routes (via Caddy, LAN IP)"
for h in home photos files llm web opencode dockge glances status tv sparky; do
  printf '  %-9s %s\n' "$h" "$(curl -s -m 10 -o /dev/null -w '%{http_code}' --resolve $h.fx504.duckdns.org:443:192.168.4.38 https://$h.fx504.duckdns.org/)"
done
echo "== Remote access"; ss -ltn | grep -E ':(3389|22|47990) ' | awk '{print "  listening " $4}'
systemctl --user is-active app-org.kde.krdpserver.service app-dev.lizardbyte.app.Sunshine.service opencode-serve.service 2>&1 | paste -sd' ' | sed 's/^/  krdp sunshine opencode: /'
