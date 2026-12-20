#!/bin/sh
# Run on Linux or directly on DSM as a non-root user. All privileged commands
# and network requests are mocked; this test never stops a real service.
set -eu
script="$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)/nas-cc.sh"
command -v flock >/dev/null || { echo 'flock required'; exit 1; }
test "$(id -u)" != 0 || { echo 'Run as a non-root user'; exit 1; }
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
mkdir "$tmp/bin" "$tmp/home"
export HOME="$tmp/home" MOCK="$tmp" PATH="$tmp/bin:$PATH"
cat >"$tmp/bin/sudo" <<'EOF'
#!/bin/sh
case "$1" in
    -v) exit 0;;
    synopkg)
        case "$2" in
            status) printf '{"status":"%s"}\n' "$(cat "$MOCK/status")";;
            stop) echo stop >>"$MOCK/log"; echo stopped >"$MOCK/status";;
            start) echo start >>"$MOCK/log"; echo running >"$MOCK/status";;
        esac;;
    docker)
        case "$2" in
            top) printf 'COMMAND\ndocker-init\nsleep\n';;
            exec) echo launch >>"$MOCK/log"; if [ "${MOCK_HOLD:-0}" = 1 ]; then
                    : >"$MOCK/ready"; while [ ! -e "$MOCK/release" ]; do sleep 0.1; done
                  fi; exit "${MOCK_EXIT:-0}";;
        esac;;
    sed) exit 1;;
    *) exit 99;;
esac
EOF
cat >"$tmp/bin/curl" <<'EOF'
#!/bin/sh
case "${MOCK_PLAYBACK:-idle}" in
    idle) printf '<MediaContainer size="0"/>\n';;
    active) printf '<MediaContainer size="1"><Video/></MediaContainer>\n';;
    malformed) printf '<Error/>\n';;
    *) exit 22;;
esac
EOF
chmod +x "$tmp/bin/sudo" "$tmp/bin/curl"
reset() { echo running >"$tmp/status"; : >"$tmp/log"; }
expect() { actual=$(tr '\n' ' ' <"$tmp/log"); [ "$actual" = "$1" ] || { echo "Expected '$1', got '$actual'"; exit 1; }; }

reset; sh "$script" horowell; expect 'stop launch start '
reset; MOCK_PLAYBACK=active sh "$script"; expect 'launch '
reset; MOCK_PLAYBACK=malformed sh "$script"; expect 'launch '
reset; MOCK_PLAYBACK=unknown sh "$script"; expect 'launch '
reset; sh "$script" --keep-plex; expect 'launch '
reset; echo stopped >"$tmp/status"; sh "$script"; expect 'launch '
reset; MOCK_EXIT=7 sh "$script" && exit 1 || test "$?" = 7; expect 'stop launch start '
reset; MOCK_PLAYBACK=active sh "$script" plex off && exit 1; expect ''
reset; MOCK_HOLD=1 sh "$script" & first=$!
for i in 1 2 3 4 5; do [ ! -e "$tmp/ready" ] || break; sleep 1; done
test -e "$tmp/ready"
sh "$script"; expect 'stop launch launch '
touch "$tmp/release"; wait "$first"; expect 'stop launch launch start '
echo 'NAS launcher mock tests passed.'
