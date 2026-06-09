#!/usr/bin/env bash
# wire-cockpit.sh — turn ON the dream-machine cockpit (context gauge + live todo list
# in Claude Code's bottom status line). This is the ONE step install.sh deliberately
# leaves out, because it edits settings.json. It is opt-in, idempotent, and backs up
# every file it touches before changing it.
#
#   ./wire-cockpit.sh              wire the status-line cockpit (gauge + todos)
#   ./wire-cockpit.sh --with-kanban   also add the SessionStart auto-open side panel (macOS)
#   ./wire-cockpit.sh --unwire    restore settings.json from the newest backup this made
#
# Honors CLAUDE_CONFIG_DIR (defaults to ~/.claude).
set -euo pipefail
: "${HOME:?HOME must be set}"
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
CLAUDE_DIR="${CLAUDE_CONFIG_DIR:-$HOME/.claude}"
HOOKS_DIR="$CLAUDE_DIR/hooks"
SETTINGS="$CLAUDE_DIR/settings.json"
STATUSLINE_DST="$CLAUDE_DIR/statusline-context.sh"

# --- dependency: jq (the cockpit script parses Claude Code's session JSON with it) ---
if ! command -v jq >/dev/null 2>&1; then
  echo "✗ 'jq' is required by the cockpit and was not found."
  echo "  Install it, then re-run:   brew install jq      (macOS)"
  echo "                             sudo apt install jq  (Debian/Ubuntu)"
  exit 1
fi

# --- python for safe JSON merge (preserves your existing settings) ---
PY=""
for c in python3 python; do command -v "$c" >/dev/null 2>&1 && { PY="$c"; break; }; done
[ -n "$PY" ] || { echo "✗ need python3 to safely edit settings.json"; exit 1; }

newest_backup() { ls -1t "$SETTINGS".cockpit-bak.* 2>/dev/null | head -1; }

if [ "${1:-}" = "--unwire" ]; then
  BK="$(newest_backup || true)"
  [ -n "$BK" ] || { echo "No cockpit backup found next to $SETTINGS"; exit 1; }
  cp "$BK" "$SETTINGS"
  echo "✓ restored $SETTINGS from $BK"
  exit 0
fi

mkdir -p "$CLAUDE_DIR" "$HOOKS_DIR"

# 1) Copy the cockpit scripts in (back up anything we'd overwrite).
copy_in() {  # $1 src  $2 dst
  if [ -f "$2" ] && ! cmp -s "$1" "$2"; then cp "$2" "$2.cockpit-bak.$(date +%s)"; fi
  cp "$1" "$2"; chmod +x "$2"
}
copy_in "$HERE/statusline-context.sh" "$STATUSLINE_DST"
copy_in "$HERE/board.sh"              "$CLAUDE_DIR/board.sh"
echo "  ✓ copied statusline-context.sh + board.sh into $CLAUDE_DIR"

# 2) Merge statusLine into settings.json (backup first; never clobber other keys).
WITH_KANBAN=0; [ "${1:-}" = "--with-kanban" ] && WITH_KANBAN=1
"$PY" - "$SETTINGS" "$STATUSLINE_DST" "$HOOKS_DIR/dream-board-autoopen.sh" "$WITH_KANBAN" <<'PY'
import json, os, sys, shutil, time
settings, statusline, hookpath, with_kanban = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4] == "1"
data = {}
if os.path.exists(settings):
    try:
        data = json.load(open(settings))
    except Exception as e:
        sys.exit(f"✗ {settings} is not valid JSON ({e}). Aborting — your file was NOT touched.")
    shutil.copy(settings, f"{settings}.cockpit-bak.{int(time.time())}")
had = data.get("statusLine")
data["statusLine"] = {"type": "command", "command": statusline, "padding": 1}
note = " (replaced your previous status line — backup saved)" if had else ""
if with_kanban:
    hooks = data.setdefault("hooks", {}).setdefault("SessionStart", [])
    cmd = f"bash {hookpath}"
    if not any(cmd in json.dumps(g) for g in hooks):
        hooks.append({"hooks": [{"type": "command", "command": cmd}]})
        note += " + kanban auto-open hook"
os.makedirs(os.path.dirname(settings), exist_ok=True)
json.dump(data, open(settings, "w"), indent=2)
print(f"  ✓ wired statusLine in {settings}{note}")
PY

# 3) If kanban requested, make sure the hook script is present.
if [ "$WITH_KANBAN" = "1" ]; then
  copy_in "$HERE/hooks/dream-board-autoopen.sh" "$HOOKS_DIR/dream-board-autoopen.sh"
  sed -i.bak "s#\$HOME/dream-machine/board.sh#$CLAUDE_DIR/board.sh#g" "$HOOKS_DIR/dream-board-autoopen.sh"
  rm -f "$HOOKS_DIR/dream-board-autoopen.sh.bak"
  [ "$(uname -s)" = "Darwin" ] || echo "  • non-macOS: the auto-open window no-ops; the bottom-bar gauge + todos still work."
fi

echo ""
echo "Cockpit wired. Open a NEW Claude Code session to see it:"
echo "  • bottom line shows  [model] dir · 🧠 NN% full  + your live todo list"
echo "  • undo any time with:  ./wire-cockpit.sh --unwire"
