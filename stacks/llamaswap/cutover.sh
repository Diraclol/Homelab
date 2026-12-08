#!/bin/bash
# Move 127.0.0.1:8090 from the old single llama-server (stacks/llamacpp) to llama-swap (this stack).
# Downtime: the old container stops, llama-swap starts and preloads "local" (~5-10 s with a warm page cache).
# Rollback: ./rollback.sh
set -euo pipefail
SWAP=/var/mnt/storage/docker/stacks/llamaswap
OLD=/var/mnt/storage/docker/stacks/llamacpp

docker run --rm -v "$SWAP:/config:ro" ghcr.io/mostlygeek/llama-swap:unified-cuda \
  -config /config/config.yaml -validate

docker compose -f "$OLD/compose.yaml" --project-directory "$OLD" -p llamacpp down
docker compose -f "$SWAP/compose.yaml" --project-directory "$SWAP" -p llamaswap up -d

for i in $(seq 1 240); do
  if curl -fsS -m 2 http://127.0.0.1:8090/running 2>/dev/null | grep -q '"model":"local","state":"ready"'; then
    echo "8090: llama-swap up, \"local\" ready after ~$((i / 2)) s"
    exit 0
  fi
  sleep 0.5
done
echo "\"local\" not ready within 120 s: check 'docker logs llamaswap'; roll back with ./rollback.sh" >&2
exit 1
