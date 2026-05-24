"""Phase-1 minimal auto-fixers.

Dry-run by default. A fix mutates a file only when dry_run=False AND its name is on
the AllowList — backed up, ChangeCap-bumped, and audited first. Fixers are matched to
findings by detector name; threading the Finding.fixable flag is deliberately left to Phase 2.
"""
from pathlib import Path
from .config import DEFAULTS
from .safety import backup_file


class MemoryCompactFixer:
    """Bring an over-cap MEMORY.md back under its byte cap by moving overflow lines to an archive."""
    name = "memory_compact"

    def applies_to(self, finding) -> bool:
        return finding.detector == "memory_health"

    def _split(self, path: Path, max_bytes: int):
        lines = path.read_text(encoding="utf-8").splitlines(keepends=True)
        kept, size = [], 0
        for ln in lines:
            b = len(ln.encode("utf-8"))
            if size + b > max_bytes:
                break
            kept.append(ln)
            size += b
        return kept, lines[len(kept):]

    def propose(self, finding, config) -> str:
        path = Path(finding.target)
        max_bytes = int(config.get("memory_max_bytes", DEFAULTS["memory_max_bytes"]))
        try:
            _, overflow = self._split(path, max_bytes)
        except OSError:
            return f"would compact {path} (currently unreadable)"
        over_bytes = sum(len(l.encode("utf-8")) for l in overflow)
        return (f"move the last {len(overflow)} line(s) ({over_bytes} bytes) of {path.name} "
                f"into {path.stem}.archive.md to get under the {max_bytes}-byte cap (backup first)")

    def apply(self, finding, config, backup_dir) -> dict:
        path = Path(finding.target)
        max_bytes = int(config.get("memory_max_bytes", DEFAULTS["memory_max_bytes"]))
        backup = backup_file(path, Path(backup_dir).expanduser())
        kept, overflow = self._split(path, max_bytes)
        archive = path.parent / f"{path.stem}.archive.md"
        with archive.open("a", encoding="utf-8") as f:
            f.writelines(overflow)
        path.write_text("".join(kept), encoding="utf-8")
        return {"backup": str(backup), "archived_lines": len(overflow), "archive": str(archive)}


FIXERS = [MemoryCompactFixer()]


def run_fixes(findings, config, allowlist, audit, change_cap, dry_run=True, fixers=None):
    """Propose (and, only when un-gated, apply) fixes. Returns a list of result dicts.

    Mutation requires BOTH dry_run=False AND allowlist.allows(fixer.name). Every action audited.
    """
    fixers = FIXERS if fixers is None else fixers
    backup_dir = config.get("backup_dir", DEFAULTS["backup_dir"])
    results = []
    for finding in findings:
        for fx in fixers:
            if not fx.applies_to(finding):
                continue
            proposal = fx.propose(finding, config)
            if dry_run or not allowlist.allows(fx.name):
                audit.record("fix-proposed", finding.target, f"{fx.name}: {proposal}")
                results.append({"fixer": fx.name, "target": finding.target,
                                "applied": False, "proposal": proposal})
            else:
                change_cap.bump()
                detail = fx.apply(finding, config, backup_dir)
                audit.record("fix-applied", finding.target, f"{fx.name}: {detail}")
                results.append({"fixer": fx.name, "target": finding.target,
                                "applied": True, "detail": detail})
            break
    return results
