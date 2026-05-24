#!/bin/bash
# Claude Code status line: context gauge (line 1) + project tracker (lines 2+).
#
# Line 1 : [model] dir · 🧠 NN% full (used/max)   [+ ⚠ relay hint when >=70% full]
# Lines 2+:
#   - if a project-local STATUS.md is found (searching cwd up to $HOME): FOCUSED view
#   - else: a compact MULTI-project mini-kanban from ~/.dream-machine/projects.txt
#   - else: ~/.dream-machine/active-status.md fallback (focused)
#
# Source of truth = STATUS.md files. Full kanban: ~/dream-machine/board.sh
# Reads session JSON from stdin. Never crashes; never prints a fake number.
# (No `set -e`: grep -c returns non-zero on zero matches, which is expected.)

input=$(cat)
MODEL=$(printf '%s' "$input" | jq -r '.model.display_name // "?"')
DIR=$(printf '%s' "$input" | jq -r '.workspace.current_dir // .cwd // "."')
DIR_NAME="${DIR##*/}"
PCT=$(printf '%s' "$input" | jq -r '.context_window.used_percentage // empty')
PCT_INT="${PCT%.*}"
USED=$(printf '%s' "$input" | jq -r '.context_window.total_input_tokens // 0')
MAX=$(printf '%s'  "$input" | jq -r '.context_window.context_window_size // 200000')

R=$'\033[31m'; Y=$'\033[33m'; G=$'\033[32m'; DIM=$'\033[2m'; B=$'\033[1m'; X=$'\033[0m'

# ---------- line 1: gauge + relay hint ----------
if [ -z "$PCT_INT" ]; then
    printf '%s[%s] %s%s\n' "$DIM" "$MODEL" "$DIR_NAME" "$X"
else
    usedk=$(( USED / 1000 )); maxk=$(( MAX / 1000 )); HINT=""
    if   [ "$PCT_INT" -ge 90 ]; then C="$R"; HINT=" ${R}${B}⚠ relay now — context nearly full${X}"
    elif [ "$PCT_INT" -ge 70 ]; then C="$Y"; HINT=" ${Y}${B}⚠ say \"relay\" to spin up a fresh session${X}"
    else                              C="$G"
    fi
    printf '[%s] %s%s%s · %s🧠 %s%% full%s %s(%sk/%sk)%s%s\n' \
      "$MODEL" "$DIM" "$DIR_NAME" "$X" "$C" "$PCT_INT" "$X" "$DIM" "$usedk" "$maxk" "$X" "$HINT"
fi

# ---------- shared parser ----------
parse_status() {  # sets TITLE DONE PROG OPEN TOTAL CURRENT
  local f="$1"
  TITLE=$(grep -m1 '^# ' "$f" | sed 's/^# //'); [ -z "$TITLE" ] && TITLE=$(basename "$(dirname "$f")")
  DONE=$(grep -cE '^[[:space:]]*-[[:space:]]\[[xX]\]' "$f"); DONE=${DONE:-0}
  PROG=$(grep -cE '^[[:space:]]*-[[:space:]]\[[~>]\]' "$f"); PROG=${PROG:-0}
  OPEN=$(grep -cE '^[[:space:]]*-[[:space:]]\[[[:space:]]\]' "$f"); OPEN=${OPEN:-0}
  TOTAL=$(( DONE + PROG + OPEN ))
  CURRENT=$(grep -m1 -E '^[[:space:]]*-[[:space:]]\[[~>]\]' "$f" | sed -E 's/^[[:space:]]*-[[:space:]]\[.\][[:space:]]*//')
  [ -z "$CURRENT" ] && CURRENT=$(grep -m1 -E '^[[:space:]]*-[[:space:]]\[[[:space:]]\]' "$f" | sed -E 's/^[[:space:]]*-[[:space:]]\[[[:space:]]\][[:space:]]*//')
}

render_focused() {
  local f="$1" shown=0 cap=5 item
  parse_status "$f"
  printf '%s📋 %s%s  %s✓%s/%s%s\n' "$B" "$TITLE" "$X" "$DIM" "$DONE" "$TOTAL" "$X"
  while IFS= read -r line; do
    item=$(printf '%s' "$line" | sed -E 's/^[[:space:]]*-[[:space:]]\[[~>]\][[:space:]]*//')
    printf '  %s▸ %s%s\n' "$Y" "$item" "$X"; shown=$((shown+1))
  done < <(grep -E '^[[:space:]]*-[[:space:]]\[[~>]\]' "$f")
  while IFS= read -r line; do
    [ "$shown" -ge "$cap" ] && break
    item=$(printf '%s' "$line" | sed -E 's/^[[:space:]]*-[[:space:]]\[[[:space:]]\][[:space:]]*//')
    printf '  %s▢ %s%s\n' "$DIM" "$item" "$X"; shown=$((shown+1))
  done < <(grep -E '^[[:space:]]*-[[:space:]]\[[[:space:]]\]' "$f")
  local rem=$(( OPEN + PROG - shown )); [ "$rem" -gt 0 ] && printf '  %s…+%s more open%s\n' "$DIM" "$rem" "$X"
}

render_multi() {  # clean per-project kanban glance: ✓done ▸doing ▢todo → current
  local reg="$1" any=0 p cur t
  while IFS= read -r p; do
    [ -z "$p" ] && continue; case "$p" in \#*) continue ;; esac
    p="${p/#\~/$HOME}"; [ -f "$p" ] || continue
    parse_status "$p"; any=1; cur="${CURRENT:0:36}"; t="${TITLE:0:20}"
    printf '%s📋 %-20s%s %s✓%s%s %s▸%s%s %s▢%s%s  %s→ %s%s\n' \
      "$B" "$t" "$X" "$G" "$DONE" "$X" "$Y" "$PROG" "$X" "$DIM" "$OPEN" "$X" "$DIM" "$cur" "$X"
  done < "$reg"
  [ "$any" = 0 ] && printf '  %s(no projects yet — add a STATUS.md)%s\n' "$DIM" "$X"
}

# ---------- locate + render ----------
proj_status=""
if [ -n "${DREAM_STATUS:-}" ] && [ -f "$DREAM_STATUS" ]; then proj_status="$DREAM_STATUS"; fi
if [ -z "$proj_status" ]; then
  d="$DIR"
  while [ -n "$d" ] && [ "$d" != "/" ]; do
    [ -f "$d/STATUS.md" ] && { proj_status="$d/STATUS.md"; break; }
    [ "$d" = "$HOME" ] && break; d="${d%/*}"
  done
fi
if [ -n "$proj_status" ]; then
  render_focused "$proj_status"
elif [ -f "$HOME/.dream-machine/projects.txt" ]; then
  render_multi "$HOME/.dream-machine/projects.txt"
elif [ -f "$HOME/.dream-machine/active-status.md" ]; then
  render_focused "$HOME/.dream-machine/active-status.md"
fi
exit 0
