import json
from pathlib import Path
from dream_machine.safety import backup_file, AuditLog, ChangeCap, ChangeCapExceeded
import pytest


def test_backup_copies_with_timestamp(tmp_path):
    src = tmp_path / "MEMORY.md"
    src.write_text("hello")
    backup_dir = tmp_path / "backups"
    out = backup_file(src, backup_dir)
    assert out.exists()
    assert out.read_text() == "hello"
    assert out.parent == backup_dir
    assert src.name in out.name  # timestamp prefixed/suffixed onto original name


def test_audit_log_appends_jsonl(tmp_path):
    log = AuditLog(tmp_path / "audit.jsonl")
    log.record("detect", "MEMORY.md", "over cap")
    log.record("detect", "CLAUDE.md", "broken path")
    lines = (tmp_path / "audit.jsonl").read_text().strip().splitlines()
    assert len(lines) == 2
    first = json.loads(lines[0])
    assert first["action"] == "detect"
    assert first["target"] == "MEMORY.md"
    assert "ts" in first


def test_change_cap_raises_over_limit():
    cap = ChangeCap(limit=2)
    cap.bump()
    cap.bump()
    with pytest.raises(ChangeCapExceeded):
        cap.bump()
