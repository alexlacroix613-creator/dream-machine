#!/usr/bin/env bash
# dream-machine installer — idempotent and non-destructive.
#   ./install.sh              install
#   ./install.sh --uninstall  remove user files (your repo clone is left intact)
# Honors CLAUDE_CONFIG_DIR (defaults to ~/.claude). Never edits your settings.json.
set -euo pipefail
: "${HOME:?HOME must be set and non-empty}"
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
CLAUDE_DIR="${CLAUDE_CONFIG_DIR:-$HOME/.claude}"
HOOKS_DIR="$CLAUDE_DIR/hooks"

uninstall() {
  echo "Removing dream-machine user files (repo clone left intact)..."
  rm -f "$HOME/.dream-machine.json"
  rm -rf "$HOME/.dream-machine"
  echo "  • removed ~/.dream-machine.json and ~/.dream-machine/"
  echo "Note: cockpit scripts copied into $CLAUDE_DIR were left in place; remove by hand"
  echo "if you wired them into $CLAUDE_DIR/settings.json. Package: pip uninstall dream-machine"
  exit 0
}
[ "${1:-}" = "--uninstall" ] && uninstall

echo "Installing dream-machine from $HERE ..."

# 1) Python package -> the `dream` command (needs Python >= 3.11; set DREAM_SKIP_PIP=1 to skip)
PY=""
for c in python3.14 python3.13 python3.12 python3.11 python3; do
  if command -v "$c" >/dev/null 2>&1 \
     && "$c" -c 'import sys; raise SystemExit(0 if sys.version_info >= (3, 11) else 1)' 2>/dev/null; then
    PY="$c"; break
  fi
done
if [ -z "${DREAM_SKIP_PIP:-}" ]; then
  if [ -n "$PY" ]; then
    "$PY" -m pip install -e "$HERE" >/dev/null \
      && echo "  ✓ pip install -e . (via $PY)" \
      || echo "  ! pip install failed — run '$PY -m pip install -e .' yourself, or use ./bin/dream"
  else
    echo "  ! no Python >= 3.11 found on PATH — use ./bin/dream instead"
  fi
fi

# 2) Default config (never overwrite)
if [ -f "$HOME/.dream-machine.json" ]; then
  echo "  • ~/.dream-machine.json exists (left untouched)"
else
  cp "$HERE/examples/dream-machine.example.json" "$HOME/.dream-machine.json"
  echo "  ✓ wrote ~/.dream-machine.json (edit paths/tokens before first run)"
fi

# 3) Cockpit scripts — copied in; existing files are backed up, never silently clobbered.
mkdir -p "$HOOKS_DIR"
install_script() {  # $1 = src in repo, $2 = dst in CLAUDE_DIR
  if [ -f "$2" ]; then
    cp "$2" "$2.dream-bak.$(date +%s)"
    echo "  • backed up existing $(basename "$2")"
  fi
  cp "$1" "$2"
  chmod +x "$2"
}
install_script "$HERE/statusline-context.sh" "$CLAUDE_DIR/statusline-context.sh"
install_script "$HERE/hooks/dream-board-autoopen.sh" "$HOOKS_DIR/dream-board-autoopen.sh"
# Point the installed hook at THIS clone's board.sh (supports clones outside ~/dream-machine).
sed -i.bak "s#\$HOME/dream-machine/board.sh#$HERE/board.sh#g" "$HOOKS_DIR/dream-board-autoopen.sh"
rm -f "$HOOKS_DIR/dream-board-autoopen.sh.bak"
echo "  ✓ copied cockpit scripts into $CLAUDE_DIR"

# 4) OS awareness — the auto-open kanban window is macOS-only
OS="$(uname -s)"
[ "$OS" = "Darwin" ] || echo "  • non-macOS ($OS): the auto-open kanban window will no-op; CLI + detectors work normally."

cat <<EOF

Almost there. To enable the on-screen cockpit, add to $CLAUDE_DIR/settings.json:
  • statusLine.command  ->  "$CLAUDE_DIR/statusline-context.sh"
  • a SessionStart hook ->  "bash $HOOKS_DIR/dream-board-autoopen.sh"
(left for you to wire — this installer never edits settings.json.)

Try it:  dream run     (or ./bin/dream run if you skipped pip)
EOF
