import re
import subprocess
import sys
from pathlib import Path

_EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
_HOME_PATH = re.compile(r"/Users/[A-Za-z0-9._-]+")
_KEY = re.compile(r"(sk-[A-Za-z0-9]{8,}|AKIA[0-9A-Z]{12,}|api[_-]?key\s*[=:]\s*['\"][^'\"]+)", re.I)

# Files we never scan. `tests` is skipped on purpose: test fixtures deliberately
# contain leak-shaped strings (fake emails, /Users/ paths) to exercise this scanner.
_SKIP_DIRS = {".git", "__pycache__", ".pytest_cache", "local", "tests", ".venv"}
_SKIP_SUFFIX = {".png", ".jpg", ".jpeg", ".webp", ".pdf", ".zip", ".psd", ".xlsx", ".xlsb", ".xls"}


def _scan_file(path: Path, rel: str, banned: list[str]) -> list[dict]:
    """Scan one file for leaks. `rel` is the repo-relative path (used for skip rules + reporting)."""
    if any(part in _SKIP_DIRS for part in Path(rel).parts):
        return []
    if Path(rel).suffix.lower() in _SKIP_SUFFIX:
        return []
    try:
        text = Path(path).read_text(errors="ignore")
    except OSError:
        return []
    hits: list[dict] = []
    low = text.lower()
    for tok in banned:
        if tok in low:
            hits.append({"file": rel, "kind": "banned_token", "match": tok})
    if _EMAIL.search(text):
        hits.append({"file": rel, "kind": "email", "match": _EMAIL.search(text).group()})
    if _HOME_PATH.search(text):
        hits.append({"file": rel, "kind": "home_path", "match": _HOME_PATH.search(text).group()})
    if _KEY.search(text):
        hits.append({"file": rel, "kind": "secret", "match": "<redacted>"})
    return hits


def scan_for_leaks(root: Path, banned_tokens: list[str]) -> list[dict]:
    """Walk every file under `root` (minus skip dirs) and report leak hits."""
    root = Path(root)
    banned = [t.lower() for t in banned_tokens if t.strip()]
    hits: list[dict] = []
    for path in root.rglob("*"):
        if path.is_dir():
            continue
        rel = str(path.relative_to(root))
        hits += _scan_file(path, rel, banned)
    return hits


def _tracked_files(root: Path) -> list[str] | None:
    """Return repo-relative paths of git-tracked files, or None if `root` isn't a usable git repo."""
    try:
        out = subprocess.run(
            ["git", "ls-files"], cwd=str(root),
            capture_output=True, text=True, timeout=10,
        )
    except (FileNotFoundError, subprocess.SubprocessError):
        return None
    if out.returncode != 0:
        return None
    return [line for line in out.stdout.splitlines() if line.strip()]


def scan_tracked(root: Path, banned_tokens: list[str]) -> list[dict]:
    """Scan only git-tracked files (the publish surface). Falls back to a full walk off-repo."""
    root = Path(root)
    files = _tracked_files(root)
    if files is None:
        return scan_for_leaks(root, banned_tokens)
    banned = [t.lower() for t in banned_tokens if t.strip()]
    hits: list[dict] = []
    for rel in files:
        hits += _scan_file(root / rel, rel, banned)
    return hits


def main(argv: list[str]) -> int:
    from .config import load_config
    root = Path(argv[1]) if len(argv) > 1 else Path.cwd()
    cfg = load_config()
    hits = scan_tracked(root, cfg.get("scrub_banned_tokens", []))
    if hits:
        print(f"LEAK CHECK FAILED — {len(hits)} hit(s):")
        for h in hits:
            print(f"  {h['file']}: {h['kind']} ({h['match']})")
        return 1
    print("LEAK CHECK PASSED — no personal/business data found.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
