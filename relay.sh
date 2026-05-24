#!/usr/bin/env bash
# dream-machine RELAY — the context-rot escape hatch.
# Launches a BRAND-NEW Claude Code session in a new Terminal window, pre-briefed to
# continue the current project at peak. Fresh context (no rot carried over); the new
# session auto-loads global + project CLAUDE.md and reads a briefing file.
#
# Usage:
#   relay.sh [--dry-run] [PROJECT_DIR] [BRIEFING_FILE]
#     PROJECT_DIR    default: the directory this script lives in
#     BRIEFING_FILE  default: auto-generated from PROJECT_DIR/STATUS.md
#
# Best briefing = the assistant writes one from live conversation, then calls this.
# Standalone (`./relay.sh`) falls back to a STATUS.md-derived briefing.

set -euo pipefail

DRY=0
[ "${1:-}" = "--dry-run" ] && { DRY=1; shift; }

PROJECT_DIR="${1:-$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)}"
PROJECT_DIR="${PROJECT_DIR/#\~/$HOME}"
BRIEFING="${2:-}"

CLAUDE_BIN="$HOME/.local/bin/claude"
[ -x "$CLAUDE_BIN" ] || CLAUDE_BIN="$(command -v claude || echo claude)"

mkdir -p "$PROJECT_DIR"

# Auto-generate a briefing from STATUS.md if none supplied.
if [ -z "$BRIEFING" ]; then
  BRIEFING="$PROJECT_DIR/RELAY-BRIEFING.md"
  {
    echo "# Relay briefing — generated $(date '+%Y-%m-%d %H:%M %Z')"
    echo
    echo "You are a fresh-context successor session. Continue this project at peak."
    echo "Your global + project CLAUDE.md are already loaded — that is your operating mode."
    echo
    echo "## Live checklist (source of truth)"
    if [ -f "$PROJECT_DIR/STATUS.md" ]; then
      cat "$PROJECT_DIR/STATUS.md"
    else
      echo "(no STATUS.md found in $PROJECT_DIR)"
    fi
    echo
    echo "## How to proceed"
    echo "- Resume at the first open ( [ ] ) item; follow any plan referenced above."
    echo "- Tick each box to [x] in STATUS.md the moment its tests pass."
    echo "- Small commits; do not push without an explicit go."
  } > "$BRIEFING"
fi

SEED="Read ${BRIEFING} and continue this project from the first open task. First confirm the current state back to me in 3 lines, then proceed."

# Avoid nested-quote hell: write a tiny runner, then point Terminal at it.
RUN_DIR="$HOME/.dream-machine"
RUN="$RUN_DIR/relay-run.sh"
mkdir -p "$RUN_DIR"
{
  echo '#!/bin/zsh -l'
  printf 'cd %q\n' "$PROJECT_DIR"
  printf '%q %q\n' "$CLAUDE_BIN" "$SEED"
} > "$RUN"
chmod +x "$RUN"

if [ "$DRY" = "1" ]; then
  echo "[dry-run] project : $PROJECT_DIR"
  echo "[dry-run] claude  : $CLAUDE_BIN"
  echo "[dry-run] briefing: $BRIEFING ($(wc -l < "$BRIEFING" | tr -d ' ') lines)"
  echo "[dry-run] runner  : $RUN"
  echo "----- runner contents -----"
  cat "$RUN"
  echo "----- would run: osascript -> Terminal -> /bin/zsh -l $RUN"
  exit 0
fi

osascript -e "tell application \"Terminal\" to do script \"/bin/zsh -l $RUN\"" >/dev/null
osascript -e 'tell application "Terminal" to activate' >/dev/null
echo "Relay launched in a new Terminal window."
