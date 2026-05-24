import json
import shutil
from datetime import datetime, timezone
from pathlib import Path


def backup_file(src: Path, backup_dir: Path) -> Path:
    """Copy src into backup_dir with a UTC timestamp in the filename. Returns the copy."""
    backup_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    dest = backup_dir / f"{src.name}.{stamp}.bak"
    shutil.copy2(src, dest)
    return dest


class AuditLog:
    """Append-only JSONL log of everything the doctor sees or does."""

    def __init__(self, path: Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def record(self, action: str, target: str, detail: str = "") -> None:
        entry = {
            "ts": datetime.now(timezone.utc).isoformat(),
            "action": action,
            "target": target,
            "detail": detail,
        }
        with self.path.open("a") as f:
            f.write(json.dumps(entry) + "\n")


class ChangeCapExceeded(Exception):
    """Raised when a run would change more than the configured number of things."""


class ChangeCap:
    """Hard ceiling on mutating actions per run. Phase 2 fixers must bump() before each change."""

    def __init__(self, limit: int):
        self.limit = limit
        self.count = 0

    def bump(self) -> None:
        self.count += 1
        if self.count > self.limit:
            raise ChangeCapExceeded(f"change cap {self.limit} exceeded")


class AllowList:
    """Names of fix types sanctioned to mutate files. Empty by default — fixes are opt-in.

    A fixer whose name is not on the list can only be proposed (dry-run), never applied.
    """

    def __init__(self, allowed=None):
        self._allowed = set(allowed or [])

    def allows(self, name: str) -> bool:
        return name in self._allowed
