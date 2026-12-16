#!/usr/bin/env bash
# Create OmniRoute's .env with fresh secrets. Run as jguy (no sudo). Prints no secrets.
set -euo pipefail
cd "$(dirname "$0")"
[[ -e .env ]] && { echo ".env already exists; not overwriting"; exit 1; }
umask 077
gen_b64() { openssl rand -base64 48 | tr -d '\n'; }
gen_hex() { openssl rand -hex 32; }
pw=$(openssl rand -base64 24 | tr -d '/+=\n' | cut -c1-24)
cat > .env <<ENV
# Generated $(date -Is). Secrets: never print, paste or commit this file.
JWT_SECRET=$(gen_b64)
API_KEY_SECRET=$(gen_hex)
STORAGE_ENCRYPTION_KEY=$(gen_hex)
STORAGE_ENCRYPTION_KEY_VERSION=v1
INITIAL_PASSWORD=$pw
REQUIRE_API_KEY=true
APP_BIND_HOST=127.0.0.1
AUTH_COOKIE_SECURE=false
OMNIROUTE_MEMORY_MB=2048
ARENA_ELO_SYNC_ENABLED=false
OMNIROUTE_NO_UPDATE_NOTIFIER=1
NEXT_TELEMETRY_DISABLED=1
ENV
chmod 600 .env
install -d -m 700 data
echo ".env written (600) with new JWT/API-key/storage secrets and a random dashboard password."
echo "Read the password yourself with:  grep INITIAL_PASSWORD $(pwd)/.env"
