#!/bin/bash
# keeper: keep the resident "local" model loaded.
# llama-swap unloads local-fast / local-deep after their idle ttl but does not load anything in their place.
# This loop polls /running; when NO model is loaded or starting for two polls in a row, it asks for
# /upstream/local/health, which makes llama-swap load "local" again.
# - Two empty polls (default 2 x 15 s) so the sub-second gap inside a normal swap never triggers a reload.
# - To free the GPU on purpose (gaming, lab runs) use pause, not unload:
#     curl -X POST http://127.0.0.1:8090/api/models/pause     (resume: .../api/models/resume)
#   While paused, llama-swap answers 503 and the keeper's reload attempt does nothing.
set -u
URL="${KEEPER_URL:-http://127.0.0.1:8080}"
INTERVAL="${KEEPER_INTERVAL:-15}"
MODEL="${KEEPER_MODEL:-local}"
empty=0
log() { printf '%s keeper: %s\n' "$(date -u +%FT%TZ)" "$*"; }
log "watching $URL every ${INTERVAL}s, resident model: $MODEL"
while sleep "$INTERVAL"; do
  if ! running=$(curl -fsS -m 5 "$URL/running" 2>/dev/null); then
    empty=0
    continue
  fi
  # a model that is ready, starting or stopping counts as loaded; "stopped" or an empty list does not
  if printf '%s' "$running" | grep -Eq '"state":"(ready|starting|stopping|shutdown)"'; then
    empty=0
    continue
  fi
  empty=$((empty + 1))
  if [ "$empty" -ge 2 ]; then
    log "no model loaded for $((empty * INTERVAL))s: loading $MODEL"
    t0=$(date +%s)
    code=$(curl -s -o /dev/null -w '%{http_code}' -m 600 "$URL/upstream/$MODEL/health")
    log "load request for $MODEL returned HTTP $code after $(( $(date +%s) - t0 ))s"
    empty=0
  fi
done
