#!/usr/bin/env bash
# SessionStart hook: auto-open the dream-machine kanban side panel — but only ONCE.
# No-op if a board is already running, or the registry has no projects.
set -uo pipefail

# Already open anywhere? do nothing (the "if one is not already open" guard).
pgrep -f "board.sh --watch" >/dev/null 2>&1 && exit 0

REG="$HOME/.dream-machine/projects.txt"
[ -f "$REG" ] || exit 0
# At least one real (non-comment, non-blank) project line?
grep -qE '^[[:space:]]*[^#[:space:]]' "$REG" || exit 0

BOARD="$HOME/dream-machine/board.sh"
[ -x "$BOARD" ] || exit 0

# Launch detached so session start stays snappy.
nohup "$BOARD" --open >/dev/null 2>&1 &
exit 0
