#!/bin/bash
# Claude Code status line: context gauge (line 1) + project tracker (lines 2+).
#
# Line 1 : [model] dir · 🧠 NN% full (used/max)   [+ ⚠ relay hint when >=70% full]
# Lines 2+: THIS window's project board — only if cwd is inside a tracked project
#   (a STATUS.md found searching cwd up to $HOME). Windows that aren't in a project
#   show just the gauge above; the multi-project kanban lives in the side panel
#   (board.sh --open), not jammed into every window's status line.
#
# Source of truth = STATUS.md files. Full kanban: ~/dream-machine/board.sh
# Reads session JSON from stdin. Never crashes; never prints a fake number.
# (No `set -e`: grep -c returns non-zero on zero matches, which is expected.)

# macOS ships bash 3.2 under a non-UTF-8 locale, which mangles multibyte text
# (box-drawing, block bars) in string ops. Force a UTF-8 ctype so glyphs render.
export LC_ALL="${LC_ALL:-en_US.UTF-8}"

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

_bar() {  # $1=pct $2=width -> block progress bar; raw bytes = locale-proof on bash 3.2
  local pct="$1" w="$2" f i out=""
  local FULL EMPTY; FULL=$(printf '\xe2\x96\x88'); EMPTY=$(printf '\xe2\x96\x91')
  f=$(( pct * w / 100 )); (( f > w )) && f=$w; (( f < 0 )) && f=0
  for ((i=0; i<w; i++)); do [ "$i" -lt "$f" ] && out="$out$FULL" || out="$out$EMPTY"; done
  printf '%s' "$out"
}

render_focused() {  # cool ASCII project panel: gutter + progress bar + the actual checklist
  local f="$1"
  parse_status "$f"
  local pct=0; [ "$TOTAL" -gt 0 ] && pct=$(( DONE * 100 / TOTAL ))
  local AC="$G"   # single calm accent; progress is shown by the bar fill, not alarm colors
  local bar title; bar=$(_bar "$pct" 18); title="${TITLE:0:46}"
  printf '%s▌%s %s%s%s\n' "$AC" "$X" "$B" "$title" "$X"
  printf '%s▌%s %s%s%s %s%d%%%s   %s✓%d%s %s▸%d%s %s○%d%s\n' \
    "$AC" "$X" "$AC" "$bar" "$X" "$B" "$pct" "$X" \
    "$G" "$DONE" "$X" "$B" "$PROG" "$X" "$DIM" "$OPEN" "$X"
  # nothing left to do -> collapse to one line
  if [ "$(( PROG + OPEN ))" -eq 0 ]; then
    [ "$TOTAL" -gt 0 ] && printf '%s▌%s %s✓ all shipped%s\n' "$AC" "$X" "$G" "$X"
    return
  fi
  # the checklist itself — what's left, DOING (▸ bold) then TODO (○ dim), file order, capped
  local cap=6 shown=0 item line
  while IFS= read -r line; do
    [ "$shown" -ge "$cap" ] && break
    item=$(printf '%s' "$line" | sed -E 's/^[[:space:]]*-[[:space:]]\[[~>]\][[:space:]]*//'); item="${item:0:54}"
    printf '%s▌%s %s▸ %s%s%s\n' "$AC" "$X" "$AC" "$B" "$item" "$X"; shown=$((shown+1))
  done < <(grep -E '^[[:space:]]*-[[:space:]]\[[~>]\]' "$f")
  while IFS= read -r line; do
    [ "$shown" -ge "$cap" ] && break
    item=$(printf '%s' "$line" | sed -E 's/^[[:space:]]*-[[:space:]]\[[[:space:]]\][[:space:]]*//'); item="${item:0:54}"
    printf '%s▌%s %s○ %s%s\n' "$AC" "$X" "$DIM" "$item" "$X"; shown=$((shown+1))
  done < <(grep -E '^[[:space:]]*-[[:space:]]\[[[:space:]]\]' "$f")
  local rem=$(( PROG + OPEN - shown )); [ "$rem" -gt 0 ] && printf '%s▌%s %s…+%d more%s\n' "$AC" "$X" "$DIM" "$rem" "$X"
}

render_todos() {  # cool ASCII panel from this window's LIVE session todos (real-time, like the gauge)
  local todos="$1" counts dn prog pend total pct AC bar cap shown st content
  counts=$(printf '%s' "$todos" | jq -r '[([.[]|select(.status=="completed")]|length),([.[]|select(.status=="in_progress")]|length),([.[]|select(.status=="pending")]|length),length]|@tsv' 2>/dev/null)
  [ -z "$counts" ] && return 1
  IFS=$'\t' read -r dn prog pend total <<< "$counts"
  [ "${total:-0}" -eq 0 ] && return 1
  pct=0; [ "$total" -gt 0 ] && pct=$(( dn * 100 / total ))
  AC="$G"; bar=$(_bar "$pct" 18)
  printf '%s▌%s %s%s%s %s· live%s\n' "$AC" "$X" "$B" "$DIR_NAME" "$X" "$DIM" "$X"
  printf '%s▌%s %s%s%s %s%d%%%s   %s✓%d%s %s▸%d%s %s○%d%s\n' \
    "$AC" "$X" "$AC" "$bar" "$X" "$B" "$pct" "$X" "$G" "$dn" "$X" "$B" "$prog" "$X" "$DIM" "$pend" "$X"
  if [ "$(( prog + pend ))" -eq 0 ]; then
    printf '%s▌%s %s✓ all done%s\n' "$AC" "$X" "$G" "$X"; return 0
  fi
  cap=6; shown=0
  while IFS=$'\t' read -r st content; do
    [ "$shown" -ge "$cap" ] && break
    content="${content:0:54}"
    if [ "$st" = "in_progress" ]; then
      printf '%s▌%s %s▸ %s%s%s\n' "$AC" "$X" "$AC" "$B" "$content" "$X"
    else
      printf '%s▌%s %s○ %s%s\n' "$AC" "$X" "$DIM" "$content" "$X"
    fi
    shown=$((shown+1))
  done < <(printf '%s' "$todos" | jq -r '(.[]|select(.status=="in_progress")|"in_progress\t"+.content),(.[]|select(.status=="pending")|"pending\t"+.content)' 2>/dev/null)
  local rem=$(( prog + pend - shown )); [ "$rem" -gt 0 ] && printf '%s▌%s %s…+%d more%s\n' "$AC" "$X" "$DIM" "$rem" "$X"
}

# ---------- locate + render ----------
# 1) LIVE checklist — this window's own session todos, straight from its transcript (real-time)
tx=$(printf '%s' "$input" | jq -r '.transcript_path // empty' 2>/dev/null)
if [ -z "$tx" ] || [ ! -f "$tx" ]; then
  sid=$(printf '%s' "$input" | jq -r '.session_id // empty' 2>/dev/null)
  [ -n "$sid" ] && tx=$(ls -t "$HOME"/.claude/projects/*/"$sid".jsonl 2>/dev/null | head -1)
fi
live_todos=""
if [ -n "$tx" ] && [ -f "$tx" ]; then
  live_todos=$(grep '"name":"TodoWrite"' "$tx" 2>/dev/null | tail -1 \
    | jq -c 'first(.. | objects | select(.name?=="TodoWrite") | .input.todos) // empty' 2>/dev/null)
fi
if [ -n "$live_todos" ] && [ "$live_todos" != "null" ] && [ "$live_todos" != "[]" ]; then
  render_todos "$live_todos"
else
  # 2) fallback — a curated STATUS.md in this window's tree (else just the gauge above)
  proj_status=""
  if [ -n "${DREAM_STATUS:-}" ] && [ -f "$DREAM_STATUS" ]; then proj_status="$DREAM_STATUS"; fi
  if [ -z "$proj_status" ]; then
    d="$DIR"
    while [ -n "$d" ] && [ "$d" != "/" ]; do
      [ -f "$d/STATUS.md" ] && { proj_status="$d/STATUS.md"; break; }
      [ "$d" = "$HOME" ] && break; d="${d%/*}"
    done
  fi
  [ -n "$proj_status" ] && render_focused "$proj_status"
fi
exit 0
