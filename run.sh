#!/bin/bash
# Launch-BLOCKED offline launcher for Pokémon Black (game code IRBO).
# Offline reader work only. No environment variable re-enables launch.
set -e
DIR="$(cd "$(dirname "$0")" && pwd)"
ROM="${1:-$DIR/rom/black.nds}"

# Read-only Black ROM gate. Fails closed before any launch path.
if [ ! -f "$ROM" ]; then
  echo "BLACK_ROM_MISSING: $ROM" >&2
  exit 1
fi
VERSION="$(python3 -c 'import sys; sys.path.insert(0, sys.argv[1]); import g5version; print(g5version.detect(sys.argv[2]))' "$DIR/tools" "$ROM")"
if [ "$VERSION" != "BLACK" ]; then
  echo "BLACK_ROM_REJECTED: expected IRBO (BLACK), got $VERSION: $ROM" >&2
  exit 1
fi

# shortcut: remove this guard only with fresh, explicit, bounded live authorization on a separate Black port and jar verification.
echo "BLACK_LAUNCH_BLOCKED: autonomous emulator launch is disabled" >&2
exit 1
