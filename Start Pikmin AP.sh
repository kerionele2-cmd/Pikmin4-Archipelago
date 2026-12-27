#!/usr/bin/env sh
set -e
DIR="$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)"
cd "$DIR"
# Ensure Linux shader translator stays executable if bundled beside the game binary.
for xlate in "$DIR/build/pluckomp-ap-test/pluckomp_xlate" "$DIR/pluckomp_xlate"; do
    if [ -f "$xlate" ] && [ ! -x "$xlate" ]; then
        chmod +x "$xlate" 2>/dev/null || true
    fi
done
exec python3 "Start Pikmin AP.pyw" "$@"
