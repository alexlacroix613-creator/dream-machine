#!/usr/bin/env bash
# dream-machine BOARD — ASCII kanban across all tracked projects.
# Lanes: TODO | DOING | DONE, one block per project.
#
# Usage:
#   board.sh            print the board once (pipe to `less -R` to scroll a long one)
#   board.sh --watch    live board, refreshes every 2s (Ctrl-C to quit)
#   board.sh --open     open the board in a NEW Terminal window (natively scrollable)
#
# Registry: ~/.dream-machine/projects.txt (one STATUS.md path per line; '#' = comment).
# Checkbox syntax in each STATUS.md:  - [ ] todo   - [~] doing   - [x] done
set -uo pipefail

MODE="print"
case "${1:-}" in
  --watch) MODE="watch"; shift ;;
  --open)  MODE="open";  shift ;;
esac
REG="${1:-$HOME/.dream-machine/projects.txt}"
W=26
DASH="--------------------------"

render() {
  local f="$1" title line item
  [ -f "$f" ] || return 0
  title=$(grep -m1 '^# ' "$f" | sed 's/^# //'); [ -z "$title" ] && title=$(basename "$(dirname "$f")")
  local t_todo=() t_doing=() t_done=()
  while IFS= read -r line; do
    item=$(printf '%s' "$line" | sed -E 's/^[[:space:]]*-[[:space:]]\[.\][[:space:]]*//' | cut -c1-$((W-2)))
    case "$line" in
      *"- [ ]"*)            t_todo+=("$item") ;;
      *"- [~]"*|*"- [>]"*)  t_doing+=("$item") ;;
      *"- [x]"*|*"- [X]"*)  t_done+=("$item") ;;
    esac
  done < "$f"
  local nt=${#t_todo[@]} nd=${#t_doing[@]} nx=${#t_done[@]}
  local n=$nt; (( nd > n )) && n=$nd; (( nx > n )) && n=$nx
  local total=$(( nt + nd + nx ))
  echo
  printf '== %s  (%s/%s done) ==\n' "$title" "$nx" "$total"
  printf '%-*s %-*s %-*s\n' $W "TODO ($nt)" $W "DOING ($nd)" $W "DONE ($nx)"
  printf '%-*s %-*s %-*s\n' $W "$DASH" $W "$DASH" $W "$DASH"
  local i
  for (( i=0; i<n; i++ )); do
    printf '%-*s %-*s %-*s\n' $W "${t_todo[i]:-}" $W "${t_doing[i]:-}" $W "${t_done[i]:-}"
  done
}

render_all() {
  echo "dream-machine board — $(date '+%Y-%m-%d %H:%M')   (scroll for more)"
  while IFS= read -r p; do
    [ -z "$p" ] && continue
    case "$p" in \#*) continue ;; esac
    render "${p/#\~/$HOME}"
  done < "$REG"
}

case "$MODE" in
  open)
    SELF="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/board.sh"
    # New Terminal window (natively scrollable, --watch keeps it live),
    # docked to the right ~third of the screen as a side panel.
    osascript >/dev/null 2>&1 <<OSA
tell application "Terminal"
    activate
    do script "$SELF --watch"
    delay 0.3
    try
        tell application "Finder" to set sb to bounds of window of desktop
        set sw to item 3 of sb
        set sh to item 4 of sb
        set bounds of front window to {(sw * 62 / 100) as integer, 0, sw, sh}
    end try
end tell
OSA
    echo "Board opened as a right-side live panel."
    exit 0
    ;;
esac

[ -f "$REG" ] || { echo "No registry at $REG. Add STATUS.md paths (one per line)."; exit 0; }

case "$MODE" in
  watch) while true; do clear; render_all; echo; echo "(live · Ctrl-C to quit · scroll for history)"; sleep 2; done ;;
  *)     render_all ;;
esac
