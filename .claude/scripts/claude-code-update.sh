#!/usr/bin/env bash
# Use npm only when the active executable actually belongs to npm's global
# @anthropic-ai/claude-code package. Native installs retain `claude update`.
set -uo pipefail

package='@anthropic-ai/claude-code'
claude_path="$(command -v claude)" || { echo 'Claude Code is not installed.'; exit 1; }

if command -v npm >/dev/null 2>&1 && command -v node >/dev/null 2>&1; then
    npm_root="$(npm root -g 2>/dev/null)" || npm_root=''
    if [ -n "$npm_root" ]; then
        npm_package="$npm_root/$package"
        if node -e 'const fs=require("fs"),p=require("path");try{const bin=fs.realpathSync(process.argv[1]),pkg=fs.realpathSync(process.argv[2]);process.exit(bin.startsWith(pkg+p.sep)?0:1)}catch{process.exit(1)}' "$claude_path" "$npm_package"; then
            echo 'Using npm-managed Claude Code installation.'
            # Serialize update checks where flock is available (e.g. NAS Linux).
            if command -v flock >/dev/null 2>&1; then
                mkdir -p "$HOME/.claude" || exit 1
                exec 9>"$HOME/.claude/cc-update.lock" || exit 1
                flock -w 60 9 || { echo 'Another update is running; skipping.'; exit 0; }
            fi
            current="$(node -p 'require(process.argv[1]).version' "$npm_package/package.json")" || exit 1
            latest="$(npm view "$package" version --fetch-retries=0 --fetch-timeout=15000)" || exit 1
            if [ "$current" = "$latest" ]; then
                echo "Claude Code is up to date ($current)."
                exit 0
            fi
            # npm's latest tag is normally a numeric stable release. Do not
            # downgrade or guess how to order an unexpected version string.
            if ! node -e 'const [a,b]=process.argv.slice(1);if(!/^\d+\.\d+\.\d+$/.test(a)||!/^\d+\.\d+\.\d+$/.test(b))process.exit(1);const x=a.split(".").map(Number),y=b.split(".").map(Number);for(let i=0;i<3;i++){if(x[i]!==y[i])process.exit(y[i]>x[i]?0:1)}process.exit(1)' "$current" "$latest"; then
                echo "Keeping installed version $current (npm latest: $latest)."
                exit 0
            fi
            echo "Updating Claude Code $current -> $latest..."
            npm install -g "$package@$latest" --no-audit --no-fund || exit 1
            claude --version
            exit $?
        fi
    fi
fi

claude update
