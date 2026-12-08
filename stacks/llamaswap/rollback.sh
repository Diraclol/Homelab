#!/bin/bash
# Roll 127.0.0.1:8090 back from llama-swap to the old single llama-server (stacks/llamacpp, Qwen3.5-4B, -ngl 15).
# Downtime: ~17 s (tested 2026-12-08; stopping llama-swap is most of it, the old image's CUDA kernels are cached
# in stacks/llamacpp/cuda-cache, so no JIT).
# Undo the rollback (back to llama-swap): ./cutover.sh
set -euo pipefail
SWAP=/var/mnt/storage/docker/stacks/llamaswap
OLD=/var/mnt/storage/docker/stacks/llamacpp

# the old stack must be in its GPU config (.env without GPU_LAYERS/EXTRA_ARGS overrides)
if grep -Eq '^\s*(GPU_LAYERS|EXTRA_ARGS)=' "$OLD/.env" 2>/dev/null; then
  echo "warning: $OLD/.env overrides GPU_LAYERS/EXTRA_ARGS (lab mode?):" >&2
  grep -E '^\s*(GPU_LAYERS|EXTRA_ARGS)=' "$OLD/.env" >&2
fi

docker compose -f "$SWAP/compose.yaml" --project-directory "$SWAP" -p llamaswap down
docker compose -f "$OLD/compose.yaml" --project-directory "$OLD" -p llamacpp up -d

for i in $(seq 1 120); do
  if curl -fsS -m 2 http://127.0.0.1:8090/health >/dev/null 2>&1; then
    echo "8090: old llama-server up after ~$((i / 2)) s"
    exit 0
  fi
  sleep 0.5
done
echo "8090 did not become healthy within 60 s: check 'docker logs llamacpp'" >&2
exit 1
