#!/bin/sh
# DSM host launcher, not a container launcher. Never run this script as root.
# The only privileged operations are explicit sudo calls to DSM/Docker tools.
set -u
set +x
umask 077

state="$HOME/.cc-nas-plex"
restore="$state/restore"
container=claude-code
package=PlexMediaServer
preferences='/volume1/PlexMediaServer/AppData/Plex Media Server/Preferences.xml'

say() { printf '%s\n' "$*" >&2; }
pkg() { sudo synopkg "$1" "$package"; }
launch_cc() { sudo docker exec -it -u node "$container" bash -ic 'cc "$@"' cc "$@"; }

# DSM reports JSON; status may legitimately exit nonzero for a stopped package.
plex_state() {
    result=$(pkg status 2>/dev/null) || :
    if printf '%s' "$result" | grep -Eq '"status"[[:space:]]*:[[:space:]]*"running"'; then
        printf '%s\n' running
    elif printf '%s' "$result" | grep -Eq '"status"[[:space:]]*:[[:space:]]*"stop(ped)?"'; then
        printf '%s\n' stopped
    else
        printf '%s\n' unknown
    fi
}

# Only loopback requests. Keep the optional token out of logs and argv; do not
# relax Plex authentication or persist credentials in the repo or state files.
plex_playback() {
    response=$(curl -q -fsS --noproxy '*' --max-time 5 -H 'Accept: application/xml' \
        http://127.0.0.1:32400/status/sessions 2>/dev/null) || response=''
    if [ -z "$response" ]; then
        token=$(sudo sed -n 's/.*PlexOnlineToken="\([A-Za-z0-9_-]*\)".*/\1/p' "$preferences" 2>/dev/null) || token=''
        case "$token" in ''|*[!A-Za-z0-9_-]*) printf '%s\n' unknown; return;; esac
        response=$(printf 'header = "X-Plex-Token: %s"\n' "$token" | \
            curl -q -fsS --config - --noproxy '*' --max-time 5 -H 'Accept: application/xml' \
            http://127.0.0.1:32400/status/sessions 2>/dev/null) || response=''
        unset token
    fi
    # The MediaContainer root's size is the active session count. Anything
    # unrecognizable is unknown, never evidence that it's safe to stop Plex.
    size=$(printf '%s' "$response" | sed -n 's/.*<MediaContainer[^>]*[[:space:]]size="\([0-9][0-9]*\)"[^>]*>.*/\1/p')
    case "$size" in
        0) printf '%s\n' idle;;
        ''|*[!0-9]*) printf '%s\n' unknown;;
        *) printf '%s\n' active;;
    esac
}

# Serialize transitions and hold a separate lease for each invocation. The
# kernel releases leases even if an SSH connection or wrapper crashes.
lock() { flock -x -w 30 9; }
unlock() { flock -u 9; }
prune_leases() {
    for file in "$state"/session.*; do
        [ -f "$file" ] || continue
        if flock -n "$file" true; then rm -f -- "$file"; fi
    done
}
other_leases() {
    for file in "$state"/session.*; do [ ! -f "$file" ] || return 0; done
    return 1
}

# Older/unmanaged sessions can outlive their host wrapper. Be conservative:
# only the idle container's init and sleep processes may remain.
container_idle() {
    processes=$(sudo docker top "$container" -eo comm 2>/dev/null) || return 1
    [ -n "$processes" ] || return 1
    unexpected=$(printf '%s\n' "$processes" | awk 'NR>1 && $1!="docker-init" && $1!="sleep" && NF {print}')
    [ -z "$unexpected" ]
}

restore_plex() {
    [ -f "$restore" ] || return 0
    if [ "$(plex_state)" = running ]; then rm -f -- "$restore"; return 0; fi
    say 'Last managed Claude Code session finished; restoring Plex...'
    if pkg start && [ "$(plex_state)" = running ]; then
        rm -f -- "$restore"
    else
        say 'Plex could not be verified running. Retry with: plex on'
        return 1
    fi
}

cleanup() {
    code=$?
    trap - EXIT HUP INT TERM
    if lock; then
        rm -f -- "$lease"
        exec 8>&-
        prune_leases
        if ! other_leases && [ -f "$restore" ]; then
            if container_idle; then restore_plex || :
            else say 'Other container processes are still running; Plex restore deferred. Use plex on when ready.'; fi
        fi
        unlock
    else
        say 'Could not coordinate Plex restore. Use plex on if necessary.'
    fi
    exit "$code"
}

manual=0
if [ "${1:-}" = plex ]; then manual=1; shift; fi
if [ "$(id -u)" = 0 ]; then say 'Run as your normal DSM account, not root.'; exit 1; fi
if ! command -v flock >/dev/null 2>&1 || ! mkdir -p "$state"; then
    say 'Plex coordination unavailable (flock/state). No automatic Plex changes.'
    [ "$manual" = 0 ] || exit 1
    [ "${1:-}" != --keep-plex ] || shift
    launch_cc "$@"; exit $?
fi
exec 9>"$state/lock" || exit 1

if [ "$manual" = 1 ]; then
    case "${1:-}" in on|off|status) ;; *) say 'Usage: plex on|off|status'; exit 2;; esac
    sudo -v || exit 1
    lock || { say 'Plex coordination is busy; try again.'; exit 1; }
    case "$1" in
        status) say "Plex: $(plex_state)"; [ ! -f "$restore" ] || say 'Automatic restore pending.';;
        on) if [ "$(plex_state)" = running ] || { pkg start && [ "$(plex_state)" = running ]; }; then
                rm -f -- "$restore"; else exit 1; fi;;
        off) case "$(plex_state)" in
                 stopped) rm -f -- "$restore";;
                 running) if [ "$(plex_playback)" != idle ]; then
                              say 'Playback is active or could not be verified; Plex left running.'; exit 1
                          fi
                          if pkg stop && [ "$(plex_state)" = stopped ]; then rm -f -- "$restore"; else exit 1; fi;;
                 *) say 'Plex status unavailable; no stop attempted.'; exit 1;;
             esac;;
    esac
    exit 0
fi

keep=0
if [ "${1:-}" = --keep-plex ]; then keep=1; shift; fi
sudo -v || exit 1
if ! lock; then say 'Plex coordination busy; launching without changing Plex.'; launch_cc "$@"; exit $?; fi
prune_leases
lease=$(mktemp "$state/session.XXXXXXXX") || { unlock; exit 1; }
exec 8>"$lease" || { unlock; exit 1; }
flock -x 8 || { unlock; exit 1; }
trap cleanup EXIT
trap 'exit 129' HUP
trap 'exit 130' INT
trap 'exit 143' TERM

if [ "$keep" = 1 ]; then
    say 'Plex unchanged (--keep-plex).'
elif [ "$(plex_state)" = running ]; then
    case "$(plex_playback)" in
        idle)
            say 'Plex idle; stopping it to free memory...'
            # Record intent before stopping so a failure/crash can be recovered.
            if : >"$restore"; then
                if pkg stop && [ "$(plex_state)" = stopped ]; then say 'Plex stopped.'
                else say 'Could not verify Plex stopped; continuing with Claude Code.'; fi
            else say 'Could not record restore intent; Plex left running.'; fi;;
        *) say 'Plex in use or playback status unavailable; leaving it running.';;
    esac
else
    say 'Plex not confirmed running; no stop attempted.'
fi
unlock
launch_cc "$@"
exit $?
