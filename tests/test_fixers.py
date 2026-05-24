import pytest
from pathlib import Path
from dream_machine.detectors.base import Finding
from dream_machine.safety import AllowList, AuditLog, ChangeCap, ChangeCapExceeded
from dream_machine.fixers import run_fixes


def _mem(tmp_path, n=2000):
    p = tmp_path / "MEMORY.md"
    p.write_text("".join(f"line {i}\n" for i in range(n)))
    return p


def _cfg(tmp_path, max_bytes=200):
    return {"memory_max_bytes": max_bytes, "backup_dir": str(tmp_path / "backups"),
            "audit_log": str(tmp_path / "audit.jsonl"), "change_cap": 25}


def _finding(p):
    return Finding(detector="memory_health", severity="critical", target=str(p), message="too big")


def test_allowlist_allows():
    assert AllowList(["x"]).allows("x")
    assert not AllowList(["x"]).allows("y")
    assert not AllowList().allows("x")


def test_dry_run_proposes_without_modifying(tmp_path):
    p = _mem(tmp_path); before = p.read_text(); cfg = _cfg(tmp_path)
    audit = AuditLog(Path(cfg["audit_log"]))
    results = run_fixes([_finding(p)], cfg, AllowList(["memory_compact"]), audit, ChangeCap(25), dry_run=True)
    assert results[0]["applied"] is False
    assert p.read_text() == before


def test_not_allowed_never_applies_even_when_not_dry_run(tmp_path):
    # THE second-gate test: dry_run=False but fix NOT on the allowlist -> no mutation.
    p = _mem(tmp_path); before = p.read_text(); cfg = _cfg(tmp_path)
    audit = AuditLog(Path(cfg["audit_log"]))
    results = run_fixes([_finding(p)], cfg, AllowList([]), audit, ChangeCap(25), dry_run=False)
    assert results[0]["applied"] is False
    assert p.read_text() == before
    log = Path(cfg["audit_log"]).read_text()
    assert "fix-proposed" in log and "fix-applied" not in log


def test_applies_when_allowed_and_not_dry_run(tmp_path):
    p = _mem(tmp_path); cfg = _cfg(tmp_path)
    audit = AuditLog(Path(cfg["audit_log"]))
    results = run_fixes([_finding(p)], cfg, AllowList(["memory_compact"]), audit, ChangeCap(25), dry_run=False)
    assert results[0]["applied"] is True
    assert len(p.read_text().encode("utf-8")) <= cfg["memory_max_bytes"]
    archive = tmp_path / "MEMORY.archive.md"
    assert archive.exists() and archive.read_text()           # overflow preserved
    assert list((tmp_path / "backups").glob("MEMORY.md.*.bak"))  # backed up first
    assert "fix-applied" in Path(cfg["audit_log"]).read_text()


def test_fixer_skips_unrelated_detector(tmp_path):
    other = Finding(detector="broken_paths", severity="warn", target="/x", message="m")
    cfg = _cfg(tmp_path); audit = AuditLog(Path(cfg["audit_log"]))
    results = run_fixes([other], cfg, AllowList(["memory_compact"]), audit, ChangeCap(25), dry_run=False)
    assert results == []


def test_change_cap_exceeded_propagates(tmp_path):
    p1 = _mem(tmp_path)
    d2 = tmp_path / "d2"; d2.mkdir()
    p2 = d2 / "MEMORY.md"; p2.write_text("".join(f"line {i}\n" for i in range(2000)))
    cfg = _cfg(tmp_path)
    audit = AuditLog(Path(cfg["audit_log"]))
    with pytest.raises(ChangeCapExceeded):
        run_fixes([_finding(p1), _finding(p2)], cfg, AllowList(["memory_compact"]),
                  audit, ChangeCap(1), dry_run=False)
