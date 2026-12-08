#!/usr/bin/env bash
# sunshine-healthcheck - run every minute by sunshine-healthcheck.timer (user unit).
#
# Keeps the Sunshine flatpak (user unit app-dev.lizardbyte.app.Sunshine.service) usable.
# Installed copy: ~/.local/bin/sunshine-healthcheck   Source: ~/homelab/systemd/sunshine-healthcheck.sh
# Background and evidence: ~/homelab/docs/archive/SUNSHINE-FORENSICS-2026-12-06.md (runbook: docs/REMOTE-DESKTOP.md)
#
# What it checks, in order:
#   1. unit inactive/failed            -> start it (only once the graphical session is up)
#   2. unit starting/stopping          -> leave it alone (the old check restarted Sunshine
#                                         while it was still in its start-up sleep)
#   3. ports 47989/47990 not bound     -> restart. This is the "hung at start-up right after
#      45 s after the process started     '[portalgrab] Loaded portal restore token'" case.
#   4. HTTP API (47989/serverinfo) dead -> restart after 2 failed checks in a row
#   5. fatal start-up/encoder error in  -> restart when idle ("Unable to find display or
#      the current sunshine.log            encoder", "Couldn't create GBM device", ...)
#   6. flatpak app/runtime/GL extension -> restart when idle, so the next stream does not
#      updated under the running process  dlopen() files that no longer exist (GBM ENOENT)
#                                          and so a new Sunshine release is picked up.
# Safety rules:
#   - never restarts while a stream is active (Sunshine's UDP stream sockets are bound)
#   - "when idle" restarts (5, 6) also need: no client connected in the last 10 min and no
#     app other than "Desktop" running (restarting runs the app's undo command, e.g. it
#     would close Steam Big Picture)
#   - at most one restart per 90 s and 8 per hour
#
# DRY_RUN=1 sunshine-healthcheck   -> print the decision, change nothing.
# To stop Sunshine on purpose, stop the timer first:
#   systemctl --user stop sunshine-healthcheck.timer app-dev.lizardbyte.app.Sunshine.service

set -u

UNIT=app-dev.lizardbyte.app.Sunshine.service
APP=dev.lizardbyte.app.Sunshine
SUN_DIR="$HOME/.var/app/$APP/config/sunshine"
SUN_LOG="$SUN_DIR/sunshine.log"
STATE_DIR="${XDG_RUNTIME_DIR:-/run/user/$(id -u)}/sunshine-healthcheck"
GRACE_S=45        # a fresh Sunshine binds its ports in ~2-5 s; 45 s is generous
MIN_GAP_S=90      # minimum time between restarts done by this script
MAX_PER_HOUR=8
IDLE_S=600        # "idle" = no CLIENT CONNECTED in the sunshine.log for this long
DRY_RUN="${DRY_RUN:-0}"

mkdir -p "$STATE_DIR"
NOW=$(date +%s)

log() { echo "sunshine-healthcheck: $*"; }

# ---------- facts ----------------------------------------------------------------------

unit_prop() { systemctl --user show -P "$1" "$UNIT" 2>/dev/null; }

port_bound() {   # TCP listener on 127.0.0.1/0.0.0.0/[::] for port $1
    ss -Htln "( sport = :$1 )" 2>/dev/null | grep -q .
}

stream_active() {  # Sunshine binds its UDP video/control/audio sockets only during a session
    ss -Huan '( sport = :47998 or sport = :47999 or sport = :48000 )' 2>/dev/null | grep -q .
}

SERVERINFO=""
http_ok() {
    SERVERINFO=$(curl -s -m 5 "http://127.0.0.1:47989/serverinfo?uniqueid=0123456789ABCDEF" 2>/dev/null)
    [[ "$SERVERINFO" == *'status_code="200"'* ]]
}

current_game() {  # app id Sunshine reports as running, 0 = none
    local g
    g=$(sed -n 's:.*<currentgame>\([0-9]*\)</currentgame>.*:\1:p' <<<"$SERVERINFO")
    echo "${g:-unknown}"
}

# Text of sunshine.log since the last start banner (the log is rotated at every start)
current_log() {
    [[ -r "$SUN_LOG" ]] || return 0
    awk '/: Info: Sunshine version: /{buf=""} {buf=buf $0 "\n"} END{printf "%s", buf}' "$SUN_LOG"
}

last_app_executed() {
    current_log | sed -n 's/.*: Info: Executing \[\(.*\)\]$/\1/p' | tail -n1
}

seconds_since_last_client() {
    local ts
    ts=$(current_log | grep ': Info: CLIENT CONNECTED' | tail -n1 | sed -n 's/^\[\([0-9-]* [0-9:]*\)\..*/\1/p')
    if [[ -z "$ts" ]]; then echo 999999; return; fi
    echo $(( NOW - $(date -d "$ts" +%s 2>/dev/null || echo 0) ))
}

fatal_in_log() {  # prints the first matching line, if any
    current_log | grep -m1 -E \
        'Fatal: (Unable to find display or encoder|HTTP interface failed|Couldn.t start http server)|Error: Couldn.t create GBM device|Error: Unable to initialize capture method' \
        | cut -c1-160
}

# Is the running flatpak instance using an app/runtime/extension commit that is no longer
# deployed? Prints a short reason when it is.
stale_flatpak() {
    local inst info key val id commit
    inst=$(flatpak ps --columns=instance,application 2>/dev/null | awk -v a="$APP" '$2==a{print $1; exit}')
    [[ -n "$inst" ]] || return 1
    info="${XDG_RUNTIME_DIR:-/run/user/$(id -u)}/.flatpak/$inst/info"
    [[ -r "$info" ]] || return 1
    local app_commit runtime_ref runtime_commit exts
    app_commit=$(sed -n 's/^app-commit=//p' "$info")
    runtime_commit=$(sed -n 's/^runtime-commit=//p' "$info")
    runtime_ref=$(sed -n 's/^runtime=runtime\///p' "$info")
    exts=$(sed -n 's/^runtime-extensions=//p' "$info")
    if [[ -n "$app_commit" && "$(flatpak info --show-commit "$APP" 2>/dev/null)" != "$app_commit" ]]; then
        echo "app updated"; return 0
    fi
    if [[ -n "$runtime_ref" && -n "$runtime_commit" ]]; then
        local rid rbranch
        rid=${runtime_ref%%/*}; rbranch=${runtime_ref##*/}
        if [[ "$(flatpak info --show-commit "$rid//$rbranch" 2>/dev/null)" != "$runtime_commit" ]]; then
            echo "runtime $rid updated"; return 0
        fi
    fi
    local IFS=';'
    for kv in $exts; do
        id=${kv%%=*}; commit=${kv#*=}
        [[ -n "$id" && -n "$commit" && "$id" != "$kv" ]] || continue
        case "$id" in   # only the extensions that capture/encode depends on (GPU drivers, VA-API)
            *.GL.*|*.GL32.*|*.VAAPI.*|*.codecs-extra) ;;
            *) continue ;;
        esac
        # deploy dirs are named <commit> or, for partial (e.g. Locale) deploys, <commit>-<subpaths>
        if ! compgen -G "/var/lib/flatpak/runtime/$id/*/*/$commit*" >/dev/null &&
           ! compgen -G "$HOME/.local/share/flatpak/runtime/$id/*/*/$commit*" >/dev/null; then
            echo "extension $id updated"; return 0
        fi
    done
    return 1
}

# A session whose encoder could not be created (2026-10-17: "Couldn't create GBM device") keeps
# its UDP sockets open but never sends video and was never cleaned up. Prints the error line
# when such an error came after the last CLIENT CONNECTED and is older than 5 minutes.
zombie_session_error() {
    current_log | awk -v now="$NOW" '
        /: Info: CLIENT CONNECTED/ { err=""; next }
        /: Error: Couldn.t create GBM device/ && err=="" { err=$0 }
        END { if (err != "") print err }' | while IFS= read -r line; do
            ts=$(sed -n 's/^\[\([0-9-]* [0-9:]*\)\..*/\1/p' <<<"$line")
            [[ -n "$ts" ]] || continue
            (( NOW - $(date -d "$ts" +%s) > 300 )) && cut -c1-160 <<<"$line"
        done
}

# ---------- actions --------------------------------------------------------------------

may_restart() {   # rate limit; returns 1 (and logs) when we must not restart now
    local f="$STATE_DIR/restarts" last n
    touch "$f"
    awk -v now="$NOW" 'now-$1 < 3600' "$f" > "$f.tmp" && mv "$f.tmp" "$f"
    n=$(wc -l < "$f")
    last=$(tail -n1 "$f")
    if [[ -n "$last" ]] && (( NOW - last < MIN_GAP_S )); then
        log "would restart ($1) but last restart was $(( NOW - last ))s ago - waiting"; return 1
    fi
    if (( n >= MAX_PER_HOUR )); then
        log "would restart ($1) but already restarted $n times in the last hour - backing off"; return 1
    fi
    return 0
}

do_restart() {    # $1 = verb (start|restart), $2 = reason
    may_restart "$2" || return 0
    if [[ "$DRY_RUN" == 1 ]]; then log "DRY_RUN: would $1 Sunshine: $2"; return 0; fi
    log "$1 Sunshine: $2"
    echo "$NOW" >> "$STATE_DIR/restarts"
    [[ "$(unit_prop ActiveState)" == failed ]] && systemctl --user reset-failed "$UNIT"
    systemctl --user "$1" --no-block "$UNIT"
}

# ---------- decision -------------------------------------------------------------------

STATE=$(unit_prop ActiveState); SUB=$(unit_prop SubState)

case "$STATE" in
    activating|deactivating|reloading|refreshing)
        log "unit is $STATE/$SUB - leaving it alone"; exit 0 ;;
    inactive|failed)
        if ! systemctl --user -q is-active graphical-session.target; then
            log "unit is $STATE but the graphical session is not up yet - not starting"; exit 0
        fi
        do_restart start "unit was $STATE/$SUB"; exit 0 ;;
esac

# active: give a freshly started Sunshine time to probe encoders and bind its ports
main_pid=$(unit_prop MainPID)
age_s=$(ps -o etimes= -p "${main_pid:-0}" 2>/dev/null | tr -d ' ')
age_s=${age_s:-0}
if (( age_s < GRACE_S )); then
    log "Sunshine started ${age_s}s ago - grace period"; exit 0
fi

STREAMING=0; stream_active && STREAMING=1

ports_ok() { port_bound 47990 && port_bound 47989; }
if ! ports_ok; then
    sleep 10   # the web UI "Restart" button re-execs Sunshine in place; ports return in ~3 s
    ports_ok && { log "ports were briefly unbound (in-place restart?) - fine now"; exit 0; }
    if (( STREAMING )); then
        log "WARNING: web/API port not bound but a stream is active - not restarting"; exit 0
    fi
    # most common cause: start-up hung on the xdg portal (see docs/archive/SUNSHINE-FORENSICS-2026-12-06.md)
    do_restart restart "ports 47989/47990 not bound ${age_s}s after start"; exit 0
fi

if ! http_ok; then
    strikes=$(( $(cat "$STATE_DIR/http_strikes" 2>/dev/null || echo 0) + 1 ))
    echo "$strikes" > "$STATE_DIR/http_strikes"
    if (( strikes >= 2 && ! STREAMING )); then
        rm -f "$STATE_DIR/http_strikes"
        do_restart restart "HTTP API on 47989 not answering ($strikes checks in a row)"
    else
        log "HTTP API on 47989 not answering (check $strikes, stream active=$STREAMING)"
    fi
    exit 0
fi
rm -f "$STATE_DIR/http_strikes"

# Healthy as far as the network side goes. Optional restarts below only when idle.
if (( STREAMING )); then
    if z=$(zombie_session_error) && [[ -n "$z" ]]; then
        do_restart restart "stream sockets open but that session's encoder failed >5 min ago: $z"
    fi
    exit 0
fi

game=$(current_game); app=$(last_app_executed)
idle_for=$(seconds_since_last_client)
# A restart runs the running app's undo command (Steam Big Picture: closes Big Picture),
# so optional restarts only happen with no app running or with the plain Desktop app.
if [[ "$game" == 0 || "$app" == "Desktop" ]]; then app_ok=1; else app_ok=0; fi

reason=""
if fatal=$(fatal_in_log) && [[ -n "$fatal" ]]; then
    reason="error in current sunshine.log: $fatal"
elif why=$(stale_flatpak); then
    reason="flatpak $why since Sunshine started (avoids GBM/driver ENOENT on the next stream)"
fi
[[ -n "$reason" ]] || exit 0

if (( ! app_ok )); then
    log "would restart ($reason) but app '$app' is running - leaving it"; exit 0
fi
if (( idle_for < IDLE_S )); then
    log "would restart ($reason) but a client connected ${idle_for}s ago - waiting for ${IDLE_S}s idle"; exit 0
fi
do_restart restart "$reason"
exit 0
