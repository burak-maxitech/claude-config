#!/usr/bin/env bash
# Network-free regression checks for the launcher updater. Requires Node.js.
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
UPDATER="$SCRIPT_DIR/../claude-code-update.sh"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT
export HOME="$TMP/home" NPM_ROOT="$TMP/global" LOG="$TMP/calls"
export PATH="$TMP/bin:$PATH"
mkdir -p "$HOME" "$TMP/bin" "$NPM_ROOT/@anthropic-ai/claude-code/bin"
PKG="$NPM_ROOT/@anthropic-ai/claude-code"
printf '{"version":"2.1.353"}\n' > "$PKG/package.json"
cat > "$PKG/bin/claude" <<'EOF'
#!/bin/bash
printf 'claude %s\n' "$*" >> "$LOG"
echo '2.1.353'
EOF
chmod +x "$PKG/bin/claude"
ln -s "$PKG/bin/claude" "$TMP/bin/claude"
cat > "$TMP/bin/npm" <<'EOF'
#!/bin/bash
printf 'npm %s\n' "$*" >> "$LOG"
case "$1" in
    root) echo "$NPM_ROOT" ;;
    view) [ "${FAIL_VIEW:-0}" = 0 ] || exit 1; echo "$LATEST" ;;
    install) [ "${FAIL_INSTALL:-0}" = 0 ] || exit 1 ;;
    *) exit 2 ;;
esac
EOF
chmod +x "$TMP/bin/npm"
assert_no() {
    if grep -Eq "$1" "$LOG"; then
        echo "Unexpected call matching $1"; cat "$LOG"; exit 1
    fi
}

export LATEST=2.1.353
: > "$LOG"
bash "$UPDATER" | grep -F 'up to date (2.1.353)'
assert_no '^npm install|^claude update'

export LATEST=2.1.354
: > "$LOG"
bash "$UPDATER"
grep -F 'npm install -g @anthropic-ai/claude-code@2.1.354' "$LOG"
assert_no '^claude update'

export LATEST=2.1.352
: > "$LOG"
bash "$UPDATER" | grep -F 'Keeping installed version'
assert_no '^npm install'

export LATEST=2.1.354 FAIL_VIEW=1
: > "$LOG"
if bash "$UPDATER"; then echo 'Expected npm view failure'; exit 1; fi
assert_no '^npm install'
unset FAIL_VIEW

export FAIL_INSTALL=1
if bash "$UPDATER"; then echo 'Expected npm install failure'; exit 1; fi
unset FAIL_INSTALL

# A native executable outside the npm root must still invoke claude update.
rm "$TMP/bin/claude"
cp "$PKG/bin/claude" "$TMP/bin/claude"
: > "$LOG"
bash "$UPDATER"
grep -Fx 'claude update' "$LOG"
assert_no '^npm view|^npm install'
echo 'All Claude Code updater checks passed.'
