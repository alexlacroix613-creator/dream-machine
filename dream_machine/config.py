import json
from pathlib import Path

DEFAULTS = {
    "memory_dirs": ["~/.claude/projects/*/memory"],
    "claude_md_paths": ["~/.claude/CLAUDE.md"],
    "memory_max_bytes": 24000,
    "report_dir": "~/.dream-machine/reports",
    "backup_dir": "~/.dream-machine/backups",
    "audit_log": "~/.dream-machine/audit.jsonl",
    "change_cap": 25,
    "scrub_banned_tokens": [],
    "allowed_fixes": [],
}

CONFIG_FILENAME = ".dream-machine.json"


def load_config(path: Path | None = None) -> dict:
    """Return DEFAULTS merged with the user's ~/.dream-machine.json (if present)."""
    cfg = dict(DEFAULTS)
    cfg_path = path or (Path.home() / CONFIG_FILENAME)
    if cfg_path.exists():
        user = json.loads(cfg_path.read_text())
        cfg.update(user)
    return cfg
