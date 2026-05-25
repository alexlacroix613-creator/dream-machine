# dream-machine

A deterministic-first "system doctor" for [Claude Code](https://claude.com/claude-code) setups.
It runs cheaply in the background and keeps your agent **smart, not dumb** — by catching the
ways a long-lived Claude Code setup quietly decoheres:

- **memory-health** — your auto-memory `MEMORY.md` grew past the byte cap and its tail
  stopped loading.
- **broken-paths** — your `CLAUDE.md` / memory files reference files that no longer exist
  and steer the agent wrong.
- **dead-crons** — a scheduled job points at a script that was moved or deleted.

The **doctor** (above) detects and reports — it never modifies your files. The **cockpit**
(a context-window gauge + live to-do list in Claude Code's bottom status line) ships now too;
turn it on with [`./wire-cockpit.sh`](#turn-on-the-cockpit). Auto-fix and a `/handoff` helper
are Phase 2.

## Requirements

Python 3.11 or newer.

## Install

```bash
git clone https://github.com/alexlacroix613-creator/dream-machine.git
cd dream-machine
./install.sh            # pip-installs `dream`, writes a default config, copies the cockpit
dream run
```

Prefer to do it by hand? `pip install -e .` then `dream init` (writes `~/.dream-machine.json`
from defaults), edit the paths/tokens, and `dream run`. Remove everything with `./install.sh --uninstall`.

No pip? You can run it straight from the clone with `./bin/dream run` (it auto-selects a
Python >= 3.11 on your PATH).

## Turn on the cockpit

The cockpit is the live bar at the **bottom of Claude Code**: `[model] dir · 🧠 NN% full`
plus your running to-do list. It's standalone bash + `jq` (no Python needed). Turning it on
edits `settings.json`, so it's a separate, opt-in step — it backs up every file first and is
undoable:

```bash
./wire-cockpit.sh                # gauge + to-do list in the status line
./wire-cockpit.sh --with-kanban  # also auto-open the pop-out kanban side panel (macOS)
./wire-cockpit.sh --unwire       # restore settings.json from the newest backup
```

Then start a **new** Claude Code session. Requires `jq` (`brew install jq` on macOS).

## Configuration

All machine-specific paths live in `~/.dream-machine.json` (never committed). Run `dream init`
to create it from defaults, or copy `examples/dream-machine.example.json`.

## Fixing (opt-in, off by default)

Phase 1 is detect-only. The auto-fixer is opt-in and **dry-run by default** — it proposes,
it does not touch your files:

```bash
dream fix          # show what it *would* change (dry-run)
```

To let a specific fix actually run, add its name to `allowed_fixes` in `~/.dream-machine.json`
(e.g. `"allowed_fixes": ["memory_compact"]`) and then:

```bash
dream fix --apply  # applies only allow-listed fixes; backs up every file first, and audits each change
```

`memory_compact` brings an over-cap `MEMORY.md` back under its byte limit by moving the
overflow lines into a sibling `MEMORY.archive.md` (originals are backed up first). Richer,
entry-aware compression is planned for Phase 2.

## Privacy / publishing

`dream-machine` ships a leak firewall. Before pushing a fork, run:

```bash
dream scrub .
```

It fails (exit 1) if it finds emails, `/Users/<name>` paths, secret-like strings, or any
token you listed in `scrub_banned_tokens`. Inside a git repo it scans only tracked files
(your publish surface); elsewhere it falls back to a full directory walk. No personal or
business data should ever reach the repo.

## License

MIT.
