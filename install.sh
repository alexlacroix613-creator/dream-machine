#!/usr/bin/env bash
# dream-machine installer — idempotent and non-destructive.
#   ./install.sh              install
#   ./install.sh --uninstall  remove user files (your repo clone is left intact)
# Honors CLAUDE_CONFIG_DIR (defaults to ~/.claude). Never edits your settings.json.
set -euo pipefail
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

# 1) Python package -> the `dream` command (set DREAM_SKIP_PIP=1 to skip)
if [ -z "${DREAM_SKIP_PIP:-}" ]; then
  if command -v pip >/dev/null 2>&1; then
    pip install -e "$HERE" >/dev/null 2>&1 \
      && echo "  ✓ pip install -e ." \
      || echo "  ! pip install failed (needs Python >= 3.11) — use ./bin/dream instead"
  else
    echo "  ! pip not found — use ./bin/dream instead"
  fi
fi

# 2) Default config (never overwrite)
if [ -f "$HOME/.dream-machine.json" ]; then
  echo "  • ~/.dream-machine.json exists (left untouched)"
else
  cp "$HERE/examples/dream-machine.example.json" "$HOME/.dream-machine.json"
  echo "  ✓ wrote ~/.dream-machine.json (edit paths/tokens before first run)"
fi

# 3) Cockpit scripts (copied in; never edits settings.json)
mkdir -p "$HOOKS_DIR"
cp "$HERE/statusline-context.sh" "$CLAUDE_DIR/statusline-context.sh"
cp "$HERE/hooks/dream-board-autoopen.sh" "$HOOKS_DIR/dream-board-autoopen.sh"
chmod +x "$CLAUDE_DIR/statusline-context.sh" "$HOOKS_DIR/dream-board-autoopen.sh"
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
