#!/bin/bash
# Start the harness with a HeartGold ROM.
# Usage: ./run.sh /path/to/heartgold.nds
set -e
DIR="$(cd "$(dirname "$0")" && pwd)"
JAVA="$DIR/tools/java/Contents/Home/bin/java"
JAR="$DIR/tools/app/ai-plays-online-1.0.1-universal.jar"
ROM="${1:-$POKEMON_ROM}"
if [ -z "$ROM" ]; then
  echo "No ROM path. Use: ./run.sh /path/to/heartgold.nds"
  exit 1
fi
if [ ! -f "$ROM" ]; then
  echo "ROM not found: $ROM"
  exit 1
fi
export DECISION_BACKEND=mcp
export MCP_PORT="${MCP_PORT:-3333}"
exec "$JAVA" -jar "$JAR" "$ROM"
